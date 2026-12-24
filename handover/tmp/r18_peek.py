import re, sys
from pathlib import Path
repo = Path(sys.argv[1])
def flat(p): return p.read_text(encoding="utf-8", newline="").replace("\r\n", "\n")
package = flat(repo / "docs/AMC-DECISION-PACKAGES.md")
xd = package[package.index("## XD-02 ·"):package.index("## Số đo máy phát triển")]
print("== XD-02 full"); print(xd.strip())
print("== package heads"); print([l for l in package.split("\n") if l.startswith("## ") or l.startswith("| XD-")])
for name in ("evaluation/C3_STRONGER_ROLE.md", "evaluation/C3-LOCAL-RESOURCES.md", "research/C3-QUALITY-AND-REVIEWER-CAPACITY.md"):
    p = repo / name
    if not p.exists():
        print("== MISSING", name); continue
    lines = flat(p).split("\n")
    hits = [(i + 1, l) for i, l in enumerate(lines) if re.search(r"USD|\$\s?\d|giá|price|token/s|tok/s|tokens? ?/ ?s|VRAM|GPU|\bRAM\b|Q4_K_M|revision|digest|sha256|Apache|llama\.cpp|GB\b", l)]
    print("==", name, "lines", len(lines), "hits", len(hits))
    for n, l in hits[:28]:
        print(f"  {n}: {l[:260]}")
