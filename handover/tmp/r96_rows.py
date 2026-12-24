"""Run 96: print the ledger rows that the read-only reader of this run flagged as stale, and the section 11 rows about the
support desk, so that the closing swaps are written from the real text. Read-only.
Usage: r96_rows.py <repo> <out>"""
import sys
from pathlib import Path

ledger = (Path(sys.argv[1]) / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
out = []
heads = [(i, line) for i, line in enumerate(ledger) if line.startswith("## ")]
sec11 = next(i for i, line in heads if "11" in line.split(" ")[1][:4])


def show(label, i, limit=900):
    out.append(f"### {label} | line {i + 1} | len {len(ledger[i])}")
    out.append(ledger[i][:limit])
    out.append("")


for i, line in enumerate(ledger[:sec11]):
    if "AD-56" in line and (line.startswith("| ") or line.startswith("- ")):
        for m in [p for p in range(len(line)) if line.startswith("AD-56", p)]:
            show("section 0..10 mentions AD-56", i)
            out.append("   ..." + line[max(0, m - 260):m + 200] + "...")
            out.append("")
            break
for i, line in enumerate(ledger):
    if line.startswith("| Chờ chủ dự án |"):
        show("Chờ chủ dự án", i, 1600)
    if line.startswith("| Việc kế |"):
        at = line.find("Chờ chủ dự án")
        show("Việc kế (head)", i, 500)
        out.append("   ..." + line[max(0, at - 200):at + 700] + "...")
        out.append("")
for i in range(sec11, heads[[h[0] for h in heads].index(sec11) + 1][0] if [h[0] for h in heads].index(sec11) + 1 < len(heads) else len(ledger)):
    line = ledger[i]
    if line.startswith("| ") and ("hỗ trợ" in line or "support desk" in line or "AD-20" in line):
        show("section 11 support", i, 1500)
out.append("### section 11 heading: " + ledger[sec11])
out.append("### heads: " + " | ".join(f"{i + 1}:{line[:40]}" for i, line in heads))
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("written", len(out), "lines")
