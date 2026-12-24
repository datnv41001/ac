import json, sys
from pathlib import Path
rows = Path(sys.argv[1]).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
h = rows.index(next(r for r in rows if r.startswith("### AD-60 · ")))
for i in range(h, h + 40):
    if rows[i].startswith("| ") and i > h:
        print(i + 1, len(rows[i]), rows[i][:46])
    if rows[i].startswith("## 9."):
        break
risk = [r for r in rows if r.startswith("| ") and "MKT-14 ở sandbox (AD-09" in r]
print("RISK HEAD:", repr(risk[0][:60]))
same = [r[:40] for r in rows if r.startswith(risk[0][:24])]
print("rows sharing the first 24 chars:", len(same))
obs = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
print("OBS KEYS:", list(obs))
print("STEP KEYS:", list(obs["steps"]))
print("READING KEYS:", list(obs["readings"][0]))
print("WIDTHS:", sorted({r.get("width") for r in obs["readings"]}, key=str))
print("THEMES:", sorted({r.get("theme") for r in obs["readings"]}))
print("STAGES:", [r.get("stage") or r.get("name") for r in obs["readings"]])
print("BROWSER:", obs.get("browser"))
