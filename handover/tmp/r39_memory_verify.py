import sys
folder = sys.argv[1]
index = open(folder + "/MEMORY.md", encoding="utf-8").read()
note = open(folder + "/amc-project-location-and-env-caveats.md", encoding="utf-8").read()
rows = [line for line in index.split("\n") if line.startswith("- [")]
line = [r for r in rows if "amc-project-location-and-env-caveats.md" in r][0]
print("index entries:", len(rows), "| AMC entries:", sum("amc-project-location-and-env-caveats.md" in r for r in rows))
for needle, want in (("state after run 39 (2026-12-12 14:22, HEAD `a89e30f`;", 1), ("row 3 after run 39: 20 swept", 1), ("row 3 after run 38 per the second inventory: 19 swept", 0),
                     ("NEXT: run 40 starts directly with AD-05", 1), ("NEXT: run 39 starts", 0), ("`$W/tmp/r39.json` is the latest model", 1), ("«since review 8» is 5", 1), ("«since review 32» is 6", 1),
                     ("opens at run 34", 0), ("7 unswept (five Studio", 0), ("19 swept, 1 not applicable, 1 partial (`sandbox/commands`), 7 unswept", 0)):
    print("ok " if line.count(needle) == want else "BAD", "|", want, "|", line.count(needle), "|", needle)
print("note: run-39 anchor bullets:", sum(1 for t in note.split("\n") if t.startswith("- Next run order written in the ledger after run 39:")),
      "| CR in note:", "\r" in note, "| CR in index:", "\r" in index, "| note lines:", len(note.split("\n")), "| index lines:", len(index.split("\n")))
