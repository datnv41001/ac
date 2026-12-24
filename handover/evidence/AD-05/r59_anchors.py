"""Read-only: print the ledger anchors run 59 edits (UTF-8 file for the Read tool).
Usage: r59_anchors.py <ledger> <out>"""
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out = []


def row(prefix):
    found = [r for r in rows if r.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


plan = row("| Việc kế |")
START, END = "`AD-05`, từ lượt 59: ", "viết báo cáo đóng milestone ở lưu trữ phần A theo 8 câu, nêu lý do cho phần không có phép thử."
head = plan[plan.index(START):plan.index(END) + len(END)]
out.append(f"### PLAN head [{len(head)}] starts ok {head.startswith(START)} ends ok {head.endswith(END)}\n{head}")
after = plan.index(END) + len(END)
out.append("### PLAN after head (520)\n" + plan[after:after + 520])
at = plan.find("`$W/tmp/r58.py`")
out.append("### PLAN models mention\n" + plan[max(0, at - 80):at + 160])
k = row("| Kế tiếp |")
out.append("### KEP head (420)\n" + k[:420])
a = k.index("Review 8 lần thứ 7")
out.append("### KEP sentence\n" + k[a - 30:a + 230])
for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng", "Lượt BUSY hoặc BLOCKED: không có khóa",
              "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
    out.append("### counter " + row(f"| {label} |"))
out.append("### SHEET tail\n" + row("| AD-05 |")[-300:])
for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):
    line = next(r for r in rows if r.startswith(f"| {field} |"))
    out.append(f"### {field} [{len(line)}] tail\n" + line[-170:])
m = row("| Milestone |")
i = m.find("dòng 4 có phép thử từ lượt 08:38")
out.append("### MILESTONE row 4\n" + m[i:i + 260])
b = row("| Chín dòng thiếu của ma trận")
i = b.find("dòng 4 và 7 mỗi dòng một phép thử cho đường chính")
out.append("### BLOCKER rows 4/7\n" + b[i:i + 200])
out.append("### BLOCKER tail\n" + b[-330:])
f = row("| Sàn test |")
out.append("### FLOOR head\n" + f[:520])
Path(sys.argv[2]).write_text("\n".join(out), encoding="utf-8")
print("anchors written", len(out))
