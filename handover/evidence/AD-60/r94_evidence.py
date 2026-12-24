"""Run 94: copy evidence into $W/evidence/AD-60/ and write summary-lines-94.txt.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r94_evidence.py <repo> <W>"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
E.mkdir(parents=True, exist_ok=True)
LABEL = "AD-60c"
FACTS = json.loads((E / "closing-facts-94.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-94.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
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
    "preview-94.txt": W / "tmp" / "r94_preview.txt", "lock-94.txt": W / "logs" / f"{LABEL}-lock.txt",
    "prelock-94.log": W / "logs" / f"{LABEL}-prelock.log", "release-94.txt": W / "tmp" / "r94-release.txt",
    "shape-records-94.log": W / "logs" / f"{LABEL}-shape.log",
    "red-94.log": W / "logs" / f"{LABEL}-red.log", "sqlite-94.log": W / "logs" / f"{LABEL}-sqlite-3.log",
    "lab-94.log": W / "logs" / f"{LABEL}-lab-final.log", "mutate-94.log": W / "logs" / f"{LABEL}-mutate.log",
    "widths-94.log": W / "logs" / f"{LABEL}-widths.log", "inventory-94.log": W / "logs" / f"{LABEL}-inventory.log",
    "fingerprint-append-94.log": W / "logs" / f"{LABEL}-fingerprint-append.log", "lab-migrate-94.log": W / "logs" / f"{LABEL}-lab-migrate.log",
    "lab-versions-94.log": W / "logs" / f"{LABEL}-lab-versions.log", "default-94.log": W / "logs" / f"{LABEL}-default.log",
    "ruff-94.log": W / "logs" / f"{LABEL}-ruff.log", "model-after-94.txt": W / "logs" / f"{LABEL}-model-after.txt",
    "r94-write-94.log": W / "logs" / f"{LABEL}-r94-write.log",
}
copied = 0
for name, source in copies.items():
    assert source.exists(), name
    data = source.read_bytes()
    if name == "prelock-94.log":
        # The pre-lock log names the keys of the env file to prove its shape; the names stay out of the evidence copy.
        data = re.sub(rb"keys: [A-Z_ ]+", b"keys: <names withheld>", data)
    assert secret.encode() not in data and not re.search(rb"token[=:\s\"']+[0-9a-f]{16,}", data), name
    assert not re.search(rb"(?i)bearer |password|postgres(ql)?://", data), name
    (E / name).write_bytes(data)
    copied += 1
for path in sorted((W / "tmp").iterdir()):
    if re.match(r"^r94[a-z0-9_]*\.py$", path.name):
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
SPOT = (E / "spotcheck-94.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 51 ok, 0 failed", SPOT
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']} IN_PROGRESS): code of AD-60 part two (drafts with numbered revisions, the rule-based scope check and the checked mark on a handed-over brief) committed `{FACTS['code']}` "
    f"({len(FACTS['files'])} files, +{FACTS['insertions']}/-18): tables `influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`, migration influence v3, {CC['routes']} draft routes, "
    f"{CC['policies']} policies, {CC['functions']} trigger functions, {CC['guards']} SQLite guards, {CC['new'] if 'new' in CC else FACTS['new_test_funcs']} new test functions; records `{head}`.",
    "pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "lock:", "backup ", "fingerprint:"])),
    f"lock (masked copy): {lockline}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]} — after file written {datetime.fromtimestamp((W / 'logs' / f'{LABEL}-model-after.txt').stat().st_mtime).strftime('%H:%M:%S')}.",
    f"tests: red on old code {FACTS['red'][0]} failed / {FACTS['red'][1]} passed / {FACTS['red'][2]} skipped ({FACTS['red'][4]} s); SQLite {FACTS['sqlite'][1]} passed / {FACTS['sqlite'][2]} skipped ({FACTS['sqlite'][4]} s); "
    f"PostgreSQL lab {FACTS['lab'][1]} passed ({FACTS['lab'][4]} s, whole pair on the committed tree); mutations {FACTS['mutations_killed']} of {FACTS['mutations']} killed — "
    f"{FACTS['mutations_held']} `except IntegrityError` branches (revise, check) are indistinguishable by status from the sibling `except DBAPIError` clause (owed: assert the detail text); varchar widths ok {FACTS['widths']}, 0 narrow; inventory 1 passed; ruff clean.",
    f"default suite on the clean tree `{FACTS['code']}`: {FACTS['collected']} collected, {D['passed']} passed, {D['skipped']} skipped, {FACTS['subtests']} subtests, {D['seconds']} s, exit {D['exit']}, ended {D['ended']}.",
    f"fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys) appended at {FACTS['append_at']} before the first migrate of this run; before it `{FACTS['fingerprint_before']}`.",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records {LABELS['AT']}, released {LABELS['RELEASE']} — held {held:.0f} minutes; the default suite waited in the foreground (1296 s); no BUSY line.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, IN_PROGRESS {FACTS['items']['tally'].get('IN_PROGRESS', 0)}, OPEN {FACTS['items']['tally'].get('OPEN', 0)}.",
    "checks: spot check 51 ok; guard clean; token scan clean; NOT run in this run: the counting phrase check and the seed proof of the preview; owed: message-level assertions for the two held except branches; "
    "the «Trước đó» link of the floor of run 93 in «Sàn test» lost the word «sạch» (wording only).",
]
assert not any(secret in line for line in out)
(E / "summary-lines-94.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines; held", f"{held:.0f}", "minutes;", copied, "files copied")
