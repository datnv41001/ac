"""Run 111: print the start of the checkpoint row (the priority sentence) and its «Bắt đầu bằng» sentence in full.
Usage: r111_cpshow.py <repo> <out>"""
import subprocess
import sys
from pathlib import Path

repo, OUT = sys.argv[1], Path(sys.argv[2])
led = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
cp = [r for r in led.split("\n") if r.startswith("**Checkpoint cho lượt kế")][0]
a = cp.index("Bắt đầu bằng:")
b = cp.index("$W/tmp/r108_doccheck.py", a)
c = cp.index("mẫu:", b) if "mẫu:" in cp[b:b + 1500] else b + 900
vk = [r for r in led.split("\n") if r.startswith("| Việc kế |")][0]
d = vk.index("$W/tmp/r110.py` cho lượt thêm một nút")
out = [f"CP[{len(cp)}] HEAD: " + cp[:3300], "", "CP BẮT ĐẦU: " + cp[a:c + 60], "", "VK model note: " + vk[d - 260:d + 700]]
OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("written")
