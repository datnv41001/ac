"""Run 110: append the durable lessons of run 110 to four memory notes (counted insertions at the end of each file, in the file's own
style) and move the two clause counts of the index by one without changing its size. Backups go to $W/logs/memory-before-r110/feedback/.
Usage: r110_feedback.py <memory dir> <W>"""
import shutil
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
backup = W / "logs" / "memory-before-r110" / "feedback"
assert not backup.exists(), backup
backup.mkdir()
NAMES = ["feedback/amc-browser-journey-import-file-client-fixture.md", "feedback/amc-closing-library-gotchas.md", "derive-counters-and-silent-checks.md", "never-hand-transcribe-hashes.md"]
for name in NAMES + ["MEMORY.md"]:
    target = backup / name.replace("/", "__")
    shutil.copy2(MEM / name, target)
    assert target.read_bytes() == (MEM / name).read_bytes()
ADD = {
    NAMES[0]: ("run 110", "run 110: a model gained a status (`withdrawn`) while the card label of `#/influence` compared only `reconciled` against everything else, so a withdrawn card would have read «Đã khai» with the new button alone — when a status gains a value, grep the page script for every comparison on it (`===`, `!==`, ternaries) and give each new branch its journey step before the part is drawn\n"),
    NAMES[1]: ("run 110", "run 110: run numbers typed as offsets in a closing script (`values[0] - 2` = 107 where the run that wrote the migration was 109; the correction `- 1` was wrong too) — name a run by `git log --format=%h -1 --grep='^AD-60 run N records'` and assert the value; seconds of the journey logs print with a comma in the ledger (`.replace(\".\", \",\")` on the parsed tuple); a spot check that reads the three documents at a commit runs on a seeded clone too, and must know: the ledger holds TWO sheets (a field row = the LAST row of its label), a new field row = the old row without its final `|` + the appended text + `|`, the new head of «Sàn test» replaces the words «chạy lại ở» and ends with «Trước đó,», measure rows are inserted above the older ones (compare the archive without its three new rows), the timings of an observation JSON sit under `steps`, and a timing key that contains another key as a substring is counted with its closing quote\n"),
    NAMES[2]: ("Run 110", "\nRun 110: a run NUMBER typed as arithmetic in a closing script (`values[0] - 2` for the run that wrote the migration, then `- 1` when correcting it): the lint reported problems 0 and only reading the preview showed «lượt 107» in five rows; derive a run number by a Git lookup (`git log --format=%h -1 --grep='^AD-60 run N records'`) and assert it against a known constant, as for the counters of section 0. A reader's claim about a schedule position («review 14 opens at 116») is checked the same way: read the counter from the records commit of each run — the review run itself has no progress (0 after it), so the window is seven runs with progress plus the review run.\n"),
    NAMES[3]: ("Run 110", "\nRun 110 (AMC, 2026-12-15): a code-part commit hash typed into the memory tool while reading the old state (`089d402` for `08940d2`); caught by grepping the five part hashes in the ledger before the tool ran. Grep every hash literal of a helper against its source (ledger, `git log`) before the helper runs; better, copy the parenthetical from the old text by a regular expression and assert it is present.\n"),
}
for name, (label, clause) in ADD.items():
    path = MEM / name
    raw = path.read_bytes()
    assert b"\r\n" not in raw and raw.endswith(b"\n") and label.encode("utf-8") not in raw, (name, raw[-30:])
    path.write_bytes(raw + clause.encode("utf-8"))
    after = path.read_bytes()
    assert after == raw + clause.encode("utf-8") and after.count(label.encode("utf-8")) == 1
    print(f"appended to {name}: {len(raw)} -> {len(after)} bytes")
index = MEM / "MEMORY.md"
raw = index.read_bytes()
SWAPS = [(b"(per-run detail: 7 further clauses live in the topic file; 7 of them moved from the index on 2026-12-15)", b"(per-run detail: 8 further clauses live in the topic file; 8 of them moved from the index on 2026-12-15)"),
         (b"(per-run detail: 36 further clauses live in the topic file; 36 of them moved from the index on 2026-12-15)", b"(per-run detail: 37 further clauses live in the topic file; 37 of them moved from the index on 2026-12-15)")]
new = raw
for old, swapped in SWAPS:
    assert new.count(old) == 1 and len(old) == len(swapped), (new.count(old), len(old), len(swapped))
    new = new.replace(old, swapped)
assert len(new) == len(raw)
index.write_bytes(new)
print(f"index: {len(raw)} bytes before and after; two clause counts moved by one")
