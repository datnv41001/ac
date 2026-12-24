# r122m_lockfix.py — run 122 (main session): replace the cause text of ONE note of tmp/r122-lockless.json by the content of a
# cause file (the third note of 2026-12-16 first said the schedule «was paused» before the pause tool had answered: it
# answered «already paused, nothing changed»). Usage: r122m_lockfix.py <tally line> <cause file>
import json
import pathlib
import sys

T = pathlib.Path(__file__).resolve().parent
path = T / "r122-lockless.json"
notes = json.loads(path.read_text(encoding="utf-8"))
hits = [note for note in notes if note["tally"] == sys.argv[1]]
assert len(hits) == 1, (len(hits), sys.argv[1])
before = hits[0]["cause"]
hits[0]["cause"] = pathlib.Path(sys.argv[2]).read_text(encoding="utf-8").strip()
assert hits[0]["cause"] and "\n" not in hits[0]["cause"]
path.write_text(json.dumps(notes, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(f"note {sys.argv[1]}: cause replaced ({len(before)} -> {len(hits[0]['cause'])} chars); notes: {len(notes)}")
