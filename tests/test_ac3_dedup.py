"""AC3：相似度 >= 0.8 的重复候选只保留 1 条。"""

from quote_verify import Candidate, Segment, jaccard, process_candidates

SEGMENTS = [
    Segment(seq=1, text="把每一次相遇都变成一次合作的开始", start_ms=0, end_ms=16000),
    # seq 2 是另一段原文里的近似金句：逐字成立，但与已有金句只差一字。
    Segment(seq=2, text="把每一次相遇都变成一次合作的开端", start_ms=16000, end_ms=32000),
    Segment(seq=5, text="时间会奖励那些认真做事的人", start_ms=64000, end_ms=77000),
]

EXISTING = ["把每一次相遇都变成一次合作的开始"]


def test_identical_duplicate_discarded():
    result = process_candidates(
        [Candidate("把每一次相遇都变成一次合作的开始", declared_seq=1, rank=1)],
        SEGMENTS, existing_quotes=EXISTING,
    )
    assert result["kept_count"] == 0
    assert result["discard_counts"] == {"not_verbatim": 0, "duplicate": 1}


def test_near_duplicate_jaccard_above_threshold():
    # 只差一字：始 -> 端；字符集交 13 并 15，Jaccard = 0.8667 >= 0.8。
    assert jaccard("把每一次相遇都变成一次合作的开始",
                   "把每一次相遇都变成一次合作的开端") >= 0.8
    result = process_candidates(
        [Candidate("把每一次相遇都变成一次合作的开端", declared_seq=2, rank=1)],
        SEGMENTS, existing_quotes=EXISTING,
    )
    assert result["kept_count"] == 0
    assert result["discard_counts"]["duplicate"] == 1


def test_different_quote_kept():
    assert jaccard("把每一次相遇都变成一次合作的开始",
                   "时间会奖励那些认真做事的人") < 0.8
    result = process_candidates(
        [Candidate("时间会奖励那些认真做事的人", declared_seq=5, rank=1)],
        SEGMENTS, existing_quotes=EXISTING,
    )
    assert result["kept_count"] == 1
    assert result["discard_counts"] == {"not_verbatim": 0, "duplicate": 0}


def test_rank_keeps_first_of_duplicates():
    cands = [
        Candidate("把每一次相遇都变成一次合作的开始", declared_seq=1, rank=1),
        Candidate("把每一次相遇都变成一次合作的开始", declared_seq=1, rank=2),
        Candidate("把每一次相遇都变成一次合作的开端", declared_seq=2, rank=3),
    ]
    result = process_candidates(cands, SEGMENTS, existing_quotes=[])
    assert result["kept_count"] == 1
    assert result["kept"][0]["candidate"].rank == 1
    assert result["discard_counts"] == {"not_verbatim": 0, "duplicate": 2}
