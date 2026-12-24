"""Run 112: print the ledger rows the closing script of run 112 will edit, whole, from the real file at HEAD (anchors are copied from
this output, never typed from memory). Read-only. Usage: r112_anchors.py <repo> <out>"""
import re
import subprocess
import sys
from pathlib import Path

repo, OUT = Path(sys.argv[1]), Path(sys.argv[2])
text = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
rows = text.split("\n")
out = [f"HEAD ledger: {len(rows)} lines, {len(text)} chars"]
for prefix in ("| Hạng mục đang làm |", "| Việc kế |", "| Lượt trước |", "| Lịch |", "| Sàn test |", "| Kiểm thử |", "| Lab |", "| AD-60 |", "**Checkpoint cho lượt kế", "| Kế tiếp |", "| MKT-14 ở sandbox (AD-09, lượt 12:04): "):
    hits = [i for i, r in enumerate(rows) if r.startswith(prefix)]
    out.append(f"##### {prefix!r}: rows {hits} | lengths {[len(rows[i]) for i in hits]}")
    for i in hits:
        if prefix in ("| Kế tiếp |",):
            out.append("TAIL 900: " + rows[i][-900:])
        elif prefix == "| MKT-14 ở sandbox (AD-09, lượt 12:04): ":
            out.append(rows[i][:1700])
        else:
            out.append(rows[i])
out.append("##### counters")
for r in rows:
    if re.match(r"\| (Lượt đã lấy khóa, tính dồn|Trong đó có tiến triển|Trong đó thất bại[^|]*|Lượt BUSY hoặc BLOCKED[^|]*|Lượt có tiến triển từ review 8 gần nhất|Lượt có tiến triển từ lần rà 32 gần nhất) \|", r):
        out.append(r)
OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"written {OUT.name}: {len(out)} lines")
