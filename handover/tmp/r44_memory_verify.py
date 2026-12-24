"""Reads the two memory files back after the run-44 update and compares them with the backup."""
import sys
from pathlib import Path
folder, backup = Path(sys.argv[1]), Path(sys.argv[2])
index = (folder / "MEMORY.md").read_text(encoding="utf-8")
note = (folder / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
old_index = (backup / "MEMORY.md").read_text(encoding="utf-8")
old_note = (backup / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
print("index chars", len(old_index), "->", len(index), "| note chars", len(old_note), "->", len(note), "| cr:", "\r" in index or "\r" in note)
rows, old_rows = index.split("\n"), old_index.split("\n")
TITLE = "- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) — "
assert [r for r in rows if not r.startswith(TITLE)] == [r for r in old_rows if not r.startswith(TITLE)], "another index line changed"
pointer = [r for r in rows if r.startswith(TITLE)]
assert len(rows) == len(old_rows) and len(pointer) == 1
state = pointer[0][pointer[0].index("«state» "):pointer[0].index(" «/state»")]
print("other index lines unchanged:", len(rows) - 3, "| pointer chars", len(pointer[0]))
print("pointer state:", state)
assert "state after run 44 (2026-12-12 16:28, HEAD `5135465`)" in state and "counters 44 productive, 10 without lock, 2 since review 8, 11 since review 32" in state
lines, old_lines = note.split("\n"), old_note.split("\n")
assert len(lines) == len(old_lines) + 3, (len(lines), len(old_lines))
at = [i for i, r in enumerate(lines) if r.startswith("- Next run order written in the ledger after run 44: run 45 (lock item `AD-05`) starts directly with AD-05")]
assert len(at) == 1
print("new bullets:", [(len(r), r[:58]) for r in lines[at[0] - 3:at[0] + 1]])
assert lines[at[0] - 3].startswith("- Next run order written in the ledger after run 43: run 44")
assert lines[at[0] - 2].startswith("- SUPERSEDED after run 44") and lines[at[0] - 1].startswith("- Forty-fourth scheduled run")
# everything before the run-43 order bullet is unchanged except the state bullet
first_changed = next(i for i, (a, b) in enumerate(zip(lines, old_lines)) if a != b)
print("first differing line:", first_changed + 1, "| starts:", lines[first_changed][:44])
assert lines[first_changed].startswith("- Current state after run 44 (")
assert old_lines[first_changed].startswith("- Current state after run 43 (")
assert lines[first_changed + 1:at[0] - 2] == old_lines[first_changed + 1:at[0] - 2], "a line between the state bullet and the new record changed"
assert lines[at[0] + 1:] == old_lines[at[0] - 2:], "the tail after the new bullets changed"
sb = lines[first_changed]
for must in ("run 44 (`91f8f83` test, `5135465` records)", "`$W/tmp/r44.json` is the latest model", "NEXT: run 45 (lock item `AD-05`)", "«since review 32» is 11", "floor 1055 / 676 / 379 / 43 on `91f8f83`"):
    assert sb.count(must) == 1, must
for gone in ("state after run 43 (2026-12-12 15:56", "NEXT: run 44 (lock item", "`$W/tmp/r43.json` is the latest model"):
    assert gone not in sb, gone
print("state bullet chars:", len(sb), "| checks passed")
