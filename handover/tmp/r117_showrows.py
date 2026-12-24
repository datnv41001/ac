"""Run 117: print whole rows of the rehearsal's committed documents that the main session patched (read-back before the lock).
Usage: r117_showrows.py <repo> <out>"""
import subprocess
import sys
from pathlib import Path

repo, out = sys.argv[1], Path(sys.argv[2])


def show(rev, name):
    return subprocess.run(["git", "-C", repo, "show", f"{rev}:{name}"], capture_output=True, check=True).stdout.decode("utf-8")


ledger, archive, lessons = show("HEAD", "docs/AMC-AUTO-DEV-LEDGER.md"), show("HEAD", "docs/AMC-AUTO-DEV-ARCHIVE.md"), show("HEAD", "docs/AMC-AUTO-DEV-LESSONS.md")
lines = []
for prefix in ("| Lượt trước |", "| Hành trình `tests/browser_billing.py` bước 4:", "| Hạng mục đang làm |"):
    lines.append(next(row for row in ledger.split("\n") if row.startswith(prefix)))
cp = next(row for row in ledger.split("\n") if row.startswith("**Checkpoint cho lượt kế"))
lines.append(cp[:cp.index("Giữ quy định review")])
old = show("HEAD~1", "docs/AMC-AUTO-DEV-ARCHIVE.md")
lines += [row for row in archive.split("\n") if row and row not in old.split("\n")]
lines.append(lessons.split("\n")[-2] if lessons.endswith("\n") else "")
wrapped = []
for row in lines:
    while len(row) > 1300:
        wrapped.append(row[:1300])
        row = "… " + row[1300:]
    wrapped.append(row)
    wrapped.append("")
out.write_text("\n".join(wrapped), encoding="utf-8", newline="\n")
print(len(lines), "rows;", sum(len(row) for row in lines), "characters;", len(wrapped), "lines")
