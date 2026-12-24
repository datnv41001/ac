"""Run 72, read-only: the whole of the long ledger rows this run's closing edits, read from the ledger itself (one row per line) and
wrapped at 900 characters. For the two longest rows only the parts around AD-09 and the tail are printed. The needles live in this
file because they hold Vietnamese letters.
Usage: r72_rows3.py <ledger> <out>"""
import re
import sys
from pathlib import Path

ledger, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = ledger.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lines = []
for n, line in enumerate(rows, start=1):
    if line.startswith("| Việc kế |"):
        a = line.index("`AD-09` (")
        b = line.index("xem trường 15 của phiếu", a)
        lines += [f"##### ledger line {n} | {len(line)} chars | Việc kế: from AD-09 to +900 after the pointer, then the tail"] + [line[a:b + 900][k:k + 900] for k in range(0, len(line[a:b + 900]), 900)]
        lines += ["…TAIL: " + line[-700:]]
    elif line.startswith("| Kế tiếp |"):
        lines += [f"##### ledger line {n} | {len(line)} chars | Kế tiếp: AD-09 mentions and the tail"]
        for m in re.finditer("AD-09", line):
            lines.append(f"[{m.start()}] …" + line[max(0, m.start() - 200):m.start() + 300] + "…")
        lines.append("…TAIL: " + line[-900:])
    elif line.startswith(("| Chờ chủ dự án |", "**M3 chốt lúc 01:00 ngày")):
        lines += [f"##### ledger line {n} | {len(line)} chars | {line[:24]}"]
        for m in re.finditer("AD-09", line):
            lines.append(f"[{m.start()}] …" + line[max(0, m.start() - 160):m.start() + 420] + "…")
    elif line.startswith(("| Lượt đã lấy khóa", "| Trong đó có tiến triển |", "| Trong đó thất bại", "| Lượt BUSY", "| Lượt có tiến triển từ review 8", "| Lượt có tiến triển từ lần rà 32")):
        lines.append(f"##### ledger line {n}: {line}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines ->", out.name)
