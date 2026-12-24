"""Run 124 (main session): MEMORY.md index — add the pointer to amc-run-124-in-progress.md and shorten the run 123 line so the
index stays near its size limit. Every hash written is first asserted to stand in the line it is taken from.
Usage: r124m_memory_patch1.py <MEMORY.md>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
raw = p.read_bytes().decode("utf-8")
eol = "\r\n" if "\r\n" in raw else "\n"
lines = raw.replace("\r\n", "\n").split("\n")
idx = [i for i, line in enumerate(lines) if line.startswith("- [AMC run 123 closed / next run 124](amc-run-123-closed.md)")]
assert len(idx) == 1, idx
old = lines[idx[0]]
assert not any(line.startswith("- [AMC run 124 in progress]") for line in lines), "already there"
for h in ("bcc207a", "c4b02db", "cc8bc9c"):
    assert h in old, h
new123 = ("- [AMC run 123 closed](amc-run-123-closed.md) — run 123 (AD-59i) CLOSED 17/12/2026 17:46; commits `bcc207a` / `c4b02db` / "
          "`cc8bc9c`; counters 123/121/2/45/0/24; floor 1310/794/516/43; next steps and per-run detail in the file")
new124 = ("- [AMC run 124 in progress](amc-run-124-in-progress.md) — refund decision note kept on the row (migration 005, billing line "
          "[1..5]); NO lock yet; READ `tmp/r124m-state.txt` first; code + rehearsals done on tmp/r124-clone; agents relaunched 19:44 "
          "on 17/12/2026")
lines[idx[0]:idx[0] + 1] = [new123, new124]
p.write_bytes(eol.join(lines).encode("utf-8"))
print("old run 123 line:", len(old), "chars ->", len(new123), "| run 124 line:", len(new124))
print("MEMORY.md now", p.stat().st_size, "bytes")
