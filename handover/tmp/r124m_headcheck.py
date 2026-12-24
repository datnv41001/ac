"""Run 124 (main session): does the closing's «Sàn test» head regex match the REAL ledger at cc8bc9c (read-only)?
Usage: r124m_headcheck.py <repo> <r124.py>"""
import importlib.util
import re
import sys
from pathlib import Path

led = (Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
row = next(r for r in led if r.startswith("| Sàn test |"))
src = Path(sys.argv[2]).read_text(encoding="utf-8")
line = next(l for l in src.split("\n") if l.strip().startswith('HEADM = re.search('))
pat = re.search(r"re\.search\(r\"(.*?)\", c\.rows\[k\]\)", line).group(1)
m = re.search(pat, row)
print("pattern:", pat[:90], "...")
print("match:", bool(m))
if m:
    print("group 1..3:", m.group(1), m.group(2), m.group(3))
    print("floor groups:", m.group(5, 6, 7, 8))
    print("head text start:", m.group(0)[:150])
print("row starts:", row[:420])
kt = next(r for r in led if r.startswith("| Kiểm thử |"))
kline = next(l for l in src.split("\n") if l.strip().startswith("KHEAD = re.search("))
kpat = re.search(r"re\.search\(r\"(.*?)\", kt\)", kline).group(1)
km = re.search(kpat, kt)
print("KHEAD match:", bool(km), km.groups()[:7] if km else kt[:200])
