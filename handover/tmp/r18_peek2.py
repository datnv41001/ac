"""Print the XD-02 package and what the related research documents already say about models, hardware and prices. Usage: r18_peek2.py <repo>"""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])


def flat(path):
    return open(path, encoding="utf-8", newline="").read().replace("\r\n", "\n")


package = flat(repo / "docs" / "AMC-DECISION-PACKAGES.md")
xd = package[package.index("## XD-02 ·"):package.index("## Số đo máy phát triển")]
print("== XD-02 full")
print(xd.strip())
print("== package heads")
print([line for line in package.split("\n") if line.startswith("## ") or line.startswith("| XD-")])
for name in ("evaluation/C3_STRONGER_ROLE.md", "evaluation/C3-LOCAL-RESOURCES.md", "research/C3-QUALITY-AND-REVIEWER-CAPACITY.md"):
    path = repo / name
    if not path.exists():
        print("== MISSING", name)
        continue
    lines = flat(path).split("\n")
    hits = [(i + 1, line) for i, line in enumerate(lines)
            if re.search(r"USD|\$\s?\d|giá|price|token/s|tok/s|tokens? ?/ ?s|VRAM|GPU|\bRAM\b|Q4_K_M|revision|digest|sha256|Apache|llama\.cpp|GB\b", line)]
    print("==", name, "lines", len(lines), "hits", len(hits))
    for number, line in hits[:28]:
        print(f"  {number}: {line[:260]}")
