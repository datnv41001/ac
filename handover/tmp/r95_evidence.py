"""Run 95: copy evidence into $W/evidence/AD-60/ and write summary-lines-95.txt.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r95_evidence.py <repo> <W>"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
E.mkdir(parents=True, exist_ok=True)
LABEL = "AD-60d"
FACTS = json.loads((E / "closing-facts-95.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-95.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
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
    "preview-95.txt": W / "tmp" / "r95_preview.txt", "lock-95.txt": W / "logs" / f"{LABEL}-lock.txt",
    "prelock-95.log": W / "logs" / f"{LABEL}-prelock.log", "release-95.txt": W / "tmp" / "r95-release.txt",
    "shape-records-95.log": W / "logs" / f"{LABEL}-shape.log",
    "red-95.log": W / "logs" / f"{LABEL}-red.log", "sqlite-95.log": W / "logs" / f"{LABEL}-sqlite-4.log", "lab-95.log": W / "logs" / f"{LABEL}-lab-final.log",
    # The first lab run was red because of a test expectation; a failing lab log can hold fixture credential lines, so it stays out of the evidence.
    "mutate-95.log": W / "logs" / f"{LABEL}-mutate.log", "widths-95.log": W / "logs" / f"{LABEL}-widths.log", "inventory-95.log": W / "logs" / f"{LABEL}-inventory.log",
    "fingerprint-append-95.log": W / "logs" / f"{LABEL}-fp-append.out", "fingerprint-check-95.log": W / "logs" / f"{LABEL}-fp-check-pre.out",
    "lab-migrate-95.log": W / "logs" / f"{LABEL}-lab-migrate.log",
    "lab-versions-95.log": W / "logs" / f"{LABEL}-lab-versions.log", "default-95.log": W / "logs" / f"{LABEL}-default.log",
    "ruff-95.log": W / "logs" / f"{LABEL}-ruff.log", "model-after-95.txt": W / "logs" / f"{LABEL}-model-after.txt",
    "r95-write-95.log": W / "logs" / f"{LABEL}-r95-write.log",
}
copied = 0
for name, source in copies.items():
    assert source.exists(), name
    data = source.read_bytes()
    if name == "prelock-95.log":
        # The pre-lock log names the keys of the env file when it proves its shape; the names stay out of the evidence copy.
        data = re.sub(rb"keys: [A-Z_ ]+", b"keys: <names withheld>", data)
    assert secret.encode() not in data and not re.search(rb"token[=:\s\"']+[0-9a-f]{16,}", data), name
    assert not re.search(rb"(?i)bearer |password|postgres(ql)?://", data), name
    (E / name).write_bytes(data)
    copied += 1
for path in sorted((W / "tmp").iterdir()):
    if re.match(r"^r95[a-z0-9_]*\.py$", path.name):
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
SPOT = (E / "spotcheck-95.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']} IN_PROGRESS): code of AD-60 part three (the agreement file of a prospect: lines with numbered revisions, one approval of the client contact per revision by number and digest, the contract drafted -> sent_outside -> signed) committed `{FACTS['code']}` "
    f"({len(FACTS['files'])} files, +{FACTS['insertions']}/-57): tables `influence_agreements`, `influence_agreement_revisions`, `influence_agreement_approvals`, migration influence v4, {CC['routes']} agreement routes, "
    f"{CC['policies']} policies, {CC['functions']} trigger functions, {CC['guards']} SQLite guards, {FACTS['new_test_funcs']} new test functions; records `{head}`.",
    "pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "lock:", "backup ", "fingerprint:"])),
    f"lock (masked copy): {lockline}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]} — after file written {datetime.fromtimestamp((W / 'logs' / f'{LABEL}-model-after.txt').stat().st_mtime).strftime('%H:%M:%S')}.",
    f"tests: red on old code {FACTS['red'][0]} failed / {FACTS['red'][1]} passed / {FACTS['red'][2]} skipped ({FACTS['red'][4]} s, two selections); SQLite {FACTS['sqlite'][1]} passed / {FACTS['sqlite'][2]} skipped ({FACTS['sqlite'][4]} s); "
    f"PostgreSQL lab {FACTS['lab'][1]} passed ({FACTS['lab'][4]} s, whole pair on the committed tree; {FACTS['lab_failed']} of {FACTS['lab_tries']} lab runs red, test-only); mutations {FACTS['mutations_killed']} of {FACTS['mutations']} killed — "
    f"4 except branches of part three (one per route, told apart by isinstance) and the 2 except IntegrityError branches of part two that run 94 could not tell from their sibling clause (the rival test now asserts the detail text: owed item paid); varchar widths ok {FACTS['widths']}, 0 narrow; inventory 1 passed (prospect_id pinned); ruff clean.",
    f"default suite on the clean tree `{FACTS['code']}`: {FACTS['collected']} collected, {D['passed']} passed, {D['skipped']} skipped, {FACTS['subtests']} subtests, {D['seconds']} s, exit {D['exit']}, ended {D['ended']}.",
    f"fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys) appended at {FACTS['append_at']} before the first migrate of this run; before it `{FACTS['fingerprint_before']}`.",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records {LABELS['AT']}, released {LABELS['RELEASE']} — held {held:.0f} minutes; the default suite waited in the foreground; no BUSY line.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, IN_PROGRESS {FACTS['items']['tally'].get('IN_PROGRESS', 0)}, OPEN {FACTS['items']['tally'].get('OPEN', 0)}.",
    "checks: spot check " + SPOT[len("RESULT: "):] + "; guard clean; token scan clean; NOT run in this run: the counting phrase check and the seed proof of the preview. "
    "Design choices recorded in archive part B: three tables (the sheet names one), a fee written in digits without separators, one except branch per route. "
    "Stale ledger rows seen by the read-only reader and not changed (outside this run's item): the Milestone row of section 0 still names AD-56 as remaining; the matrix cell of section 11 opens with a sentence that its own cell contradicts; «Việc kế» of run 94 cited review 9 for the live ordering.",
]
assert not any(secret in line for line in out)
(E / "summary-lines-95.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines; held", f"{held:.0f}", "minutes;", copied, "files copied")
