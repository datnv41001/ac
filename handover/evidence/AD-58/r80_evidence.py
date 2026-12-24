"""Run 80: copy the evidence of the run into its evidence folder and write the summary lines: the course of the run read from the
logs, the facts file, the labels and Git (nothing typed where a file holds it). The attempts of the session that left no log are
listed as such. The token of the run is never read here.
Usage: r80_evidence.py <repo> <W>"""
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-58"
LABEL = "AD-58a"
FACTS = json.loads((E / "closing-facts-80.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-80.txt").read_text(encoding="utf-8").split("\n") if "=" in line)


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def picked(name, needles):
    return [line.strip() for line in log(name).split("\n") if any(needle in line for needle in needles) and "token" not in line.lower()]


copies = {"preview-80.txt": W / "tmp" / "r80_preview.txt", "release-80.txt": W / "tmp" / f"{LABEL}-release.txt", "guard-80.log": W / "logs" / f"{LABEL}-guard.log",
          "seed-80.log": W / "logs" / f"{LABEL}-seed.log", "anchors-80.txt": W / "tmp" / "r80-anchors.txt", "lock-80.txt": W / "logs" / f"{LABEL}-lock.txt",
          "prelock-80.log": W / "logs" / f"{LABEL}-prelock.log"}
for name, source in copies.items():
    text = source.read_text(encoding="utf-8")
    assert not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", text), name
    shutil.copyfile(source, E / name)
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(re.search(r"started=\S+T(\d\d:\d\d:\d\d)", log(f"{LABEL}-lock.txt")).group(1), "%H:%M:%S")).total_seconds() / 60
shape = log(f"{LABEL}-shape.log")
NOW_PARTS, UNTERMINATED = re.findall(r" now \{[^}]*\}", shape), "unterminated': 0"
preview = (W / "tmp" / "r80_preview.txt").read_text(encoding="utf-8").split("\n")[0]
spot = (E / "spotcheck-80.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']}): an opening run — the sheet of fifteen fields in ledger section 8 before any code, seven design decisions in archive part B, "
    f"three sources in part C; no file under app/, migrations/ or tests/ touched; the default suite was not run again (the floor stays the measurement on tree `{FACTS['floor_code']}`).",
    f"pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "RESULT"])) ,
    f"lock (masked copy): {log(f'{LABEL}-lock.txt').strip().splitlines()[0]}",
    f"model calls: {picked(f'{LABEL}-model-before.txt', ['model calls'])[0]} | {picked(f'{LABEL}-model-after.txt', ['model calls'])[0].split(' (')[0]}",
    f"reading: the ledger read in full by a read-only agent ({FACTS['wrapped_lines']} wrapped lines); the anchors of the closing script printed from the real file before the first dry run (`anchors-80.txt`); "
    f"inventory on tree `{FACTS['prev']}` by command: {FACTS['inventory']['routes']} route and {FACTS['inventory']['tables']} table for quote, proposal, invoice, order, contract.",
    f"dry runs and the write: the preview of the real write reads «{preview}» ({FACTS['sheet_lines']} sheet lines, {FACTS['decisions']} decisions, {FACTS['sources']} sources, {len(FACTS['lessons'])} lessons); the phrases of the preview counted by script (`r80_check.py`): 0 mismatch after the expectations were corrected.",
    "attempts of the session that left no log of their own: (1) the first dry run stopped on a mistyped anchor («lượt 79» written for «lượt 78» in the «Lịch» row) and was corrected from the printed anchors; "
    "(2) the first phrase count carried expectations typed by hand — seven were wrong while the text was right, each occurrence was then printed and counted; "
    "(3) the closing library `$W/tmp/run_close.py` computed the problems of the archive rows and never added them, so «problems 0» had never covered the run table, the decisions and the sources — found when an unregistered number of a decision row passed; one line added; "
    "(4) the first seeded proof reported one number of three because two seeds stood inside the 24-character window of an allowed shape (the date of a row, the marker of a lesson); the seeds were moved;",
    f"seeded proof on the committed files (`r80_seed2.py`): {log(f'{LABEL}-seed.log').strip().splitlines()[0]} — one per file.",
    f"guard before the records commit (exit 0): " + " | ".join(line.strip() for line in log(f"{LABEL}-guard.log").split("\n") if line.strip())
    + " | the guard's own line about its secret scan is missing from the kept log because the log was written through a filter that drops every line holding the word «token»; the same two assertions were measured again on the committed diff: " + log(f"{LABEL}-diffscan.log").strip(),
    f"shape check: {len(NOW_PARTS)} files, {sum(1 for part in NOW_PARTS if UNTERMINATED in part)} without an unterminated row; the new archive row has six cells.",
    f"spot check (`r80_spotcheck.py`): {spot} — on its third run: the first run failed four checks and the second one, all of the check script itself (a prefix compared without the full stop the opening adds, a script named once where two were expected, the diff header counted as a removed line, a log that prints both the HEAD and the current column).",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"backup: {picked(f'{LABEL}-release.log', ['backup holds'])[0]}",
    f"release: " + " | ".join(picked(f"{LABEL}-release.log", ["khóa trước khi nhả", "nhả khóa lúc", "run-status sau đó", "tệp lab/RUN.lock", "tiến trình pytest"])),
    f"token scan: {log(f'{LABEL}-token-scan.log').strip().splitlines()[-1]}",
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({re.search(r'started=\S+T(\d\d:\d\d:\d\d)', log(f'{LABEL}-lock.txt')).group(1)}), records written {LABELS['AT']}, released {LABELS['RELEASE']} on {FACTS['day']} — the lock held {held:.0f} minutes; {FACTS['gap']} minutes after the release of the run before.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, OPEN {FACTS['items']['tally']['OPEN']}, IN_PROGRESS {FACTS['items']['tally']['IN_PROGRESS']}, BLOCKED {FACTS['items']['tally']['BLOCKED-OWNER']}.",
    "cost: no model call, no provider call, nothing outside the lab; the app still reports the schedule paused (`enabled` 0) while the run was activated — the seventh run in a row; reported to the owner, no schedule created.",
]
(E / "summary-lines-80.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines;", len(copies), "files copied; held", f"{held:.0f}", "minutes")
