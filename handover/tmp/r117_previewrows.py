"""Run 117: from the dry-run preview print (whole, wrapped at 1300 characters) the NEW version of the rows that carry the real
numbers of the run, and the adjacent doubled words (4+ letters) inside those new rows with their context.
Usage: r117_previewrows.py <preview> <out>"""
import re
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
PREFIXES = ("| Lượt trước |", "| Lịch |", "| Sàn test |", "| Fingerprint runtime |", "| AD-59 |", "| 5. Current baseline commit |", "| 10. Acceptance criteria |",
            "| 11. Test requirements |", "| 14. Required evidence |", "| Hành trình `tests/browser_billing.py` bước 4:", "| Kiểm thử |", "| Chất lượng đầu ra |", "| 2026-12-16,",
            "| 219 |", "| Bộ mặc định trên SQLite, cây sạch `802bb3b`", "| Hành trình Chromium «Hóa đơn»", "| Mục tiêu AD-59 phần một")
out = []
for prefix in PREFIXES:
    hits = [row for row in rows if row.startswith(prefix)]
    out.append(f"##### {prefix} ({len(hits)} in the preview; the last one printed)")
    for row in hits[-1:]:
        out += [row[i:i + 1300] for i in range(0, len(row), 1300)]
    out.append("")
cp = [row for row in rows if row.startswith("**Checkpoint cho lượt kế")]
if cp:
    out.append("##### checkpoint head"); out.append(cp[-1][:1500]); out.append("")
text = "\n".join(rows)
for m in re.finditer(r"\b([A-Za-zÀ-ỹđĐ]{4,})\s+\1\b", text):
    out.append(f"DOUBLED WORD {m.group(0)!r} at {m.start()}: …{text[max(0, m.start() - 110):m.end() + 90]}…")
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(len(out), "lines;", sum(len(x) for x in out), "characters; preview rows", len(rows))
