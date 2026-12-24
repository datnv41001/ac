"""Run 70, read-only check of the memory files after the update, and the wrapped new state line, order line and index pointer
written to a UTF-8 file for reading.
Usage: r70_memcheck.py <memory dir> <out wrapped>"""
import re
import subprocess
import sys
from pathlib import Path

MEM, out = Path(sys.argv[1]), Path(sys.argv[2])
note = (MEM / "amc-project-location-and-env-caveats.md").read_bytes().decode("utf-8")
index = (MEM / "MEMORY.md").read_bytes().decode("utf-8")
feedback = (MEM / "feedback" / "amc-new-table-sqlite-vs-postgres.md").read_bytes().decode("utf-8")
assert "\r" not in note + index + feedback, "a memory file holds CR"
lines = note.split("\n")
state = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
order = [n for n, line in enumerate(lines) if line.startswith("- Next run order written in the ledger after run ")]
history = [n for n, line in enumerate(lines) if line.startswith("- History kept below: ")]
assert len(state) == len(order) == len(history) == 1, (state, order, history)
assert lines[state[0]].startswith("- Current state after run 70 (2026-12-13 12:04, HEAD `efb1f74`;") and "released 12:06:19" in lines[state[0]], lines[state[0]][:120]
assert lines[order[0]].startswith("- Next run order written in the ledger after run 70: run 71 (lock item `AD-09`")
assert "removed after run 70 (" in lines[history[0]] and "memory-before-r70" in lines[history[0]]
assert not any(line.startswith(("- Superseded detail", "- SUPERSEDED after run", "- DONE in run ")) for line in lines)
assert lines[state[0] + 1] == lines[history[0]] and lines[state[0] + 2] == lines[order[0]], (state, history, order)
pointer = [line for line in index.split("\n") if line.startswith("- [AMC project location & env caveats](")]
fb = [line for line in index.split("\n") if line.startswith("- [AMC new tables: SQLite vs PostgreSQL](")]
assert len(pointer) == len(fb) == 1 and "«state» state after run 70 (2026-12-13 12:04, HEAD `efb1f74`): AD-09 (MKT-14 PR & Influence in the sandbox) IN_PROGRESS" in pointer[0]
assert "AD-09 is the next to open" not in fb[0] and "(AD-07, AD-08 and AD-09 were opened this way)" in fb[0] and "run 70: the varchar miss repeated" in fb[0]
head = feedback.split("---\n")
assert feedback.startswith("---\nname: amc-new-table-sqlite-vs-postgres\n") and "AD-09 is next" not in feedback and "  type: feedback\n" in feedback
assert feedback.count("- **SQLite ignores varchar width") == 2 and "AMC_TEST_PG=1" in feedback and "raw-SQL negative test must not count a person of the scope itself" in feedback
assert len([line for line in feedback.split("\n") if line.startswith("- **")]) == 12, [line[:50] for line in feedback.split("\n") if line.startswith("- **")]
W = Path(sys.argv[3]) if len(sys.argv) > 3 else None
text = "\n".join([
    "STATE", *subprocess.run([sys.executable, "-X", "utf8", str(W / "tmp" / "r42_wrap_generic.py"), "-", "-", "1500"], capture_output=True, text=True).stdout.split("\n")[:0],
    lines[state[0]], "", "ORDER", lines[order[0]], "", "HISTORY", lines[history[0]], "", "INDEX POINTER", pointer[0], "", "INDEX FEEDBACK HOOK", fb[0], ""])
out.write_text(text, encoding="utf-8")
print(f"ok | note {len(note.encode('utf-8'))} bytes, {len(lines)} lines; state line {state[0] + 1} ({len(lines[state[0]])} chars); order {len(lines[order[0]])} chars; "
      f"index {len(index.encode('utf-8'))} bytes; feedback {len(feedback.encode('utf-8'))} bytes")
