"""Run 132 (main session): READ-ONLY — prints exact spans of the ledger at HEAD that the closing of run 132 anchors on."""
import re, subprocess, sys
from pathlib import Path
W = Path(__file__).resolve().parent.parent
rows = subprocess.run(["git", "-C", str(W / "main"), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
def row(p): return next(r for r in rows if r.startswith(p))
def around(r, key, before=120, after=260, every=False):
    starts = [m.start() for m in re.finditer(re.escape(key), r)]
    print(f"  [{key}] x{len(starts)}")
    for s in (starts if every else starts[-1:]):
        print("     …" + r[max(0, s - before):s + after] + "…")
cp = row("**Checkpoint cho lượt kế")
around(cp, "139", 260, 200)
around(cp, "trước khi viết mã; chưa có mã", 60, 260)
around(cp, "Việc ưuu", 5, 5)
i = cp.index("Việc ưu tiên:"); j = cp.index("chờ chủ dự án;", i)
print("  PRIO: " + cp[i:j + len("chờ chủ dự án;")])
vk = row("| Việc kế |")
i = vk.index("Việc kế: lượt 132"); j = vk.index("không tự quyết;", i)
print("  VK_PLAN: " + vk[i:j + len("không tự quyết;")])
i = vk.index("`$W/tmp/r131.py`"); j = vk.index("`$W/tmp/r99.py`")
print("  VK MODEL r131 entry: " + vk[i:j])
print("  count r131 entry in Việc kế: " + str(vk.count(vk[i:j])) + " | in checkpoint: " + str(cp.count(vk[i:j])))
ke = row("| Kế tiếp |")
i = ke.rindex("; Lượt 131 (")
print("  KE tail: " + ke[i:])
print("  LICH full: " + row("| Lịch |"))
i = vk.index("Review quản trị lần thứ 16 viết ở đầu lượt 131"); j = vk.index("sửa ở lượt 115", i)
print("  VK REVOLD: " + vk[i:j + len("sửa ở lượt 115") + 2])
hd = row("| Hạng mục đang làm |")
i = hd.index("Review quản trị lần thứ 16"); j = hd.index("theo phiếu.", i)
print("  HD span: " + hd[i:j + len("theo phiếu.")])
