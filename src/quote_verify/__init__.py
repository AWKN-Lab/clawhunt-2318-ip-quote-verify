"""金句逐字校验、去重与原文时间戳定位（ClawHunt #2318 / S5-IP-017 最小样品）。

纯函数加写库函数，不读真实数据、不发任何请求，只用虚构测试数据。
"""

from .normalize import FILLER_WORDS, normalize
from .verify import (
    Candidate,
    Location,
    OutputVersions,
    Segment,
    jaccard,
    process_candidates,
    verify_candidate,
    write_kept,
)

__all__ = [
    "FILLER_WORDS",
    "normalize",
    "Candidate",
    "Location",
    "OutputVersions",
    "Segment",
    "jaccard",
    "process_candidates",
    "verify_candidate",
    "write_kept",
]
