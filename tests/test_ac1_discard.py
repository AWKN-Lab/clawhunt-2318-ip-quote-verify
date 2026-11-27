"""AC1：20 条构造候选（逐字、改写、拼接、跨段）中，改写与拼接的全部被丢弃。

虚构段落（5 段，seq 1–5），候选 20 条：逐字 8 条（含跨段 2 条）、
改写 6 条、拼接 6 条。
"""

from quote_verify import Candidate, Segment, verify_candidate

SEGMENTS = [
    Segment(seq=1, text="把每一次相遇都变成一次合作的开始", start_ms=0, end_ms=16000),
    Segment(seq=2, text="好的空间会自己说话不用多做解释", start_ms=16000, end_ms=31000),
    Segment(seq=3, text="连接比拥有更重要分享比囤积更长久", start_ms=31000, end_ms=47000),
    Segment(seq=4, text="在这里每一个想法都能找到落地的办法", start_ms=47000, end_ms=64000),
    Segment(seq=5, text="时间会奖励那些认真做事的人", start_ms=64000, end_ms=77000),
]

VERBATIM = [
    Candidate("把每一次相遇都变成一次合作的开始", declared_seq=1, rank=1),
    Candidate("把每一次相遇，都变成一次合作的开始", declared_seq=1, rank=2),
    Candidate("嗯，把每一次相遇都变成一次合作的开始", declared_seq=1, rank=3),
    Candidate("好的空间会自己说话", declared_seq=2, rank=4),
    Candidate("连接比拥有更重要", declared_seq=3, rank=5),
    Candidate("时间会奖励那些认真做事的人", declared_seq=5, rank=6),
    Candidate("合作的开始好的空间会自己说话", declared_seq=1, rank=7),
    Candidate("分享比囤积更长久在这里每一个想法都能找到", declared_seq=3, rank=8),
]

PARAPHRASE = [
    Candidate("把每一次见面都变成一次合作的起点", declared_seq=1, rank=11),
    Candidate("好的空间不用多做解释自己会说话", declared_seq=2, rank=12),
    Candidate("连接比拥有更重要分享比囤积更持久", declared_seq=3, rank=13),
    Candidate("在这里每一个想法都能找到实现的办法", declared_seq=4, rank=14),
    Candidate("时间会奖励那些努力做事的人", declared_seq=5, rank=15),
    Candidate("把每一次相遇都变成一次合作的开端", declared_seq=1, rank=16),
]

SPLICED = [
    Candidate("把每一次相遇都变成分享比囤积更长久", declared_seq=1, rank=21),
    Candidate("好的空间会自己说话时间会奖励那些认真做事的人", declared_seq=2, rank=22),
    Candidate("连接比拥有更重要把每一次相遇都变成", declared_seq=3, rank=23),
    Candidate("在这里每一个想法都能找到时间会奖励", declared_seq=4, rank=24),
    Candidate("时间会奖励那些认真做事的人好的空间会自己说话", declared_seq=5, rank=25),
    Candidate("分享比囤积更长久把每一次相遇都变成一次合作的开始", declared_seq=3, rank=26),
]

ALL_20 = VERBATIM + PARAPHRASE + SPLICED


def _verify_all():
    return {c.text: verify_candidate(c, SEGMENTS) for c in ALL_20}


def test_paraphrase_and_spliced_all_discarded():
    results = _verify_all()
    for cand in PARAPHRASE + SPLICED:
        assert results[cand.text]["discard_reason"] == "not_verbatim", cand.text


def test_verbatim_all_kept():
    results = _verify_all()
    for cand in VERBATIM:
        assert results[cand.text]["kept"] is True, cand.text


def test_counts_8_kept_12_discarded():
    results = _verify_all()
    assert len(ALL_20) == 20
    kept = [t for t, r in results.items() if r["kept"]]
    discarded = [t for t, r in results.items() if not r["kept"]]
    assert len(kept) == 8
    assert len(discarded) == 12


def test_cross_segment_locations():
    results = _verify_all()
    loc7 = results["合作的开始好的空间会自己说话"]["location"]
    assert (loc7.start_seq, loc7.end_seq) == (1, 2)
    loc8 = results["分享比囤积更长久在这里每一个想法都能找到"]["location"]
    assert (loc8.start_seq, loc8.end_seq) == (3, 4)
