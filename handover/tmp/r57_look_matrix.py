"""Read-only: print the matrix table header, the row-2 rows of run 53 and the «Dòng 2 sau lượt 53» paragraph (UTF-8 file).
Usage: r57_look_matrix.py <matrix> <out>"""
import sys
from pathlib import Path

raw = Path(sys.argv[1]).read_bytes()
assert raw.count(b"\r\n") == raw.count(b"\n"), "bare LF in the matrix"
lines = raw.decode("utf-8").split("\r\n")
out = []


def show(title, text):
    out.append(f"### {title} [{len(text)}]\n{text}\n")


start = next(k for k, line in enumerate(lines) if line.startswith("## ") and "AD-05" in line)
out.append(f"### section starts at line {start + 1}: {ascii(lines[start])}")
for k in range(start, start + 6):
    show(f"line {k + 1}", lines[k])
for k, line in enumerate(lines):
    if line.startswith("| 53 |") or line.startswith("| 56 |"):
        show(f"line {k + 1}", line[:1500])
for k, line in enumerate(lines):
    if line.startswith("Dòng 2 sau lượt 53"):
        show(f"line {k + 1}", line)
    if line.startswith("Phép đối chứng của lượt 26"):
        show(f"line {k + 1} (300)", line[:300])
Path(sys.argv[2]).write_text("\n".join(out), encoding="utf-8")
print("lines", len(lines) - 1, "| written")
