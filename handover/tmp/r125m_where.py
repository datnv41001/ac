"""Run 125 (main session): where do two carried clauses of the ledger come from — «phần F» (the checkpoint's note on the
run-113 journal row) and «sau một lượt liên tiếp báo tạm dừng» (the schedule row)? Read-only.
Usage: r125m_where.py <tmp dir>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
NEEDLES = ["phần F", "phần A", "dòng nhật ký của lượt 113", "liên tiếp báo tạm dừng", "liên tiếp báo hoạt động"]
for name in ("run_close.py", "run_docs_lib.py", "r124.py", "r123.py", "r122.py", "r121.py"):
    path = T / name
    if not path.exists():
        continue
    lines = path.read_text(encoding="utf-8").split("\n")
    for needle in NEEDLES:
        hits = [i + 1 for i, line in enumerate(lines) if needle in line]
        if hits:
            print(f"{name}: «{needle}» at lines {hits[:8]}")
            first = lines[hits[0] - 1]
            at = first.find(needle)
            print("    ", first[max(0, at - 150):at + 170].replace("\n", " "))
