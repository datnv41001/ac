"""Read-only. Print the ledger rows that run 65 will edit, wrapped, to a UTF-8 file, so that every anchor is read from the
real file before the first dry run.
Usage: r65_anchors.py <ledger> <out>"""
import sys
from pathlib import Path

ledger, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = ledger.read_text(encoding="utf-8").split("\n")
WIDTH = 900


def wrap(text):
    return [text[n:n + WIDTH] for n in range(0, len(text), WIDTH)] or [""]


def section(name, stop):
    a = next(n for n, line in enumerate(rows) if line.startswith(name))
    b = next(n for n in range(a + 1, len(rows)) if rows[n].startswith(stop))
    return a, b


out_lines = []
for name, stop in (("## 0.", "## 1."), ("## 7.", "## 8."), ("## 9.", "## 10."), ("## 11.", "## 12."), ("## 12.", "## 13.")):
    a, b = section(name, stop)
    out_lines.append(f"=== {name} lines {a + 1}-{b} ===")
    for n in range(a, b):
        line = rows[n]
        if line.startswith("|"):
            out_lines.append(f"[{n + 1}] len {len(line)} :: {line.split('|')[1].strip()}")
        elif line.strip():
            out_lines.append(f"[{n + 1}] len {len(line)} :: {line[:70]}")

FULL = ("| Hạng mục đang làm |", "| Lịch |", "| Sàn test |", "| Bộ đầy đủ có PostgreSQL |", "| Giai đoạn |", "| Kiểm thử |",
        "| Hạng mục của vòng tự động |", "| AD-06 |")
for prefix in FULL:
    row = next(line for line in rows if line.startswith(prefix))
    out_lines.append(f"=== FULL {prefix} len {len(row)} ===")
    out_lines.extend(wrap(row))
for prefix in ("| Việc kế |", "| Kế tiếp |", "| Lượt trước |", "| Milestone |"):
    row = next(line for line in rows if line.startswith(prefix))
    out_lines.append(f"=== HEAD 700 + TAIL 700 of {prefix} len {len(row)} ===")
    out_lines.extend(wrap(row[:700]))
    out_lines.append("   ...")
    out_lines.extend(wrap(row[-700:]))
risk = [line for line in rows if line.startswith("| SAA-09 ở sandbox")]
out_lines.append(f"=== risk rows {len(risk)} ===")
for line in risk:
    out_lines.extend(wrap(line))
crit = next(n for n, line in enumerate(rows) if line.startswith("**Tiêu chí của giai đoạn bốn module trong sandbox"))
out_lines.append(f"=== criteria paragraph line {crit + 1} ===")
out_lines.extend(wrap(rows[crit]))
out_lines.append(f"=== lines {crit + 2}-{crit + 4} ===")
for n in range(crit + 1, min(crit + 4, len(rows))):
    out_lines.extend(wrap(rows[n]))
r32 = [n for n, line in enumerate(rows) if line.startswith("**Rà 32 (ghi ở lượt")]
out_lines.append(f"=== rà 32 conclusions at lines {[n + 1 for n in r32]} ===")
for n in r32:
    out_lines.extend(wrap(rows[n]))
    out_lines.append(f"   next line {n + 2}: {rows[n + 1][:80]!r}")
out.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print("written", len(out_lines), "lines")
