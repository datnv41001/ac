import re, sys
from pathlib import Path
rows = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
cp = next(r for r in rows if r.startswith("**Checkpoint cho lượt kế"))
out = []
for m in re.finditer(r"r\d\d\.py", cp):
    out.append(f"@{m.start()}: " + cp[max(0, m.start() - 60):m.start() + 150])
i = cp.find("Mẫu:", 0)
out.append("LEN " + str(len(cp)))
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out))
