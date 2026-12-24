"""Sixth proofreading pass of r63.py: count both pinned routes by their common prefix.
Usage: r63_fix6.py <path of r63.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
OLD = """pins=INV.count('{tenant_id}/support/incidents": (')"""
NEW = """pins=INV.count("/api/tenants/{tenant_id}/support/")"""
assert text.count(OLD) == 1, text.count(OLD)
path.write_text(text.replace(OLD, NEW), encoding="utf-8", newline="\n")
print("applied")
