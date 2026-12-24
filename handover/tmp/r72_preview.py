"""Run 72, read-only: the closing preview in a form to read — every new line wrapped at 900 characters; the fields of the moved sheet
that did not change are only named, the five grown fields are printed from 700 characters before their end. The needles live in
this file because they hold Vietnamese letters.
Usage: r72_preview.py <preview> <out>"""
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
GROWN = ("| 6. Scope |", "| 10. Acceptance criteria |", "| 11. Test requirements |", "| 14. Required evidence |", "| 15. Stop, rollback, handoff |")
out = []
for line in text.split("\n"):
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        out += ["", "########## " + line + " ##########"]
        continue
    if len(line) > 40 and line[1:4].isdigit() and line.startswith("| ") and line[5:7] == ". " and line.split("|")[1].strip().rstrip(".") not in ("6", "10", "11", "14", "15"):
        out.append("(sheet field unchanged) " + line[:44])
        continue
    if any(line.startswith(field) for field in GROWN):
        out.append("[grown field, last 700 chars] …" + line[-700:])
        continue
    out += [line[k:k + 900] for k in range(0, len(line), 900)]
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "lines ->", Path(sys.argv[2]).name, "|", len(text), "chars")
