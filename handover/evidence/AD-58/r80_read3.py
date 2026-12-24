"""Run 80: where the three commercial questions of AGY-03 already live — the rows of ledger section 10, the row «Chờ chủ dự án»,
and archive part G (the proposals to the owner, with the format of the latest one).
Usage: r80_read3.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
a, b = L.index("## 10. Việc thuộc chủ dự án"), L.index("## 11. Rủi ro và blocker")
lines.append(f"===== LEDGER section 10 ({b - a} lines): every row, first 420 chars")
lines.extend(f"{n + 1}\t{row[:420]}" for n, row in enumerate(L[a:b], a) if row.startswith("| ") and not row.startswith("|---"))
row = next(r for r in L if r.startswith("| Chờ chủ dự án |"))
lines.append("===== LEDGER «Chờ chủ dự án» (whole)")
lines.append(row)
lines.append("===== LEDGER rows naming AGY-03 or thương mại or AD-58 outside sections 7 and 10")
lines.extend(f"{n + 1}\t{r[:500]}" for n, r in enumerate(L) if re.search(r"AGY-03|AD-58", r) and not (r.startswith("| AD-58 |") or a <= n < b))
A = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
g = max(n for n, r in enumerate(A) if r.startswith("## G."))
lines.append(f"===== ARCHIVE part G from line {g + 1} of {len(A)}")
lines.extend(f"{n + 1}\t{r[:1500]}" for n, r in enumerate(A[g:], g) if r.strip())
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(len(lines), "lines written;", sum(len(x) for x in lines), "chars")
