"""Run 118: read-only facts of the ledger and the archive of HEAD, for the repairs this run's full read asks (printed, not written).
Usage: r118_facts0.py <repo>"""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
led = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
arc = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")


def cells(row):
    return len([c for c in row.strip().strip("|").split("|")])


print("ledger lines:", len(led), "| «bốn đường ghi» at lines:", [n + 1 for n, r in enumerate(led) if "bốn đường ghi" in r])
print("«ba đường ghi» at lines:", [n + 1 for n, r in enumerate(led) if "ba đường ghi" in r])
a, b = next(i for i, r in enumerate(arc) if r.startswith("## B.")), next(i for i, r in enumerate(arc) if r.startswith("## C."))
rows = [r for r in arc[a:b] if r.startswith("|")]
print("part B: lines", a + 2, "..", b, "| table rows:", len(rows), "| rows naming AD-59:", sum("AD-59" in r for r in rows),
      "| rows naming `AD-59`:", sum("`AD-59`" in r for r in rows), "| rows with 'hành trình nghiệm thu':", sum("hành trình nghiệm thu" in r for r in rows))
for r in rows:
    if "AD-59" in r:
        print("   ", r[:110].replace("\n", " "))
k = next(i for i, r in enumerate(led) if r.startswith("| Hạng mục | Blocker |"))
n = k + 1
short = []
while n < len(led) and led[n].startswith("|"):
    if not led[n].startswith("|---"):
        print("   blocker row line", n + 1, "cells", cells(led[n]), "|", led[n][:70])
        if cells(led[n]) != cells(led[k]):
            short.append(n + 1)
    n += 1
print("blocker table: header cells", cells(led[k]), "| rows with another cell count:", len(short), short)
print("app/billing_invoicing.py POST routes:", re.findall(r'^@router\.post\("([^"]+)"', (repo / "app" / "billing_invoicing.py").read_text(encoding="utf-8"), re.M))
