"""Fifth proofreading pass of r63.py, driven by its own derived facts: the migration holds seven policies (three on incidents,
two on conditions, two on events), and the inventory keys start with the method, so the pin count must not start at a quote.
Usage: r63_fix5.py <path of r63.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
SWAPS = [
    ("""pins=INV.count('"/api/tenants/{tenant_id}/support/incidents')""", """pins=INV.count('{tenant_id}/support/incidents": (')"""),
    ("""== (3, 6, 3, 8, 3, 2, 2, 8), C""", """== (3, 7, 3, 8, 3, 2, 2, 8), C"""),
]
for old, new in SWAPS:
    assert text.count(old) == 1, (text.count(old), old)
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="\n")
print("applied", len(SWAPS))
