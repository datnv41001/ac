"""Print only the joins to check in a closing preview of run 58 (the review run): the whole review block, and the head and tail of each
changed row. Read only.
Usage: r58_spots.py <preview> <out>"""
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
out = []


def both(prefix, head, tail):
    found = [r for r in rows if r.startswith(prefix)]
    if not found:  # a row this run does not change is not in the preview
        out.append(f"### {prefix} | not in the preview (unchanged)")
        return
    line = found[0]
    out.append(f"### {prefix} | chars {len(line)}")
    if len(line) <= head + tail + 40:
        out.append(line)
    else:
        out.append("HEAD| " + line[:head])
        out.append("TAIL| " + line[-tail:])


out.append("### REVIEW BLOCK")
start = next(k for k, r in enumerate(rows) if r.startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 7)"))
k = start
while k < len(rows) and not rows[k].startswith("**Review quản trị sau tám lượt có tiến triển (lần thứ 6)"):
    out.append(rows[k])
    k += 1
out.append(f"### review block lines: {k - start}")
both("| Hạng mục đang làm |", 9999, 0)
both("| Việc kế |", 1900, 60)
both("| Lượt trước |", 9999, 0)
both("| Lịch |", 9999, 0)
for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
              "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
    both(f"| {label} |", 9999, 0)
both("| Milestone |", 0, 420)
both("| AD-05 |", 60, 330)
line = next(r for r in rows if r.startswith("| Kế tiếp |"))
a = line.index("Review 8 lần thứ 7")
out += ["### Kế tiếp", "HEAD| " + line[:640], "SENTENCE| " + line[a - 10:a + 210]]
for field in ("6. Scope", "10. Acceptance criteria", "14. Required evidence", "15. Stop, rollback, handoff"):
    both(f"| {field} |", 40, 330)
both("**Checkpoint", 9999, 0)
both("| 2026-12-12, 22:58", 9999, 0)
out.append("### DECISION")
out.append(next(r for r in rows if r.startswith("| 12/12/2026 | AD-05 chấm dứt")))
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("spots", len(out), "lines |", sum(len(x) for x in out), "chars")
