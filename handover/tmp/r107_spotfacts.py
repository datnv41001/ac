"""Run 107, read-only: print the committed text behind the failed checks of the spot check (facts before blame).
Usage: r107_spotfacts.py <repo> <out>"""
import re
import subprocess
import sys
from pathlib import Path


def show(name):
    return subprocess.run(["git", "-C", sys.argv[1], "show", f"HEAD:{name}"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


R = show("docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
A = show("docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
out = []
ms = next(r for r in R if r.startswith("| Milestone |"))
for m in re.finditer(r"Review quản trị sau tám lượt có tiến triển:.*?\(lưu trữ phần A\)\.", ms):
    out.append("MILESTONE: " + m.group(0))
i = ms.find("lần thứ 9 ở lượt 21:42")
out.append(f"count of «lần thứ 9 ở lượt 21:42 ngày 13/12/2026» in the row: {ms.count('lần thứ 9 ở lượt 21:42 ngày 13/12/2026')}")
if i >= 0:
    out.append("CTX9: …" + ms[max(0, i - 200):i + 90])
lich = next(r for r in R if r.startswith("| Lịch |"))
i = lich.find("`active`")
out.append("LICH: …" + lich[i:i + 210])
table = [n for n, line in enumerate(A) if re.match(r"^\| 2026-12-1[45], \d\d:\d\d đến \d\d:\d\d \| ", line)][:10]
out.append("TABLE: " + str([A[n][:34] for n in table]))
cp = next(r for r in R if r.startswith("**Checkpoint cho lượt kế"))
i = cp.find("`active`")
out.append("CP: …" + cp[i - 30:i + 90])
Path(sys.argv[2]).write_text("\n".join(out), encoding="utf-8")
print("written", len(out))
