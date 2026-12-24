"""Run 78: the lines of the static app and the test helpers that the webhook page is modelled on, in one UTF-8 file for reading.
Usage: r78_read.py <repo> <out>"""
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
PARTS = [
    ("app/static/app.js", [(1, 80), (84, 92), (178, 204), (404, 418)]),
    ("app/static/screens.js", [(1, 64)]),
    ("app/static/index.html", [(1, 70), (186, 206)]),
    ("app/static/billing-desk.js", [(1, 30)]),
    ("app/static/interface-icons.svg", [(1, 16)]),
    ("tests/browser_visual_checks.py", [(1, 60)]),
    ("tests/browser_c3_content_gate.py", [(1, 84)]),
]
lines = []
for name, ranges in PARTS:
    rows = (repo / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    for a, b in ranges:
        lines.append(f"===== {name} lines {a}-{min(b, len(rows))} of {len(rows)}")
        lines += [f"{n}\t{rows[n - 1]}" for n in range(a, min(b, len(rows)) + 1)]
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written")
