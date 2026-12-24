"""Run 92 (read-only): show where the ledger names the review that set the AD-60 -> AD-59 order, the G-10 wording, and the
long «OPEN RUN 84» line of the memory note. Output goes to a file to be read with the Read tool.
Usage: r92_drift.py <repo> <memory note> <out>"""
import re
import sys
from pathlib import Path

repo, note, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
L = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n")
lines = L.split("\n")
res = []
for prefix in ("| AD-59 |", "| AD-60 |", "| Việc kế |", "| Kế tiếp |"):
    row = next(l for l in lines if l.startswith(prefix))
    hits = [m.group(0) for m in re.finditer(r"[^.;]{0,70}review (?:8 |quản trị )?(?:lần thứ )?\d+[^.;]{0,90}", row)]
    res.append(f"{prefix} review mentions ({len(hits)}):")
    res += [f"   - {h.strip()}" for h in hits]
g10 = [l for l in lines if "G-10" in l]
res.append(f"lines naming G-10: {len(g10)}")
for l in g10:
    i = l.index("G-10")
    res.append("   - " + l[max(0, i - 40):i + 260])
res.append("section 10 rows naming AD-58 or AD-57: " + str([l[:60] for l in lines if ("AD-58" in l or "AD-57" in l)]))
mem = note.read_text(encoding="utf-8").split("\n")
open84 = [l for l in mem if l.startswith("- OPEN RUN 84")]
res.append(f"memory note lines starting with '- OPEN RUN 84': {len(open84)}")
for l in open84:
    for n in range(0, len(l), 900):
        res.append("   | " + l[n:n + 900])
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print("written", len(res), "lines")
