"""Run 109, read-only: the exact text of every anchor the closing script will use, printed from the committed files.
Usage: r109_anchors.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
led = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
arc = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
L = []


def row(prefix):
    hits = [r for r in led if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


def span(name, text, start, size):
    at = text.index(start)
    L.append(f"== {name} | at {at} | count {text.count(start)}\n{text[at:at + size]}")


hd = row("| Hạng mục đang làm |")
span("HD remaining", hd, "tài liệu module `docs/INFLUENCE-OPERATIONS.md`", 520)
vk = row("| Việc kế |")
span("VK next", vk, "Việc kế: lượt 109", 900)
L.append("== VK model anchor count: " + str(vk.count("`$W/tmp/r99.py` cho lượt có đồng thời review 8 và lần rà 32 (")))
ke = row("| Kế tiếp |")
L.append("== KE tail\n" + ke[-460:])
cp = row("**Checkpoint cho lượt kế")
span("CP priority", cp, "**Checkpoint cho lượt kế", 1500)
span("CP step 3", cp, "(3) sau mã", 560)
span("CP step 4 start", cp, "(4) quy tắc giữ nguyên", 60)
span("CP carried", cp, "Còn ghi để chủ dự án", 520)
span("CP schedule", cp, "Lịch: ứng dụng báo", 240)
span("CP begin", cp, "Bắt đầu bằng:", 430)
span("CP dang", cp, "Việc dang:", 60)
L.append("== CP versions count: " + str(cp.count("`influence_versions=[1, 2, 3, 4, 5, 6]`")) + " | models count r108: " + str(cp.count("`$W/tmp/r108.py`")))
span("LICH", row("| Lịch |"), "| Lịch |", 900)
span("FLOOR", row("| Sàn test |"), "| Sàn test |", 1100)
L.append("== FLOOR Trước đó count: " + str(row("| Sàn test |").count("Trước đó, ")))
span("KIEMTHU", row("| Kiểm thử |"), "| Kiểm thử |", 520)
fp = row("| Fingerprint runtime |")
span("FP", fp, "| Fingerprint runtime |", 420)
L.append("== FP 214 count: " + str(fp.count("214 fingerprint trong tệp khóa;")) + " | 213 lúc đó count: " + str(fp.count("213 fingerprint trong tệp khóa lúc đó;")))
a60 = row("| AD-60 |")
L.append("== AD-60 tail\n" + a60[-420:])
L.append("== LUOC TRUOC head\n" + row("| Lượt trước |")[:140])
di = arc.index("| Lần | Commit | Interpreter | Fingerprint | Lý do |")
L.append("== ARCHIVE D table\n" + "\n".join(arc[di:di + 12]))
table = [i for i, line in enumerate(arc) if re.match(r"^\| 2026-12-1[45], \d\d:\d\d đến \d\d:\d\d \| ", line)]
L.append("== ARCHIVE first journal row\n" + arc[table[0]][:200])
L.append("== COUNTERS\n" + "\n".join(r for r in led if r.startswith(("| Lượt đã lấy khóa", "| Trong đó có tiến triển", "| Trong đó thất bại", "| Lượt BUSY", "| Lượt có tiến triển từ"))))
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("anchors written:", len(L))
