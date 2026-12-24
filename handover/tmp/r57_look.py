"""Read-only: print the ledger anchors run 57 edits, verbatim (UTF-8 file, read with the Read tool).
Usage: r57_look.py <ledger> <out>"""
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out = []


def row(prefix):
    found = [line for line in rows if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def show(title, text):
    out.append(f"### {title} [{len(text)}]\n{text}\n")


plan = row("| Việc kế |")
START, END = "`AD-05`, từ lượt 57: ", "viết báo cáo đóng milestone ở lưu trữ phần A theo 8 câu."
head = plan[plan.index(START):plan.index(END) + len(END)]
show("Việc kế head", head)
after = plan.index(END) + len(END)
show("Việc kế after head (500)", plan[after:after + 500])
for name in ("r56", "r55"):
    at = plan.find(f"`$W/tmp/{name}.py`")
    show(f"Việc kế mention {name}.py", plan[max(0, at - 60):at + 120] if at >= 0 else "NOT FOUND")
    at = plan.find(f"{name}_matrix.py`")
    show(f"Việc kế mention {name}_matrix.py", plan[max(0, at - 60):at + 80] if at >= 0 else "NOT FOUND")

blocker = row("| Chín dòng thiếu của ma trận")
at = blocker.index("dòng 1 và dòng 2 có phép thử")
show("Blocker row-2 sentence (900)", blocker[at:at + 900])
show("Blocker tail (700)", blocker[-700:])

nxt = row("| Kế tiếp |")
show("Kế tiếp (1300)", nxt[:1300])
show("Kế tiếp tail (400)", nxt[-400:])

sheet = row("| AD-05 |")
show("AD-05 sheet tail (600)", sheet[-600:])
show("Hạng mục đang làm", row("| Hạng mục đang làm |"))
show("Lịch", row("| Lịch |"))
show("Lượt trước (300)", row("| Lượt trước |")[:300])
show("Kiểm thử (260)", row("| Kiểm thử |")[:260])
for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
              "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
    show("counter " + label, row(f"| {label} |"))
brief = [k for k, line in enumerate(rows) if line.startswith("### AD-05 · Viết phép thử âm còn thiếu")][0]
for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):
    line = next(rows[k] for k in range(brief, len(rows)) if rows[k].startswith(f"| {field} |"))
    show("brief " + field + f" [{len(line)}] tail (420)", line[-420:])
check = [k for k, line in enumerate(rows) if line.startswith("**Checkpoint cho lượt kế (ghi lúc")]
out.append(f"### checkpoint rows: {check}\n")
show("Checkpoint head (260)", rows[check[0]][:260])
for k, line in enumerate(rows):
    if line.startswith("| 2026-12-12, 22:00") or line.startswith("| Bộ mặc định, cây `b41a1d6`"):
        show(f"archive line {k} (330)", line[:330])
Path(sys.argv[2]).write_text("\n".join(out), encoding="utf-8")
print("rows", len(rows), "| written", sys.argv[2])
