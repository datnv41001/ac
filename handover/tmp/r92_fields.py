"""Run 92: measure the sheet of AD-60 in a preview (field order, cell count, width of fields 10 and 11 against the review caps).
Usage: r92_fields.py <preview file> <cap field 10> <cap field 11>"""
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
CAP10, CAP11 = int(sys.argv[2]), int(sys.argv[3])
ledger = text.split("\nARCHIVE\n", 1)[0]
lines = ledger.split("\n")
start = next(n for n, line in enumerate(lines) if line.startswith("### AD-60 "))
rows = [line for line in lines[start + 1:] if re.match(r"^\| \d+\. ", line)]
numbers = [int(re.match(r"^\| (\d+)\.", line).group(1)) for line in rows]
print("fields:", len(rows), "| order 1..15:", numbers == list(range(1, 16)))
bad = numbers != list(range(1, 16))
for line in rows:
    number = int(re.match(r"^\| (\d+)\.", line).group(1))
    stripped = line.rstrip()
    closing = stripped.endswith("|") and stripped.startswith("| ")
    cells = stripped[2:-1].split(" | ") if closing else []
    # A sheet row is `| <label> | <body> |`; the body itself may hold further ` | ` separators.
    body = " | ".join(cells[1:])
    cap = {10: CAP10, 11: CAP11}.get(number)
    within = cap is None or len(body) <= cap
    bad += not closing or len(cells) < 2 or not within or not body.strip()
    print(f"field {number:2d} | cells {max(len(cells) - 1, 0)} | body chars {len(body):4d}" + (f" (cap {cap})" if cap else "") + f" | closing pipe {closing} | within cap {within}")
print("BAD:", bad)
sys.exit(1 if bad else 0)
