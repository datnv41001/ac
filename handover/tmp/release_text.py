"""The two-line release text of a run: the title, then the ledger's «Lượt trước» cell read back from the committed file.
Usage: release_text.py <repo> <out> <run> <title | @file holding the title>"""
import re
import subprocess
import sys
from pathlib import Path

repo, out, run, title = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
if title.startswith("@"):
    title = Path(title[1:]).read_text(encoding="utf-8").strip()
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
assert re.search(rf"\| Lượt đã lấy khóa, tính dồn \| {run} \|", ledger), run
row = next(line for line in ledger.splitlines() if line.startswith("| Lượt trước |"))
cell = re.match(r"\| Lượt trước \| (.*?) \|\s*$", row).group(1)
assert not re.search(r"token=", cell, re.I)
out.write_text(title + "\n" + cell + "\n", encoding="utf-8")
head = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip()
print("release text written:", out.name, "| run", run, "| head", head, "| cell chars", len(cell))
