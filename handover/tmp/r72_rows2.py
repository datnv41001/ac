"""Run 72, read-only: the long ledger rows this run's closing edits, printed from the wrapped copy with the wrap markers removed.
Only the parts that will be swapped are printed for the longest rows. The needles live in this file because they hold Vietnamese
letters.
Usage: r72_rows2.py <wrapped ledger> <out>"""
import re
import sys
from pathlib import Path

wrapped, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = [re.sub(r"^\[\d+/\d+\] ", "", line) for line in wrapped.read_text(encoding="utf-8").split("\n")]
FULL = ("| Sàn test |", "| Bộ đầy đủ có PostgreSQL |", "| Kiểm thử |", "| Chờ chủ dự án |", "| MKT-14 ở sandbox", "| SAA-05 ở sandbox", "| Quy tắc hai giờ", "| Việc kế |", "| Kế tiếp |",
        "| Hạng mục đang làm |", "**M3 chốt lúc 01:00 ngày", "**Checkpoint cho lượt kế")
lines = []
for n, line in enumerate(rows, start=1):
    if not line.startswith(FULL):
        continue
    lines += [f"##### row {n} | {len(line)} chars | {line[:34]}"]
    if line.startswith(("| Việc kế |", "| Kế tiếp |")):
        # the parts that name AD-09, AD-56, AD-19, the tools of a page run and the tail of the row
        seen = []
        for m in re.finditer(r"AD-09|AD-56|AD-19|r7\d\.py|r6\d\.py|AD-08", line):
            a, b = max(0, m.start() - 160), min(len(line), m.end() + 260)
            if seen and a <= seen[-1][1]:
                seen[-1] = (seen[-1][0], b)
            else:
                seen.append((a, b))
        for a, b in seen:
            lines.append(f"[{a}:{b}] …" + line[a:b] + "…")
        lines.append("[tail 420] …" + line[-420:])
    elif line.startswith(("| Chờ chủ dự án |", "**M3 chốt lúc 01:00 ngày")):
        for m in re.finditer(r"AD-09", line):
            a, b = max(0, m.start() - 200), min(len(line), m.end() + 420)
            lines.append(f"[{a}:{b}] …" + line[a:b] + "…")
    else:
        lines += [line[k:k + 1800] for k in range(0, len(line), 1800)]
    lines.append("")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines ->", out.name)
