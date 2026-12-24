"""Run 129 records agent: print every anchor from the real ledger at HEAD (must be 253e07b) before the tools are written.
Read-only. Usage: r129-rec-anchors.py <repo> <out file>"""
import io
import re
import subprocess
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
head = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
assert head == "253e07b", head
led = io.open(repo / "docs/AMC-AUTO-DEV-LEDGER.md", encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
arc = io.open(repo / "docs/AMC-AUTO-DEV-ARCHIVE.md", encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
lines = []


def p(label, text):
    lines.append(f"=== {label} ===")
    lines.append(repr(text))


cp = led[38]
PRIO_END = "(các câu hỏi giữ nguyên ở dòng «Chờ chủ dự án»)."
p("CP prio full span", cp[cp.index("Việc ưu tiên:"):cp.index(PRIO_END) + len(PRIO_END)])
p("CP prio end tail", cp[cp.index(PRIO_END):cp.index(PRIO_END) + 640])
i0 = cp.index("với các mẫu ")
i1 = cp.index(". Việc dang:", i0)
p("CP models span", cp[i0:i1 + 2])
p("CP batdau full span", cp[cp.index("Bắt đầu bằng:"):i1 + 2])
p("CP lich", re.search(r"Lịch: .*?;", cp).group(0))
p("CP automation", re.search(r"tiếp tục kiểm bằng `automation_check\.py`[^,]*,", cp).group(0))
p("CP review/ra32", "; ".join(re.findall(r"Lần review 8 kế \(lần thứ \d+\) ở đầu lượt \d+|lần rà 32 kế \(lần thứ \w+\) ở đầu lượt \d+", cp)))
p("CP run128 sentence", re.search(r"Lượt 128 đo hai nhánh của lần đóng `AD-59`[^.]*\.", cp).group(0))
p("CP end of run128 sentence tail", cp[cp.index("Lượt 128 đo hai nhánh của lần đóng"):cp.index("Lượt 128 đo hai nhánh của lần đóng") + 800])
for i in range(29, 35):
    p(f"counter line {i + 1}", led[i])
f6 = led[244]
p("f6 every-phần anchor", f6[f6.index("Mỗi phần: phép thử SQLite") - 240:f6.index("Mỗi phần: phép thử SQLite") + 40])
p("f6 trang count", f6.count("Trang `#/billing`"))
f10 = led[248]
p("f10 boundary", f10[f10.index("Tiến độ lượt 116") - 120:f10.index("Tiến độ lượt 116") + 60])
p("f10 tail", f10[-130:])
p("L21 san PG clause", re.search(r"Bộ PostgreSQL đầy đủ chạy lần gần nhất[^;]*;", led[20]).group(0))
p("L22 pg row head", re.search(r"Mặc định có nhánh PostgreSQL đầy đủ \(`AMC_TEST_PG=1`\)[^;]*;", led[21]).group(0)[:600])
p("L369 duration row head", led[368][:340])
r350 = led[349]
p("L350 billing row tail", r350[-260:])
p("L375 MKT-14 row", led[374][:200])
p("L376 two-hour row", led[375][:260])
# archive anchors
f_idx = next(i for i, l in enumerate(arc) if l.startswith("## F. Kiểm chứng lịch tự động"))
p("archive F idx (1-based)", f_idx + 1)
p("archive line before F", arc[f_idx - 1][:80])
p("archive line before-before F", arc[f_idx - 2][:120])
p("archive AD-60 heading idx", next(i for i, l in enumerate(arc) if l.startswith("### AD-60 · ")) + 1)
jh = next(i for i, l in enumerate(arc) if l.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
jr128 = arc[436]
p("archive 437 (journal 128) cells", jr128.count(" | "))
p("archive 437 head", jr128[:160])
p("archive 437 tail", jr128[-160:])
DIH = next(i for i, l in enumerate(arc) if l.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
n = 0
for r in arc[DIH + 2:]:
    if not r.startswith("|"):
        break
    if r.startswith("|---") or r.startswith("| Ngày |"):
        continue
    if "AD-59" in r.split("|")[2]:
        n += 1
p("archive part B rows naming AD-59 (before this run)", n)
p("archive newest part E heading idx", next(i for i, l in enumerate(arc) if l.startswith("### AD-60 · ")) + 1)
out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(f"{len(lines)} anchor lines -> {out.name}")
