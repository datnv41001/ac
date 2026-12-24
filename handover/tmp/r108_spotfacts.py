"""Run 108, read-only: print the facts behind the failed checks of the spot check (facts before blame).
Usage: r108_spotfacts.py <repo> <W> <out>"""
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"


def show(commit, name):
    return subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{name}"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


F = json.loads((E / "closing-facts-108.json").read_text(encoding="utf-8"))
R, RO = show("HEAD", "docs/AMC-AUTO-DEV-LEDGER.md").split("\n"), show("HEAD~2", "docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
L = []
cp = next(r for r in R if r.startswith("**Checkpoint cho lượt kế"))
AT, DAY, D = F["at"], F["day"], F["doc"]
for name, needle in (
        ("head", f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** Việc ưu tiên: lượt {F['next_run']} lấy khóa bằng mã `AD-60` (đang IN_PROGRESS; tài liệu module `docs/INFLUENCE-OPERATIONS.md` ở `{D['code']}`;"),
        ("review sentence", "Lần review 8 kế (lần thứ 14) ở đầu lượt 115, lần rà 32 kế (lần thứ tư) ở đầu lượt 131"),
        ("schedule clause", f"`active` ở đầu lượt {F['facts']['prev']} và lượt {F['run']} (sau chuỗi"),
        ("check at 109", "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 109, không tự tạo lịch mới."),
        ("(3)", "(3) sau mã của lối rút lại (chi tiết ở trường 8 của phiếu:")):
    L.append(f"CP {name}: count {cp.count(needle)}")
L.append("CP head: " + cp[:430])
vk, vk_old = next(r for r in R if r.startswith("| Việc kế |")), next(r for r in RO if r.startswith("| Việc kế |"))
m = re.search(r"Review quản trị lần thứ 13 viết ở đầu lượt 107 .*?dời thêm một lượt\);", vk_old)
L.append("VK review sentence (old row): " + (m.group(0)[:520] if m else "NOT FOUND"))
L.append("VK review sentence in the new row: " + str(bool(m and m.group(0) in vk)) + " | model list: " + str("`$W/tmp/r108.py` cho lượt viết tài liệu module của một hạng mục đã mở kèm sửa một dòng sổ, " in vk))
w = (W / "tmp" / "r108-ledger-w.txt").read_text(encoding="utf-8").split("\n")
while w and w[-1] == "":
    w.pop()
L.append(f"wrapped lines: trailing-empty-popped {len(w)} | non-empty {[len([x for x in w if x != ''])]} | fact file {F['lines']} | interior empty lines {w.count('')}")
report = (E / "agent-108-read.txt").read_text(encoding="utf-8")
meta = json.loads((E / "agent-108-metadata.json").read_text(encoding="utf-8"))
L.append("reader report head: " + report[:60] + " | meta keys: " + str(sorted(meta)))
L.append(f"agent age {F['agent_age']} | duration ms {meta['totalDurationMs']}")
start = R.index(next(r for r in R if r.startswith("### AD-60 · ")))  # field labels repeat across sheets: scope to the sheet of AD-60
end = next(i for i in range(start + 1, len(R)) if R[i].startswith(("### ", "## ")))
f14 = next(R[i] for i in range(start, end) if R[i].startswith("| 14. Required evidence |"))
seg = f14[f14.index(f"Thêm lượt {F['run']}:"):]
L.append("field 14 segment: " + seg)
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("written", len(L))
