"""After a context compaction: the ledger lines that differ from the commit whose ledger was read in full, wrapped for reading with
their current line numbers. The same comparison as r43_ledger_delta.py (lines of one side absent from the other).
Usage: r54_delta_rows.py <repo> <commit read in full> <out wrapped>"""
import subprocess
import sys

EOL = chr(10)
repo, read_commit, out = sys.argv[1], sys.argv[2], sys.argv[3]
old = subprocess.run(["git", "-C", repo, "show", f"{read_commit}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True,
                     encoding="utf-8").stdout.replace("\r\n", EOL).split(EOL)
new = open(repo + "/docs/AMC-AUTO-DEV-LEDGER.md", encoding="utf-8", newline="").read().replace("\r\n", EOL).split(EOL)
removed = [line for line in old if line not in set(new)]
added = [(number, line) for number, line in enumerate(new, 1) if line not in set(old)]
rows = []
for number, line in added:
    pieces = [line[start:start + 1800] for start in range(0, len(line), 1800)] or [""]
    for index, piece in enumerate(pieces, 1):
        rows.append(f"L{number}/{len(pieces)}| {piece}" if len(pieces) > 1 else f"L{number}| {piece}")
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
print("read in full at", read_commit, "| ledger lines now", len(new) - (new[-1] == ""), "| removed", len(removed), "| added", len(added),
      "| added chars", sum(len(line) for _, line in added), "| wrapped lines", len(rows))
print("added line numbers:", [number for number, _ in added])
