"""The two-line release text of run 18: the title, then the ledger's «Lượt trước» cell read back from the committed file.
Usage: r18_release.py <repo> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
run = re.search(r"\| Lượt đã lấy khóa, tính dồn \| (\d+) \|", ledger).group(1)
row = next(line for line in ledger.splitlines() if line.startswith("| Lượt trước |"))
cell = re.match(r"\| Lượt trước \| (.*?) \|\s*$", row).group(1)
head = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip()
title = f"Lượt {run} · AD-36: tra giá có nguồn, điền số vào gói XD-02 (commit {head})"
out.write_text(title + "\n" + cell + "\n", encoding="utf-8")
print(out.read_text(encoding="utf-8"))
