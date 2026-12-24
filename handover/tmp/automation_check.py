"""Compare the prompt stored for the automation with the fenced block of the repository copy. Read-only.

Usage: automation_check.py <tasks-index.sqlite> <docs/AMC-AUTO-DEV-INSTRUCTIONS.md> <automation id>
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

con = sqlite3.connect(Path(sys.argv[1]).as_uri() + "?mode=ro", uri=True)
columns = [row[1] for row in con.execute('pragma table_info("automations")')]
rows = [dict(zip(columns, row)) for row in con.execute("select * from automations")]
matches = [row for row in rows if sys.argv[3] in json.dumps(row, default=str)]
if len(matches) != 1:
    print("expected one automation row, found", len(matches), "columns:", columns)
    sys.exit(2)
row = matches[0]
stored = row.get("prompt")
if not isinstance(stored, str):
    print("no prompt field; columns:", columns)
    sys.exit(3)
print("title:", row.get("title"), "| enabled:", row.get("enabled"), "| status:", row.get("status") or row.get("lifecycle_status"))
text = Path(sys.argv[2]).read_text(encoding="utf-8").replace("\r\n", "\n")
blocks = re.findall(r"```text\n(.*?)\n```", text, flags=re.S)
if len(blocks) != 1:
    print("expected one fenced block, found", len(blocks))
    sys.exit(4)
expected = blocks[0]
print("stored chars:", len(stored), "| copy chars:", len(expected), "| stored lines:", stored.count("\n") + 1, "| copy lines:", expected.count("\n") + 1)
print("IDENTICAL" if stored == expected else "DIFFERENT")
if stored != expected:
    for number, (left, right) in enumerate(zip(stored.splitlines(), expected.splitlines()), 1):
        if left != right:
            print("first differing line", number)
            print(" stored:", left[:200])
            print(" copy  :", right[:200])
            break
    sys.exit(1)
