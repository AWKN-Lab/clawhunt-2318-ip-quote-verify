"""生成 MANIFEST.sha256：列入全部入仓文件（除 MANIFEST 自身与 evidence 日志）。

排除：.venv、__pycache__、.pytest_cache、.git、MANIFEST.sha256 自身、
evidence/*.log（自测输出日志，写入即改变自身哈希，无法列入清单自证）。
用法：python3 scripts/make_manifest.py（在仓根运行）。
"""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache"}
SKIP_FILES = {"MANIFEST.sha256"}


def main() -> None:
    files = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if rel.name in SKIP_FILES:
            continue
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if rel.parts[0] == "evidence" and rel.suffix == ".log":
            continue
        files.append(rel)
    lines = []
    for rel in files:
        digest = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        lines.append("%s  %s\n" % (digest, rel.as_posix()))
    (ROOT / "MANIFEST.sha256").write_text("".join(lines))
    print("MANIFEST.sha256: %d files" % len(files))


if __name__ == "__main__":
    main()
