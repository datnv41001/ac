"""Run 73, read-only: the facts of the final report, printed from the closing facts, the labels file and Git — nothing typed by hand.
Usage: r73_report_facts.py <W> <labels file> <records commit>"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

W, labels_path, HEAD = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
F = json.loads((W / "evidence" / "AD-19" / "closing-facts-73.json").read_text(encoding="utf-8"))
L = dict(line.split("=", 1) for line in labels_path.read_text(encoding="utf-8").split("\n") if "=" in line)
FR = F["full_run"]
C = FR["counts"]
FAILED = list(FR["failed"])
started = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-19a-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(L["RELEASE"], "%H:%M:%S") - datetime.strptime(started, "%H:%M:%S")).total_seconds() / 60


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


skipped = ", ".join(f"{a}:{b} ({n})" for a, b, n in FR["skipped_at"])
print("run: 73 | item: AD-19 | label: AD-19a")
print(f"lock taken {L['DAY']} {started} | records written {L['AT']} | released {L['RELEASE']} | held {held:.0f} minutes")
print(f"suite: tree {FR['tree']} | {FR['started']} to {FR['ended']} | {C['passed']} passed, {C['failed']} failed, {C['skipped']} skipped, {C.get('xfailed', 0)} xfailed, {C['subtests']} subtests | "
      f"{FR['seconds']:.2f} s by pytest | {FR['wall_seconds']} s by the clock ({FR['wall_minutes']} min) | exit {FR['exit']}")
print(f"summary line: {FR['summary']}")
print(f"failed ({len(FAILED)}): " + " ; ".join(FAILED))
print(f"new failures: {FR['new_failures']} | gone: {FR['gone']}")
print(f"skipped ({len(FR['skipped_at'])} lines): {skipped}")
old_path = W / "evidence" / "AD-55" / "full-run.json"
if old_path.exists():
    old = json.loads(old_path.read_text(encoding="utf-8"))
    oc = old["counts"]
    print(f"previous (AD-55): {oc['passed']} passed, {oc['failed']} failed, {oc['skipped']} skipped, {oc['subtests']} subtests | {old['wall_seconds']} s by the clock | "
          f"delta passed {C['passed'] - oc['passed']:+d}, failed {C['failed'] - oc['failed']:+d}, skipped {C['skipped'] - oc['skipped']:+d}")
print(f"counters {F['counters']} (lock, progressed, failed, no lock, since review 8, since review 32) | items {F['items']} | stage {F['stage']}")
print(f"modules {F['modules']}")
print(f"floor {F['floor']['passed']} passed, {F['floor']['skipped']} skipped, {F['floor']['subtests']} subtests | journeys {F['journeys']['passed']} passed in {F['journeys']['seconds']} s")
print(f"model calls used: {F['calls']['calls']['used']} | automation {F['app']}")
head = git("rev-parse", "--short=7", "HEAD")
print(f"HEAD {head} == records commit {HEAD}: {head == HEAD} | backup {(W / 'backup' / 'HEAD.txt').read_text(encoding='utf-8').strip()[:7]} | "
      f"ahead of origin/main {git('rev-list', '--count', 'origin/main..HEAD')} | tree clean: {git('status', '--porcelain') == ''}")
print("last 3 commits:")
for line in git("log", "-3", "--format=%h %s").split("\n"):
    print("  " + line[:230])
