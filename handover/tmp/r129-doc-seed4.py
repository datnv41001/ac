"""Seed 4: put the stale phrase back into the patched handbook of the seed clone.
Usage: r129-doc-seed4.py <clone>"""
import sys
from pathlib import Path

p = Path(sys.argv[1]) / "docs" / "BILLING-OPERATIONS.md"
raw = p.read_bytes()
needle = "`AD-59` đóng ở mức L3 trong lab (ngày 18/12/2026, lượt 129".encode("utf-8")
assert raw.count(needle) == 1, raw.count(needle)
p.write_bytes(raw.replace(needle, "`AD-59` đang làm. `AD-59` đóng ở mức L3 trong lab (ngày 18/12/2026, lượt 129".encode("utf-8")))
print("seed4: put the stale phrase «`AD-59` đang làm» back into docs/BILLING-OPERATIONS.md")
