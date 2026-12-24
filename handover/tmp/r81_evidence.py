"""Run 81: copy the evidence of the run into its evidence folder and write the summary lines: the course of the run read from the
logs, the facts file, the labels and Git (nothing typed where a file holds it). The attempts of the session that left no log are
listed as such. The token of the run is never read here.
Usage: r81_evidence.py <repo> <W>"""
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-58"
LABEL = "AD-58b"
FACTS = json.loads((E / "closing-facts-81.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-81.txt").read_text(encoding="utf-8").split("\n") if "=" in line)


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def picked(name, needles):
    """The lines holding a needle, without any line that holds a token value (a line that only names the token of this run is kept)."""
    return [line.strip() for line in log(name).split("\n") if any(needle in line for needle in needles) and not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", line)]


def unique(lines):
    return list(dict.fromkeys(lines))


copies = {"preview-81.txt": W / "tmp" / "r81_preview.txt", "release-81.txt": W / "tmp" / f"{LABEL}-release.txt", "lock-81.txt": W / "logs" / f"{LABEL}-lock.txt",
          "prelock-81.log": W / "logs" / f"{LABEL}-prelock.log", "anchors-81.txt": W / "tmp" / "r81-anchors.txt", "anchors2-81.txt": W / "tmp" / "r81-anchors2.txt",
          "facts-81.txt": W / "tmp" / "r81-facts.txt", "check-81.txt": W / "tmp" / "r81-check-real.txt", "seed-81.log": W / "tmp" / "r81-check-seeded.txt",
          "close-receipt-81.txt": W / "logs" / f"{LABEL}-release.log", "diffpreview-81.txt": W / "tmp" / "r81-diffpreview.txt"}
for name, source in copies.items():
    text = source.read_text(encoding="utf-8")
    assert not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", text), name
    shutil.copyfile(source, E / name)
for name in ("r81.py", "r81_check.py", "r81_seed.py", "r81_spotcheck.py", "r81_labels.py", "r81_facts.py", "r81_anchors.py", "r81_anchors2.py", "r81_widths.py",
             "r81_sheet.py", "r81_diffpreview.py", "r81_read.py", "r81_read2.py", "r81_evidence.py"):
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
preview = (W / "tmp" / "r81_preview.txt").read_text(encoding="utf-8").split("\n")[0]
spot = (E / "spotcheck-81.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
check = (W / "tmp" / "r81-check-real.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
seed = (W / "tmp" / "r81-check-seeded.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
same = (W / "tmp" / "r81-diffpreview.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
LOGS = [line for line in (W / "tmp" / "r81-facts.txt").read_text(encoding="utf-8").split("\n") if line.startswith("LOG ")]
D = FACTS["default"]
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']}): a code run — part one of AD-58 (service catalog, quotes with versioned lines, the client's order by digest, the statement of work "
    f"a staff member writes from the order); the sheet was amended in three fields BEFORE any code (`r81_sheet.py`, tag r81s: {(W / 'tmp' / 'r81s_preview.txt').read_text(encoding='utf-8').split(chr(10))[0]}).",
    f"pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "RESULT"])),
    f"lock (masked copy): {log(f'{LABEL}-lock.txt').strip().splitlines()[0]}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]} — the before file of this run was overwritten by a slip of the session: `r70_model_after.py <out>` writes to the path "
    f"given to it, and the before file was given to it at {picked(f'{LABEL}-model-after.txt', ['measured at'])[0].split('measured at ')[1][:8]}; it now holds this same later measurement instead of the one taken before the lock. "
    f"The count before the lock (0: the model container is not running, so no call was possible) is known from the session record and from the after file, not from a file of its own.",
    f"reading: the ledger read in full by a read-only agent ({FACTS['wrapped'] if 'wrapped' in FACTS else FACTS['lines_read']} non-empty lines of the wrapped copy); the rows the closing script edits were printed "
    f"from the real file before the first dry run (`anchors-81.txt`, `anchors2-81.txt`); the measured facts of the run printed by `r81_facts.py` (`facts-81.txt`).",
    "logs of the run (mtime, verdict, marks), read by `r81_facts.py`:",
    *["    " + line for line in LOGS],
    f"fingerprint: " + " | ".join(unique(picked(f"{LABEL}-lock-check-1.log", ["RESULT"]) + [f"append at {FACTS['appends'][0]}"] + picked(f"{LABEL}-lock-check-2.log", ["RESULT"])
                                  + picked(f"{LABEL}-lab-migrate-1.log", ["RESULT", "schema version"]))),
    f"default suite on tree `{CODE}`: " + " | ".join(log(f"{LABEL}-default.log").split("\n")[:3] + [D["line"], f"pytest exit={D['exit']}", picked(f"{LABEL}-default.log", ["ended"])[0]]),
    f"item commit: {item} | {itemstat} — committed before the guard; the tree then held only the ledger (the sheet amendment of this run).",
    "attempts of the session that left no log of their own: (1) five dry runs before «problems 0» — four stopped on errors of the closing script itself (the name of the append log, "
    "the line of the default log that names the uncommitted file, a fact registered under another name, two regex groups joined without their separator); "
    "(2) before the first dry run the script was read again and four slips were corrected (a stray character in field 10, a space before a comma in field 15, braces in a route path, a count of triggers that was not measured); "
    "(3) the phrase check needed three runs — the first two failed on the check script itself (the third cell missing from an expected counter row, the archive lines counted together with the lessons, "
    "a phrase listed as gone that is the new counter row of progressed runs, the notes of the two review counters); (4) the spot check needed three runs (the SQLite passed count compared with the default suite's, "
    "the tail of the floor row taken from a sentence that exists only in the new row, then a count of the old head phrase that the new row turns into «Trước đó»); (5) one probe printed nothing useful "
    "because backticks inside a shell string were run as commands — the same two facts are checked inside the script files; (6) the model-before file was overwritten at the end of the run "
    "(the tool that writes the after count takes the output path as its first argument, and the before file was given to it): the pre-lock measurement lost its own file, the count did not change.",
    f"the preview of the real write reads «{preview}»; it was read in full as the dry run ({same}).",
    f"phrase check (`r81_check.py`) on the real preview: {check} — proven on a copy with three seeded errors (`r81_seed.py`): {seed}.",
    f"guard before the records commit (exit 0, kept whole): " + " | ".join(line.strip() for line in (E / "guard-81.log").read_text(encoding="utf-8").split("\n") if line.strip()),
    f"shape check at HEAD: {len(NOW_PARTS)} files, {sum(1 for part in NOW_PARTS if UNTERMINATED in part)} without an unterminated row; before the commit the tool reported the new archive row with six cells.",
    f"spot check (`r81_spotcheck.py`): {spot}",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"backup: {picked(f'{LABEL}-release.log', ['backup holds'])[0]}",
    f"release: " + " | ".join(picked(f"{LABEL}-release.log", ["khóa trước khi nhả", "khớp token trong tệp khóa", "nhả khóa lúc", "run-status sau đó", "tệp lab/RUN.lock", "tiến trình pytest"])),
    f"token scan: {log(f'{LABEL}-token-scan.log').strip().splitlines()[-1]}",
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records written {LABELS['AT']}, released {LABELS['RELEASE']} on {FACTS['day']} — the lock held {held:.0f} minutes.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, OPEN {FACTS['items']['tally']['OPEN']}, "
    f"IN_PROGRESS {FACTS['items']['tally']['IN_PROGRESS']}, BLOCKED {FACTS['items']['tally']['BLOCKED-OWNER']}.",
    "cost: no model call, no provider call, nothing outside the lab; the app still reports the schedule paused (`enabled` 0) while the run was activated — the eighth run in a row; reported to the owner, no schedule created.",
]
(E / "summary-lines-81.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines;", len(copies), "files copied; held", f"{held:.0f}", "minutes")
