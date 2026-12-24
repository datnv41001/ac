"""Run 91: copy evidence into $W/evidence/AD-57/ and write summary-lines-91.txt. Never reads the run token.
Usage: r91_evidence.py <repo> <W>"""
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-57"
LABEL = "AD-57e"
FACTS = json.loads((E / "closing-facts-91.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-91.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
TOKEN = re.compile(r"token[=:\s\"']+[0-9a-f]{16,}")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def picked(name, needles):
    return [line.strip() for line in log(name).split("\n") if any(needle in line for needle in needles) and not TOKEN.search(line)]


copies = {
    "preview-91.txt": W / "tmp" / "r91_preview.txt",
    "lock-91.txt": W / "logs" / f"{LABEL}-lock.txt",
    "prelock-91.log": W / "logs" / f"{LABEL}-prelock.log",
    "release-91.txt": W / "tmp" / f"{LABEL}-release.txt",
    "check-91.txt": W / "tmp" / "r91-check-real.txt",
    "seed-91.txt": W / "tmp" / "r91-seed.txt",
}
for name in ("sqlite", "lab", "journey", "journey-desk", "ruff", "shape", "shape-records"):
    copies[f"{name}-91.log"] = W / "logs" / f"{LABEL}-{name}.log"
for name, source in copies.items():
    text = source.read_text(encoding="utf-8", errors="replace")
    assert not TOKEN.search(text), name
    shutil.copyfile(source, E / name)
for name in [p.name for p in (W / "tmp").iterdir() if re.match(r"^r91[a-z0-9_]*\.py$", p.name)]:
    shutil.copyfile(W / "tmp" / name, E / name)
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
code_line = git("log", "-1", FACTS["code"], "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
fix_line = git("log", "-1", FACTS["docfix"], "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", log(f"{LABEL}-lock.txt")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(LOCKFULL, "%H:%M:%S")).total_seconds() / 60
SQL, LAB, JOUR, DESK, FL = FACTS["sqlite"], FACTS["lab"], FACTS["journey"], FACTS["journey_desk"], FACTS["floor"]
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']} CLOSED AT L3 IN LAB, documents only): {code_line}",
    f"wording fix of the module document: {fix_line}",
    "pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "RESULT"])),
    f"lock (masked copy): {log(f'{LABEL}-lock.txt').strip().splitlines()[0]}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]}",
    f"module document: {FACTS['doc_sections']} sections; {FACTS['names'][0]}/{FACTS['names'][1]} backticked names matched against the repository by script (r91_docnames.py); "
    f"SAA-09 rows updated in docs/IMPLEMENTATION_STATUS.md and docs/PR9-TRACEABILITY.md; acceptance counters untouched.",
    f"field-10 criteria cross-checked by command (r91_crosscheck.py): {FACTS['cross'][0]}/{FACTS['cross'][1]} checks ok — static needles in the test files, mutation logs of runs 88 and 89, and the re-run logs below.",
    f"re-run on the documents-only tree: SQLite {SQL[1]} passed / {SQL[2]} skipped ({SQL[4]}s); PostgreSQL lab {LAB[1]} passed ({LAB[4]}s); Chromium AD-57 journey {JOUR[1]} passed ({JOUR[4]}s), AD-06 journey {DESK[1]} passed ({DESK[4]}s); ruff clean.",
    f"default suite NOT re-run: code identical to `{FACTS['floor_commit']}` (the commit of the recorded floor {FL[0]} collected / {FL[1]} passed / {FL[2]} skipped / {FL[3]} subtests, measured at run 90).",
    f"fingerprint: {FACTS['fingerprint']} ({FACTS['fingerprint_count']} keys), unchanged (no Python under app/ nor migrations/ changed).",
    f"records commit: {head}",
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records {LABELS['AT']}, released {LABELS['RELEASE']} — held {held:.0f} minutes; no BUSY activation during the run.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, IN_PROGRESS {FACTS['items']['tally'].get('IN_PROGRESS', 0)}.",
    "next: run 92 opens AD-60 by a 15-field sheet in ledger section 8 before any code (model r87.py / r80.py); then AD-59, AD-61; review 8 #12 at run 98; 32-run review at run 97.",
]
(E / "summary-lines-91.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines; held", f"{held:.0f}", "minutes")
