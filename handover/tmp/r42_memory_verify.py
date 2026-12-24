import sys
from pathlib import Path
folder = Path(sys.argv[1])
note = (folder / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
index = (folder / "MEMORY.md").read_text(encoding="utf-8")
checks = [
    ("note", "Forty-second scheduled run", 1), ("note", "Next run order written in the ledger after run 42: run 43 (lock item `AD-05`) starts directly with AD-05", 1),
    ("note", "SUPERSEDED after run 42", 1), ("note", "Forty-first scheduled run", 1),
    ("index", "state after run 42 (2026-12-12 15:27, HEAD `7cebea5`;", 1), ("index", "state after run 41", 0),
    ("index", "54 fields never compared with a test (CORRECTED in run 42", 1), ("index", "16 operations without a row-3 test recorded in the matrix (five Studio production routes + 11 new routes), 17 unchecked fields", 0),
    ("index", "`$W/tmp/r41.json` is the latest model for test-adding runs", 1), ("index", "`$W/tmp/r41.json` is the latest model (built by", 0),
    ("index", "NEXT: run 43 (lock item `AD-05`) starts directly with AD-05", 1), ("index", "NEXT: run 42 opens with the FIFTH eight-run review first", 0),
    ("index", "counters «since review 8» is 0 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 9", 1),
    ("index", "«since review 8» is 7 (", 0),
    ("index", "G-9 (breadth of the matrix row-3 sweep", 1), ("index", "and G-8 (one AD-20 research run between AD-05 groups, proposed by the 32-run review) are awaiting", 0),
]
bad = 0
for where, needle, want in checks:
    got = (note if where == "note" else index).count(needle)
    bad += got != want
    print("ok " if got == want else "BAD", where, "|", want, "|", got, "|", needle[:58])
index_lines = index.splitlines()
print("index lines", len(index_lines), "| AMC project line present:", sum(1 for line in index_lines if line.startswith("- [AMC project location")), "| cr in note:", "\r" in note, "| cr in index:", "\r" in index, "| BAD count", bad)
