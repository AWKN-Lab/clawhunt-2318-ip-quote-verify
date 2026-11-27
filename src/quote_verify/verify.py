"""逐字校验、时间戳定位、相似度去重与写库。

约定（与任务描述一致）：
- 在声明的 seq 及其前后各 2 段内做子串匹配：把窗口内各段的归一化文本
  按 seq 顺序拼接后找子串，命中位置再映射回 (seq, 段内原文下标)。
  跨段的逐字原文因此能被保留（start_seq != end_seq），拼接/改写
  的候选不是窗口内的连续子串，直接丢弃。
- 匹配失败的候选直接丢弃，discard_reason=not_verbatim。
- 字符级 Jaccard >= 0.8 视为重复，只保留排名靠前（rank 最小）的一条。
- 通过的候选写入 ip_output_versions（output_type=quote_card）。
- 时间戳：段带逐字时间戳（char_ms，第 i 个原文字符的起始毫秒）时按
  逐字时间戳算；没有时按段内字数比例估算。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .normalize import normalize

DEDUP_THRESHOLD = 0.8
WINDOW = 2


@dataclass(frozen=True)
class Segment:
    """一段原文。char_ms 与 text 等长时为逐字时间戳，否则按比例估算。"""

    seq: int
    text: str
    start_ms: int
    end_ms: int
    char_ms: tuple[int, ...] | list[int] | None = None


@dataclass(frozen=True)
class Candidate:
    text: str
    declared_seq: int
    rank: int = 0


@dataclass(frozen=True)
class Location:
    start_seq: int
    end_seq: int
    start_offset: int  # 起始字符在起始段原文中的下标
    end_offset: int  # 末尾字符在末尾段原文中的下标
    start_ms: int
    end_ms: int


def _char_ms_estimate(seg: Segment, idx: int) -> int:
    """无逐字时间戳时按字数比例估算第 idx 个字符的起始毫秒。"""
    n = len(seg.text)
    if n == 0:
        return seg.start_ms
    span = seg.end_ms - seg.start_ms
    return seg.start_ms + (idx / n) * span


def _char_start_ms(seg: Segment, idx: int) -> int:
    if seg.char_ms is not None and 0 <= idx < len(seg.char_ms):
        return int(seg.char_ms[idx])
    return int(_char_ms_estimate(seg, idx))


def _char_end_ms(seg: Segment, idx: int) -> int:
    """第 idx 个字符的结束毫秒（下一字符起点，或段尾）。"""
    if seg.char_ms is not None and 0 <= idx < len(seg.char_ms):
        if idx + 1 < len(seg.char_ms):
            return int(seg.char_ms[idx + 1])
        return int(seg.end_ms)
    n = len(seg.text)
    if n == 0:
        return int(seg.end_ms)
    span = seg.end_ms - seg.start_ms
    return int(seg.start_ms + ((idx + 1) / n) * span)


def locate(candidate_text: str, segments: list[Segment], declared_seq: int) -> Location | None:
    """在 declared_seq 前后各 2 段的窗口内找逐字子串，找不到返回 None。"""
    cand_norm, _ = normalize(candidate_text)
    if not cand_norm:
        return None
    window = sorted(
        (s for s in segments if abs(s.seq - declared_seq) <= WINDOW),
        key=lambda s: s.seq,
    )
    if not window:
        return None
    # 拼接窗口归一化文本，并记每个归一化字符属于哪段、原文下标。
    joined: list[str] = []
    owners: list[tuple[Segment, int]] = []
    for seg in window:
        norm, mapping = normalize(seg.text)
        joined.append(norm)
        owners.extend((seg, idx) for idx in mapping)
    haystack = "".join(joined)
    pos = haystack.find(cand_norm)
    if pos < 0:
        return None
    first_seg, first_idx = owners[pos]
    last_seg, last_idx = owners[pos + len(cand_norm) - 1]
    return Location(
        start_seq=first_seg.seq,
        end_seq=last_seg.seq,
        start_offset=first_idx,
        end_offset=last_idx,
        start_ms=_char_start_ms(first_seg, first_idx),
        end_ms=_char_end_ms(last_seg, last_idx),
    )


def verify_candidate(candidate: Candidate, segments: list[Segment]) -> dict:
    """校验一条候选。返回 {"kept": bool, "location": Location|None,
    "discard_reason": str|None}。"""
    loc = locate(candidate.text, segments, candidate.declared_seq)
    if loc is None:
        return {"kept": False, "location": None, "discard_reason": "not_verbatim"}
    return {"kept": True, "location": loc, "discard_reason": None}


def jaccard(a: str, b: str) -> float:
    """字符级 Jaccard（归一化后按字符集合算）。"""
    set_a = set(normalize(a)[0])
    set_b = set(normalize(b)[0])
    if not set_a and not set_b:
        return 1.0
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


def process_candidates(
    candidates: list[Candidate],
    segments: list[Segment],
    existing_quotes: list[str] | None = None,
) -> dict:
    """先逐字校验（失败丢弃），再与已有金句 + 已保留的做去重。

    返回 {"kept": [...], "discarded": [{"text","reason"}], "kept_count": int,
    "discard_counts": {"not_verbatim": int, "duplicate": int}}；
    kept 每项为 {"candidate": Candidate, "location": Location}。
    """
    existing = list(existing_quotes or [])
    kept: list[dict] = []
    discarded: list[dict] = []
    counts = {"not_verbatim": 0, "duplicate": 0}
    for cand in sorted(candidates, key=lambda c: c.rank):
        result = verify_candidate(cand, segments)
        if not result["kept"]:
            discarded.append({"text": cand.text, "reason": "not_verbatim"})
            counts["not_verbatim"] += 1
            continue
        if any(jaccard(cand.text, q) >= DEDUP_THRESHOLD for q in existing):
            discarded.append({"text": cand.text, "reason": "duplicate"})
            counts["duplicate"] += 1
            continue
        kept.append({"candidate": cand, "location": result["location"]})
        existing.append(cand.text)
    return {
        "kept": kept,
        "discarded": discarded,
        "kept_count": len(kept),
        "discard_counts": counts,
    }


@dataclass
class OutputVersions:
    """ip_output_versions 的内存替身：只记行，不连真实数据库。"""

    rows: list[dict] = field(default_factory=list)


def write_kept(store: OutputVersions, processed: dict) -> int:
    """把通过的候选写入 ip_output_versions（output_type=quote_card）。"""
    for item in processed["kept"]:
        cand = item["candidate"]
        loc = item["location"]
        store.rows.append(
            {
                "output_type": "quote_card",
                "text": cand.text,
                "start_seq": loc.start_seq,
                "end_seq": loc.end_seq,
                "start_offset": loc.start_offset,
                "end_offset": loc.end_offset,
                "start_ms": loc.start_ms,
                "end_ms": loc.end_ms,
            }
        )
    return len(processed["kept"])
