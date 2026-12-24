"""Run 82: the rows of the ledger and of the archive that the review and the closing of this run edit, printed from the files (anchors are read,
never recalled). Read-only. Usage: r82_anchors.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lines = []


def emit(text, head=None, tail=None):
    shown = text if head is None and tail is None else (text[:head] if tail is None else text[-tail:])
    for start in range(0, len(shown), 1500):
        lines.append(shown[start:start + 1500])


def row(prefix, head=None, tail=None):
    hits = [n for n, r in enumerate(L) if r.startswith(prefix)]
    lines.append(f"===== LEDGER {prefix!r}: {len(hits)} hit(s), line(s) {[h + 1 for h in hits]}")
    for h in hits:
        emit(L[h], head, tail)


for prefix in ("| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |", "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng |",
               "| Lượt BUSY hoặc BLOCKED: không có khóa |", "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |"):
    row(prefix)
row("| Lịch |")
row("| Lượt trước |")
row("| Hạng mục đang làm |")
row("| Sàn test |", head=1500)
row("| Kiểm thử |", head=700)
row("| Fingerprint runtime |", head=700)
row("| Kế tiếp |", tail=700)
vk = next(r for r in L if r.startswith("| Việc kế |"))
lines.append("===== «Việc kế»: sentences naming AD-58, r81.py or review")
for sentence in re.split(r"(?<=\.)\s", vk):
    if "AD-58" in sentence or "r81.py" in sentence or "review" in sentence.lower() or "Review" in sentence:
        emit(sentence)
cp = next(r for r in L if r.startswith("**Checkpoint cho lượt kế"))
lines.append(f"===== CHECKPOINT {len(cp)} chars")
emit(cp)
start = next(i for i, r in enumerate(L) if r.startswith("### AD-58 · "))
end = next(i for i in range(start + 1, len(L)) if L[i].startswith(("### ", "## ")))
lines.append(f"===== SHEET AD-58 lines {start + 1}-{end}")
for i in range(start, end):
    m = re.match(r"^\| (\d+)\. ([^|]+) \|", L[i])
    if m:
        lines.append(f"--- field {m.group(1)} {m.group(2).strip()} len {len(L[i])}")
        emit(L[i])
for n, r in enumerate(L):
    if r.startswith("**M3 chốt lúc") or r.startswith("## 9."):
        lines.append(f"===== LEDGER line {n + 1}: " + r[:1500])
# --- the archive: headings, the review blocks, the run rows since review 9, the AD-58 rows of parts B and D --------------------------------
lines.append("===== ARCHIVE headings: " + repr([(n + 1, r[:70]) for n, r in enumerate(A) if r.startswith("#")][:3] + [(n + 1, r[:60]) for n, r in enumerate(A) if r.startswith("## ")]))
revs = [(n + 1, r) for n, r in enumerate(A) if r.startswith("**Review")]
lines.append(f"===== ARCHIVE review markers at lines {[n for n, _ in revs]}")
if revs:
    first = revs[0][0] - 1
    last = revs[1][0] - 1 if len(revs) > 1 else first + 60
    lines.append(f"===== ARCHIVE review 9 block lines {first + 1}-{last} ({last - first} lines)")
    for n in range(first, last):
        emit(A[n])
t = next(n for n, r in enumerate(A) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
lines.append(f"===== ARCHIVE run table header at line {t + 1}; rows 74 to 81 follow")
for n in range(t, t + 12):
    emit(A[n])
dt = next(n for n, r in enumerate(A) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
lines.append(f"===== ARCHIVE decision table header at line {dt + 1}; first four rows")
for n in range(dt, dt + 6):
    emit(A[n][:500])
mt = next(n for n, r in enumerate(A) if r.startswith("| Bộ test | Kết quả |"))
lines.append(f"===== ARCHIVE measure table header at line {mt + 1}; first three rows")
for n in range(mt, mt + 5):
    emit(A[n][:600])
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written;", sum(len(x) for x in lines), "chars")
