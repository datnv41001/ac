"""Run 82: copy the evidence of the run into its evidence folder and write the summary lines: the course of the run read from the
logs, the facts file, the labels and Git (nothing typed where a file holds it). The attempts of the session that left no log are
listed as such. The token of the run is never read here.
Usage: r82_evidence.py <repo> <W>"""
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-58"
LABEL = "AD-58c"
FACTS = json.loads((E / "closing-facts-82.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-82.txt").read_text(encoding="utf-8").split("\n") if "=" in line)


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def picked(name, needles):
    """The lines holding a needle, without any line that holds a token value (a line that only names the token of this run is kept)."""
    return [line.strip() for line in log(name).split("\n") if any(needle in line for needle in needles) and not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", line)]


def unique(lines):
    return list(dict.fromkeys(lines))


copies = {"preview-82.txt": W / "tmp" / "r82_preview.txt", "lock-82.txt": W / "logs" / f"{LABEL}-lock.txt", "prelock-82.log": W / "logs" / f"{LABEL}-prelock.log",
          "anchors-82.txt": W / "tmp" / "r82-anchors.txt", "rows-lab-82.txt": W / "tmp" / "r82-rows-lab.txt", "mutation-82.log": W / "logs" / f"{LABEL}-mutation-summary.log"}
optional = {"release-82.txt": W / "tmp" / f"{LABEL}-release.txt", "close-receipt-82.txt": W / "logs" / f"{LABEL}-release.log", "check-82.txt": W / "tmp" / "r82-check-real.txt"}
for name, source in {**copies, **optional}.items():
    if not source.exists():
        continue
    text = source.read_text(encoding="utf-8")
    assert not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", text), name
    shutil.copyfile(source, E / name)
for name in [p.name for p in (W / "tmp").iterdir() if re.match(r"^r82[a-z0-9_]*\.py$", p.name)]:
    shutil.copyfile(W / "tmp" / name, E / name)
CODE = FACTS["code"]
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
item = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S", CODE)
itemstat = git("show", "--shortstat", "--format=", CODE).strip()
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", log(f"{LABEL}-lock.txt")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(LOCKFULL, "%H:%M:%S")).total_seconds() / 60
shape = log(f"{LABEL}-shape.log")
NOW_PARTS, UNTERMINATED = re.findall(r" now \{[^}]*\}", shape), "unterminated': 0"
preview = (W / "tmp" / "r82_preview.txt").read_text(encoding="utf-8").split("\n")[0]
spot = (E / "spotcheck-82.txt").read_text(encoding="utf-8").strip().split("\n")[-1] if (E / "spotcheck-82.txt").exists() else "not yet"
check = (W / "tmp" / "r82-check-real.txt").read_text(encoding="utf-8").strip().split("\n")[-1] if (W / "tmp" / "r82-check-real.txt").exists() else "not yet"
D, RV, RED, LAB = FACTS["default"], FACTS["review_facts"], FACTS["red"], FACTS["lab"]
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']}): a review run — management review {FACTS['review']['review_no']} written at the head of the run after eight productive runs "
    f"(runs {RV['rows_since_review9'][0]['day']} {RV['rows_since_review9'][0]['start']} to {RV['rows_since_review9'][-1]['day']} {RV['rows_since_review9'][-1]['start']}, {RV['minutes_total']} minutes with the lock, no failed or lock-less run in between); the numbers of the archive rows re-checked by script "
    f"({FACTS['recheck'][0]} test counts, {FACTS['recheck'][1]} of rows written before run 80, 0 wrong); then the item work of AD-58: the rival-insertion tests field 11 asks for, with two minimal fixes; the sheet was amended in two fields BEFORE the code (`r82_sheet.py`, tag r82s).",
    f"pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "RESULT"])),
    f"lock (masked copy): {log(f'{LABEL}-lock.txt').strip().splitlines()[0]}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]} — the before file of this run was written at {datetime.fromtimestamp((W / 'logs' / f'{LABEL}-model-before.txt').stat().st_mtime).strftime('%H:%M:%S')} and not touched again.",
    f"reading: the ledger read in full by a read-only agent ({sum(1 for r in (W / 'tmp' / 'r82-ledger-wrap.txt').read_text(encoding='utf-8').split(chr(10)) if r.strip())} non-empty lines of the wrapped copy); three stale rows of section 0 found by the reader and corrected in the records commit "
    f"(`rows-lab-82.txt` holds them and the version tables of the lab read by command); the anchors of the closing script printed from the real file before the first dry run (`anchors-82.txt`).",
    "logs of the run (mtime, verdict):",
    *[f"    {name}: {datetime.fromtimestamp((W / 'logs' / name).stat().st_mtime).strftime('%H:%M:%S')} | " + (next((part for part in reversed(log(name).split(chr(10))) if re.search(r'\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s', part)), log(name).strip().splitlines()[-1])[:120] if log(name).strip() else 'empty') for name in (
        f"{LABEL}-rival-red-sqlite.log", f"{LABEL}-rival-red2-sqlite.log", f"{LABEL}-rival1-sqlite.log", f"{LABEL}-rival2-sqlite.log", f"{LABEL}-rival3-sqlite.log", f"{LABEL}-rival1-lab.log",
        f"{LABEL}-ruff-1.log", f"{LABEL}-lock-check-1.log", f"{LABEL}-lock-check-2.log", f"{LABEL}-lab-migrate-1.log", f"{LABEL}-default.log")],
    "red runs and what they showed: (1) a command without the interpreter variable: nothing ran (exit 127); (2) both new tests failed on their own setup (the role typed «Editor» for «editor»); "
    "(3) on the old code the rival test failed where the first write of a quote stands outside the block that catches a lost race (a real defect: a server error instead of 409), while the test of a value of spaces alone PASSED on the old code — "
    "the models strip whitespace, so the defect announced from reading the field definitions did not exist and the claim was withdrawn in the same run; (4) after the fix a decline that comes second answered 200 on SQLite: the SQLite mirror lacked the rule that keeps a closed quote; "
    "(5) green on SQLite, green on the lab at the first run.",
    f"mutations (`r82_mutate.py`, in the file and reverted, each with its own log `AD-58c-mut-N.log`): " + log(f"{LABEL}-mutation-summary.log").strip().splitlines()[-1],
    f"default suite on tree `{CODE}`: " + " | ".join(log(f"{LABEL}-default.log").split("\n")[:3] + [D["line"], f"pytest exit={D['exit']}", picked(f"{LABEL}-default.log", ["ended"])[0]]),
    f"item commit: {item} | {itemstat} — committed before the guard; the tree then held only the ledger (the sheet amendment of this run).",
    "attempts of the session that left no log of their own: (1) the review-facts script stopped once on the sheet of an item that lives in the ledger, not in the archive (corrected); (2) the first re-check of the archive did not split old rows from new ones (two small edits); "
    "(3) the closing script was read once before its first dry run and three slips were corrected (a meaningless assertion, corner brackets in a lesson, a growth assertion written for the old rule); (4) one probe of the request models was run as a shell one-liner and failed on its own quoting; the test answered the question instead.",
    f"the preview of the real write reads «{preview}».",
    f"phrase check (`r82_check.py`) on the real preview: {check}",
    f"guard before the records commit (exit 0, kept whole): " + " | ".join(line.strip() for line in (E / "guard-82.log").read_text(encoding="utf-8").split("\n") if line.strip()),
    f"shape check at HEAD: {len(NOW_PARTS)} files, {sum(1 for part in NOW_PARTS if UNTERMINATED in part)} without an unterminated row.",
    f"spot check (`r82_spotcheck.py`): {spot}",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"backup: {picked(f'{LABEL}-release.log', ['backup holds'])[0] if (W / 'logs' / f'{LABEL}-release.log').exists() else 'not yet'}",
    f"release: " + " | ".join(picked(f"{LABEL}-release.log", ["khóa trước khi nhả", "khớp token trong tệp khóa", "nhả khóa lúc", "run-status sau đó", "tệp lab/RUN.lock", "tiến trình pytest"])) if (W / "logs" / f"{LABEL}-release.log").exists() else "release: not yet",
    f"token scan: {log(f'{LABEL}-token-scan.log').strip().splitlines()[-1] if (W / 'logs' / f'{LABEL}-token-scan.log').exists() else 'not yet'}",
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records written {LABELS['AT']}, released {LABELS['RELEASE']} on {FACTS['day']} — the lock held {held:.0f} minutes.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, OPEN {FACTS['items']['tally']['OPEN']}, "
    f"IN_PROGRESS {FACTS['items']['tally']['IN_PROGRESS']}, BLOCKED {FACTS['items']['tally']['BLOCKED-OWNER']}.",
    "cost: no model call, no provider call, nothing outside the lab; the app still reports the schedule paused (`enabled` 0) while the run was activated — the ninth run in a row; reported to the owner, no schedule created.",
]
(E / "summary-lines-82.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines;", len(copies) + len(optional), "files at most copied; held", f"{held:.0f}", "minutes")
