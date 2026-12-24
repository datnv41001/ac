# r122m_verify2.py — run 122: second pass of the checks of the ledger reader's findings (labels of hold_minutes, the
# AD-59 rows of part B by line, the sentence «9 quyết định», the logs of runs 116 and 117). Read-only.
# Usage: r122m_verify2.py <repo> <W>
import json, re, subprocess, sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])


def show(path):
    return subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{path}"], capture_output=True, encoding="utf-8", check=True).stdout


data = json.loads((W / "evidence/AD-60/review14-facts.json").read_text(encoding="utf-8"))
print("B1 top-level keys:", list(data)[:40])
for key, value in data.items():
    if isinstance(value, (str, int, float)) or (isinstance(value, list) and len(value) <= 12):
        print("B1", key, "=", str(value)[:300])
    elif isinstance(value, dict):
        print("B1", key, "= dict", {k: (str(v)[:60]) for k, v in list(value.items())[:12]})

archive = show("docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
print("B rows 560-578 (number, first 120 chars):")
for n in range(560, 579):
    print("  ", n + 1, archive[n][:120])
ledger = show("docs/AMC-AUTO-DEV-LEDGER.md")
for m in re.finditer(r".{0,200}9 quyết định ở lưu trữ phần B.{0,80}", ledger):
    print("A6 context:", m.group(0))
for name in ("AD-59b-sqlite-1.log", "AD-59b-lab-1.log", "AD-59c-sqlite-1.log", "AD-59c-lab-1.log"):
    p = W / "logs" / name
    if p.exists():
        tail = [l for l in p.read_text(encoding="utf-8", errors="replace").split("\n") if l.strip()][-2:]
        print("D5", name, "|", " || ".join(t[:230] for t in tail))
    else:
        print("D5 missing", name)
