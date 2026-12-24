"""Run 60 helper, read only: print the write-time label of the ledger row «Lượt trước» and the end of the row «Kế tiếp».
Usage: r60_label.py <ledger> <out>"""
import sys
from pathlib import Path

t = Path(sys.argv[1]).read_text(encoding="utf-8")
row = next(line for line in t.split("\n") if line.startswith("| Lượt trước |"))
label = row.split("|")[2].strip()[:52]
nxt = next(line for line in t.split("\n") if line.startswith("| Kế tiếp |"))
out = [f"label: {label}", f"Lượt 60 ( occurrences: {t.count('Lượt 60 (')}", f"Kế tiếp tail: ...{nxt[-330:]}"]
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("label digits:", "".join(ch for ch in label if ch.isdigit() or ch in ":,/ "), "| wrote", len(out), "lines")
