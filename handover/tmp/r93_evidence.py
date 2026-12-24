"""Run 93: copy evidence into $W/evidence/AD-60/ and write summary-lines-93.txt.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r93_evidence.py <repo> <W>"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
E.mkdir(parents=True, exist_ok=True)
LABEL = "AD-60b"
FACTS = json.loads((E / "closing-facts-93.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-93.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
begin = (W / "logs" / f"{LABEL}-run-begin.out").read_text(encoding="utf-8", errors="replace")
secret = re.search(r"token=(\S+)", begin).group(1)
assert len(secret) >= 12


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")


def picked(name, needles):
    return [line.strip() for line in log(name).split("\n") if any(needle in line for needle in needles)]


copies = {
    "preview-93.txt": W / "tmp" / "r93_preview.txt", "lock-93.txt": W / "logs" / f"{LABEL}-lock.txt",
    "prelock-93.log": W / "logs" / f"{LABEL}-prelock.log", "release-93.txt": W / "tmp" / "r93-release.txt",
    "shape-records-93.log": W / "logs" / f"{LABEL}-shape.log",
    "red-93.log": W / "logs" / f"{LABEL}-red.log", "sqlite-93.log": W / "logs" / f"{LABEL}-sqlite-5.log",
    "lab-93.log": W / "logs" / f"{LABEL}-lab-4.log", "mutate-93.log": W / "logs" / f"{LABEL}-mutate.log",
    "widths-93.log": W / "logs" / f"{LABEL}-widths.log", "inventory-93.log": W / "logs" / f"{LABEL}-inventory.log",
    "lab-reinstall-93.log": W / "logs" / f"{LABEL}-lab-reinstall.log",
    "fingerprint-append-93.log": W / "logs" / f"{LABEL}-fingerprint-append.log",
    "fingerprint-append-2-93.log": W / "logs" / f"{LABEL}-fingerprint-append-2.log",
    "lab-migrate-93.log": W / "logs" / f"{LABEL}-lab-migrate.log", "lab-migrate-2-93.log": W / "logs" / f"{LABEL}-lab-migrate-2.log",
    "lab-versions-93.log": W / "logs" / f"{LABEL}-lab-versions.log", "default-93.log": W / "logs" / f"{LABEL}-default.log",
    "crosscheck-93.log": W / "logs" / f"{LABEL}-crosscheck.log", "ruff-93.log": W / "logs" / f"{LABEL}-ruff.log",
    "model-after-93.txt": W / "logs" / f"{LABEL}-model-after.txt", "r93-write-93.log": W / "logs" / f"{LABEL}-r93-write.log",
}
copied = 0
for name, source in copies.items():
    assert source.exists(), name
    data = source.read_bytes()
    assert secret.encode() not in data and not re.search(rb"token[=:\s\"']+[0-9a-f]{16,}", data), name
    assert not re.search(rb"(?i)bearer |password|postgres(ql)?://", data), name
    (E / name).write_bytes(data)
    copied += 1
for path in sorted((W / "tmp").iterdir()):
    if re.match(r"^r93[a-z0-9_]*\.py$", path.name):
        data = path.read_bytes()
        assert secret.encode() not in data, path.name
        (E / path.name).write_bytes(data)
        copied += 1
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
lockline = log(f"{LABEL}-lock.txt").strip().splitlines()[0]
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", lockline).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(LOCKFULL, "%H:%M:%S")).total_seconds() / 60
D, CC = FACTS["default"], FACTS["code_counts"]
SPOT = (E / "spotcheck-93.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 51 ok, 0 failed", SPOT
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']} IN_PROGRESS): code of AD-60 part one (research list and shortlist of a handed-over brief) committed `{FACTS['code']}` "
    f"({len(FACTS['files'])} files, +{FACTS['insertions']}): tables `influence_prospects` and `influence_prospect_decisions`, migration influence v2, {CC['routes']} routes, "
    f"{CC['policies']} policies, {CC['functions']} trigger functions, {CC['guards']} SQLite guards, {CC['test_funcs']} test functions; records `{head}`.",
    "pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "lock:", "backup ", "fingerprint:"])),
    f"lock (masked copy): {lockline}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]} — after file written {datetime.fromtimestamp((W / 'logs' / f'{LABEL}-model-after.txt').stat().st_mtime).strftime('%H:%M:%S')}.",
    f"tests: red on old code {FACTS['red'][0]} failed / {FACTS['red'][2]} skipped ({FACTS['red'][4]} s); SQLite {FACTS['sqlite'][1]} passed / {FACTS['sqlite'][2]} skipped ({FACTS['sqlite'][4]} s); "
    f"PostgreSQL lab {FACTS['lab'][1]} passed ({FACTS['lab'][4]} s); mutations {FACTS['mutations_killed']} of {FACTS['mutations']} killed; varchar widths ok {FACTS['widths']}, 0 narrow; inventory 1 passed; ruff clean.",
    f"default suite on the clean tree `{FACTS['code']}`: {FACTS['collected']} collected, {D['passed']} passed, {D['skipped']} skipped, {FACTS['subtests']} subtests, {D['seconds']} s, exit {D['exit']}, ended {D['ended']}.",
    f"fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys) appended at {FACTS['append_at']} before the second migrate; `{FACTS['fingerprint_first']}` ({FACTS['fingerprint_count'] - 1} keys) at {FACTS['append1']} before the first; before them `{FACTS['fingerprint_before']}`.",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records {LABELS['AT']}, released {LABELS['RELEASE']} — held {held:.0f} minutes (past the two-hour mark: the turn stood still from about 12:10 to 13:32 while three scheduled activations arrived; {FACTS['tally_delta']} BUSY lines folded).",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, IN_PROGRESS {FACTS['items']['tally'].get('IN_PROGRESS', 0)}, OPEN {FACTS['items']['tally'].get('OPEN', 0)}.",
    "checks: spot check 51 ok; guard clean; token scan clean; code cross-check 14 of 14; NOT run in this run: the counting phrase check and the seed proof of the preview (closed under the two-hour rule); owed: the SQLite arm injects failures on 4 of 5 except branches (the decision branch is lab-only).",
]
assert not any(secret in line for line in out)
(E / "summary-lines-93.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines; held", f"{held:.0f}", "minutes;", copied, "files copied")
