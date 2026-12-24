"""Print only the joins to check in a closing preview of run 59. Read only.
Usage: r59_spots.py <preview> <out>"""
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
out = []


def both(prefix, head, tail):
    found = [r for r in rows if r.startswith(prefix)]
    if not found:
        out.append(f"### {prefix} | not in the preview (unchanged)")
        return
    line = found[0]
    out.append(f"### {prefix} | chars {len(line)}")
    if len(line) <= head + tail + 40:
        out.append(line)
    else:
        out.append("HEAD| " + line[:head])
        out.append("TAIL| " + line[-tail:])


def part(prefix, start, size, label):
    found = [r for r in rows if r.startswith(prefix)]
    if not found:
        out.append(f"### {label} | row not in the preview")
        return
    line = found[0]
    at = line.find(start)
    out.append(f"### {label}\n" + (line[at:at + size] if at >= 0 else "START NOT FOUND: " + start))


both("| Hạng mục đang làm |", 9999, 0)
both("| Việc kế |", 1500, 40)
both("| Lượt trước |", 9999, 0)
both("| Lịch |", 9999, 0)
for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
    both(f"| {label} |", 9999, 0)
both("| Sàn test |", 620, 40)
both("| Kiểm thử |", 150, 40)
part("| Milestone |", "dòng 4 có phép thử từ lượt 08:38", 560, "MILESTONE row 4")
both("| AD-05 |", 40, 260)
part("| Chín dòng thiếu của ma trận", "dòng 4 có phép thử cho đường chính", 170, "BLOCKER rows 4/7")
part("| Chín dòng thiếu của ma trận", "bốn đường duyệt còn lại của dòng 2 có phép thử với người duyệt của khách ở lượt 57", 190, "BLOCKER tail")
both("| Kế tiếp |", 470, 40)
for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):
    both(f"| {field} |", 30, 300)
both("**Checkpoint", 9999, 0)
both("| 2026-12-12, 23:11", 9999, 0)
both("| Bộ mặc định, cây `7b1010d`", 9999, 0)
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("spots", len(out), "lines |", sum(len(x) for x in out), "chars")
