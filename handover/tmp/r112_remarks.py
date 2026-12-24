"""Run 112: print, from the real files, the passages the reader's report talks about (wrapped ledger r112-ledger-w.txt), so that every
remark is checked by command before it is used or repaired. Read-only. Usage: r112_remarks.py <wrapped ledger> <repo> <out>"""
import re
import subprocess
import sys
from pathlib import Path

W, REPO, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rows = W.read_text(encoding="utf-8").split("\n")
out = []


def show(number, needle, before=200, after=500):
    row = rows[number - 1]
    hits = [m.start() for m in re.finditer(re.escape(needle), row)]
    out.append(f"##### line {number} (len {len(row)}): needle {needle!r} hits {hits}")
    for h in hits[:3]:
        out.append("   …" + row[max(0, h - before):h + after] + "…")


show(14, "M2 · năng lực AI đang làm", 0, 400)
show(22, "Review quản trị lần thứ 13 viết ở đầu lượt 107", 0, 330)
show(66, "| Lượt có tiến triển từ lần rà 32 gần nhất |", 0, 600)
show(65, "| Lượt có tiến triển từ review 8 gần nhất |", 0, 600)
show(19, "6/6 đột biến", 260, 200)
show(246, "4/6 đột biến", 200, 120)
show(317, "4/6", 250, 250)
show(358, "31 lượt có tiến triển", 300, 400)
show(73, "AD-52 ghi `OPEN`", 300, 300)
for i, row in enumerate(rows, 1):
    for needle in ("Hành trình trình duyệt hỏng", "chỉ đọc đọc sổ"):
        for m in re.finditer(needle, row):
            out.append(f"##### line {i} doubled? {needle!r}: …{row[max(0, m.start() - 60):m.start() + 60]}…")
git = lambda *a: subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, encoding="utf-8", check=True).stdout
out.append("##### records commits of runs 94 to 100")
out.append(git("log", "--format=%h %ci %s", "--grep=^AD-60 run 9[4-9] records", "--grep=^AD-60 run 100 records").strip()[:1500])
OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"written {OUT.name}: {len(out)} lines")
