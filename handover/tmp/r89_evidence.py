"""Run 89: copy evidence into $W/evidence/AD-57/ and write summary-lines-89.txt. Never reads the run token.
Usage: r89_evidence.py <repo> <W>"""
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
LABEL = "AD-57c"
FACTS = json.loads((E / "closing-facts-89.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-89.txt").read_text(encoding="utf-8").split("\n") if "=" in line)


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def picked(name, needles):
    return [line.strip() for line in log(name).split("\n") if any(needle in line for needle in needles) and not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", line)]


copies = {
    "preview-89.txt": W / "tmp" / "r89_preview.txt",
    "lock-89.txt": W / "logs" / f"{LABEL}-lock.txt",
    "prelock-89.log": W / "logs" / f"{LABEL}-prelock.log",
    "widths-89.log": W / "logs" / f"{LABEL}-widths.log",
    "mutate-89.log": W / "logs" / f"{LABEL}-mutate.log",
    "release-89.txt": W / "tmp" / f"{LABEL}-release.txt",
    "close-receipt-89.txt": W / "logs" / f"{LABEL}-release.log",
    "check-89.txt": W / "tmp" / "r89-check-real.txt",
}
for name, source in copies.items():
    if not source.exists():
        continue
    text = source.read_text(encoding="utf-8")
    assert not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", text), name
    shutil.copyfile(source, E / name)
for name in [p.name for p in (W / "tmp").iterdir() if re.match(r"^r89[a-z0-9_]*\.py$", p.name)]:
    shutil.copyfile(W / "tmp" / name, E / name)
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
code_line = git("log", "-1", FACTS["code"], "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", log(f"{LABEL}-lock.txt")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(LOCKFULL, "%H:%M:%S")).total_seconds() / 60
D = FACTS["default"]
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']} PART TWO CODE): {code_line}",
    "pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "RESULT"])),
    f"lock (masked copy): {log(f'{LABEL}-lock.txt').strip().splitlines()[0]}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]}",
    f"tests: red 3/4 -> SQLite 12 passed / 14 skipped -> PG lab 26 passed (0 failed); 4/4 mutations killed; 11 varchar widths ok; inventory 1 passed; default suite {FACTS['collected']} collected / {D['passed']} passed / {D['skipped']} skipped / {D['subtests']} subtests ({D['seconds']}s).",
    f"fingerprint: {FACTS['fingerprint']} ({FACTS['fingerprint_count']} keys, after {FACTS['fingerprint_before']}); support_versions=[1, 2, 3].",
    f"records commit: {head}",
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records {LABELS['AT']}, released {LABELS['RELEASE']} — held {held:.0f} minutes.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, IN_PROGRESS {FACTS['items']['tally'].get('IN_PROGRESS', 0)}.",
]
(E / "summary-lines-89.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines; held", f"{held:.0f}", "minutes")
