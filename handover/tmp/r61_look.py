"""Read-only: the anchors r61.py relies on, with the first characters of each line, written to one UTF-8 file for reading.
Usage: r61_look.py <repo> <out>"""
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = []


def show(label, lines, width=110):
    L.append(f"== {label}")
    for n, line in lines:
        L.append(f"{n:>4} | {len(line):>5} | {line[:width]}{'…' if len(line) > width else ''}")
    L.append("")


ledger = (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
a = next(n for n, line in enumerate(ledger) if line.startswith("### AD-05 ·"))
b = next(n for n, line in enumerate(ledger) if line.startswith("### M3 ·"))
e = next(n for n, line in enumerate(ledger) if line.startswith("## 9. Milestone hiện tại"))
show(f"section 8 from the AD-05 sheet ({a}) to section 9 ({e})", list(enumerate(ledger[a:e], start=a)), 90)
show("section 0 rows", [(n, line) for n, line in enumerate(ledger) if line.startswith(("| Blocker |", "| Chờ chủ dự án |", "| Lab |", "| HEAD", "| Fingerprint runtime |"))], 700)
show("risk row", [(n, line) for n, line in enumerate(ledger) if "PostgreSQL mất khoảng" in line], 260)
show("section 9 tail", [(n, line) for n, line in enumerate(ledger) if line.startswith(("- AD-04:", "**Khi đóng một milestone", "**Báo cáo khi đóng milestone"))], 90)

archive = (repo / "docs/AMC-AUTO-DEV-ARCHIVE.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
m = next(n for n, line in enumerate(archive) if line.startswith("**Báo cáo đóng milestone M1 ·"))
show("archive around the M1 report", list(enumerate(archive[m - 4:m + 8], start=m - 4)), 130)
f = next(n for n, line in enumerate(archive) if line.startswith("## F. Kiểm chứng lịch tự động"))
show("archive around part F", list(enumerate(archive[f - 6:f + 1], start=f - 6)), 110)
show("archive part E headings", [(n, line) for n, line in enumerate(archive) if line.startswith(("#", "Đóng ở lượt", "**Kết quả", "**Thách thức"))][-14:], 110)

matrix = (repo / "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
show("matrix: headings and table heads", [(n, line) for n, line in enumerate(matrix) if line.startswith("#") or line.startswith("|---") or line.startswith("| Lượt") or line.startswith("| Dòng")], 170)
show("matrix: first rows", [(n, line) for n, line in enumerate(matrix) if line.startswith("| ") and line[2:3].isdigit()][:9], 330)
added = [(n, line) for n, line in enumerate(matrix) if line.startswith("| ") and line[2:5].isdigit() and "`" in line[:16]]
show(f"matrix: {len(added)} rows of the added table (first three and last two)", added[:3] + added[-2:], 420)
k = next(n for n, line in enumerate(matrix) if line == "## Kiểm lại")
show("matrix before «## Kiểm lại»", list(enumerate(matrix[k - 3:k + 1], start=k - 3)), 120)

road = (repo / "docs/AMC-ROADMAP.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
r = next(n for n, line in enumerate(road) if line.startswith("**11/12/2026 · Đã chạy trong lab tới L3, chưa PASS_DEV.**"))
show("roadmap around the 11/12 entry", list(enumerate(road[r - 2:r + 4], start=r - 2)), 150)
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"written {len(L)} lines")
