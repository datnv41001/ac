import sys
from pathlib import Path
repo = Path(sys.argv[1])
led = (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
PREFIXES = [p for p in sys.argv[2:] if p]
out = []
for i, row in enumerate(led, 1):
    for p in PREFIXES:
        if row.startswith(p) or (p.startswith("*") and row.startswith(p)):
            out.append(f"[line {i}] {row}")
            break
Path(sys.argv[0]).write_text("", encoding="utf-8") if False else None
Path("r118-rows-sel.txt").write_text("\n\n".join(out), encoding="utf-8", newline="\n")
print(f"{len(out)} rows selected")
