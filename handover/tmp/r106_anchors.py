"""Run 106: print the committed ledger fragments the closing script must anchor on (read before the first dry run).
Usage: r106_anchors.py <ledger> <out>"""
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
out.append("HD-TAIL: " + hd[hd.find("giao diện phần một (ứng viên)"):])
vk = row("| Việc kế |")
out.append("VK-TAIL: " + vk[vk.find("Việc kế: lượt 106"):])
cp = row("**Checkpoint cho lượt kế")
out.append("CP-PRIO: " + around(cp, "Việc ưu tiên:", 0, 900))
out.append("CP-PART3: " + around(cp, "(3) tài liệu `docs/INFLUENCE-OPERATIONS.md`", 0, 520))
out.append("CP-AUTO: " + around(cp, "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt", 150, 60))
out.append("CP-ACTIVE: " + around(cp, "`active` ở đầu lượt", 12, 90))
out.append("CP-REVIEW: " + around(cp, "Lần review 8 kế", 0, 190))
d60 = row("| AD-60 |")
out.append("AD60-TAIL: " + d60[-230:])
risk = [r for r in rows if r.startswith("| MKT-14 ở sandbox (AD-09")]
out.append("RISK-MKT14 count: " + str(len(risk)) + " | TAIL: " + risk[0][-420:])
out.append("KE-TIEP-TAIL: " + row("| Kế tiếp |")[-330:])
out.append("KT-HEAD: " + row("| Kiểm thử |")[:430])
out.append("FLOOR-HEAD: " + row("| Sàn test |")[:640])
out.append("LICH-TAIL: " + row("| Lịch |")[-520:])
out.append("PREV-ROW-HEAD: " + row("| Lượt trước |")[:150])
h = rows.index(row("### AD-60 · "))
for n in (6, 8, 10, 11, 14, 15):
    i, r = [(i, r) for i, r in enumerate(rows) if r.startswith(f"| {n}. ") and i > h][-1]
    out.append(f"SHEET-F{n} (line {i + 1}, {len(r)} chars) HEAD: " + r[:40] + " … TAIL: " + r[-150:])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "fragments")
