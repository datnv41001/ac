import sys
folder = sys.argv[1]
index = open(folder + "/MEMORY.md", encoding="utf-8").read()
note = open(folder + "/amc-project-location-and-env-caveats.md", encoding="utf-8").read()
rows = [line for line in index.split("\n") if line.startswith("- [")]
amc = [line for line in rows if "amc-project-location-and-env-caveats.md" in line]
print("index entries:", len(rows), "| AMC entries:", len(amc))
line = amc[0]
for needle, want in (("state after run 38 (2026-12-12 13:57, HEAD `f1d52ce`;", 1), ("row 3 now 20 swept", 0), ("row 3 after run 38 per the second inventory: 19 swept", 1),
                     ("NEXT: run 39 starts directly with AD-05", 1), ("NEXT: run 38 starts", 0), ("opens at run 34", 0), ("«since review 8» is 4", 1), ("«since review 32» is 5", 1),
                     ("`$W/tmp/r38.json` is the latest model", 1), ("no model calls), then the rest of row 8", 0), ("body-id-routes-v2.json", 2)):
    print("ok " if line.count(needle) == want else "BAD", "|", want, "|", line.count(needle), "|", needle)
bullets = [n for n, text in enumerate(note.split("\n"), start=1) if text.startswith("- Next run order written in the ledger after run 38:")]
print("note: new anchor bullet at line(s)", bullets, "| run-38 bullets:", sum(note.startswith("- " + word) or True for word in []) or sum(1 for text in note.split("\n") if "run 38" in text and text.startswith("- ")))
print("note has CR:", "\r" in note, "| index has CR:", "\r" in index)
