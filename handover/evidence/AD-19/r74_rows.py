"""Run 74, read-only: the ledger rows and the archive blocks the review of this run needs — the checkpoint, the rows of section 0,
the sheet of AD-19 (fields 1, 6, 8 to 11, 13), the milestone lines of section 9, the review-8 block of archive part A (the model of
a review block) and the journal rows of the runs since review 8 with the minutes each run held the lock. Wrapped at 900.
Usage: r74_rows.py <repo> <out>"""
import re
import sys
from datetime import datetime
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out_lines = []


def wrap(label, line, width=900):
    return [f"{label} | {len(line)} chars"] + [line[k:k + width] for k in range(0, len(line), width)]


L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
for prefix in ("**Checkpoint cho lượt kế (ghi lúc", "| Hạng mục đang làm |", "| Lịch |", "| Lượt đã lấy khóa, tính dồn |", "| Trong đó có tiến triển |",
               "| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng |", "| Lượt BUSY hoặc BLOCKED: không có khóa |", "| Lượt có tiến triển từ review 8 gần nhất |",
               "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Chờ chủ dự án", "| Hạng mục của vòng tự động |", "| Việc kế |", "| Lượt trước |"):
    found = [line for line in L if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    out_lines += wrap(f"LEDGER | {prefix[:38]}", found[0])
h = next(n for n, line in enumerate(L) if line.startswith("### AD-19 · "))
e = next(n for n in range(h + 1, len(L)) if L[n].startswith("## "))
out_lines.append(f"##### SHEET AD-19: ledger lines {h + 1} to {e}")
for n in range(h, e):
    if re.match(r"^\| (1\. Task ID|6\. Scope|7\. Non-scope|8\. Functional requirements|9\. Technical constraints|10\. Acceptance criteria|11\. Test requirements|13\. Documentation requirements|14\. Required evidence|15\. Stop, rollback, handoff) \|", L[n]):
        out_lines += wrap(f"ledger line {n + 1}", L[n])
s9 = next(n for n, line in enumerate(L) if line.startswith("## 9."))
s10 = next(n for n, line in enumerate(L) if line.startswith("## 10."))
out_lines.append("##### SECTION 9 (every line)")
for n in range(s9, s10):
    if L[n].strip():
        out_lines += wrap(f"ledger line {n + 1}", L[n])
r8 = next(n for n, line in enumerate(A) if line.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 8)"))
r32 = next(n for n, line in enumerate(A) if line.startswith("**Review quản trị sau ba mươi hai lượt có tiến triển"))
out_lines.append(f"##### ARCHIVE review 8 block: lines {r8 + 1} to {r32}")
for n in range(r8, r32):
    if A[n].strip():
        out_lines += wrap(f"archive line {n + 1}", A[n])
out_lines.append("##### ARCHIVE journal rows of 2026-12-13 from 09:00: start, end, item, minutes held, first 260 chars of the result cell")
for n, line in enumerate(A):
    m = re.match(r"^\| 2026-12-13, (\d\d):(\d\d) đến (\d\d):(\d\d) \| (\S+) \| (.*) \|", line)
    if m:
        start = datetime(2026, 12, 13, int(m.group(1)), int(m.group(2)))
        end = datetime(2026, 12, 13, int(m.group(3)), int(m.group(4)))
        if int(m.group(1)) >= 9:
            out_lines.append(f"archive line {n + 1} | {m.group(1)}:{m.group(2)} to {m.group(3)}:{m.group(4)} | {m.group(5)} | {(end - start).total_seconds() / 60:.0f} min | {m.group(6)[:260]}")
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
