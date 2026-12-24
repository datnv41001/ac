"""Run 73, read-only: every ledger line that states which run of the full PostgreSQL suite is the latest (by time, tree hash or
duration), plus the lines the closing script edits and that were not printed in this context yet. Wrapped at 900.
Usage: r73_peek2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out_lines = []


def wrap(prefix, line):
    return [f"{prefix} | {len(line)} chars"] + [line[k:k + 900] for k in range(0, len(line), 900)]


NEEDLES = ["01:08 ngày 13/12/2026", "d70af2d", "2830", "2817", "43 phút", "kết thúc giai đoạn", "01:08 đến 01:55"]
out_lines.append("##### every line with a needle: line number, prefix (40 chars), count per needle")
for n, line in enumerate(ledger, start=1):
    hits = {needle: line.count(needle) for needle in NEEDLES if needle in line}
    if hits:
        out_lines.append(f"{n} | {line[:40]!r} | {hits}")
out_lines.append("##### the same needles in the archive: line number, prefix, count per needle")
for n, line in enumerate(archive, start=1):
    hits = {needle: line.count(needle) for needle in NEEDLES if needle in line}
    if hits:
        out_lines.append(f"{n} | {line[:40]!r} | {hits}")
out_lines.append("##### full lines")
for prefix in ["| Sàn test |", "| Lịch |", "| Lượt có tiến triển từ review 8 gần nhất |", "| Việc kế |", "| Kế tiếp |", "| Kiểm thử |", "**Checkpoint cho lượt kế",
               "**M3 chốt lúc 01:00 ngày", "**Tiêu chí của giai đoạn bốn module trong sandbox", "| Lượt trước |", "| Lượt đã lấy khóa, tính dồn |",
               "| Trong đó có tiến triển |", "| Trong đó thất bại", "| Lượt BUSY hoặc BLOCKED", "| Lượt có tiến triển từ lần rà 32 gần nhất |"]:
    found = [(n, line) for n, line in enumerate(ledger, start=1) if line.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    out_lines += wrap(f"ledger line {found[0][0]}", found[0][1])
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
