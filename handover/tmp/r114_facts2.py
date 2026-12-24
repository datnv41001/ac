"""Run 114: the remaining anchors and the numbers of each part of AD-60, read from the facts files (nothing typed by hand).
usage: r114_facts2.py <repo> <W> <out>"""
import json
import subprocess
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
L = []


def short(value, depth=0):
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {short(v, depth + 1)}" for k, v in list(value.items())[:16]) + (", …" if len(value) > 16 else "") + "}"
    if isinstance(value, list):
        return f"[{len(value)}: " + ", ".join(short(v, depth + 1) for v in value[:3]) + (", …" if len(value) > 3 else "") + "]"
    text = repr(value)
    return text if len(text) <= 100 else text[:97] + "…"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")


L.append("##### (a) per-run facts of AD-60")
KEYS = ("run", "item", "kind", "code", "code_counts", "sqlite", "lab", "mutations", "mutations_killed", "new_test_funcs", "fingerprint", "collected", "default", "journey", "journeys", "shots",
        "readings", "steps", "tests", "counts", "doc", "floor", "lock", "at", "day", "page1", "page2", "screens", "suite")
for run in (93, 94, 95, 96, 97, 100, 101, 102, 105, 106, 108, 109, 110, 111, 112):
    doc = json.loads((W / "evidence" / "AD-60" / f"closing-facts-{run}.json").read_text(encoding="utf-8"))
    L.append(f"--- run {run}")
    for key in KEYS:
        if key in doc:
            L.append(f"{key} = {short(doc[key])}")
led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
L.append("##### (b) ledger line 375 (risk row MKT-14)")
L.append(led[374])
L.append("##### (c) «Milestone» row: places naming AD-60 or AD-59")
line = led[13]
start = 0
while True:
    k = min([x for x in (line.find("AD-60", start), line.find("AD-59", start)) if x >= 0] or [-1])
    if k < 0:
        break
    L.append(f"…{line[max(0, k - 200):k + 220]}…")
    start = k + 5
L.append(f"Milestone row len {len(line)}")
L.append("##### (d) «Lịch» row")
L.append(next(x for x in led if x.startswith("| Lịch |")))
knext = next(x for x in led if x.startswith("| Kế tiếp |"))
L.append(f"##### (e) «Ké tiếp» row: len {len(knext)}; last 700 chars")
L.append(knext[-700:])
L.append("##### (f) item row AD-60")
L.append(next(x for x in led if x.startswith("| AD-60 |")))
m3 = next(x for x in led if x.startswith("**M3 chốt lúc 01:00 ngày"))
k = m3.find("việc hiện tại là AD-60")
L.append(f"##### (g) M3 paragraph: len {len(m3)}; last {len(m3) - k + 40} chars from «việc hiện tại là AD-60» minus 40")
L.append(m3[k - 40:])
g = next(x for x in led if x.startswith("| Giai đoạn |"))
k = g.find("việc hiện tại là AD-60")
L.append(f"##### (h) «Giai đoạn» row: len {len(g)}")
L.append(g[max(0, k - 500):])
out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
print(len(L), "lines written")
