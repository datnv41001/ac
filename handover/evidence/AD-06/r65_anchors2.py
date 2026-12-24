"""Read-only. Collect, into one UTF-8 file, the remaining anchors of run 65: the checkpoint paragraph, the middle of the
«Việc kế» and «Kế tiếp» rows, the SAA-09 lines of the two module docs, the newest rows of the archive tables and the
signatures of the closing library.
Usage: r65_anchors2.py <repo> <W> <out>"""
import re
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lines = []


def wrap(text, width=900):
    return [text[n:n + width] for n in range(0, len(text), width)] or [""]


ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
k = next(n for n, line in enumerate(ledger) if line.startswith("**Checkpoint cho lượt kế"))
lines.append(f"=== ledger line {k + 1} (checkpoint) len {len(ledger[k])} ===")
lines.extend(wrap(ledger[k]))
lines.append(f"next lines: {[ledger[k + j][:60] for j in range(1, 4)]}")
for prefix, a, b in (("| Việc kế |", 700, 1800), ("| Kế tiếp |", 690, 3110)):
    row = next(line for line in ledger if line.startswith(prefix))
    lines.append(f"=== {prefix} chars {a}:{b} of {len(row)} ===")
    lines.extend(wrap(row[a:b]))
row = next(line for line in ledger if line.startswith("| Milestone |"))
lines.append("=== | Milestone | counts ===")
for needle in ("rà 32", "Rà 32", "sandbox", "AD-07", "AD-06", "review 8", "Review quản trị"):
    for m in re.finditer(re.escape(needle), row):
        lines.append(f"{needle!r} at {m.start()}: …{row[max(0, m.start() - 160):m.start() + 220]}…")
for name in ("docs/IMPLEMENTATION_STATUS.md", "docs/PR9-TRACEABILITY.md"):
    rows = (repo / name).read_text(encoding="utf-8").split("\n")
    hits = [n for n, line in enumerate(rows) if "SAA-09" in line]
    lines.append(f"=== {name}: lines with SAA-09: {[n + 1 for n in hits]} ===")
    for n in hits:
        lines.append(f"[{n + 1}] len {len(rows[n])}")
        lines.extend(wrap(rows[n]))
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
lines.append("=== archive lines 1-18 (prefixes 160) ===")
for n in range(0, 18):
    lines.append(f"[{n + 1}] len {len(archive[n])} :: {archive[n][:160]}")
lines.append("=== newest run row of part A (first 700 chars) ===")
runrow = next(line for line in archive if re.match(r"^\| 2026-12-\d\d, \d\d:\d\d đến \d\d:\d\d \| ", line))
lines.extend(wrap(runrow[:700]))
for head, pat in (("B", r"^\| 2026-12-\d\d \| "), ("D", r"^\| 2026-12-\d\d")):
    a = next(n for n, line in enumerate(archive) if line.startswith(f"## {head}."))
    b = next(n for n in range(a + 1, len(archive)) if archive[n].startswith("## "))
    dated = [n for n in range(a, b) if re.match(pat, archive[n])]
    lines.append(f"=== part {head} lines {a + 1}-{b}: dated rows at {[n + 1 for n in dated[:3]]} … {[n + 1 for n in dated[-2:]]} ===")
    for n in (a, a + 1, a + 2, a + 3, a + 4):
        lines.append(f"[{n + 1}] :: {archive[n][:200]}")
    for n in dated[:1] + dated[-1:]:
        lines.append(f"[{n + 1}] len {len(archive[n])}")
        lines.extend(wrap(archive[n][:1100]))
lib = (W / "tmp" / "run_close.py").read_text(encoding="utf-8").split("\n")
lines.append(f"=== run_close.py defs ({len(lib)} lines) ===")
for n, line in enumerate(lib):
    if re.match(r"^\s*def |^class |^[A-Z_]+ = ", line):
        lines.append(f"[{n + 1}] {line}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written", len(lines), "lines")
