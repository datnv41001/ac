"""Run 103: append what this run taught to two feedback memory notes (append-only; each file must not hold its marker yet).
Dry by default (prints the lengths); --write applies. Usage: r103_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv[2:]
NOTES = {
    "feedback/amc-read-the-preview-not-only-the-lint.md": ("Run 103:", (
        "Run 103: the lint passed the provisional preview (`problems 0`) while three sentences were wrong, found only by reading every change: "
        "the floor head claimed an uncommitted ledger while the suite had run on a clean tree (the phrase was carried from the model of run 102); "
        "the «Kiểm thử» row dropped the below-floor run of 102 (a regex that swallows a whole parenthetical also swallows its history: read the old "
        "clause back with its own pattern and keep what must stay); the checkpoint named `r103.py` a model of «sheet before code» although that run "
        "wrote the sheet after the code (a model list describes what a script DID, not what its run was supposed to do). "
        "`r102_changes.py` prints a middle whole only when it is over 300 characters; the shorter middles of rows that share a 24-character label "
        "(«Việc kế», «Lịch», the counters, a section 7 row, a risk row, the dashboard, the tail of «Kế tiếp») were printed whole by "
        "`$W/tmp/r103_mids2.py <repo> <preview> <out> <row prefix>…` and read. The real preview was then compared with the provisional one with "
        "difflib: 22 differing fragments, all the write time, the suite end time or the suite seconds. My own spot check failed once on its "
        "expectation (the expected string of a row began at the second cell: a whole-row check starts with the label cell «| Lượt trước |»)."
    )),
    "feedback/amc-closing-library-gotchas.md": ("(99)", (
        "(99) `--dry --provisional` reads a marked placeholder of the suite log; its first line must START with the text the closing script asserts "
        "(`tree <code> uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started `) with the PROVISIONAL marker after it in the same line, "
        "the verdict line holding the expected numbers and the last line `suite end 00:00:00`; the reader rejects anything else before the dry run starts. "
        "(100) `r102_changes.py` prints a middle whole only above 300 characters: print the short middles of the other rows with `r103_mids2.py`. "
        "(101) The model list of the checkpoint describes what each script DID in its run. (102) A pytest column default is a callable that receives "
        "the execution context (`lambda context: frozen`), and the default object is patched at `Column.default.arg`. (103) A mutant is built in memory "
        "and must read the names of the module under test THROUGH that module (a lambda defined in the mutant's own module read its own `utcnow` and "
        "survived). (104) `tests/test_review_lifecycle.py` has 10 tests, three with the `postgres` variant only: the lab run collects 17, SQLite 20. "
        "(105) A NEW evidence folder needs an empty `tools-sha256.txt` before the first run of `r41_hashes.py` (it reads the listing before writing one); "
        "every copy still carries the run label. (106) The section 8 sheet of an old item can be missing (AD-54 at run 103): write it BEFORE the code "
        "in the same run (`c.add_brief` first; models `r80.py`, `r81.py`), not after; run 103 wrote it after and had to record the deviation in the "
        "sheet, field 15 and lesson 151."
    )),
}
for name, (marker, text) in NOTES.items():
    path = MEM / name
    body = path.read_text(encoding="utf-8")
    assert marker not in body, (name, marker)
    if WRITE:
        path.write_text(body.rstrip("\n") + "\n\n" + text + "\n", encoding="utf-8", newline="\n")
        print("appended:", name, len(body), "->", len(path.read_text(encoding="utf-8")))
    else:
        print("dry:", name, len(body), "-> +", len(text))
