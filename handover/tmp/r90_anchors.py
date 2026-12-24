"""Run 90: print the anchors r90.py will edit, from the real files (never typed by hand).
Usage: r90_anchors.py <repo> <W>"""
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LEDGER = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
ARCHIVE = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out = []

# Section 0 rows: the first table of the ledger (every row up to the checkpoint line).
k = next(i for i, row in enumerate(LEDGER) if row.startswith("**Checkpoint cho lượt kế"))
out.append(f"LEDGER lines={len(LEDGER)} checkpoint_line={k + 1}")
for i in range(0, k):
    if LEDGER[i].startswith("| ") and not LEDGER[i].startswith("| ---"):
        cells = [cell.strip() for cell in LEDGER[i].split("|")]
        out.append(f"[L{i + 1}] {cells[1]} | cells={len(cells) - 2} | n2={cells[2][:60]!r} | n3={cells[3][:120]!r} | len={len(LEDGER[i])}")
NAMES = ("Lịch", "Lượt trước", "Hạng mục đang làm", "Việc kế", "Sàn test", "Kiểm thử", "Fingerprint runtime", "Kế tiếp", "Lab", "Milestone", "Chờ chủ dự án")
for name in NAMES:
    hits = [r for r in LEDGER if r.startswith(f"| {name} |")]
    if not hits:
        out.append(f"=== {name}: MISSING (rows starting with the first word: {[r[:40] for r in LEDGER if r.startswith('| ' + name.split()[0])][:6]})")
        continue
    row = hits[0]
    out.append(f"=== {name} ({len(row)} chars, {len(hits)} row(s), before checkpoint={any(r is row for r in LEDGER[:k])})")
    for at in range(0, len(row), 1500):
        out.append("  @" + str(at) + ": " + row[at:at + 1500])

# The AD-57 row of section 7 and the sheet of AD-57 in section 8.
out.append("=== AD-57 section 7")
for i, row in enumerate(LEDGER):
    if re.match(r"^\| AD-57 \| ", row):
        out.append(f"[L{i + 1}] " + row)
h = next(i for i, row in enumerate(LEDGER) if row.startswith("### AD-57 · "))
e = next(i for i in range(h + 1, len(LEDGER)) if LEDGER[i].startswith(("### ", "## ")))
out.append(f"=== AD-57 sheet L{h + 1}..L{e}")
for i in range(h, e):
    m = re.match(r"^\| (\d+)\. ", LEDGER[i])
    if m and m.group(1) in ("8", "9", "10", "11", "14", "15"):
        out.append(f"[L{i + 1}] field {m.group(1)} len={len(LEDGER[i])}")
        for at in range(0, len(LEDGER[i]), 1500):
            out.append("  @" + str(at) + ": " + LEDGER[i][at:at + 1500])

# Archive: headings only (the closing library places review, journal and measurement rows itself).
cp = LEDGER[k]
out.append(f"=== Checkpoint ({len(cp)} chars)")
for at in range(0, len(cp), 1500):
    out.append("  @" + str(at) + ": " + cp[at:at + 1500])
knext = next(r for r in LEDGER if r.startswith("| Kế tiếp |"))
out.append(f"=== Kế tiếp tail ({len(knext)} chars)")
out.append("  tail: " + knext[-520:])
ktest = next(r for r in LEDGER if r.startswith("| Kiểm thử |"))
out.append(f"=== Kiểm thử head ({len(ktest)} chars)")
out.append("  head: " + ktest[:330])
out.append(f"ARCHIVE lines={len(ARCHIVE)}")
for i, row in enumerate(ARCHIVE):
    if row.startswith("**Review quản trị") or re.match(r"^## ", row):
        out.append(f"[A{i + 1}] " + row[:230])
out.append("archive rows starting with '| 2026-12-14': " + str([i + 1 for i, row in enumerate(ARCHIVE) if row.startswith("| 2026-12-14")][-12:]))

(W / "tmp" / "r90-anchors-raw.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
