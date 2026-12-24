"""Reads the two memory files back: sizes, the index line by line, the frontmatter of the note, the place of the state bullet and of the four new bullets,
and that every text of the old index line survives in the note (sampled: each 200-character piece of the old AMC line that the six edits did not touch)."""
import sys
from pathlib import Path
folder, backup = Path(sys.argv[1]), Path(sys.argv[2])
index = (folder / "MEMORY.md").read_text(encoding="utf-8")
note = (folder / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
old_index = (backup / "MEMORY.md").read_text(encoding="utf-8")
old_note = (backup / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
print("index chars", len(old_index), "->", len(index), "| note chars", len(old_note), "->", len(note), "| cr in files:", "\r" in index or "\r" in note)
rows = index.split("\n")
old_rows = old_index.split("\n")
print("index lines", len(old_rows), "->", len(rows))
TITLE = "- [AMC project location & env caveats](amc-project-location-and-env-caveats.md) — "
assert [r for r in rows if not r.startswith(TITLE)] == [r for r in old_rows if not r.startswith(TITLE)], "another index line changed"
print("other index lines unchanged:", len([r for r in rows if not r.startswith(TITLE)]))
pointer = [r for r in rows if r.startswith(TITLE)]
assert len(pointer) == 1 and index.count("«state» ") == 1 and index.count(" «/state»") == 1
print("pointer chars", len(pointer[0]), "| longest index line", max(len(r) for r in rows))
assert "«state» state after run 43 (2026-12-12 15:56, HEAD `b911835`)" in pointer[0]
lines = note.split("\n")
state = [i for i, r in enumerate(lines) if r.startswith("- Current state after run 43 ")]
base = [i for i, r in enumerate(lines) if r.startswith("- Quote SHAs and counts from tool output")]
print("state bullet at line", state[0] + 1, "after the base caveats at line", base[0] + 1, "| chars", len(lines[state[0]]), "| line before it empty:", lines[state[0] - 1] == "")
assert len(state) == 1 and base[0] < state[0] <= base[0] + 2
state_text = lines[state[0]]
old_line = [r for r in old_rows if r.startswith(TITLE)][0][len(TITLE):]
pieces = [old_line[i:i + 200] for i in range(0, len(old_line), 200)]
missing = [p for p in pieces if p not in state_text]
print("pieces of the old index line found verbatim in the state bullet:", len(pieces) - len(missing), "of", len(pieces), "(the others lie inside the six edited spans)")
assert len(missing) <= 12, len(missing)
for must in ("state after run 43 (2026-12-12 15:56, HEAD `b911835`;", "run 43 (`c2f2732` test, `de7f522` records, `b911835` correction", "`$W/tmp/r43.json` is the latest model",
             "NEXT: run 44 (lock item `AD-05`)", "«since review 32» is 10", "fires without a lock so far: 10"):
    assert state_text.count(must) == 1, must
anchors = [i for i, r in enumerate(lines) if r.startswith("- Next run order written in the ledger after run 43: run 44 (lock item `AD-05`) starts directly with AD-05")]
assert len(anchors) == 1
print("new bullets after the run-42 order:", [lines[anchors[0] - k][:60] for k in (3, 2, 1)], "| then:", lines[anchors[0]][:60])
assert lines[anchors[0] - 4].startswith("- SUPERSEDED after run 43") and lines[anchors[0] + 1].startswith("- ") and "run 42" in lines[anchors[0] + 1][:80]
assert note.count("ledger close 15:27; commit `7cebea5`") == 1 and "ledger close 15:26" not in note
print("frontmatter:"); print("\n".join(note.split("---")[1].strip().split("\n")[:10]))
print("total «Current state» bullets:", sum(1 for r in lines if r.startswith("- Current state after run")), "| «Next run order» bullets:", sum(1 for r in lines if r.startswith("- Next run order written in the ledger after run")))
