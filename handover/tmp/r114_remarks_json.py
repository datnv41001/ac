"""Run 114: build the facts of the reader's remarks from the hand-written verdict file (tmp/r114-remarks.txt), so that the numbers
of the ledger text are counted by script and not typed. The verdict lines start with the remark key (R1..R4, N1..N3) and hold
either «EDIT in run 114» or «NO EDIT».
usage: r114_remarks_json.py <verdict file> <out json>"""
import json
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
rows = {}
for line in text.split("\n"):
    m = re.match(r"^(R\d|N\d)  ", line)
    if m:
        key = m.group(1)
        assert key not in rows, key
        rows[key] = line
assert sorted(rows) == ["N1", "N2", "N3", "R1", "R2", "R3", "R4"], sorted(rows)
edited = sorted(k for k, line in rows.items() if "EDIT in run 114" in line)
kept = sorted(k for k, line in rows.items() if "NO EDIT" in line)
assert edited == ["R1", "R3"] and kept == ["N1", "N2", "N3", "R2", "R4"] and len(edited) + len(kept) == len(rows), (edited, kept)
doc = {"total": len(rows), "edited": edited, "kept": kept, "verdicts": rows,
       "source": str(Path(sys.argv[1])), "report": str(Path(sys.argv[1]).with_name("r114-ledger-read.txt")),
       "memory": "Seven remarks of the reader, each located by command (r114_remarks.py -> r114-remarks.json, contexts r114-ctx-w.txt): two held and are edited in run 114 (risk row of section 11 with 51 minutes / 3042 s; the phrase reading as a doubled word in the risk row of the two-hour rule); five are history true when written, a known blocker row (4 cells for 5 columns) or a definition written in the counter's own cell."}
Path(sys.argv[2]).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(f"remarks total {doc['total']} | edited {edited} | kept {kept}")
