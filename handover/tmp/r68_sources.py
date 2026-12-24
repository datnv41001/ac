"""Run 68, read-only. Collect into one UTF-8 file the sources of AD-08 (SAA-05 Subscription & Billing in the sandbox): the
work-breakdown rows of the module, the rows of the product spec, the lines of the Master Instructions (headings, then parts E
and F when their headings are found), the traceability and status lines, the ledger rows that speak of the module, the
closed sheet of AD-07 in archive part E (the format of a sheet of this stage) and the paragraph on the stage.
Usage: r68_sources.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
O = []
NEEDLES = ["SAA-05", "Subscription", "subscription", "Billing", "billing", "entitlement", "WF-24", "đổi gói", "Đổi gói", "PSP"]


def wrap(text, width=700):
    return [text[n:n + width] for n in range(0, len(text), width)] or [""]


def show(name, needles, limit=40, width=700, regex=False):
    rows = (repo / name).read_text(encoding="utf-8").split("\n")
    pattern = "|".join(needles) if regex else None
    hits = [(n, line) for n, line in enumerate(rows) if (re.search(pattern, line) if regex else any(k in line for k in needles))]
    O.append(f"=== {name}: {len(rows)} lines, {len(hits)} match {needles if len(needles) < 9 else 'the needles'} (showing up to {limit}) ===")
    for n, line in hits[:limit]:
        if line.strip():
            O.append(f"[{n + 1}] len {len(line)}")
            O.extend(wrap(line[:width]))


mi = (repo / "docs" / "AMC-MASTER-INSTRUCTIONS.md").read_text(encoding="utf-8").split("\n")
O.append(f"=== docs/AMC-MASTER-INSTRUCTIONS.md: {len(mi)} lines; headings ===")
heads = [(n, line) for n, line in enumerate(mi) if line.startswith("#")]
for n, line in heads:
    O.append(f"[{n + 1}] len {len(line)} {line[:140]}")
# Parts E and F: from the heading that names E to the heading before the one that names G.
def part(letter):
    for n, line in heads:
        if re.match(r"^#+\s*(?:Phần\s+|Part\s+)?" + letter + r"\b[\s.·:—-]", line) or re.match(r"^#+\s*[A-Z]\d*[\s.·:—-]+.*\b" + letter + r"\b", line) is None and re.match(r"^#+\s*" + letter + r"[\s.·:—-]", line):
            return n
    return None


for letter in "EFG":
    O.append(f"heading of part {letter}: line {None if part(letter) is None else part(letter) + 1}")
show("docs/AMC-WORK-BREAKDOWN.md", NEEDLES, limit=40, width=900)
show("docs/PRODUCT_SPEC_V1.md", NEEDLES + ["plan", "gói"], limit=45, width=900)
show("docs/PR9-TRACEABILITY.md", ["SAA-05", "SAA-0"], limit=14)
show("docs/IMPLEMENTATION_STATUS.md", ["SAA-05", "SAA-0", "Subscription", "Billing"], limit=14, width=600)
show("docs/AMC-AUTO-DEV-LEDGER.md", ["SAA-05", "AD-08", "Subscription", "Billing", "entitlement", "đổi gói"], limit=30, width=500)
show("docs/AMC-WORK-BREAKDOWN.md", ["SAA-0", "WF-2"], limit=40, width=600)
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
a = next(n for n, line in enumerate(archive) if line.startswith("### AD-07 ·"))
b = next(n for n in range(a + 1, len(archive)) if archive[n].startswith("### ") or archive[n].startswith("## "))
O.append(f"=== ARCHIVE lines {a + 1}-{b}: the closed sheet of AD-07 (part E) ===")
for n in range(a, b):
    if archive[n].strip():
        O.extend(wrap(archive[n], 900))
out.write_text("\n".join(O) + "\n", encoding="utf-8")
print("written", len(O), "lines")
