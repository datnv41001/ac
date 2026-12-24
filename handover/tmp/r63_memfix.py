"""Separate two sentences that the template of run 62 had glued in the state bullet of run 63 (the bullet of run 62 is left as it is).
Usage: r63_memfix.py <memory dir>"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "amc-project-location-and-env-caveats.md"
text = path.read_bytes().decode("utf-8")
lines = text.split("\n")
at = [n for n, line in enumerate(lines) if line.startswith("- Current state after run 63 (")]
assert len(at) == 1, at
OLD = "absent from `$W/evidence/AD-05/` no model calls unless a budget is written first"
assert lines[at[0]].count(OLD) == 1
lines[at[0]] = lines[at[0]].replace(OLD, "absent from `$W/evidence/AD-05/`; no model calls unless a budget is written first")
path.write_bytes("\n".join(lines).encode("utf-8"))
print("fixed")
