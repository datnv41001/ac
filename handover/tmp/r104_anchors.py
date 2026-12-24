"""Run 104: print the committed ledger fragments the closing script of AD-54 must anchor on (read before the first dry run).
Usage: r104_anchors.py <ledger> <out>"""
import re
import sys
from pathlib import Path

rows = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out = []


def row(prefix):
    hits = [r for r in rows if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def around(text, key, before=0, after=400):
    i = text.find(key)
    assert i >= 0, key
    return text[max(0, i - before):i + after]


hd = row("| Hạng mục đang làm |")
i = hd.find("`AD-54` (thứ tự lịch sử duyệt khi đồng hồ thô) cũng đang làm")
assert i >= 0
out.append("HD-TAIL: " + hd[i:])
out.append("HD-HEAD: " + hd[:i])
vk = row("| Việc kế |")
out.append("VK: " + around(vk, "Việc kế: lượt 104 lấy khóa bằng mã `AD-54`", 200, 700))
cp = row("**Checkpoint cho lượt kế")
out.append("CP-HEAD: " + cp[:420])
out.append("CP-R105: " + around(cp, "ghi rõ điều đó. Rồi lượt 105 lấy khóa bằng mã `AD-60`", 60, 520))
out.append("CP-START: " + around(cp, "Bắt đầu bằng:", 0, 330))
out.append("CP-AUTO: " + around(cp, "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt", 120, 120))
out.append("CP-MODELS: " + around(cp, "mẫu: `$W/tmp/r102.py` cho lượt thêm", 40, 330))
out.append("CP-MODELS2: " + around(cp, "`r103.py` (root fix of a recorded risk", 10, 10) if "`r103.py` (root fix" in cp else "CP-MODELS2: (no such text)")
out.append("CP-MODELS3: " + around(cp, "`$W/tmp/r80.py` cho lượt mở một hạng mục bằng phiếu ngay sau khi hạng mục trước đóng", 10, 200))
out.append("CP-DANG: " + around(cp, "Việc dang:", 0, 120))
out.append("RISK: " + row("| Trên máy có đồng hồ thô (15,6 ms một bước"))
d58 = row("| AD-58 |")
out.append("AD58-HEAD: " + d58[:160])
out.append("AD58-TAIL: " + d58[-260:])
kt = row("| Kế tiếp |")
out.append("KE-TIEP-TAIL: " + kt[-460:])
out.append("KT-POINTER: " + around(row("| Kiểm thử |"), "trường 11 của phiếu AD-54", 60, 260))
out.append("FLOOR-POINTER: " + around(row("| Sàn test |"), "Lý do ghi ở trường 11 của phiếu AD-54", 20, 80))
out.append("PREV-ROW-HEAD: " + row("| Lượt trước |")[:150])
for r in rows:
    if r.startswith("| ") and "AD-54" in r and not r.startswith(("| AD-54 |", "| Trên máy có đồng hồ", "| Hạng mục đang làm", "| Việc kế", "| Kế tiếp |", "| Kiểm thử |", "| Sàn test |", "| Lượt trước |", "| 10. ", "| 11. ", "| 14. ", "| 15. ")):
        out.append("OTHER-ROW-WITH-AD-54: " + r[:300])
cp = row("**Checkpoint cho lượt kế")
for m in re.finditer("AD-54", cp):
    out.append("CP-AD54: …" + cp[max(0, m.start() - 80):m.start() + 120] + "…")
for r in rows:
    if r.startswith("| Milestone |") or r.startswith("| Chờ chủ dự án |") or r.startswith("| Giai đoạn |") or r.startswith("| Blocker |"):
        out.append("ROW " + r[:22] + "…: " + r[:700])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "fragments")
