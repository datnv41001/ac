"""Run 78: the remaining lines the webhook page is modelled on — the theme variables and the shared classes, the fixtures of
accounts and of the agency, and the line-ending style of the files the run will edit.
Usage: r78_read2.py <repo> <out>"""
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
PARTS = [
    ("app/static/design-system.css", [(1, 60), (84, 100)]),
    ("tests/agency_fixtures.py", [(1, 112)]),
    ("tests/identity_fixtures.py", [(50, 70)]),
]
lines = []
for name, ranges in PARTS:
    raw = (repo / name).read_bytes()
    rows = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    lines.append(f"===== {name}: {len(raw)} bytes, CRLF={raw.count(bytes([13, 10]))}, LF={raw.count(bytes([10]))}")
    for a, b in ranges:
        lines.append(f"----- lines {a}-{min(b, len(rows))} of {len(rows)}")
        lines += [f"{n}\t{rows[n - 1][:400]}" for n in range(a, min(b, len(rows)) + 1)]
for name in ("app/static/index.html", "app/static/app.js", "app/static/interface-icons.svg", "app/static/influence-desk.js", "app/static/influence-desk.css",
             "tests/browser_influence.py", "tests/test_webhooks.py", "app/static/screens.js"):
    raw = (repo / name).read_bytes()
    lines.append(f"===== ENDINGS {name}: {len(raw)} bytes, CRLF={raw.count(bytes([13, 10]))}, LF={raw.count(bytes([10]))}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written")
