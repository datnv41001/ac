"""Run 77: the feedback memory on new tables gets what run 77 added (the file keeps its CRLF line endings), and the index line
of that memory gets one clause. Numbers and names come from the files themselves.
Usage: r77_feedback.py <feedback file> <index file> [--write]"""
import sys
from pathlib import Path

path, index_path = Path(sys.argv[1]), Path(sys.argv[2])
WRITE = "--write" in sys.argv
raw = path.read_bytes()
assert b"\r" not in raw, "the file was read as LF; look again before writing"
lines = raw.decode("utf-8").split("\n")
index_raw = index_path.read_bytes()
assert b"\r" not in index_raw
itext = index_raw.decode("utf-8")


def swap_once(text, old, new):
    assert text.count(old) == 1, (old[:70], text.count(old))
    return text.replace(old, new)


last = [n for n, line in enumerate(lines) if line.startswith("- **A lab mutation needs `AMC_TEST_PG=1`**")]
why = [n for n, line in enumerate(lines) if line.startswith("**Why:**")]
desc = [n for n, line in enumerate(lines) if line.startswith("description: ")]
assert len(last) == 1 and len(why) == 1 and last[0] + 2 == why[0] and lines[last[0] + 1] == "" and len(desc) == 1, (last, why, desc)
assert not any("run 77" in line for line in lines), "the file already speaks of run 77"
NEW = [
    "- **Read the answer before the commit on every return path** (run 77, AD-56, 2026-12-13): the create path obeyed the rule of run 63; the replay path read `prior.first_result` after `db.commit()` and answered 500 on the lab while SQLite was green. Before the first lab run, list every `return` of each new route and check that each one reads its rows before the commit.",
    "- **Without an ORM relationship the insert order of a transaction is the writer's** (run 77): two `db.add` calls followed by one `db.flush()` flushed the effect before its event and the foreign key failed. Flush the parent row before adding the child.",
    "- **A positive control must name a row that does not yet carry what the refusal guards** (run 77): the control of the raw-SQL test named an event the API had already given an effect, so the key of one effect per event refused the control as designed and the test read that as a failure. Name the row the test inserted itself.",
    "- **Role expectations come from the sheet** (run 77): a test expected an administrator to be refused a read where the sheet lets all staff read. Read the who-may-do-what part of the sheet before writing the role loop of a test.",
]
lines = lines[:last[0] + 1] + NEW + lines[last[0] + 1:]
old_why = "its six SQLite runs and two lab runs paid for the three bullets above."
lines[why[0] + len(NEW)] = swap_once(lines[why[0] + len(NEW)], old_why, old_why + " Run 77 (AD-56, 2026-12-13) kept the steps as commands and still repeated the first bullet of run 63 on the replay path (500 on the lab, green on SQLite): its five SQLite runs and three lab runs paid for the four bullets above.")
lines[desc[0]] = swap_once(lines[desc[0]], "(AD-07, AD-08 and AD-09 were opened this way)", "(AD-07, AD-08, AD-09 and AD-56 were opened this way)")
text = "\n".join(lines)
entry = [line for line in itext.split("\n") if line.startswith("- [AMC new tables: SQLite vs PostgreSQL](feedback/amc-new-table-sqlite-vs-postgres.md)")]
assert len(entry) == 1 and "run 77" not in entry[0] and entry[0].endswith("a mutation that stays green on PostgreSQL means another layer holds"), entry[0][-120:]
tail = "; run 77 (AD-56): the read-before-commit rule repeated on the replay path (500 on the lab, green on SQLite), a child flushed before its parent when no ORM relationship orders them, a positive control that named a row already carrying what the refusal guards"
itext = swap_once(itext, entry[0], entry[0] + tail)
if WRITE:
    path.write_bytes(text.encode("utf-8"))
    index_path.write_bytes(itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | feedback {len(raw)} -> {len(text.encode('utf-8'))} bytes, {len(raw.split(b'\n'))} -> {len(lines)} lines (LF kept) | index {len(index_raw)} -> {len(itext.encode('utf-8'))} bytes")
print("NEW LINES OF THE FEEDBACK FILE")
for line in NEW:
    print(line)
print("WHY LINE (the added sentence onward)")
print(lines[why[0] + len(NEW)][lines[why[0] + len(NEW)].index(old_why):])
print("DESCRIPTION LINE")
print(lines[desc[0]])
print("INDEX LINE (the added clause onward)")
print(itext[itext.index(tail):][:len(tail) + 40])
