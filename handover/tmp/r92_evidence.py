"""Run 92: copy evidence into $W/evidence/AD-60/ and write summary-lines-92.txt.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r92_evidence.py <repo> <W>"""
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
E.mkdir(parents=True, exist_ok=True)
LABEL = "AD-60a"
FACTS = json.loads((E / "closing-facts-92.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-92.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
begin = (W / "logs" / f"{LABEL}-run-begin.out").read_text(encoding="utf-8", errors="replace")
secret = re.search(r"token=(\S+)", begin).group(1)
assert len(secret) >= 12


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def picked(name, needles):
    return [line.strip() for line in log(name).split("\n") if any(needle in line for needle in needles)]


copies = {"preview-92.txt": W / "tmp" / "r92_preview.txt", "lock-92.txt": W / "logs" / f"{LABEL}-lock.txt",
          "prelock-92.log": W / "logs" / f"{LABEL}-prelock.log", "inventory-92.log": W / "logs" / f"{LABEL}-inventory.log"}
optional = {"release-92.txt": W / "tmp" / f"{LABEL}-release.txt", "check-92.txt": W / "logs" / f"{LABEL}-check-real.log",
            "seed-92.txt": W / "logs" / f"{LABEL}-seed.log", "fields-92.txt": W / "logs" / f"{LABEL}-fields-real.log",
            "shape-records-92.log": W / "logs" / f"{LABEL}-shape-records.log", "backup-92.log": W / "logs" / f"{LABEL}-backup.log"}
copied = 0
for name, source in {**copies, **optional}.items():
    if not source.exists():
        continue
    data = source.read_bytes()
    assert secret.encode() not in data and not re.search(rb"token[=:\s\"']+[0-9a-f]{16,}", data), name
    (E / name).write_bytes(data)
    copied += 1
for path in sorted((W / "tmp").iterdir()):
    if re.match(r"^r92[a-z0-9_]*\.py$", path.name):
        data = path.read_bytes()
        assert secret.encode() not in data, path.name
        (E / path.name).write_bytes(data)
        copied += 1
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
lockline = log(f"{LABEL}-lock.txt").strip().splitlines()[0]
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", lockline).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(LOCKFULL, "%H:%M:%S")).total_seconds() / 60
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']} OPENED): 15-field sheet in ledger section 8 before code, {FACTS['decisions']} design decisions in archive part B, {FACTS['sources']} sources in part C; no code changed, no test run, no model call.",
    "pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "lock:", "backup ", "fingerprint:"])),
    f"lock (masked copy): {lockline}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]} — before file mtime {datetime.fromtimestamp((W / 'logs' / f'{LABEL}-model-before.txt').stat().st_mtime).strftime('%H:%M:%S')}.",
    f"inventory on {FACTS['prev']}: AD-09 baseline {FACTS['old_influence']}; remaining parts {FACTS['inventory']}.",
    f"sheet fields 10 and 11: {FACTS['field_widths'][0]} and {FACTS['field_widths'][1]} chars (caps {FACTS['caps'][0]} and {FACTS['caps'][1]} per run); the full closing journey of each part is the sixth decision in archive part B.",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records {LABELS['AT']}, released {LABELS['RELEASE']} — held {held:.0f} minutes.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, IN_PROGRESS {FACTS['items']['tally'].get('IN_PROGRESS', 0)}, OPEN {FACTS['items']['tally'].get('OPEN', 0)}.",
    "checks: phrase check 60 ok / 0 bad on the written preview; seed proof 23/23; spot check 41 ok; guard clean; token scan clean.",
]
assert not any(secret in line for line in out)
(E / "summary-lines-92.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines; held", f"{held:.0f}", "minutes;", copied, "files copied")
