"""变异自证（mutation check）：证明测试真能抓错，不是摆设。

三相：
  A 相：原样跑 pytest，全过；
  B 相：把 src+tests 拷到仓外临时目录，注入两个单点变异，各跑
        对应测试，预期变红——M1 逐字校验条件取反（AC1 测试须失败）、
        M2 时间戳比例估算恒返回段首（AC2 测试须失败）；
  C 相：核对原文件 SHA256 未变，再跑一遍原样 pytest，全过。
临时目录在仓外（~/.tmp-2318-mutation），不进 MANIFEST、不依赖 /tmp
余量（本机 /tmp 为 512M tmpfs）。跑完清理。
用法：.venv/bin/python scripts/mutation_check.py；通过时打印 MUTATION CHECK: PASS。
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TMP = Path.home() / ".tmp-2318-mutation"
PYTHON = sys.executable

MUTATIONS = [
    (
        "M1-verbatim-check-inverted",
        "src/quote_verify/verify.py",
        "    loc = locate(candidate.text, segments, candidate.declared_seq)\n    if loc is None:",
        "    loc = locate(candidate.text, segments, candidate.declared_seq)\n    if loc is not None:",
        "tests/test_ac1_discard.py",
    ),
    (
        "M2-timestamp-estimate-always-segment-start",
        "src/quote_verify/verify.py",
        "    return seg.start_ms + (idx / n) * span",
        "    return seg.start_ms",
        "tests/test_ac2_timestamps.py",
    ),
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_pytest(cwd: Path, target: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [PYTHON, "-m", "pytest", "-q", target],
        cwd=str(cwd), capture_output=True, text=True, timeout=120,
    )


def main() -> int:
    watched = [ROOT / "src" / "quote_verify" / "verify.py"]
    before = {str(p.relative_to(ROOT)): sha256(p) for p in watched}

    proc_a = run_pytest(ROOT, "tests/")
    print("A phase (original): exit=%d" % proc_a.returncode)
    print(proc_a.stdout.strip().splitlines()[-1] if proc_a.stdout.strip() else "")
    if proc_a.returncode != 0:
        print(proc_a.stdout + proc_a.stderr)
        print("MUTATION CHECK: FAIL (A phase did not pass)")
        return 1

    if TMP.exists():
        shutil.rmtree(TMP)
    shutil.copytree(ROOT / "src", TMP / "src")
    shutil.copytree(ROOT / "tests", TMP / "tests")

    for name, rel, old, new, test_file in MUTATIONS:
        target = TMP / rel
        text = target.read_text()
        assert old in text, "%s: mutation anchor not found in %s" % (name, rel)
        target.write_text(text.replace(old, new, 1))
        proc_b = run_pytest(TMP, test_file)
        tail = proc_b.stdout.strip().splitlines()[-1] if proc_b.stdout.strip() else ""
        print("%s (%s): exit=%d %s" % (name, test_file, proc_b.returncode, tail))
        if proc_b.returncode == 0:
            print(proc_b.stdout + proc_b.stderr)
            print("MUTATION CHECK: FAIL (%s did not turn red)" % name)
            shutil.rmtree(TMP, ignore_errors=True)
            return 1
        # 恢复该变异，再注入下一个。
        target.write_text(text)

    after = {str(p.relative_to(ROOT)): sha256(p) for p in watched}
    if before != after:
        print("MUTATION CHECK: FAIL (original files changed: %s)" % (before, after))
        shutil.rmtree(TMP, ignore_errors=True)
        return 1
    print("C phase (original files unchanged): SHA256 match")

    proc_c = run_pytest(ROOT, "tests/")
    print("C phase (original rerun): exit=%d" % proc_c.returncode)
    print(proc_c.stdout.strip().splitlines()[-1] if proc_c.stdout.strip() else "")
    if proc_c.returncode != 0:
        print(proc_c.stdout + proc_c.stderr)
        print("MUTATION CHECK: FAIL (C phase did not pass)")
        shutil.rmtree(TMP, ignore_errors=True)
        return 1

    shutil.rmtree(TMP, ignore_errors=True)
    print("MUTATION CHECK: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
