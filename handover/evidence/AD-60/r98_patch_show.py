import sys
from pathlib import Path
p = Path(sys.argv[1]); t = p.read_text(encoding="utf-8")
old = '    out.append("COUNTER: " + row(p))'
new = '    out.append("COUNTER: " + row(p)) if any(l.startswith(p) for l in L) else None'
assert t.count(old) == 1
p.write_text(t.replace(old, new), encoding="utf-8"); print("patched")
