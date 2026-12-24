import sys
folder = sys.argv[1]
index = open(folder + "/MEMORY.md", encoding="utf-8").read()
note = open(folder + "/amc-project-location-and-env-caveats.md", encoding="utf-8").read()
rows = [line for line in index.split("\n") if line.startswith("- [")]
line = [r for r in rows if "amc-project-location-and-env-caveats.md" in r][0]
print("index entries:", len(rows), "| AMC entries:", sum("amc-project-location-and-env-caveats.md" in r for r in rows))
for needle, want in (("state after run 40 (2026-12-12 14:44, HEAD `cd08d28`;", 1), ("row 3 after run 40: 21 swept", 1), ("row 3 after run 39: 20 swept", 0),
                     ("NEXT: run 41 starts directly with AD-05", 1), ("NEXT: run 40 starts", 0), ("`$W/tmp/r40.json` is the latest model", 1), ("«since review 8» is 6", 1), ("«since review 32» is 7", 1),
                     ("6 unswept (five Studio", 0), ("opens at run 34", 0), ("r40_mutate_multi.py", 1), ("INVENTORY LIMITATION", 1)):
    print("ok " if line.count(needle) == want else "BAD", "|", want, "|", line.count(needle), "|", needle)
print("note: run-40 anchor bullets:", sum(1 for t in note.split("\n") if t.startswith("- Next run order written in the ledger after run 40:")),
      "| CR in note:", "\r" in note, "| CR in index:", "\r" in index, "| note lines:", len(note.split("\n")))
