"""Run 83: copy evidence into $W/evidence/AD-58/ and write summary-lines-83.txt. Never reads the run token.
Usage: r83_evidence.py <repo> <W>"""
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-58"
LABEL = "AD-58d"
FACTS = json.loads((E / "closing-facts-83.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-83.txt").read_text(encoding="utf-8").split("\n") if "=" in line)


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def picked(name, needles):
    return [line.strip() for line in log(name).split("\n") if any(needle in line for needle in needles) and not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", line)]


copies = {"preview-83.txt": W / "tmp" / "r83_preview.txt", "lock-83.txt": W / "logs" / f"{LABEL}-lock.txt",
          "prelock-83.log": W / "logs" / f"{LABEL}-prelock.log", "anchors-83.txt": W / "tmp" / "r83-anchors.txt"}
optional = {"release-83.txt": W / "tmp" / f"{LABEL}-release.txt", "close-receipt-83.txt": W / "logs" / f"{LABEL}-release.log",
            "check-83.txt": W / "tmp" / "r83-check-real.txt"}
for name, source in {**copies, **optional}.items():
    if not source.exists():
        continue
    text = source.read_text(encoding="utf-8")
    assert not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", text), name
    shutil.copyfile(source, E / name)
for name in [p.name for p in (W / "tmp").iterdir() if re.match(r"^r83[a-z0-9_]*\.py$", p.name)]:
    shutil.copyfile(W / "tmp" / name, E / name)
CODE = FACTS["code"]
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
item = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S", CODE)
itemstat = git("show", "--shortstat", "--format=", CODE).strip()
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", log(f"{LABEL}-lock.txt")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(LOCKFULL, "%H:%M:%S")).total_seconds() / 60
D = FACTS["default"]
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']}): part-one quotes page (#/quotes, {CODE}) and Chromium journey (3 passed with browser_commercial.py, 18 screenshots, {FACTS['samples']} text samples, min contrast {FACTS['ratio']}).",
    "pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "RESULT"])),
    f"lock (masked copy): {log(f'{LABEL}-lock.txt').strip().splitlines()[0]}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]} — before file mtime {datetime.fromtimestamp((W / 'logs' / f'{LABEL}-model-before.txt').stat().st_mtime).strftime('%H:%M:%S')}.",
    f"item commit: {item} | {itemstat}",
    f"default suite on tree `{CODE}`: " + " | ".join(log(f"{LABEL}-default.log").split("\n")[:3] + [D["line"], f"pytest exit={D['exit']}", picked(f"{LABEL}-default.log", ["ended"])[0]]),
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records {LABELS['AT']}, released {LABELS['RELEASE']} — held {held:.0f} minutes.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}.",
    "visual inspection finding (client-sent-390-dark.png): a draft quote withdrawn before ever being sent (sent_at NULL) still appeared in the client contact's list because visible() and RLS filter state != 'draft' without checking sent_at IS NOT NULL — logged for fix before closing AD-58.",
]
(E / "summary-lines-83.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines; held", f"{held:.0f}", "minutes")
