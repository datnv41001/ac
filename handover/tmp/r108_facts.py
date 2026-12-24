"""Run 108, read-only: the facts the module document cites, printed from the repository, the ledger and the evidence folder.
Usage: r108_facts.py <repo> <W> <out>"""
import json
import re
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
L = []


def read(name):
    return (repo / name).read_text(encoding="utf-8")


# --- routers, audit events, error messages of the influence line -------------------------------------------------------
for name in ("app/influence.py", "app/influence_execution.py"):
    src = read(name)
    L.append(f"== {name}")
    L.append("  router: " + " | ".join(line.strip() for line in src.splitlines() if "APIRouter(" in line))
    L.append("  docstring: " + " ".join(line.strip() for line in src.split('"""')[1].splitlines() if line.strip())[:1500])
    L.append(f"  audit events: {sorted(set(re.findall(chr(34) + '(influence[.][a-z_]+)' + chr(34), src)))}")
    details = sorted(set(re.findall(r'detail="([^"]+)"', src)))
    L.append(f"  error details ({len(details)}): {details}")
    L.append("  top-level defs: " + ", ".join(re.findall(r"^(?:def|class) (\w+)", src, re.M)))
for name in ("app/main.py", "app/__init__.py", "app/api.py"):
    if (repo / name).exists():
        src = read(name)
        hits = [line.strip() for line in src.splitlines() if "influence" in line]
        if hits:
            L.append(f"== {name}: {hits}")
# --- the ledger: AD-09 and AD-60 rows, the sheet fields 10 and 11 -------------------------------------------------------
led = read("docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n").split("\n")
row09 = next(r for r in led if r.startswith("| AD-09 |"))
L.append("== AD-09 row (last 700): …" + row09[-700:])
row60 = next(r for r in led if r.startswith("| AD-60 |"))
L.append(f"== AD-60 row ({len(row60)} chars): " + row60)
start = next(i for i, r in enumerate(led) if r.startswith("### AD-60 · "))
fields = {re.match(r"^\| (\d+)\. ", led[i]).group(1): led[i] for i in range(start, start + 40) if re.match(r"^\| \d+\. ", led[i])}
for n in ("1", "2", "9", "10", "11", "13"):
    L.append(f"== AD-60 field {n}: " + fields[n])
# --- evidence: pictures and readings of the journeys ---------------------------------------------------------------------
for folder in sorted((W / "evidence" / "AD-60").glob("screens-*")):
    pngs = len(list(folder.glob("*.png")))
    obs = sorted(folder.glob("browser-observations*.json"))
    L.append(f"== {folder.name}: {pngs} png, {len(obs)} observations files")
    for p in obs:
        try:
            O = json.loads(p.read_text(encoding="utf-8"))
        except Exception as error:  # noqa: BLE001
            L.append(f"   {p.name}: unreadable {error}")
            continue
        readings = O.get("readings", [])
        steps = O.get("steps", {})
        L.append(f"   {p.name}: keys {sorted(O)} | viewports {[v[0] if isinstance(v, list) else v for v in O.get('viewports', [])]} | themes {O.get('themes')} | readings {len(readings)}"
                 f" | min ratio {min((r.get('minimum_ratio', 99) for r in readings), default=None)} | steps {steps} | browser {O.get('browser')}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("facts lines", len(L), "chars", sum(len(x) for x in L))
