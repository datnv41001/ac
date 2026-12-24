"""Run 131 (main session, read-only): try the two row regexes of r131.py (read FROM the tool by line number, never copied here) on the
real ledger rows, to see whether they match BEFORE the agent's rehearsal does. Usage: r131m_regexprobe.py <repo> <r131.py>"""
import re
import sys
from pathlib import Path

repo, tool = Path(sys.argv[1]), Path(sys.argv[2])
led = (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
src = tool.read_text(encoding="utf-8").split("\n")
for n in (113, 118):
    line = src[n - 1]
    m = re.search(r're\.search\(r"(.*?)", (SANT|KT)\)', line)
    assert m, line[:80]
    pattern, var = m.group(1), m.group(2)
    row = next(r for r in led if r.startswith("| Sàn test |" if var == "SANT" else "| Kiểm thử |"))
    hit = re.search(pattern, row)
    print(f"r131.py L{n}: {'MATCH' if hit else 'NO MATCH'} ->", hit.groups() if hit else None)
