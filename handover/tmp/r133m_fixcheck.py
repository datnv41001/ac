"""Run 133 (main session): list EVERY edit of tmp/r133m_fix_closing.py whose expected substrings do not match the generated
r133.py (all at once; nothing is written). Usage: r133m_fixcheck.py"""
import re
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
src = (T / "r133m_fix_closing.py").read_text(encoding="utf-8").split("# ---- apply from the bottom up")[0]
ns = {"__file__": str(T / "r133m_fix_closing.py")}
exec(compile(src, "fix", "exec"), ns)
L, E = ns["L"], ns["E"]
bad = 0
for first, last, exp_first, exp_last, new in E:
    ok1, ok2 = exp_first in L[first - 1], exp_last in L[last - 1]
    if not (ok1 and ok2):
        bad += 1
        print(f"EDIT {first}-{last}: first {'ok' if ok1 else 'MISSING'}, last {'ok' if ok2 else 'MISSING'}")
        if not ok1:
            print("   want:", exp_first[:100]); print("   line:", L[first - 1][:160])
        if not ok2:
            print("   want:", exp_last[:100]); print("   line:", L[last - 1][-170:])
print(f"{len(E)} edits, {bad} with a missing expected substring")
sys.exit(1 if bad else 0)
