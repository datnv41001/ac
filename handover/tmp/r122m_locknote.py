# r122m_locknote.py — run 122 (main session): the note a run without a lock leaves for its tally line. The closing
# (r122.py) reads <workspace>/tmp/r122-lockless.json: a list of {tally, at, kind, cause}; every tally line not folded yet
# needs exactly one note. The workspace is the REHEARSAL workspace for --rehearsal, the real one for --real.
#   r122m_locknote.py <workspace> --rehearsal <tally line>
#   r122m_locknote.py <workspace> --real <tally line> -|"<HH:MM ngày DD/MM/YYYY>" "<kind>" "<cause>"
# A second note for the same tally line is refused. With «-» the time is derived from the tally line (never typed).
import datetime
import json
import pathlib
import sys

WS = pathlib.Path(sys.argv[1])
MODE = sys.argv[2]
LINE = sys.argv[3]
assert MODE in ("--rehearsal", "--real") and len(sys.argv) == (4 if MODE == "--rehearsal" else 7), sys.argv[1:]
parts = LINE.split(" ")
assert len(parts) == 3 and parts[1] in ("BUSY", "BLOCKED"), LINE
if MODE == "--rehearsal":
    AT, KIND, CAUSE = "12:58 ngày 16/12/2026", f"`{parts[1]}`", "(dòng dựt của bản tập dượt) động cơ Docker Desktop xuống nên không lấy khóa"
else:
    AT, KIND, CAUSE = sys.argv[4], f"`{sys.argv[5]}`", sys.argv[6]
    assert sys.argv[5] == parts[1], (sys.argv[5], LINE)
    if AT == "-":
        stamp = datetime.datetime.strptime(parts[0], "%Y-%m-%dT%H:%M:%S")
        AT = f"{stamp:%H:%M} ngày {stamp:%d/%m/%Y}"
path = WS / "tmp" / "r122-lockless.json"
notes = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
assert all(note["tally"] != LINE for note in notes), ("a note for this tally line exists", path)
notes.append({"tally": LINE, "at": AT, "kind": KIND, "cause": CAUSE})
path.write_text(json.dumps(notes, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(f"note written: {path} | {len(notes)} note(s) | {LINE} | {AT} {KIND}: {CAUSE}")
