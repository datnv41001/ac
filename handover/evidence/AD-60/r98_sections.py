import sys
from pathlib import Path
rows = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
heads = [(n, r) for n, r in enumerate(rows) if r.startswith("## ")]
for i, (n, r) in enumerate(heads):
    end = heads[i + 1][0] if i + 1 < len(heads) else len(rows)
    print(n, end, end - n, "lines", sum(len(x) for x in rows[n:end]), "chars |", r[:70].encode("ascii", "replace").decode())
a = next(n for n, r in enumerate(rows) if r.startswith("## 9. "))
b = next(n for n, r in enumerate(rows) if r.startswith("## 10. "))
Path(sys.argv[2]).write_text("\n".join(rows[a:b]), encoding="utf-8")
print("section 9 written", b - a, "lines")
