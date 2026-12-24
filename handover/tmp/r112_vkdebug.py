"""Run 112: debug helper of the spot check: why a needle of the «Việc kế» row does not match (no shell involved: backticks stay)."""
import json
import subprocess
import sys
from pathlib import Path

repo, W = sys.argv[1], Path(sys.argv[2])
F = json.loads((W / "evidence" / "AD-60" / "closing-facts-112.json").read_text(encoding="utf-8"))
CODE = F["code"]
L = subprocess.run(["git", "-C", repo, "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
vk = [line for line in L.split("\n") if line.startswith("| Việc kế |")]
print("rows:", len(vk), "| code in facts:", CODE)
IMPL, PR9 = "docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"
needle = ("Việc kế: lượt 113 lấy khóa bằng mã `AD-60` và đóng `AD-60` ở mức L3 trong lab (chạy lại toàn bộ hành trình và bộ PostgreSQL đầy đủ; tài liệu module ở `2932153`, đã nói lối rút lại; dòng MKT-14 ở hai tệp trạng thái ở `" + CODE + ";")
print("needle in row:", needle in vk[0])
i = vk[0].index("Việc kế: lượt 113")
seg = vk[0][i:i + len(needle) + 5]
for k in range(min(len(needle), len(seg))):
    if needle[k] != seg[k]:
        print("first difference at", k, "| needle:", ascii(needle[max(0, k - 20):k + 30]), "| row:", ascii(seg[max(0, k - 20):k + 30]))
        break
