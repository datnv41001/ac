"""Run 73, read-only: the ledger rows, archive blocks and instruction passages this run works with, printed from the real files (one
row per line) and wrapped at 900 characters. The needles live in this file because they hold Vietnamese letters.
Usage: r73_rows.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out_lines = []


def wrap(line):
    return [line[k:k + 900] for k in range(0, len(line), 900)]


def dump(title, rows, prefixes, around=None):
    out_lines.extend([f"##### {title}"])
    for n, line in enumerate(rows, start=1):
        if line.startswith(prefixes):
            out_lines.extend([f"----- line {n} | {len(line)} chars"] + wrap(line))
        elif around and any(word in line for word in around):
            for word in around:
                for m in re.finditer(re.escape(word), line):
                    out_lines.extend([f"----- line {n} around «{word}» [{m.start()}]:" + line[max(0, m.start() - 220):m.start() + 420]])
    out_lines.extend([""])


ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
dump("LEDGER section 0 rows of this run", ledger, ("| Hạng mục đang làm |", "| Việc kế |", "| Lịch |", "| Lượt trước |", "| Sàn test |", "| Bộ đầy đủ có PostgreSQL |",
                                                    "| Kiểm thử |", "| Fingerprint runtime |", "| Giai đoạn |", "| Blocker |", "| Chờ chủ dự án |"))
dump("LEDGER checkpoint and milestone lines", ledger, ("**Checkpoint cho lượt kế", "**M3 chốt lúc 01:00 ngày"))
dump("LEDGER mentions of AD-19 and of the stage", ledger, ("| AD-19 |",), around=("AD-19", "kết thúc giai đoạn", "bộ đầy đủ"))
dump("LEDGER the Kế tiếp row head", [next(l for l in ledger if l.startswith("| Kế tiếp |"))[:1500]], ("| Kế tiếp |",))
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
heads = [(n + 1, line[:70]) for n, line in enumerate(archive) if line.startswith(("## ", "**Báo cáo", "**Review quản trị"))]
out_lines += ["##### ARCHIVE headings and report blocks (line, first 70 chars)"] + [f"{n}: {h}" for n, h in heads[:40]] + [""]
# The report block of the M3 closing in part A: from its heading to the next block heading.
report = [n for n, line in enumerate(archive) if line.startswith("**Báo cáo")]
if report:
    a = report[0]
    b = next((n for n in range(a + 1, len(archive)) if archive[n].startswith(("**Báo cáo", "**Review quản trị", "## B."))), min(a + 30, len(archive)))
    out_lines.append(f"##### ARCHIVE first report block: lines {a + 1} to {b} ({b - a} lines)")
    for n in range(max(a - 3, 0), min(b, a + 40)):
        out_lines.append(f"----- line {n + 1} | {len(archive[n])} chars")
        out_lines += wrap(archive[n])
    out_lines.append("")
mi = (repo / "docs" / "AMC-MASTER-INSTRUCTIONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out_lines.append("##### MASTER INSTRUCTIONS headings and lines on threat model / trust boundary / isolation")
for n, line in enumerate(mi, start=1):
    if line.startswith("## ") or re.search(r"threat|trust boundary|Trust boundary|đe dọa|ranh giới tin cậy|AD-19", line):
        out_lines.append(f"----- line {n} | {len(line)} chars")
        out_lines += wrap(line[:1200])
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
