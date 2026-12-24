"""Run 111: verify the state of the memory files after r111_feedback.py (its last assert was wrong the first time: the paragraph of the
schedule note starts with a capital "Run 111 (", so the lowercase count was 0; the bytes written were right) and after r111_memory.py.
Each note must be its backup + one appended clause (or, for the state note, the backup with the state bullet line replaced).
Usage: r111_memcheck.py <memory dir> <W>"""
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
B = W / "logs" / "memory-before-r111"
ok = True


def say(name, good, detail):
    global ok
    ok = ok and good
    print(("ok   " if good else "FAIL ") + name + " | " + detail)


for name, start, needle in (("feedback/amc-read-the-preview-not-only-the-lint.md", "run 111: a document-only run", "run 111:"),
                            ("feedback/amc-schedule-arrivals-stall-a-running-turn.md", "Run 111 (2026-12-15): the lock was released at 11:44:45", "Run 111 (2026-12-15):")):
    cur, old = (MEM / name).read_bytes(), (B / "feedback" / name.replace("/", "__")).read_bytes()
    added = cur[len(old):]
    say(name, cur.startswith(old) and len(added) > 200 and added.decode("utf-8").startswith(start) and added.count(needle.encode("utf-8")) == 1 and cur.count(needle.encode("utf-8")) == 1 and added.endswith(b"\n") and b"\r" not in added,
        f"{len(old)} -> {len(cur)} bytes; appended {len(added)} bytes, needle once in the file")
index = (MEM / "MEMORY.md").read_bytes()
old, new = b"(per-run detail: 14 further clauses live in the topic file; 14 of them moved from the index on 2026-12-15)", b"(per-run detail: 15 further clauses live in the topic file; 15 of them moved from the index on 2026-12-15)"
say("MEMORY.md", len(index) == 12070 and index.count(new) == 1 and old not in index and index == (B / "memory-index" / "MEMORY.md").read_bytes().replace(old, new), f"{len(index)} bytes; one clause count moved by one")
name = "amc-project-location-and-env-caveats.md"
cur, old = (MEM / name).read_bytes(), (B / name).read_bytes()
eol = b"\r\n" if b"\r\n" in old else b"\n"
a, b = cur.split(eol), old.split(eol)
diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y] if len(a) == len(b) else [-1]
line = a[diff[0]] if len(diff) == 1 and diff[0] >= 0 else b""
head, tail = line.split(b"Review findings to carry:", 1)
oldline = b[diff[0]] if diff else b""
say("state note", len(a) == len(b) and len(diff) == 1 and line.startswith("- Current state after run 111 (15/12/2026 11:43, HEAD `9e87ea2`".encode("utf-8")) and line.count(b"Review findings to carry:") == 1
    and tail == oldline.split(b"Review findings to carry:", 1)[1] and b"stalled the turn until 12:58" in head and b"r111" in head and not line.startswith(b"- Current state after run 110 ("),
    f"lines {len(b)}; changed lines {len(diff)}; state bullet {len(oldline)} -> {len(line)} chars (head {len(head)}, tail kept {len(tail)}); anchor count {line.count(b'Review findings to carry:')}")
print("RESULT: memcheck-111:", "ok" if ok else "FAILED")
sys.exit(0 if ok else 1)
