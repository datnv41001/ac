"""Run 72, read-only: the ledger rows and the doc rows this run's closing will edit, printed from the wrapped copy of the ledger
(line numbers of the wrapped file) and from the two module docs and the work breakdown. The needles live in this file because
they hold Vietnamese letters.
Usage: r72_rows.py <wrapped ledger> <ledger map> <repo> <out>"""
import sys
from pathlib import Path

wrapped, mapping, repo, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
rows = wrapped.read_text(encoding="utf-8").split("\n")
PREFIXES = ("| AD-09 |", "| Hạng mục đang làm |", "| Việc kế |", "| Giai đoạn |", "| Kế tiếp |", "| Sàn test |", "| Kiểm thử |", "| Bộ đầy đủ có PostgreSQL |", "| Lịch |",
            "| Lượt trước |", "**Checkpoint cho lượt kế", "**M3 chốt lúc 01:00 ngày", "| Fingerprint runtime |", "| Blocker |", "| Hạng mục của vòng tự động |", "| AD-08 |",
            "| AD-10 |", "| AD-56 |", "| AD-19 |", "| Chờ chủ dự án |")
lines = []
for n, line in enumerate(rows, start=1):
    if line.startswith(PREFIXES) or line.startswith(("### AD-09 ", "MKT-14 ở sandbox", "SAA-05 ở sandbox", "Quy tắc hai giờ", "## 9. ", "## E.", "## F.", "## A.", "## B.", "## D.")):
        lines += [f"##### wrapped {n} | {len(line)} chars"] + [line[k:k + 1800] for k in range(0, len(line), 1800)] + [""]
head = [f"##### wrapped {n} | {len(line)} chars"] + [line[k:k + 1800] for k in range(0, len(line), 1800)] + [""]
# The sheet of AD-09 in full and the last closed sheet of part E (its first and last lines).
h = next(n for n, line in enumerate(rows) if line.startswith("### AD-09 "))
e = next(n for n in range(h + 1, len(rows)) if rows[n].startswith("## 9. "))
sheet = [(n + 1, rows[n]) for n in range(h - 1, e) if rows[n].strip()]
lines += ["===== SHEET AD-09 (wrapped line, chars, text) ====="]
for n, line in sheet:
    lines += [f"----- wrapped {n} | {len(line)} chars"] + [line[k:k + 1800] for k in range(0, len(line), 1800)]
lines += ["", "(part E and part F are in the archive, not in this file)"]
docs = []
for name in ("IMPLEMENTATION_STATUS.md", "PR9-TRACEABILITY.md", "AMC-WORK-BREAKDOWN.md"):
    text = (repo / "docs" / name).read_text(encoding="utf-8")
    docs.append(f"===== {name}: {len(text.splitlines())} lines | crlf {text.count(chr(13))} =====")
    for n, line in enumerate(text.splitlines(), start=1):
        if "MKT-14" in line or line.startswith(("**Thanh toán và thuê bao (SAA-05) ·", "**Thương mại (AGY-03) ·", "| SAA-05 | Subscription & Billing |", "| SAA-05, SAA-09 |")):
            docs += [f"----- line {n} | {len(line)} chars"] + [line[k:k + 1800] for k in range(0, len(line), 1800)]
status = (repo / "docs" / "IMPLEMENTATION_STATUS.md").read_text(encoding="utf-8").splitlines()
at = next(n for n, line in enumerate(status) if line.startswith("**Thanh toán và thuê bao (SAA-05) ·"))
docs += ["===== IMPLEMENTATION_STATUS.md around the SAA-05 paragraph ====="]
for n in range(at - 3, at + 6):
    if 0 <= n < len(status):
        docs.append(f"{n + 1}: {status[n][:160]}")
out.write_text("\n".join(lines) + "\n\n" + "\n".join(docs) + "\n", encoding="utf-8")
print(len(lines), "ledger lines;", len(docs), "doc lines ->", out.name, "| map:", mapping.read_text(encoding="utf-8").split("\n")[:3])
