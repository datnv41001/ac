"""The ledger against the commit whose ledger was read in full: which lines differ, and section 0 plus the newest journal row wrapped for reading.
Usage: r43_ledger_delta.py <repo> <commit read in full> <out section 0> <out journal row>"""
import subprocess, sys
EOL = chr(10)
repo, read_commit, out_zero, out_journal = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
show = lambda path: subprocess.run(["git", "-C", repo, "show", f"{read_commit}:{path}"], capture_output=True, text=True, encoding="utf-8").stdout.replace("\r\n", EOL).split(EOL)
old = show("docs/AMC-AUTO-DEV-LEDGER.md")
new = open(repo + "/docs/AMC-AUTO-DEV-LEDGER.md", encoding="utf-8", newline="").read().replace("\r\n", EOL).split(EOL)
removed = [line for line in old if line not in set(new)]
added = [line for line in new if line not in set(old)]
label = lambda line: line[:44]
print("ledger lines now", len(new) - (1 if new[-1] == "" else 0), "| chars", sum(len(line) for line in new), "| lines read in full at", read_commit, len(old) - (1 if old[-1] == "" else 0))
print("removed", len(removed), "| added", len(added))
same_spot = sum(1 for a, b in zip(sorted(map(label, removed)), sorted(map(label, added))) if a[:18] == b[:18])
print("changed lines whose label is the same on both sides:", same_spot, "of", len(added))
for line in added:
    print("  NEW", label(line))
def wrap(rows, path, first=1):
    out = []
    for number, row in enumerate(rows, first):
        pieces = [row[start:start + 1800] for start in range(0, len(row), 1800)] or [""]
        for index, piece in enumerate(pieces, 1):
            out.append(f"L{number}/{len(pieces)}| {piece}" if len(pieces) > 1 else f"L{number}| {piece}")
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    return len(out)
zero = new.index("## 1. Ủy quyền, phạm vi và cách điều hành")
print("section 0 wrapped lines:", wrap(new[:zero], out_zero))
archive = open(repo + "/docs/AMC-AUTO-DEV-ARCHIVE.md", encoding="utf-8", newline="").read().replace("\r\n", EOL).split(EOL)
header = archive.index("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |")
print("journal row wrapped lines:", wrap(archive[header:header + 3], out_journal, header + 1))
