"""Run 108, read-only: the texts behind two sentences of the closing script (the reader's fingerprint-minute claim and the ledger
phrase it doubts), field 8 of the AD-60 sheet, the files changed since the tree of the floor and the last lesson numbers.
Usage: r108_grep2.py <repo> <W> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
L = []
report = (W / "tmp" / "r108-ledger-read.txt").read_text(encoding="utf-8").split("\n")
L.append("== reader report, lines holding 03:10")
L += [f"{i + 1}: {line[:900]}" for i, line in enumerate(report) if "03:10" in line]
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
L.append("== ledger rows holding «ghi ở lượt 03:10»")
for i, row in enumerate(ledger):
    for m in re.finditer(r"ghi ở lượt 03:10", row):
        L.append(f"line {i + 1}: …{row[max(0, m.start() - 160):m.end() + 60]}…")
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
L.append("== archive: count of 03:10 = " + str(archive.count("03:10")))
L.append("== lessons tail: " + (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").strip()[-330:])
L.append("== last lesson numbers: " + str(re.findall(r"(?m)^(\d+)\. ", (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8"))[-3:]))
start = next(i for i, r in enumerate(ledger) if r.startswith("### AD-60 · "))
field8 = next(r for r in ledger[start:] if r.startswith("| 8. "))
L.append(f"== field 8 of AD-60: {len(field8)} chars; count of «rút lại» = {field8.count('rút lại')}")
for m in re.finditer(r"rút lại", field8):
    L.append(f"  …{field8[max(0, m.start() - 200):m.end() + 300]}…")
names = subprocess.run(["git", "-C", str(repo), "diff", "--name-only", "0a26104", "HEAD"], capture_output=True, text=True, check=True).stdout.split()
L.append("== files changed from the tree of the floor to HEAD: " + str(names))
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("lines:", len(L), "| changed files:", len(names), "| non-docs:", [n for n in names if not n.startswith("docs/")])
