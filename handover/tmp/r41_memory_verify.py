import sys
from pathlib import Path
folder = Path(sys.argv[1])
note = (folder / "amc-project-location-and-env-caveats.md").read_text(encoding="utf-8")
index = (folder / "MEMORY.md").read_text(encoding="utf-8")
checks = [
    ("note", "Forty-first scheduled run", 1), ("note", "Next run order written in the ledger after run 41: run 42 (lock item `AD-05`) opens with the FIFTH eight-run review", 1),
    ("note", "SUPERSEDED after run 41", 1), ("note", "Fortieth scheduled run", 1), ("note", "lessons 72 and 73", 1),
    ("index", "state after run 41 (2026-12-12 15:05, HEAD `a4e5764`;", 1), ("index", "state after run 40", 0),
    ("index", "run 41 (`3aa97b5`, records `a4e5764`): third inventory", 1), ("index", "a third inventory by field type is step 0 of run 41", 0),
    ("index", "`$W/tmp/r41.json` is the latest model", 1), ("index", "`$W/tmp/r40.json` is the latest model", 0),
    ("index", "NEXT: run 42 opens with the FIFTH eight-run review first", 1), ("index", "NEXT: run 41 starts directly with AD-05", 0),
    ("index", "«since review 8» is 7 (the fourth eight-run review was written in run 34; the fifth opens at run 42) and «since review 32» is 8;", 1),
    ("index", "«since review 8» is 6 (", 0),
]
bad = 0
for where, needle, want in checks:
    text = note if where == "note" else index
    got = text.count(needle)
    bad += got != want
    print("ok " if got == want else "BAD", where, "|", want, "|", got, "|", needle[:60])
index_lines = index.splitlines()
print("index lines", len(index_lines), "| AMC index line present:", sum(1 for line in index_lines if line.startswith("- [AMC project location")), "| cr in note:", "\r" in note, "| cr in index:", "\r" in index)
print("BAD count", bad)
