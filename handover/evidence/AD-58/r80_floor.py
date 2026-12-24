"""Run 80: why does the floor regex of the memory script not match the «Sàn test» row? Read-only.
Usage: r80_floor.py <ledger>"""
import re
import sys
from pathlib import Path

LEDGER = Path(sys.argv[1]).read_text(encoding="utf-8")
san = next(line for line in LEDGER.split("\n") if line.startswith("| Sàn test |"))
print(repr(san[:330]))
for name, pattern in (("tree", r"trên cây `([0-9a-f]{7})`"), ("open paren", r"trên cây `([0-9a-f]{7})` \(đóng AD-56"), ("to the colon", r"trên cây `([0-9a-f]{7})` \(đóng AD-56[^)]*\): "),
                      ("collected", r"\): (\d+) phép thử thu thập, "), ("passed", r"(\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, "), ("seconds", r"(\d+) subtests đạt \(([\d,]+) s\)")):
    found = re.search(pattern, san)
    print(f"{name}: {found.group(0)[-70:] if found else None}")
