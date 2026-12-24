import subprocess, sys
from pathlib import Path
repo = Path(sys.argv[1])
out = []
def git(*a):
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout
hist = [line.split() for line in git("log", "--format=%h %ad", "--date=format:%Y-%m-%d %H:%M", "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()]
def before(limit):
    return next(h for h, d, t in hist if d + " " + t < limit), next(d + " " + t for h, d, t in hist if d + " " + t < limit)
for label, limit in (("REC8", "2026-12-14 10:00"), ("REC32", "2026-12-13 08:35")):
    h, t = before(limit)
    out.append(label + " " + h + " " + t)
    rows = git("show", h + ":docs/AMC-AUTO-DEV-LEDGER.md").splitlines()
    san = next(r for r in rows if r.startswith("| Sàn test |"))
    out.append("   SAN head: " + san[:420])
Path(sys.argv[2]).write_text(chr(10).join(out) + chr(10), encoding="utf-8")
print(len(out), "lines")
