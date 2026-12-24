import re, sys
from pathlib import Path
ledger = Path(sys.argv[1]).read_text(encoding="utf-8")
lines = ledger.splitlines()
out = []
# section 0 up to section 1
s0 = ledger[:ledger.index("\n## 1.")]
out.append(s0)
# section 8: headings and the first brief's table as a template
s8 = ledger[ledger.index("\n## 8."):ledger.index("\n## 9.")]
heads = [l for l in s8.splitlines() if l.startswith("#")]
out.append("\n\n=== SECTION 8 HEADINGS ===\n" + "\n".join(heads))
blocks = re.split(r"\n(?=### )", s8)
out.append("\n\n=== FIRST BRIEF OF SECTION 8 ===\n" + (blocks[1] if len(blocks) > 1 else "(none)"))
for key in ("| AD-05 |", "| AD-04 |", "| AD-52 |"):
    out.append("\nROW " + next(l for l in lines if l.startswith(key)))
# step 5 commands that mention pytest / ruff / runtime lock
s5 = ledger[ledger.index("\n## 5."):ledger.index("\n## 6.")]
out.append("\n\n=== SECTION 5 lines with commands ===\n" + "\n".join(l for l in s5.splitlines() if ("python" in l or "pytest" in l or "ruff" in l)))
Path(sys.argv[2]).write_text("\n".join(out), encoding="utf-8")
print("written", len("\n".join(out)))
