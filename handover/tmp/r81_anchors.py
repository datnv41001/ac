"""Run 81: the real ledger rows that r81.py edits, printed from the file (anchors are read, never recalled). Read-only.
Usage: r81_anchors.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
lines = []


def row(prefix, head=None, tail=None):
    hits = [n for n, r in enumerate(L) if r.startswith(prefix)]
    lines.append(f"===== {prefix!r}: {len(hits)} hit(s), line(s) {[h + 1 for h in hits]}")
    for h in hits:
        text = L[h] if head is None and tail is None else (L[h][:head] if tail is None else L[h][-tail:])
        for start in range(0, len(text), 1500):
            lines.append(f"{h + 1}\t{text[start:start + 1500]}")


for prefix in ("| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |", "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng |", "| Lượt BUSY hoặc BLOCKED: không có khóa |",
               "| Lượt có tiến triển từ review 8 gần nhất |", "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Lịch |", "| Lượt trước |", "| Hạng mục đang làm |", "| Kiểm thử |",
               "| Fingerprint runtime |", "| Hạng mục của vòng tự động |"):
    row(prefix)
row("| Sàn test |", head=900)
row("| AD-58 |", tail=330)
row("| Kế tiếp |", tail=520)
vk = next(r for r in L if r.startswith("| Việc kế |"))
lines.append("===== «Việc kế»: sentences naming AD-58 or r80.py")
for sentence in re.split(r"(?<=\.)\s", vk):
    if "AD-58" in sentence or "r80.py" in sentence:
        lines.append("  · " + sentence[:900])
cp = next(r for r in L if r.startswith("**Checkpoint cho lượt kế"))
lines.append(f"===== checkpoint: {len(cp)} chars; its last 1500 chars")
lines.append(cp[-1500:])
lines.append("===== checkpoint: the sentences about the schedule and the lab")
for needle in ("Lịch: ở đầu", "Lab: `amc-auto-pg`"):
    at = cp.find(needle)
    lines.append(f"  {needle!r} at {at}: " + cp[at:at + 430])
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written;", sum(len(x) for x in lines), "chars")
