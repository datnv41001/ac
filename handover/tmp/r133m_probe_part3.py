"""Run 133 (main session): prints, for the design of part three of AD-61 (read-only), the texts the sheet and the threat model
give for it, the exception handlers of the app, and where the four create routes of the stage-3 modules live.
Output: tmp/r133m-probe-part3.out"""
import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
led = subprocess.run(["git", "-C", str(repo), "show", "a8eaa79:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8").stdout.replace("\r\n", "\n")
tm = (repo / "docs" / "AMC-THREAT-MODEL-STAGE3.md").read_text(encoding="utf-8").replace("\r\n", "\n")
out = []
sheet = led[led.index("### AD-61 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
for r in sheet.split("\n"):
    if re.match(r"^\| (6|8|10|11)\. ", r):
        out.append(f"===== SHEET FIELD {r[:6]} ({len(r)} chars)\n{r}\n")
for r in tm.split("\n"):
    if r.startswith("| T-06") or r.startswith("| T-03") or r.startswith("| 8 ") or "thân phản hồi" in r or "error" in r.lower():
        out.append(f"===== THREAT MODEL ({len(r)} chars)\n{r}\n")
main = (repo / "app" / "main.py").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
out.append("===== app/main.py 540-570\n" + "\n".join(f"{i + 1}: {main[i]}" for i in range(539, min(570, len(main)))) + "\n")
hits = []
for p in sorted((repo / "app").glob("*.py")):
    for n, line in enumerate(p.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n"), 1):
        if re.search(r'@router\.post\("[[^"]*(support/incidents|commercial/sows|billing/subscription|influence/briefs)"', line) or "def audit(" in line:
            hits.append(f"{p.name}:{n}: {line.strip()[:150]}")
out.append("===== create routes of the four modules and their audit helpers\n" + "\n".join(hits) + "\n")
for p in sorted((repo / "app").glob("*.py")):
    txt = p.read_text(encoding="utf-8")
    if "APIRouter(" in txt and any(k in p.name for k in ("support", "commercial", "billing", "influence")):
        out.append(f"router file: {p.name} | prefix lines: {[l.strip()[:120] for l in txt.split(chr(10)) if 'APIRouter(' in l]}")
Path(__file__).resolve().parent.joinpath("r133m-probe-part3.out").write_text("\n".join(out), encoding="utf-8", newline="\n")
print("written", len(out), "blocks")
