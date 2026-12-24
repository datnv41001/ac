"""Run 87: copy evidence into $W/evidence/AD-57/ and write summary-lines-87.txt. Never reads the run token.
Usage: r87_evidence.py <repo> <W>"""
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-57"
E.mkdir(parents=True, exist_ok=True)
LABEL = "AD-57a"
FACTS = json.loads((E / "closing-facts-87.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-87.txt").read_text(encoding="utf-8").split("\n") if "=" in line)


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def picked(name, needles):
    return [line.strip() for line in log(name).split("\n") if any(needle in line for needle in needles) and not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", line)]


copies = {"preview-87.txt": W / "tmp" / "r87_preview.txt", "lock-87.txt": W / "logs" / f"{LABEL}-lock.txt",
          "prelock-87.log": W / "logs" / f"{LABEL}-prelock.log", "anchors-87.txt": W / "tmp" / "r87-anchors.txt"}
optional = {"release-87.txt": W / "tmp" / f"{LABEL}-release.txt", "close-receipt-87.txt": W / "logs" / f"{LABEL}-release.log",
            "check-87.txt": W / "tmp" / "r87-check-real.txt"}
for name, source in {**copies, **optional}.items():
    if not source.exists():
        continue
    text = source.read_text(encoding="utf-8")
    assert not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", text), name
    shutil.copyfile(source, E / name)
for name in [p.name for p in (W / "tmp").iterdir() if re.match(r"^r87[a-z0-9_]*\.py$", p.name)]:
    shutil.copyfile(W / "tmp" / name, E / name)
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", log(f"{LABEL}-lock.txt")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(LOCKFULL, "%H:%M:%S")).total_seconds() / 60
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']} OPENED): 15-field sheet in ledger section 8 before code, 5 design decisions in archive part B, 3 sources in part C; no code changed.",
    "pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "RESULT"])),
    f"lock (masked copy): {log(f'{LABEL}-lock.txt').strip().splitlines()[0]}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]} — before file mtime {datetime.fromtimestamp((W / 'logs' / f'{LABEL}-model-before.txt').stat().st_mtime).strftime('%H:%M:%S')}.",
    f"inventory on {FACTS['prev']}: AD-06 baseline {FACTS['old_support']}; existing help/ticket/flag {FACTS['inventory']}.",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records {LABELS['AT']}, released {LABELS['RELEASE']} — held {held:.0f} minutes.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, IN_PROGRESS {FACTS['items']['tally'].get('IN_PROGRESS', 0)}.",
]
(E / "summary-lines-87.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines; held", f"{held:.0f}", "minutes")
