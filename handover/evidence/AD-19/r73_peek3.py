"""Run 73, read-only: the texts the closing script quotes or must stay consistent with — the status sentences of the four modules in
docs/IMPLEMENTATION_STATUS.md, the ledger row of the three AD-44 tests, the fields 1, 4, 6, 14 and 15 of the sheet of AD-19, the
non-scope field of the three closed sheets (AD-07, AD-08, AD-09) and the headings of the closed sheets in archive part E.
Usage: r73_peek3.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out_lines = []


def wrap(label, line):
    return [f"{label} | {len(line)} chars"] + [line[k:k + 900] for k in range(0, len(line), 900)]


status = (repo / "docs" / "IMPLEMENTATION_STATUS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
for n, line in enumerate(status, start=1):
    if "đóng ở mức L3 trong lab" in line:
        out_lines += wrap(f"STATUS line {n}", line)
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
for n, line in enumerate(ledger, start=1):
    if line.startswith("| Ba phép thử chạy mã của revision lịch"):
        out_lines += wrap(f"LEDGER line {n}", line)
    if re.match(r"^\| (1\. Task ID|4\. Canonical references|5\. Current baseline commit|6\. Scope|7\. Non-scope|14\. Required evidence|15\. Stop, rollback, handoff) \|", line):
        out_lines += wrap(f"LEDGER line {n}", line)
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
heads = [(n, line) for n, line in enumerate(archive, start=1) if line.startswith("### AD-")]
out_lines.append("##### headings of sheets in the archive")
out_lines += [f"{n}: {line}" for n, line in heads]
for code in ("AD-07", "AD-08", "AD-09"):
    start = next(n for n, line in heads if line.startswith(f"### {code} · "))
    end = next(n for n in range(start + 1, len(archive)) if archive[n].startswith(("### ", "## ", "**")))
    for n in range(start, end):
        if archive[n].startswith(("| 6. Scope |", "| 7. Non-scope |")):
            out_lines += wrap(f"ARCHIVE line {n}", archive[n])
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
