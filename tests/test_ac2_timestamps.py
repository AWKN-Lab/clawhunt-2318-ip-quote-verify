"""AC2：保留候选的 start_ms / end_ms 与虚构样例标注误差不超过 1 秒。"""

from quote_verify import Candidate, Segment, verify_candidate

TEXT_10 = "把每一次相遇都变成光"  # 10 字


def test_char_timestamps_exact():
    seg = Segment(
        seq=1, text=TEXT_10, start_ms=0, end_ms=1000,
        char_ms=tuple(i * 100 for i in range(10)),
    )
    result = verify_candidate(Candidate("每一次相遇", declared_seq=1), [seg])
    assert result["kept"] is True
    loc = result["location"]
    assert (loc.start_ms, loc.end_ms) == (100, 600)


def test_proportional_estimate_within_1s_of_annotation():
    seg = Segment(seq=1, text=TEXT_10, start_ms=0, end_ms=10000)
    result = verify_candidate(Candidate("一次相遇都", declared_seq=1), [seg])
    assert result["kept"] is True
    loc = result["location"]
    # 虚构样例标注：start 2100ms / end 6900ms；按字数比例估算为 2000/7000。
    assert abs(loc.start_ms - 2100) <= 1000
    assert abs(loc.end_ms - 6900) <= 1000


def test_last_char_end_ms_is_segment_end():
    seg = Segment(
        seq=1, text=TEXT_10, start_ms=0, end_ms=1000,
        char_ms=tuple(i * 100 for i in range(10)),
    )
    result = verify_candidate(Candidate("成光", declared_seq=1), [seg])
    assert result["kept"] is True
    loc = result["location"]
    assert (loc.start_ms, loc.end_ms) == (800, 1000)
