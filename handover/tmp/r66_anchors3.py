"""Run 66, read-only: the shape of the fingerprint table of archive part D (newest rows), where the last fingerprints are named,
the header and the last row of the risk table of ledger section 11, the decisions table header of part B and the measure
table header of part D.
Usage: r66_anchors3.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
lines = []


def around(rows, needle, width=170, limit=12):
    for n, line in enumerate(rows, start=1):
        for m in re.finditer(re.escape(needle), line):
            lines.append(f"  L{n}: …{line[max(0, m.start() - width):m.end() + width]}…")
            if len(lines) > limit:
                return


for needle in ("99b81f5d8492", "bad77bc70a5b", "3a2fb4e63ecb"):
    lines.append(f"=== archive: {needle}")
    around(archive, needle)
head = next(n for n, line in enumerate(archive) if line.startswith("| Lần | Commit | Interpreter | Fingerprint"))
lines.append(f"=== fingerprint table at L{head + 1}: header and the next rows")
lines += [f"  {line[:330]}" for line in archive[head:head + 16] if line.strip()]
lines.append(f"=== table rows after the header until the first blank: {next(k for k in range(head + 1, len(archive)) if not archive[k].strip()) - head - 1}")
risk = next(n for n, line in enumerate(ledger) if line.startswith("| SAA-09 ở sandbox (AD-06):"))
lines.append(f"=== ledger risk table (row at L{risk + 1})")
lines += [f"  {line[:260]}" for line in ledger[risk - 14:risk + 2]]
lines.append("  FULL LAST ROW: " + ledger[risk])
for title in ("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |", "| Bộ test | Kết quả |", "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"):
    n = next(k for k, line in enumerate(archive) if line.startswith(title))
    lines.append(f"=== archive L{n + 1}: {title[:40]} | next: {archive[n + 1][:40]} | first row: {archive[n + 2][:150]}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines")
