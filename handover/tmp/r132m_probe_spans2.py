"""Run 132 (main session): READ-ONLY — exact spans of the checkpoint, «Việc kế», «Hạng mục đang làm» at HEAD."""
import subprocess
from pathlib import Path
W = Path(__file__).resolve().parent.parent
rows = subprocess.run(["git", "-C", str(W / "main"), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
def row(p): return next(r for r in rows if r.startswith(p))
cp = row("**Checkpoint cho lượt kế")
i = cp.index("Lượt 131 viết review quản trị"); j = cp.index("Lịch: ứng dụng báo")
print("CP-NOTES131 [" + str(j - i) + "]: " + cp[i:j])
i = cp.index("Việc dang:"); print("CP after BEGINHEAD [" + str(cp.index("Bắt đầu bằng:") ) + "]: " + cp[i:i + 420])
vk = row("| Việc kế |")
i = vk.index("Review quản trị lần thứ 16 viết ở đầu lượt 131"); print("VK-REV [" + str(i) + "]: " + vk[i:i + 520])
hd = row("| Hạng mục đang làm |")
i = hd.index("Review quản trị lần thứ 16"); j = hd.index("theo phiếu.", i)
print("HD span: " + hd[i:j + len("theo phiếu.")])
ad = row("| AD-61 |"); print("AD-61 tail: " + ad[ad.index("; còn phần"):])
