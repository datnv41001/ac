"""Lists the ledger lines the closing changed: the prefix of the old and the new line and the section they sit in."""
import subprocess, sys
repo = sys.argv[1]
old = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8").stdout.replace("\r\n", "\n").split("\n")
new = open(repo + "/docs/AMC-AUTO-DEV-LEDGER.md", encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
def section(rows, i):
    for j in range(i, -1, -1):
        if rows[j].startswith("## "):
            return rows[j][:28]
    return "?"
prefix = lambda line: line[:38]
newset = set(new)
removed = [line for line in old if line not in newset]
added = [line for line in new if line not in set(old)]
print("removed", len(removed), "| added", len(added))
for line in removed:
    i = old.index(line)
    print("  OLD", section(old, i), "|", prefix(line))
sections = sorted({section(new, new.index(line)) for line in added})
print("sections of added lines:", sections)
print("same multiset of prefixes:", sorted(map(prefix, removed)) == sorted(map(prefix, added)))
