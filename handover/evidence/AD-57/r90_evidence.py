"""Run 90: copy evidence into $W/evidence/AD-57/ and write summary-lines-90.txt. Never reads the run token.
Usage: r90_evidence.py <repo> <W>"""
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
LABEL = "AD-57d"
FACTS = json.loads((E / "closing-facts-90.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-90.txt").read_text(encoding="utf-8").split("\n") if "=" in line)


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def picked(name, needles):
    return [line.strip() for line in log(name).split("\n") if any(needle in line for needle in needles) and not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", line)]


copies = {
    "preview-90.txt": W / "tmp" / "r90_preview.txt",
    "lock-90.txt": W / "logs" / f"{LABEL}-lock.txt",
    "prelock-90.log": W / "logs" / f"{LABEL}-prelock.log",
    "window-probe-90.log": W / "logs" / f"{LABEL}-window-probe.log",
    "release-90.txt": W / "tmp" / f"{LABEL}-release.txt",
    "close-receipt-90.txt": W / "logs" / f"{LABEL}-release.log",
    "check-90.txt": W / "tmp" / "r90-check-real.txt",
    "seed-90.txt": W / "tmp" / "r90-seed-real.txt",
}
for name, source in copies.items():
    if not source.exists():
        continue
    text = source.read_text(encoding="utf-8", errors="replace")
    assert not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", text), name
    shutil.copyfile(source, E / name)
for name in [p.name for p in (W / "tmp").iterdir() if re.match(r"^r90[a-z0-9_]*\.py$", p.name)]:
    shutil.copyfile(W / "tmp" / name, E / name)
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
code_line = git("log", "-1", FACTS["code"], "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
fix_line = git("log", "-1", FACTS["fix"], "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", log(f"{LABEL}-lock.txt")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(LOCKFULL, "%H:%M:%S")).total_seconds() / 60
D, D1, D2 = FACTS["default"], FACTS["default_first"], FACTS["default_second"]
SH = FACTS["shots"]
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']} REVIEW 8 #11 + PART THREE UI): {code_line}",
    f"test-only fix: {fix_line}",
    "pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "RESULT"])),
    f"lock (masked copy): {log(f'{LABEL}-lock.txt').strip().splitlines()[0]}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]}",
    f"journey: {FACTS['journey']['runs']['journey_runs']} runs before the commit, {FACTS['journey']['runs']['journey_failed']} failed "
    f"({FACTS['journey']['runs']['page_failures']} page-side: runs {FACTS['journey']['page']}; {FACTS['journey']['runs']['test_failures']} test-side: runs {FACTS['journey']['test']}), "
    f"final {FACTS['journey']['final'][1]} passed ({FACTS['journey']['final'][4]}s); {SH['shots']} screenshots, {SH['readings']} readings at {SH['screen']} px light/dark, min contrast {SH['ratio']}.",
    f"default suite run 1 on {FACTS['code']} (clean tree): {D1[0]} failed / {D1[1]} passed / {D1[2]} skipped ({D1[4]}s) — {FACTS['red_test']}: a stamp one second beyond the window accepted (201) when the check crossed the next whole second.",
    f"probe (receiver clock pinned): refused before the next whole second, accepted from it; fix pins the receiver clock in the test; tests/test_webhooks.py on PG lab {FACTS['webhooks_lab'][1]} passed / {FACTS['webhooks_lab'][2]} skipped.",
    f"default suite run 2 on {FACTS['fix']} (clean tree, -rfEs): {FACTS['collected']} collected / {D2[1]} passed / {D2[2]} skipped ({D2[4]}s; this mode prints no subtest count, so it is not used for the floor).",
    f"default suite run 3 on {FACTS['fix']} (clean tree, the ledger's section-5 command -q -p no:cacheprovider): {FACTS['collected']} collected / {D['passed']} passed / {D['skipped']} skipped / {D['subtests']} subtests ({D['seconds']}s), floor unchanged.",
    f"fingerprint: {FACTS['fingerprint']} ({FACTS['fingerprint_count']} keys), unchanged (no Python under app/ nor migrations/ changed).",
    f"review 11: window runs 82..89, {FACTS['review_facts']['minutes_total']} minutes, {FACTS['review_facts']['productive_runs']} productive runs; review-8 counter reset; measured caps between consecutive ledger commits {FACTS['caps']}.",
    f"records commit: {head}",
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records {LABELS['AT']}, released {LABELS['RELEASE']} — held {held:.0f} minutes.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, IN_PROGRESS {FACTS['items']['tally'].get('IN_PROGRESS', 0)}.",
]
(E / "summary-lines-90.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines; held", f"{held:.0f}", "minutes")
