"""通用行为：窗口、偏移、计数、写库、归一化。"""

from quote_verify import (
    Candidate,
    OutputVersions,
    Segment,
    normalize,
    process_candidates,
    verify_candidate,
    write_kept,
)

SEGMENTS = [
    Segment(seq=1, text="把每一次相遇都变成一次合作的开始", start_ms=0, end_ms=16000),
    Segment(seq=2, text="好的空间会自己说话不用多做解释", start_ms=16000, end_ms=31000),
    Segment(seq=5, text="时间会奖励那些认真做事的人", start_ms=64000, end_ms=77000),
]


def test_window_only_plus_minus_two_segments():
    # 逐字出自 seq 5，但声明 seq 1：窗口只到 seq 3，找不到。
    result = verify_candidate(
        Candidate("时间会奖励那些认真做事的人", declared_seq=1), SEGMENTS)
    assert result == {"kept": False, "location": None,
                      "discard_reason": "not_verbatim"}


def test_offsets_recorded():
    result = verify_candidate(Candidate("合作的开始", declared_seq=1), SEGMENTS)
    assert result["kept"] is True
    loc = result["location"]
    assert (loc.start_seq, loc.end_seq) == (1, 1)
    assert (loc.start_offset, loc.end_offset) == (11, 15)


def test_discard_counts_shape():
    result = process_candidates(
        [Candidate("把每一次见面都变成一次合作的起点", declared_seq=1, rank=1),
         Candidate("把每一次相遇都变成一次合作的开始", declared_seq=1, rank=2)],
        SEGMENTS)
    assert result["kept_count"] == 1
    assert result["discard_counts"] == {"not_verbatim": 1, "duplicate": 0}


def test_write_kept_rows():
    result = process_candidates(
        [Candidate("把每一次相遇都变成一次合作的开始", declared_seq=1, rank=1)],
        SEGMENTS)
    store = OutputVersions()
    n = write_kept(store, result)
    assert n == 1
    assert len(store.rows) == 1
    row = store.rows[0]
    assert row["output_type"] == "quote_card"
    assert row["text"] == "把每一次相遇都变成一次合作的开始"
    assert (row["start_seq"], row["end_seq"]) == (1, 1)
    assert row["start_ms"] <= row["end_ms"]


def test_normalize_fullwidth_and_filler():
    text, _ = normalize("嗯，把每一次相遇，都变成一次合作的开始")
    assert text == "把每一次相遇都变成一次合作的开始"


def test_empty_candidate_discarded():
    result = verify_candidate(Candidate("，。", declared_seq=1), SEGMENTS)
    assert result["kept"] is False
    assert result["discard_reason"] == "not_verbatim"
