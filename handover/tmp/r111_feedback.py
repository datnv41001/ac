"""Run 111: append the durable lessons of run 111 to one memory note (a counted insertion at the end of the file, in the file's own style)
and move its clause count in the index by one without changing the size of the index. Backups go to $W/logs/memory-before-r111/feedback/.
Usage: r111_feedback.py <memory dir> <W>"""
import shutil
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
backup = W / "logs" / "memory-before-r111" / "feedback"
assert not backup.exists(), backup
backup.mkdir()
NAME = "feedback/amc-read-the-preview-not-only-the-lint.md"
for name in (NAME, "MEMORY.md"):
    target = backup / name.replace("/", "__")
    shutil.copy2(MEM / name, target)
    assert target.read_bytes() == (MEM / name).read_bytes()
clause = ("run 111: a document-only run — print every anchor from the real files first (`r111_anchors.py`), patch with exactly-once anchors, read every changed span with context "
          "(`r111_wordspans.py`: git's word-diff cuts between the bytes of a Vietnamese word at a changed junction, so a garbled junction in its output is a display artifact — verify by counting the string in the file), "
          "run the document check before the commit AND on the committed tree and require identical output, grep first that no test reads the file; `git checkout -- <file>` rewrites the working copy with CRLF under autocrlf, "
          "so detect the EOL before patching and write it back; the doubling hazard of run 106 reached the memory tool in run 110 (a new head that ends with the anchor «Review findings to carry:» followed by a tail that starts with it: "
          "the assert checked only the first position) — build a spliced text without its last anchor and assert `count(anchor) == 1` after writing\n")
path = MEM / NAME
raw = path.read_bytes()
assert b"\r\n" not in raw and raw.endswith(b"\n") and b"run 111:" not in raw, raw[-40:]
path.write_bytes(raw + clause.encode("utf-8"))
after = path.read_bytes()
assert after == raw + clause.encode("utf-8") and after.count(b"run 111:") == 1
print(f"appended to {NAME}: {len(raw)} -> {len(after)} bytes")
index = MEM / "MEMORY.md"
raw = index.read_bytes()
old = b"(per-run detail: 14 further clauses live in the topic file; 14 of them moved from the index on 2026-12-15)"
new = b"(per-run detail: 15 further clauses live in the topic file; 15 of them moved from the index on 2026-12-15)"
assert raw.count(old) == 1 and len(old) == len(new), raw.count(old)
index.write_bytes(raw.replace(old, new))
print(f"index: {len(raw)} bytes before and after; one clause count moved by one")
# the second durable lesson of run 111 goes to the topic file of the schedule note (its index line is not changed: the index does not grow)
SNAME = "feedback/amc-schedule-arrivals-stall-a-running-turn.md"
sched = MEM / SNAME
sraw = sched.read_bytes()
shutil.copy2(sched, backup / SNAME.replace("/", "__"))
assert (backup / SNAME.replace("/", "__")).read_bytes() == sraw and b"run 111:" not in sraw and sraw.endswith(b"\n"), sraw[-40:]
seol = b"\r\n" if b"\r\n" in sraw else b"\n"
sclause = ("Run 111 (2026-12-15): the lock was released at 11:44:45 and the post-release work started at once (token scan 11:45:56, labels, receipt, spot check 11:48). "
           "At about 11:50 the next scheduled prompt arrived; the turn was stalled until 12:58 (about 68 minutes) and resumed only inside the turn of the next run. "
           "No lock was held during the stall, so no run was blocked; the cost was the delay of the evidence, the memory and the report of run 111. "
           "Rules: (1) release the lock before the post-release work, always (it saved this run); (2) when a prompt arrives with post-release work pending, finish that work first "
           "(spot check, memory) before taking the next lock, and start the reader of the next run in the background at once, because the stall has already cost its time; "
           "(3) state the delay in the report. My own observation of one run.").encode("utf-8") + seol
sched.write_bytes(sraw + sclause)
assert sched.read_bytes() == sraw + sclause and sched.read_bytes().count(b"Run 111 (2026-12-15): the lock was released") == 1  # the paragraph starts with a capital "Run 111 (": the file's style
print(f"appended to {SNAME}: {len(sraw)} -> {len(sraw) + len(sclause)} bytes | eol {'CRLF' if seol == bytes([13, 10]) else 'LF'}")
