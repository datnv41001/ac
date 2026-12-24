"""Run 105: print the committed ledger fragments the closing script of page part four must anchor on (read before the first dry run).
Usage: r105_anchors.py <ledger> <out>"""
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
i = hd.find("giao diện phần một (ứng viên)")
out.append("HD-TAIL: " + hd[i:])
vk = row("| Việc kế |")
out.append("VK-TAIL: " + vk[vk.find("Việc kế: lượt 105"):])
cp = row("**Checkpoint cho lượt kế")
out.append("CP-PRIO: " + around(cp, "Việc ưu tiên:", 0, 1500))
out.append("CP-PART3: " + around(cp, "(3) tài liệu `docs/INFLUENCE-OPERATIONS.md`", 0, 520))
out.append("CP-MODELS: " + around(cp, "`$W/tmp/r79.py` cho lượt đóng một hạng mục đã có mã và giao diện", 0, 120))
out.append("CP-START: " + around(cp, "Bắt đầu bằng:", 0, 200))
out.append("CP-AUTO: " + around(cp, "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt", 140, 100))
out.append("CP-ACTIVE: " + around(cp, "`active` ở đầu lượt", 20, 110))
d60 = row("| AD-60 |")
out.append("AD60-TAIL: " + d60[-620:])
risk = [r for r in rows if r.startswith("| ") and "MKT-14 ở sandbox (AD-09" in r]
out.append("RISK-MKT14 count: " + str(len(risk)) + " | TAIL: " + (risk[0][-700:] if risk else "MISSING"))
kt = row("| Kế tiếp |")
out.append("KE-TIEP-TAIL: " + kt[-360:])
out.append("KT-HEAD: " + row("| Kiểm thử |")[:420])
out.append("FLOOR-HEAD: " + row("| Sàn test |")[:1300])
out.append("PREV-ROW-HEAD: " + row("| Lượt trước |")[:120])
lich = row("| Lịch |")
out.append("LICH-TAIL: " + lich[-640:])
# the sheet of AD-60: heading, and the tails of the fields that grow
h = rows.index(row("### AD-60 · "))
for n in (6, 10, 11, 14, 15):
    hits = [(i, r) for i, r in enumerate(rows) if r.startswith(f"| {n}. ") and i > h]
    assert hits, n
    i, r = hits[-1]
    out.append(f"SHEET-F{n} (line {i + 1}, {len(r)} chars) TAIL: " + r[-260:])
out.append("SHEET-NEXT-AFTER-15: " + next(r[:60] for r in rows[rows.index(next(r for r in rows if r.startswith("| 15. ") and rows.index(r) > h)) + 1:] if r.strip()))
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "fragments")
