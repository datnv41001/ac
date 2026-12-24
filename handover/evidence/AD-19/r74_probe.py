"""Run 74, read-only: checks the claims the review will make against the ledger, the archive and the threat model document.
Every number or wording the review quotes is read here first. Wrapped at 900.
Usage: r74_probe.py <repo> <out>"""
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2]
                                   )
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
D = (repo / "docs" / "AMC-THREAT-MODEL-STAGE3.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out_lines = []


def wrap(label, line, width=900):
    return [f"{label} | {len(line)} chars"] + [line[k:k + width] for k in range(0, len(line), width)]


def context(name, rows, needle, before, after, limit=4, only=None):
    hits = [(n, line) for n, line in enumerate(rows) if needle in line and (only is None or only(line))]
    out_lines.append(f"##### {name}: {len(hits)} rows contain {needle!r}")
    for n, line in hits[:limit]:
        k = line.find(needle)
        out_lines.append(f"  line {n + 1} | " + line[max(0, k - before):k + len(needle) + after])


context("ledger 24/24", L, "24/24 bản đầu phải sửa", 220, 200)
context("ledger 5/11", L, "5/11 trường của bản nội bộ", 260, 160)
context("ledger charter", L, "49 module, 37 vai trò, 24 workflow", 20, 20)
context("ledger AD-48 21:45", L, "21:45", 240, 200, only=lambda s: "AD-48" in s)
context("ledger G-8", L, "G-8", 40, 40, limit=2)
r8 = next(n for n, line in enumerate(A) if line.startswith("**Review quản trị"))
for n in range(r8, r8 + 40):
    if A[n].startswith(("2. **Thời gian", "3. **Vấn đề lặp lại", "1. **Giá trị")):
        out_lines += wrap(f"review 8 line {n + 1}", A[n])
context("archive 1500", A, "1500 ký tự", 260, 120, limit=2)
context("archive staff-only policy", A, "chỉ dành cho nhân viên", 260, 200, only=lambda s: s.startswith("| 2026-12-13,"))
context("archive row policy holds", A, "chính sách dòng giữ", 260, 160, only=lambda s: s.startswith("| 2026-12-13,"))
context("archive varchar", A, "varchar", 200, 200, only=lambda s: s.startswith("| 2026-12-13,"))
context("archive 1123", A, "1123 đạt", 120, 120, limit=1)
out_lines.append("##### threat model gap rows")
for n, line in enumerate(D):
    if line.startswith(("| T-01", "| T-03", "| T-06", "| T-07", "| T-09")) or line.startswith("| Dòng") or (line.startswith("|") and "Còn thiếu" in line):
        out_lines += wrap(f"doc line {n + 1}", line, 1200)
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
