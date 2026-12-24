"""Run 96: copy evidence into $W/evidence/AD-60/ and write summary-lines-96.txt.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r96_evidence.py <repo> <W>"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
E.mkdir(parents=True, exist_ok=True)
LABEL = "AD-60e"
FACTS = json.loads((E / "closing-facts-96.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-96.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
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
    "preview-96.txt": W / "tmp" / "r96_preview.txt", "lock-96.txt": W / "logs" / f"{LABEL}-lock.txt",
    "prelock-96.log": W / "logs" / f"{LABEL}-prelock.log", "release-96.txt": W / "tmp" / "r96-release.txt",
    "shape-records-96.log": W / "logs" / f"{LABEL}-shape.log",
    "red-96.log": W / "logs" / f"{LABEL}-red.log", "sqlite-96.log": W / "logs" / f"{LABEL}-sqlite-6.log", "lab-96.log": W / "logs" / f"{LABEL}-lab-final.log",
    # The first lab run was red (a product defect and a test bug); a failing lab log can hold fixture credential lines, so it stays out of the evidence.
    "mutate-96.log": W / "logs" / f"{LABEL}-mutations.log", "mutate-b-96.log": W / "logs" / f"{LABEL}-mutations-b.log",
    "widths-96.log": W / "logs" / f"{LABEL}-widths-2.log", "inventory-96.log": W / "logs" / f"{LABEL}-inventory.log",
    "fingerprint-append-96.log": W / "logs" / f"{LABEL}-fp-append-2.out", "fingerprint-append-draft-96.log": W / "logs" / f"{LABEL}-fp-append.out",
    "fingerprint-check-96.log": W / "logs" / f"{LABEL}-fp-check-pre.out", "fingerprint-check-2-96.log": W / "logs" / f"{LABEL}-fp-check-4.log",
    "lab-migrate-96.log": W / "logs" / f"{LABEL}-lab-migrate-2.log", "lab-reinstall-96.log": W / "logs" / f"{LABEL}-reinstall.log",
    "lab-versions-96.log": W / "logs" / f"{LABEL}-lab-versions-2.log", "default-96.log": W / "logs" / f"{LABEL}-default.log",
    "ruff-96.log": W / "logs" / f"{LABEL}-ruff-2.log", "model-after-96.txt": W / "logs" / f"{LABEL}-model-after.txt",
    "r96-write-96.log": W / "logs" / f"{LABEL}-r96-write.log",
}
copied = 0
for name, source in copies.items():
    assert source.exists(), name
    data = source.read_bytes()
    if name == "prelock-96.log":
        # The pre-lock log names the keys of the env file when it proves its shape; the names stay out of the evidence copy.
        data = re.sub(rb"keys: [A-Z_ ]+", b"keys: <names withheld>", data)
    assert secret.encode() not in data and not re.search(rb"token[=:\s\"']+[0-9a-f]{16,}", data), name
    assert not re.search(rb"(?i)bearer |password|postgres(ql)?://", data), name
    (E / name).write_bytes(data)
    copied += 1
for path in sorted((W / "tmp").iterdir()):
    if re.match(r"^r96[a-z0-9_]*\.py$", path.name):
        data = path.read_bytes()
        assert secret.encode() not in data, path.name
        (E / path.name).write_bytes(data)
        copied += 1
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
# The masked copy of this run keeps the three lines of the lock file (item, started, token as a placeholder), not the one-line report of run-status.
locklines = [line for line in log(f"{LABEL}-lock.txt").strip().splitlines() if line.strip()]
assert len(locklines) == 3 and locklines[2] == "token=<masked>", (len(locklines), locklines[2][:6])
lockline = " | ".join(locklines)
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", lockline).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(LOCKFULL, "%H:%M:%S")).total_seconds() / 60
D, CC = FACTS["default"], FACTS["code_counts"]
SPOT = (E / "spotcheck-96.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
CODE_DEL = sum(int(line.split("\t")[1]) for line in git("show", "--numstat", "--format=", FACTS["code"]).split("\n") if line.strip())
assert CODE_DEL == 17, CODE_DEL
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']} IN_PROGRESS): code of AD-60 part four (the event tasks of a handed-over brief: title, deadline that is an instant with its UTC offset, a staff member in charge, todo -> done with the time and the author of the finish, overdue computed when read) committed `{FACTS['code']}` "
    f"({len(FACTS['files'])} files, +{FACTS['insertions']}/-{CODE_DEL}): table `influence_event_tasks`, migration influence v5 with `amc_acl.influence_staff`, {CC['routes']} task routes, "
    f"{CC['policies']} policies, {CC['functions']} functions ({CC['triggers']} triggers and the staff lookup), {CC['guards']} SQLite guards, {FACTS['new_test_funcs']} new test functions; records `{head}`.",
    "pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "lock:", "backup ", "fingerprint:"])),
    f"lock (masked copy): {lockline}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]} — after file written {datetime.fromtimestamp((W / 'logs' / f'{LABEL}-model-after.txt').stat().st_mtime).strftime('%H:%M:%S')}.",
    f"tests: red on old code {FACTS['red'][0]} failed / {FACTS['red'][1]} passed / {FACTS['red'][2]} skipped ({FACTS['red'][4]} s, one selection); SQLite {FACTS['sqlite'][1]} passed / {FACTS['sqlite'][2]} skipped ({FACTS['sqlite'][4]} s); "
    f"PostgreSQL lab {FACTS['lab'][1]} passed ({FACTS['lab'][4]} s, whole pair on the committed tree; {FACTS['lab_failed']} of {FACTS['lab_tries']} lab runs red: a PRODUCT defect (the role of another member read through `memberships` under the writer's RLS returns nothing for an editor — `membership_read` lets an editor read only their own row) plus a test bug (a raw INSERT with one expression too few); fixed in the migration, the trigger and the route with `amc_acl.influence_staff`, the draft objects of v5 removed from the lab and the corrected file installed again after a second fingerprint); "
    f"{FACTS['sqlite_failed']} of {FACTS['sqlite_tries']} SQLite runs red, test-only; mutations {FACTS['mutations_killed']} of {FACTS['mutations']} killed (4 of 5 with the rival test — 3 except branches of part four, one of them twice — and the fifth, the staff lookup on PostgreSQL, with the overdue test on a rerun: the isolation test keeps that rule in raw SQL only); varchar widths ok {FACTS['widths']}, 0 narrow; inventory 1 passed (assignee_id pinned); ruff clean.",
    f"default suite on the clean tree `{FACTS['code']}`: {FACTS['collected']} collected, {D['passed']} passed, {D['skipped']} skipped, {FACTS['subtests']} subtests, {D['seconds']} s, exit {D['exit']}, ended {D['ended']}.",
    f"fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys) appended at {FACTS['append_at']} before the second migrate of this run; before it `{FACTS['fingerprint_draft']}` appended at {FACTS['append_first']} for the first draft of the same code, and before that `{FACTS['fingerprint_before']}` of run 95.",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records {LABELS['AT']}, released {LABELS['RELEASE']} — held {held:.0f} minutes; the default suite waited in the foreground; no BUSY line.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, IN_PROGRESS {FACTS['items']['tally'].get('IN_PROGRESS', 0)}, OPEN {FACTS['items']['tally'].get('OPEN', 0)}.",
    "checks: spot check " + SPOT[len("RESULT: "):] + " (two typed expectations of the check itself were corrected: the changed-line count is positional, and the risk row says «Mở từ lượt 96»); guard clean; token scan clean; NOT run in this run: the counting phrase check and the seed proof of the preview. "
    "Design choices recorded in archive part B: one table, overdue computed when read, a read-then-change version, the staff lookup through a SECURITY DEFINER function bound to the transaction tenant. "
    "Three stale ledger rows seen by the read-only reader were corrected with asserted swaps (the Milestone row of section 0 now says AD-56 is closed; the owner list of «Việc kế» names XD-01, AD-40 and G-10 as the «Chờ chủ dự án» row does; part two of «Hạng mục đang làm» no longer says 4/6 mutations). "
    "Not changed: a section 11 matrix cell that the reader reported as self-contradicting could not be located again after the context compaction (owed to run 97). New risk row in section 11: the support desk's assign route still reads another member's row under the writer's RLS (read in code, not reproduced on the lab).",
]
assert not any(secret in line for line in out)
(E / "summary-lines-96.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines; held", f"{held:.0f}", "minutes;", copied, "files copied")
