"""Run 112: append the durable lessons of run 112 to two memory notes (counted insertions at the end of each file, in the file's own style)
and move one clause count in the index by one without changing the size of the index. Backups go to $W/logs/memory-before-r112/feedback/.
Usage: r112_feedback.py <memory dir> <W>"""
import shutil
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
backup = W / "logs" / "memory-before-r112" / "feedback"
assert not backup.exists(), backup
backup.mkdir()
NAME = "feedback/amc-closing-library-gotchas.md"
SNAME = "feedback/amc-schedule-arrivals-stall-a-running-turn.md"
for name in (NAME, SNAME, "MEMORY.md"):
    target = backup / name.replace("/", "__")
    shutil.copy2(MEM / name, target)
    assert target.read_bytes() == (MEM / name).read_bytes()
path = MEM / NAME
raw = path.read_bytes()
assert b"\r\n" not in raw and b"run 112:" not in raw, raw[-40:]
eol = b"" if raw.endswith(b"\n") else b"\n"
clause = ("run 112: rehearse the whole lock phase BEFORE the lock on a temporary `git clone --shared` plus a temporary W folder (a masked lock copy with a fictitious start, copies of the logs the closing script "
          "reads, `backup/HEAD.txt`): the closing script's dry run, the patch, the document check and the word spans all ran there first (eight rehearsal dry runs found six faults of the script; under the lock one dry "
          "run, 98 seconds held); the lint wants the numbers of a reader's remark read back from the ledger before `trust_text`; a journal row has SIX cells (five « | »); a new field row = the old row without its "
          "final `|` + the text + `|`, so a needle that ends with ` |` is searched in the appended text INCLUDING that last `|`; a needle built from a "
          "hash needs its closing backtick typed too (one missing backtick cost a false red)\n")
path.write_bytes(raw + eol + clause.encode("utf-8"))
after = path.read_bytes()
assert after == raw + eol + clause.encode("utf-8") and after.count(b"run 112:") == 1
print(f"appended to {NAME}: {len(raw)} -> {len(after)} bytes")
sched = MEM / SNAME
sraw = sched.read_bytes()
assert b"\r\n" not in sraw and sraw.endswith(b"\n") and b"Run 112 (" not in sraw, sraw[-40:]
sclause = ("Run 112 (2026-12-15): the prompt arrived at 12:58 with the post-release work of run 111 still pending and no lock held. That work was finished first, then the reader of run 112 was started in the "
           "background BEFORE the lock, and the whole lock phase was rehearsed on a temporary clone; the lock was taken at 13:39:55 and released at 13:41:33 (98 seconds). No prompt arrived while the lock was held. "
           "Rules: (1) a prompt that arrives while no lock is held loses nothing by preparing first: finish the previous post-release work, start the reader, rehearse; (2) keep the lock phase to two prepared shell "
           "scripts with the reading of the preview between them; (3) write both the prompt time and the lock time into the record. My own observation of one run.").encode("utf-8") + b"\n"
sched.write_bytes(sraw + sclause)
assert sched.read_bytes() == sraw + sclause and sched.read_bytes().count(b"Run 112 (") == 1
print(f"appended to {SNAME}: {len(sraw)} -> {len(sraw) + len(sclause)} bytes")
index = MEM / "MEMORY.md"
iraw = index.read_bytes()
old = b"(per-run detail: 37 further clauses live in the topic file; 37 of them moved from the index on 2026-12-15)"
new = b"(per-run detail: 38 further clauses live in the topic file; 38 of them moved from the index on 2026-12-15)"
assert iraw.count(old) == 1 and len(old) == len(new), iraw.count(old)
index.write_bytes(iraw.replace(old, new))
print(f"index: {len(iraw)} bytes before and after; one clause count moved by one")
