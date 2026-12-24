import re, sys
from pathlib import Path
repo = Path(sys.argv[1])
rows = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
res = []
start = next(n for n, r in enumerate(rows) if r.startswith("### AD-60 "))
end = next(n for n in range(start + 1, len(rows)) if rows[n].startswith(("### ", "## ")))
for r in rows[start:end]:
    m = re.match(r"^\| (\d+)\. ([^|]+?) \|", r)
    if m:
        res.append(f"field {m.group(1)}: label {m.group(2)!r} | row chars {len(r)} | head: {r[:150]}")
        res.append(f"      tail: ...{r[-330:]}")
    else:
        res.append("other: " + r[:200])
Path(sys.argv[2]).write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines")
