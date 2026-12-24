"""Run 80: print the real ledger rows that r80.py edits (anchors verified from the file, not from a summary), the tail of section 8,
and the numbered tail of the lessons file. Read-only.
Usage: r80_anchors.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lines = []


def row(prefix, width=None):
    hits = [n for n, r in enumerate(L) if r.startswith(prefix)]
    lines.append(f"===== {prefix!r}: {len(hits)} hit(s), line(s) {[h + 1 for h in hits]}")
    for h in hits:
        text = L[h] if width is None else L[h][:width]
        for start in range(0, len(text), 1500):
            lines.append(f"{h + 1}\t{text[start:start + 1500]}")


for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
              "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
    row(f"| {label} |")
row("| Lịch |")
row("| Lượt trước |")
row("| Hạng mục đang làm |")
row("| Hạng mục của vòng tự động |")
row("| Việc kế |")
row("| Kế tiếp |", )
row("| Sàn test |", 1700)
san = next(r for r in L if r.startswith("| Sàn test |"))
mark = "Lý do ghi ở trường 11 của phiếu AD-56, nay ở lưu trữ phần E. Trước đó, lượt 23:08 ngày 13/12/2026 trên cây `6818319`"
at = san.find(mark)
lines.append(f"===== Sàn test: LOST_MARK count={san.count(mark)} at={at}; context: {san[max(0, at - 200):at + len(mark) + 60]!r}")
row("**Checkpoint cho lượt kế")
cp = next((r for r in L if r.startswith("**Checkpoint cho lượt kế")), "")
for needle in ("Việc ưu tiên:", "Khâu chốt:", "Lịch: ở đầu", "Việc dang"):
    lines.append(f"===== checkpoint: {needle!r} count={cp.count(needle)} first={cp.find(needle)}")
a = next(n for n, r in enumerate(L) if r.startswith("### AD-35 "))
b = next(n for n, r in enumerate(L) if r.startswith("## 9."))
lines.append(f"===== section 8 tail: AD-35 sheet heading at {a + 1}, '## 9.' at {b + 1} ({L[b][:80]!r})")
lines.extend(f"{n + 1}\t{L[n][:160]!r}" for n in range(b - 4, b + 1))
for n, r in enumerate(L):
    if r.startswith("## "):
        lines.append(f"heading {n + 1}: {r}")
U = (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
numbered = [(n + 1, r) for n, r in enumerate(U) if re.match(r"^\d+\. ", r)]
lines.append(f"===== lessons: {len(numbered)} numbered rows, {len(U)} lines; last three:")
lines.extend(f"{n}\t{r[:300]}" for n, r in numbered[-3:])
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lines.append(f"===== archive: {len(A)} lines; last line: {A[-2][:200]!r}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written;", sum(len(x) for x in lines), "chars")
