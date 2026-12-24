"""Run 72, read-only: why four spot checks failed — the sheets still in ledger section 8, the head of the «Lượt trước» row, the field
rows of the moved sheet with the text the check looks for, and the numbered lines of the lessons file. Written for the Read tool.
Usage: r72_debug.py <repo> <out>"""
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
lines = ["SECTION 8 HEADINGS:"] + [line[:90] for line in ledger.split("## 8.")[1].split("## 9.")[0].split("\n") if line.startswith("### ")]
lines += ["FIELD 15 ROWS IN THE WHOLE LEDGER:"] + [line[:80] for line in ledger.split("\n") if line.startswith("| 15. ")]
lines += ["AD-09 HEADINGS IN THE LEDGER:"] + [line[:90] for line in ledger.split("\n") if "### AD-09" in line]
prev = next(line for line in ledger.split("\n") if line.startswith("| Lượt trước |"))
lines += ["LƯỢT TRƯỚC HEAD (260 chars): " + prev[:260]]
arows = archive.split("\n")
h = next(n for n, line in enumerate(arows) if line.startswith("### AD-09 "))
f = next(n for n, line in enumerate(arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
lines += [f"BLOCK: heading at {h + 1}, part F at {f + 1}, lines {f - h}"]
for line in arows[h:f]:
    if line.startswith("| ") and line[2:4].strip().rstrip(".").isdigit():
        number = line.split("|")[1].strip()
        marks = [str(n) for n in range(0, len(line)) if line.startswith("lượt 14:04", n)]
        lines.append(f"FIELD {number}: {len(line)} chars | 'lượt 14:04' at {marks[:4]} | tail: …" + line[-150:])
lines += ["BLOCK LINES (first 50 chars):"] + [repr(line[:50]) for line in arows[h:h + 10]] + ["…"] + [repr(line[:50]) for line in arows[f - 5:f]]
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines")
