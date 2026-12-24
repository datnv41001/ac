"""Print only the joins to check in a closing preview of run 57: the head and tail of each changed row, short. Read only.
Usage: r57_spots.py <preview> <out>"""
import sys
from pathlib import Path

rows = [line for line in Path(sys.argv[1]).read_text(encoding="utf-8").split("\n") if line[:1] in "|*" and not line.startswith("|---")]
out = []


def both(prefix, head, tail):
    line = next(r for r in rows if r.startswith(prefix))
    out.append(f"### {prefix} | chars {len(line)}")
    if len(line) <= head + tail + 40:
        out.append(line)
    else:
        out.append("HEAD| " + line[:head])
        out.append("TAIL| " + line[-tail:])


both("| Hạng mục đang làm |", 80, 520)
both("| Việc kế |", 1250, 420)
both("| Lượt trước |", 1400, 520)
both("| Lịch |", 400, 60)
both("| Sàn test |", 1000, 120)
both("| Kiểm thử |", 230, 40)
both("| AD-05 |", 60, 560)
line = next(r for r in rows if r.startswith("| Chín dòng thiếu của ma trận"))
a = line.index("dòng 3 có phép thử cho ")
out += ["### blocker numbers", line[a:a + 560], "### blocker row-2 sentence", line[line.index("dòng 1 và dòng 2 có phép thử"):][:1500], "### blocker tail", "TAIL| " + line[-420:]]
both("| Kế tiếp |", 560, 330)
both("| 6. Scope |", 40, 520)
both("| 10. Acceptance criteria |", 40, 420)
both("| 11. Test requirements |", 40, 1300)
both("| 14. Required evidence |", 40, 480)
both("| 15. Stop, rollback, handoff |", 40, 380)
both("**Checkpoint", 1300, 700)
both("| 2026-12-12, 22:21", 200, 430)
both("| Bộ mặc định, cây `749295a`", 200, 300)
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("spots", len(out), "lines |", sum(len(x) for x in out), "chars")
