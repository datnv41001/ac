"""Print only the joins to check in a closing preview of run 60. Read only.
Usage: r60_spots.py <preview> <out>"""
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
both("| Việc kế |", 1900, 40)
both("| Lượt trước |", 9999, 0)
both("| Lịch |", 9999, 0)
for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
    both(f"| {label} |", 9999, 0)
both("| Sàn test |", 900, 40)
both("| Kiểm thử |", 190, 40)
part("| Milestone |", "dòng 7 có phép thử từ lượt 08:54", 900, "MILESTONE row 7")
both("| AD-05 |", 40, 330)
part("| Chín dòng thiếu của ma trận", "dòng 4 và dòng 7 mỗi dòng", 300, "BLOCKER rows 4/7")
part("| Chín dòng thiếu của ma trận", "bốn đường duyệt còn lại của dòng 2 có phép thử với người duyệt của khách ở lượt 57", 330, "BLOCKER tail")
both("| Kế tiếp |", 620, 40)
for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):
    both(f"| {field} |", 30, 420)
both("**Checkpoint", 9999, 0)
both("| 2026-12-12, 23:42", 9999, 0)
both("| Bộ mặc định, cây `10794b3`", 9999, 0)
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("spots", len(out), "lines |", sum(len(x) for x in out), "chars")
