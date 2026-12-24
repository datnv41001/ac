"""Run 97: copy evidence into $W/evidence/AD-60/ and write summary-lines-97.txt.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r97_evidence.py <repo> <W>"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-60"
E.mkdir(parents=True, exist_ok=True)
LABEL = "AD-60f"
FACTS = json.loads((E / "closing-facts-97.json").read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in (E / "labels-97.txt").read_text(encoding="utf-8").split("\n") if "=" in line)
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
    "preview-97.txt": W / "tmp" / "r97_preview.txt", "lock-97.txt": W / "logs" / f"{LABEL}-lock.txt",
    "prelock-97.log": W / "logs" / f"{LABEL}-prelock.log", "prewrite-97.log": W / "logs" / f"{LABEL}-prewrite.log",
    "release-97.txt": W / "tmp" / "r97-release.txt", "shape-records-97.log": W / "logs" / f"{LABEL}-shape.log",
    "red-97.log": W / "logs" / f"{LABEL}-red.log", "sqlite-97.log": W / "logs" / f"{LABEL}-sqlite-4.log", "lab-97.log": W / "logs" / f"{LABEL}-lab-final.log",
    # The first lab run was red (a test expectation); a failing lab log can hold fixture credential lines, so it stays out of the evidence.
    "mutate-97.log": W / "logs" / f"{LABEL}-mutations.log",
    "widths-97.log": W / "logs" / f"{LABEL}-widths.log", "inventory-97.log": W / "logs" / f"{LABEL}-inventory.log",
    "fingerprint-append-97.log": W / "logs" / f"{LABEL}-fp-append.out",
    "fingerprint-check-97.log": W / "logs" / f"{LABEL}-fp-check-pre.out", "fingerprint-check-2-97.log": W / "logs" / f"{LABEL}-fp-check-2.out",
    "lab-migrate-97.log": W / "logs" / f"{LABEL}-lab-migrate.log",
    "lab-versions-97.log": W / "logs" / f"{LABEL}-lab-versions.log", "default-97.log": W / "logs" / f"{LABEL}-default.log",
    "ruff-97.log": W / "logs" / f"{LABEL}-ruff.log", "model-after-97.txt": W / "logs" / f"{LABEL}-model-after.txt",
    "r97-write-97.log": W / "logs" / f"{LABEL}-r97-write.log",
}
AT, STARTED, DAY = LABELS["AT"], LABELS["STARTED"], LABELS["DAY"]
copied = 0
for name, source in copies.items():
    assert source.exists(), name
    data = source.read_bytes()
    if name == "prelock-97.log":
        # The pre-lock log names the keys of the env file when it proves its shape; the names stay out of the evidence copy.
        data = re.sub(rb"keys: [A-Z_ ]+", b"keys: <names withheld>", data)
    if name == "preview-97.txt":
        # The preview must be the one of the real write (its journal row carries the write time), not of a dry run.
        assert f"| {DAY}, {STARTED} đến {AT} | AD-60 |".encode() in data and b"problems 0" in data, name
    assert secret.encode() not in data and not re.search(rb"token[=:\s\"']+[0-9a-f]{16,}", data), name
    assert not re.search(rb"(?i)bearer |password|postgres(ql)?://", data), name
    (E / name).write_bytes(data)
    copied += 1
TOOLS = []
for path in sorted((W / "tmp").iterdir()):
    if re.match(r"^r97[a-z0-9_]*\.py$", path.name):
        data = path.read_bytes()
        assert secret.encode() not in data, path.name
        (E / path.name).write_bytes(data)
        TOOLS.append(path.name)
        copied += 1
assert {"r97.py", "r97_hash_flow.py", "r97_memory.py", "r97_feedback.py"} <= set(TOOLS), TOOLS
head = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M:%S")
numstat = git("show", "--numstat", "--format=", "HEAD").split("\n")
# The masked copy of this run keeps the three lines of the lock file (item, started, token as a placeholder).
locklines = [line for line in log(f"{LABEL}-lock.txt").strip().splitlines() if line.strip()]
assert len(locklines) == 3 and locklines[2] == "token=<masked>", (len(locklines), locklines[2][:6])
lockline = " | ".join(locklines)
LOCKFULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", lockline).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(LOCKFULL, "%H:%M:%S")).total_seconds() / 60
D, CC = FACTS["default"], FACTS["code_counts"]
SPOT = (E / "spotcheck-97.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.startswith("RESULT: ") and SPOT.endswith(", 0 failed"), SPOT
CODE_DEL = sum(int(line.split("\t")[1]) for line in git("show", "--numstat", "--format=", FACTS["code"]).split("\n") if line.strip())
assert CODE_DEL == 16, CODE_DEL
R = FACTS["review"]
out = [
    f"RUN {FACTS['run']} ({LABEL}, item {FACTS['item']} IN_PROGRESS): code of AD-60 part five (the outcomes of a handed-over brief: each about one prospect or one draft of that brief, where and when a post was published, four declared figures, the source of the figures and its date; declared until the digest of a receipt is recorded, then reconciled and closed to change; totals computed when read, reconciled apart from declared) committed `{FACTS['code']}` "
    f"({len(FACTS['files'])} files, +{FACTS['insertions']}/-{CODE_DEL}): table `influence_outcomes`, migration influence v6 (`amc_acl.influence_versions=[1, 2, 3, 4, 5, 6]`), {CC['routes']} outcome routes, "
    f"{CC['policies']} policies, {CC['functions']} trigger functions ({CC['triggers']} triggers), {CC['guards']} SQLite guards, {FACTS['new_test_funcs']} new test functions; records `{head}`.",
    "pre-lock: " + " | ".join(picked(f"{LABEL}-prelock.log", ["IDENTICAL", "enabled:", "lock:", "backup ", "fingerprint:"])),
    f"lock (masked copy): {lockline}",
    f"model calls: {picked(f'{LABEL}-model-after.txt', ['model calls'])[0]} — after file written {datetime.fromtimestamp((W / 'logs' / f'{LABEL}-model-after.txt').stat().st_mtime).strftime('%H:%M:%S')}.",
    f"tests: red on old code {FACTS['red'][0]} failed / {FACTS['red'][1]} passed / {FACTS['red'][2]} skipped ({FACTS['red'][4]} s, one selection); SQLite {FACTS['sqlite'][1]} passed / {FACTS['sqlite'][2]} skipped ({FACTS['sqlite'][4]} s, three files incl. the inventory test); "
    f"PostgreSQL lab {FACTS['lab'][1]} passed ({FACTS['lab'][4]} s, whole pair on the committed tree; {FACTS['lab_failed']} of {FACTS['lab_tries']} lab runs red: the TEST expected 23514 for an outcome with neither subject, while the INSERT row policy refuses first with 42501); "
    f"{FACTS['sqlite_failed']} of {FACTS['sqlite_tries']} SQLite runs red before green (one cause in the product: the read route of one outcome was missing and was added; the others in the tests: the audit count taken before the prospect existed, a misplaced parenthesis in a raw-SQL test, two outcomes with one posted date made the list order indeterminate); mutations {FACTS['mutations_killed']} of {FACTS['mutations']} killed (`r97_mutate.py`: {FACTS['mutations_except']} on the {CC['excepts']} except branches of part five — the add route twice, the receipt route once — and {FACTS['mutations_summary']} on the split of the summary, each killed by its intended test); varchar widths ok {FACTS['widths']}, 0 narrow; inventory 1 passed (`prospect_id`, `draft_id` of the new route pinned); ruff clean.",
    f"default suite on the clean tree `{FACTS['code']}`: {FACTS['collected']} collected, {D['passed']} passed, {D['skipped']} skipped, {FACTS['subtests']} subtests, {D['seconds']} s, exit {D['exit']}, ended {D['ended']}.",
    f"fingerprint `{FACTS['fingerprint']}` ({FACTS['fingerprint_count']} keys) appended at {FACTS['append_at']} before the only migrate of this run (current at the first attempt); before it `{FACTS['fingerprint_before']}` of run 96.",
    f"records commit: {head} | numstat: " + "; ".join("\t".join(line.split("\t")[::-1]) for line in numstat if line.strip()),
    f"clock: lock {LABELS['DAY']} {LABELS['STARTED']} ({LOCKFULL}), records {LABELS['AT']}, released {LABELS['RELEASE']} — held {held:.0f} minutes; the default suite waited in the foreground; no BUSY line.",
    f"counters {FACTS['counters_after']} (before {FACTS['counters_before']}); items {FACTS['items']['total']}, DONE {FACTS['items']['done']}, IN_PROGRESS {FACTS['items']['tally'].get('IN_PROGRESS', 0)}, OPEN {FACTS['items']['tally'].get('OPEN', 0)}, BLOCKED-OWNER {FACTS['items']['tally'].get('BLOCKED-OWNER', 0)}.",
    "checks: spot check " + SPOT[len("RESULT: "):] + " (one typed expectation of the check itself was corrected: the row says «Về lượt 96» with a lower-case l); guard clean; token scan clean; NOT run in this run: the counting phrase check and the seed proof of the preview. "
    "Design choice recorded in archive part B: totals are computed when read and never stored, reconciled figures are summed apart from declared ones, an outcome has exactly one subject. Owed design question (field 15): no path to correct a declared figure before it is reconciled. "
    "The two feedback notes (new tables, clock/rollback) were not re-opened as files in this run: their content was in context from run 96. "
    "Three stale ledger places corrected with asserted swaps: the date of the next 32-run review in «Lịch» and «Việc kế» (97 -> 98: the failed run 71 moves it by one run, the rule written in the «Lịch» row itself; both reviews now open run 98); the opening of the matrix blocker row of section 11 (one row lacks a test, not two: row 5 has had its test since run 79, as the row's own history says); the owner list of «Ké tiếp» (now the list of section 0). "
    "Reading the provisional preview caught four wrong statements before the write: the run of the decision of part two (94, not 93), the number of the next review in the caps rule (12, not 11), the raw-SQL helper of part five (`raw_sqlstate`, not `raw_sequence`), and «3 red SQLite runs because of the tests» (one cause was a missing route in the product). "
    "Three stale-row claims that a context summary attributed to the read-only ledger reader did not hold under a command (a «Ké tiếp» row still saying AD-58 is open and XD-02 a draft, an «M2 đang làm» row, AD-46 wording in the AD-35 sheet) and were NOT written; the checkpoint lists the four that a command showed (Milestone 00:11 vs M2 00:10 for AD-36; AGY-03 and SAA-05 rows of section 11; old «Sàn test» sentences citing sheets that moved to archive part E).",
    f"ledger read: the whole ledger ({FACTS['lines_read']} wrapped lines, {FACTS['lines_nonempty']} non-empty) was read by a read-only subagent while the main context proved identity by delta — reported as a limit.",
]
assert not any(secret in line for line in out)
(E / "summary-lines-97.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(out), "summary lines; held", f"{held:.0f}", "minutes;", copied, "files copied;", len(TOOLS), "tools")
