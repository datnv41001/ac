"""Run 99, read-only: the exact passages the two reviews will change, printed verbatim for the closing script's anchors.
Usage: r99_snippets.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
res = []


def row(prefix):
    found = [r for r in rows if r.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


def around(text, needle, width=140, limit=6):
    shown = 0
    for hit in re.finditer(re.escape(needle), text):
        if shown >= limit:
            break
        res.append(f"   @{shown + 1} …{text[max(0, hit.start() - width):hit.end() + width]}…")
        shown += 1
    res.append(f"   (count of «{needle}»: {text.count(needle)})")


res.append("1 MILESTONE"); around(row("| Milestone |"), "00:11", 160)
res.append("2 AGY-03 row"); res.append(row("| AGY-03 ở sandbox"))
res.append("3 SAA-05 row"); res.append(row("| SAA-05 ở sandbox"))
res.append("4 SAN TEST references"); san = row("| Sàn test |"); around(san, "phiếu AD-57 ở mục 8", 70); around(san, "phiếu AD-58 ở mục 8", 70); around(san, "phiếu AD-60 ở mục 8", 70, 8)
m3 = next(r for r in rows if r.startswith("**M3 chốt lúc 01:00 ngày 13/12/2026"))
res.append("5 M3 block"); around(m3, "Việc còn lại: AD-55", 200)
res.append("6 VIEC KE tail"); vk = row("| Việc kế |"); res.append("   …" + vk[vk.index("rồi AD-59 theo"):])
res.append("7 AD-60 row part two"); around(row("| AD-60 |"), "4/6 đột biến", 220)
res.append("8 AD-52 row"); res.append(row("| AD-52 |"))
res.append("9 SECTION 12 items row"); res.append(row("| Hạng mục của vòng tự động |"))
res.append("10 RA 32 second block and the line after")
i = next(n for n, r in enumerate(rows) if r.startswith("**Rà 32 (lần thứ hai"))
res.append("   line " + str(i) + ": " + rows[i])
res.append("   next line " + str(i + 1) + ": " + rows[i + 1][:160])
res.append("   previous line " + str(i - 1) + ": " + rows[i - 1][-120:])
res.append("11 LICH"); res.append(row("| Lịch |"))
for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại", "Lượt BUSY hoặc BLOCKED", "Lượt có tiến triển từ review 8", "Lượt có tiến triển từ lần rà 32", "Blocker", "Giai đoạn", "Giá trị đang tạo"):
    res.append("12 " + next(r for r in rows if r.startswith(f"| {label}"))[:900])
res.append("13 SECTION 7 tally")
items = [r for r in rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = {}
for r in items:
    s = r.rstrip().split("|")[-2].strip()
    tally[s] = tally.get(s, 0) + 1
res.append("   " + str(len(items)) + " " + str(tally))
res.append("14 KETIEP tail"); kn = row("| Kế tiếp |"); res.append("   …" + kn[-520:])
res.append("15 CHECKPOINT head"); cp = row("**Checkpoint cho lượt kế"); res.append("   " + cp[:700])
res.append("16 DANGLAM viec ke"); d = row("| Hạng mục đang làm |"); res.append("   …" + d[d.index("Việc kế:"):])
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines")
