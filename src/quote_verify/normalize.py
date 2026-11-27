"""归一化：全角半角统一、去标点、去空白、去口语填充词。

normalize(text) 返回 (归一化串, 映射表)；映射表第 i 项是归一化串第 i 个
字符在原文中的下标，供时间戳定位回原文字符使用。
"""

from __future__ import annotations

import unicodedata

# 口语填充词表：只去这些词，不改其他实词；改写类候选改的是实词，不会被
# 填充词表放过（见 tests/test_ac1_discard.py 的改写用例）。
FILLER_WORDS = (
    "嗯",
    "啊",
    "呃",
    "那个",
    "这个",
    "就是",
    "然后",
    "其实",
    "吧",
    "呢",
    "嘛",
    "哦",
    "哈",
    "呀",
)


def _is_kept(ch: str) -> bool:
    if ch.isspace():
        return False
    # 标点（中英文标点都在 P 大类里）一律去掉。
    return not unicodedata.category(ch).startswith("P")


def normalize(text: str) -> tuple[str, list[int]]:
    """归一化并返回原文下标映射。"""
    # NFKC：全角字母/数字/标点统一成半角，全角空格变半角空格。
    folded = unicodedata.normalize("NFKC", text)
    # 先按原文顺序去掉填充词（多字词优先按出现位置删），再逐字过滤。
    cleaned_chars: list[str] = []
    cleaned_index: list[int] = []
    i = 0
    # 填充词按长度降序试配，避免 "那个" 被拆成单字误判。
    fillers = sorted(FILLER_WORDS, key=len, reverse=True)
    while i < len(folded):
        matched = False
        for word in fillers:
            if folded.startswith(word, i):
                i += len(word)
                matched = True
                break
        if matched:
            continue
        cleaned_chars.append(folded[i])
        cleaned_index.append(i)
        i += 1
    out_chars: list[str] = []
    out_index: list[int] = []
    for ch, idx in zip(cleaned_chars, cleaned_index):
        if _is_kept(ch):
            out_chars.append(ch)
            out_index.append(idx)
    return "".join(out_chars), out_index
