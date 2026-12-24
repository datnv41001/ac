"""Run 133 (main session): apply the edits of tmp/r133m_fix_closing.py to a DEBUG copy (tmp/r133m-r133-dbg.py) instead of r133.py,
so a syntax error can be read where it stands; r133.py itself is not touched. Usage: r133m_fixdbg.py <first line> <last line>"""
import sys
from pathlib import Path

T = Path(__file__).resolve().parent
src = (T / "r133m_fix_closing.py").read_text(encoding="utf-8").split("# ---- apply from the bottom up")[0]
ns = {"__file__": str(T / "r133m_fix_closing.py")}
exec(compile(src, "fix", "exec"), ns)
L, E = ns["L"], ns["E"]
for first, last, exp_first, exp_last, new in sorted(E, key=lambda e: -e[0]):
    assert exp_first in L[first - 1] and exp_last in L[last - 1], (first, last)
    L[first - 1:last] = new.split("\n")
dbg = T / "r133m-r133-dbg.py"
dbg.write_text("\n".join(L), encoding="utf-8", newline="\n")
rows = "\n".join(L).split("\n")
a, b = int(sys.argv[1]), int(sys.argv[2])
for n in range(a, b + 1):
    print(f"{n}: {rows[n - 1][:230]}")
try:
    compile("\n".join(L), "dbg", "exec")
    print("debug copy compiles")
except SyntaxError as error:
    print(f"SyntaxError at line {error.lineno}: {error.msg}")
