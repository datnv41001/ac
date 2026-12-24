"""Run 114: print the ledger text around each reader remark that may need an edit in this run (counters rows, the two risk rows
of section 11, the «Việc kế» row, the label rows of section 12).
usage: r114_ctx.py <repo> <out>"""
import subprocess
import sys

repo = sys.argv[1]
led = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
L = []


def ctx(n, needle, before, after):
    line = led[n - 1]
    assert line.count(needle) == 1, (n, needle, line.count(needle))
    i = line.find(needle)
    L.append(f"##### ledger line {n} (len {len(line)}) around {needle!r}\n…{line[max(0, i - before):i + len(needle) + after]}…")


for n in range(28, 37):
    L.append(f"##### ledger line {n} (len {len(led[n - 1])})\n{led[n - 1]}")
ctx(369, "mất khoảng 51 phút theo đồng hồ (3042 s ở lần gần nhất)", 700, 500)
ctx(376, "lúc chờ tác tử chỉ đọc đọc sổ ở nền", 400, 400)
ctx(16, "sau tám lượt có khóa kể từ review lần thứ 12", 300, 300)
ctx(420, "Lượt 102 (02:43)", 60, 200)
ctx(420, "Lượt 110 (10:31)", 60, 200)
ctx(420, "Lượt 109 (09:16)", 60, 200)
ctx(403, "lượt 00:10 ngày 15/12/2026 trên cây `68762f4`", 250, 250)
ctx(403, "lượt 09:14 ngày 15/12/2026, cây `aa8953a`", 250, 250)
ctx(21, "lượt 10:22 ngày 15/12/2026 trên cây sạch `4161326`", 250, 250)
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print(len(L), "blocks written")
