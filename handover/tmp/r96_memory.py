"""Run 96, the memory note: replace the compact state bullet, move the history/order lines, and update the MEMORY.md
index pointer. Dry by default (writes r96-memory-dry.txt); --write applies.
Usage: r96_memory.py <memory dir> <W> <closing facts json> <labels file> <records commit> <commit below it> [--write]"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[4]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, CODE = sys.argv[5:7]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 95 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-3", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, CODE, FACTS["prev"]] and HEAD == backup, (last, HEAD, CODE, backup)
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", HEAD).split("\n") if line.strip()]
FILES, ADDED, REMOVED = len(NUMSTAT), sum(int(row[0]) for row in NUMSTAT), sum(int(row[1]) for row in NUMSTAT)
assert FILES == 3 and sorted(git("show", "--name-only", "--format=", HEAD).split()) == [
    "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-LESSONS.md"], git("show", "--name-only", "--format=", HEAD)
CODESTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", CODE).split("\n") if line.strip()]
CODEDEL = sum(int(row[1]) for row in CODESTAT)
assert len(CODESTAT) == len(FACTS["files"]) and sum(int(row[0]) for row in CODESTAT) == FACTS["insertions"] == 759, CODESTAT

RUN = FACTS["run"]
COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (96, 20, 6, 30) and FAILED == 1 and FACTS["tally_delta"] == 0 and RUN == 96
assert FACTS["counters_before"] == [95, 94, 1, 20, 5, 29]
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0),
         FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
assert ITEMS == (62, 23, 35, 1, 3), ITEMS
D, COLLECTED, SUB = FACTS["default"], FACTS["collected"], FACTS["subtests"]
assert (D["passed"], D["skipped"], D["exit"], SUB, COLLECTED) == (754, 470, 0, 43, 1224), D
assert (FACTS["mutations"], FACTS["mutations_killed"], FACTS["mutations_killed_first"], FACTS["mutations_killed_again"], FACTS["widths"]) == (5, 5, 4, 1, 10)
assert (FACTS["lab_tries"], FACTS["lab_failed"], FACTS["sqlite_tries"], FACTS["sqlite_failed"]) == (2, 1, 6, 4)
assert (FACTS["sqlite"][1], FACTS["sqlite"][2], FACTS["lab"][1], FACTS["red"][0], FACTS["red"][2]) == ("21", "22", "42", "4", "4")
CC = FACTS["code_counts"]
assert CC == {"tables": 1, "policies": 3, "functions": 5, "triggers": 4, "guards": 9, "routes": 5, "excepts": 3, "test_funcs": 18}, CC
G10 = {int(n): FACTS["grown"][str(n)] for n in ("10", "11")}
assert G10[10] <= 700 and G10[11] <= 500, G10
LEDGER_LINES = git("show", f"{HEAD}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
H60 = next(n for n, line in enumerate(LEDGER_LINES) if line.startswith("### AD-60 · "))
FIELD11_ROW = next(line for line in LEDGER_LINES[H60:] if line.startswith("| 11. Test requirements |"))
assert FIELD11_ROW.rstrip().endswith(f"fingerprint `{FACTS['fingerprint']}`. |"), FIELD11_ROW[-60:]
FP, FPB, FPD, NKEYS = FACTS["fingerprint"], FACTS["fingerprint_before"], FACTS["fingerprint_draft"], FACTS["fingerprint_count"]
# The three fingerprints are read from the committed lock file by script, never typed from a preview.
KEYS = [key[:12] for key in json.loads((W / "main" / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]]
assert (KEYS[-1], KEYS[-2], KEYS[-3], len(KEYS), NKEYS) == (FP, FPD, FPB, 212, 212) and FPB == "84cea00c2f91" and len({FP, FPD, FPB}) == 3, KEYS[-3:]
OLD_FP = re.search(r"Fingerprint `([0-9a-f]+)` \((\d+) keys\) appended", OLD_STATE)
assert OLD_FP and (OLD_FP.group(1), int(OLD_FP.group(2))) == (FPB, 210), OLD_FP
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-60e-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r96").is_dir()
SPOT = (W / "evidence" / "AD-60" / "spotcheck-96.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
SPOTN = re.search(r"RESULT: (\d+) ok, 0 failed", SPOT)
assert SPOTN and SPOTN.group(1) == "53", SPOT
NEXT = RUN + 1

CARRIED_ANCHOR = "Owner decisions still open:"
KNOWN = "review 9 was held at run 74 after six productive runs, not eight (the review states it)."
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.count(KNOWN) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
OLD_FIELD11 = "Field 11 of the AD-60 sheet grew 311 of the 500 characters a run may add in run 95 (1687 in total; 496 in run 94): keep field 11 to a pointer plus the essentials and put numbers in the measurement rows. "
assert CARRIED.count(OLD_FIELD11) == 1 and "Field 11 of the AD-60 sheet grew 1687" not in CARRIED
CARRIED = CARRIED.replace(OLD_FIELD11, f"Field 11 of the AD-60 sheet grew {G10[11]} of the 500 characters a run may add in run 96 ({len(FIELD11_ROW)} in total; 311 in run 95, 496 in run 94): keep field 11 to a pointer plus the essentials and put numbers in the measurement rows. ")
SWAPS = (
    ("the «Chờ chủ dự án» row of section 0 names XD-01 and XD-02 while the other lists name XD-02 only; ",
     "the «Chờ chủ dự án» row of section 0 names XD-01 and XD-02 while the other lists name XD-02 only (the owner list of «Việc kế» corrected in run 96); "),
    ("the AD-60 then AD-59 order is attributed to review 9 in «Việc kế» and to review 11 in the checkpoint and the intro line of the AD-60 sheet (review 9 set it, 10 and 11 kept it; wording inherited from the run-91 checkpoint). ",
     "the AD-60 then AD-59 order was attributed to review 9 in «Việc kế» until run 96 rewrote that clause with review 11 like the checkpoint and the sheet intro (review 9 set the order, 10 and 11 kept it). "),
    ("(decision row of run 94 in archive part B; revisit in part four)",
     "(decision row of run 94 in archive part B; not revisited in part four, which has no letter; revisit in part five)"),
)
for old, new in SWAPS:
    assert CARRIED.count(old) == 1, (old[:50], CARRIED.count(old))
    CARRIED = CARRIED.replace(old, new)
STATE = (
    f"- Current state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {RUN} (`AD-60e`, item `AD-60`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes), {FACTS['gap']} minutes after run 95; app reported `enabled: 1 | status: active` at pre-lock; no BUSY line; the default suite ({D['seconds']} s) ran in the background and was waited for with a foreground poll, so the turn never ended with the lock held. "
    f"AD-60 IN_PROGRESS (MKT-14 outside its acceptance signal; 15-field sheet in ledger section 8; 8 design decisions in archive part B — the eighth is the event tasks of run 96; 3 sources in part C): five sandbox parts following WF-15 (1 research + shortlist — CODE `7f27941`; 2 drafts + deterministic scope check — CODE `08940d2`; 3 agreements `influence_agreements` — CODE `2d4fb97`; 4 event tasks `influence_event_tasks` — CODE `{CODE}`; 5 outcomes `influence_outcomes`), records only on `handed_over` briefs (409 otherwise); owner-gated: model-written drafts (XD-02), real outreach, e-sign, payouts, price policy, consent forms per market, linking a brief to orders/deliverables/campaign commands; the item adds no AI capability. "
    f"PART FOUR CODE at `{CODE}` ({len(FACTS['files'])} files, +{FACTS['insertions']}/-{CODEDEL}): `migrations/influence/005_event_tasks.sql` (`amc_acl.influence_versions` -> `[1, 2, 3, 4, 5]`; table `influence_event_tasks` per brief: `title`, `assignee_id` a staff member of the tenant, `deadline` timestamptz, `status` `todo`|`done` with `done_at` and `done_by`, `version`, request key + digest; UPDATE grant on the assignee, the finish, the version and `updated_at` only); {CC['policies']} policies, {CC['functions']} functions = {CC['triggers']} triggers (fixed columns / version step / assignee / finish) + `amc_acl.influence_staff(tenant, user)` (SECURITY DEFINER, STABLE, answers for the tenant of the transaction only, EXECUTE for amc_runtime) because `membership_read` lets an editor read only their OWN membership row; {CC['guards']} SQLite TASK_GUARDS; `app/influence_execution.py` (+{CC['routes']} routes under `/api/tenants/{{tenant_id}}/influence/briefs`: list, read, add 201, PUT `…/assignee`, PUT `…/done`; {CC['excepts']} `except DBAPIError` branches, one per write route; `assignee_of` uses the function on PostgreSQL and the ORM lookup on SQLite); overdue = `todo` and deadline before the database clock at read, stored nowhere; a finished task takes no change. "
    "Verified: red on old code 4 failed / 0 passed / 4 skipped; SQLite 21 passed / 22 skipped (4 of 6 runs red because of the TEST: journey data made a task overdue at noon, the PUT assignee route was not pinned in the inventory, a local list shadowed the helper `refused`, an unquoted value in raw SQL); PostgreSQL lab 42 passed (1 of 2 runs red: a PRODUCT defect — the role of the assignee read through `memberships` under the writer's RLS is None for an editor, so 404 at the route and 42501 at the trigger — plus a test bug, a raw INSERT with one expression too few); the draft objects of v5 were dropped from the lab (`$W/tmp/r96_reinstall.py`), the fingerprint appended a second time and the corrected file migrated again; mutations 5 of 5 (`r96_mutate.py`: 4 of 5 with the rival test; the fifth, the lookup skipped on PostgreSQL, survived the ISOLATION test, which keeps that rule in raw SQL only, and was killed by the overdue test on a rerun, `$W/tmp/r96_mutate_b.py`: 409 instead of 404 because the row policy holds); 10 varchar widths ok; inventory 1 passed (`assignee_id` of both write routes pinned); ruff clean. "
    f"Default suite on the clean tree `{CODE}`: {COLLECTED} collected / {D['passed']} passed / {D['skipped']} skipped / {SUB} subtests, exit 0, {D['seconds']} s (the closing assert caught a wrong collected count typed mid-run). Fingerprint `{FP}` ({NKEYS} keys) appended {FACTS['append_at']} before the second migrate; `{FPD}` at {FACTS['append_first']} was the first draft. "
    f"Records `{HEAD}` (ledger + archive + lessons, {FILES} files, +{ADDED}/-{REMOVED}; model `$W/tmp/r96.py`; sheet fields 10 and 11 grew {G10[10]} and {G10[11]} chars, caps 700/500; lesson 144 on the role lookup of another member under the writer's RLS). Three stale ledger rows corrected with asserted swaps (the Milestone row now says AD-56 is closed; the owner list of «Việc kế» names XD-01, AD-40 and G-10; part two is no longer «4/6 đột biến»), and the run-96 clause of «Việc kế» names review 11 like the checkpoint; one risk row added to section 11 (the support desk's `assign_ticket` still reads another member's row under the writer's RLS — read in code, not reproduced on the lab). Checks: spot check {SPOTN.group(1)} ok (two typed expectations of the check itself corrected), guard clean, token scan clean; no phrase check and no seed proof in this run. Not located again after the context compaction: a section 11 matrix cell that the read-only reader of run 96 reported as self-contradicting (owed to run 97). "
    f"NEXT (run {NEXT}, lock `AD-60`): write the code of AD-60 part five per the checkpoint (outcomes `influence_outcomes` per brief: `declared` -> `reconciled` only with a receipt digest, totals computed at read, a missing source or date -> 422; next migration -> `[1, 2, 3, 4, 5, 6]`): open the two feedback notes first, tests first; a rule about ANOTHER user's role goes through a SECURITY DEFINER function of the migration owner on policy, trigger and route, and the lab test must have an editor work with another member; one `except DBAPIError` branch per write route; mutations BEFORE the default suite, and when one survives find the test that really asserts the rule before concluding; if the lab finds a defect in an installed migration: drop the draft objects of that version (`$W/tmp/r96_reinstall.py` model), fix, append the fingerprint again, migrate again; the masked lock copy of a run is either the three lock lines or the one-line run-status report, so the pre-write check compares in the copy's shape; default suite on a clean tree waited for in the foreground (models `$W/tmp/r96.py`, `r95.py`). "
    f"After part five: the page `#/influence`, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; then AD-59, AD-61; REVIEW 8 #12 at run 98; 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED-OWNER {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert old_history.count("removed after run 95 (") == 1 and old_history.count("memory-before-r95/") == 1, old_history[:200]
HISTORY = old_history.replace("removed after run 95 (", f"removed after run {RUN} (").replace("memory-before-r95/", "memory-before-r96/")
ORDER = (f"- Next run order written in the ledger after run {RUN}: code of AD-60 part four at `{CODE}` (records `{HEAD}`); "
         f"run {NEXT} takes the lock with `AD-60` and writes the code of part five (outcomes `influence_outcomes` per brief, `declared` -> `reconciled` with a receipt digest, totals computed at read, "
         f"next migration -> `[1, 2, 3, 4, 5, 6]`; model `$W/tmp/r96.py`); then the page `#/influence`, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; after AD-60: AD-59, AD-61; "
         f"REVIEW 8 #12 at run 98, 32-run review at run 97; schedule active (`enabled: 1`), never create a schedule")
DROP = ("- Next run order written in the ledger after ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 95 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)

itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1 and "state after run 95 (" in old_pointer
kept_pointer = old_pointer[old_pointer.index(STAND):]
POINTER = (
    f" state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-60 IN_PROGRESS — code of part four committed `{CODE}` (event tasks `influence_event_tasks` per handed-over brief: title, deadline as an instant, a staff member in charge, `todo` -> `done` with time and author, version read-then-change, overdue computed at read; migration influence v5 with `amc_acl.influence_staff` — a SECURITY DEFINER staff-role lookup, because `membership_read` lets an editor read only their own membership row; the first lab run found that product defect — {CC['routes']} routes, {CC['policies']} policies, {CC['functions']} functions, {CC['guards']} SQLite guards; one `except DBAPIError` branch per write route), records `{HEAD}`; "
    f"default-suite floor {COLLECTED} collected / {D['passed']} passed / {D['skipped']} skipped / {SUB} subtests on `{CODE}`; fingerprint `{FP}` ({NKEYS} keys); "
    f"**REVIEW 8 #12 AT RUN 98**, 32-run review at run 97; review-10 caps active (<=700 field 10, <=500 field 11 per run — the `Closing` lint does NOT enforce them: measure field growth by script before the real write; keep field 11 of AD-60 to a pointer); G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-60`): write the code of AD-60 part five (outcomes `influence_outcomes`: tests first, next migration -> `[1, 2, 3, 4, 5, 6]`; models `r96.py`/`r95.py`; open the new-table and clock/rollback feedback notes first; a rule about ANOTHER user's role goes through a SECURITY DEFINER function on policy, trigger and route, with a lab test where an editor works with another member; raw-SQL controls that depend on each other in ONE transaction; a raw UPDATE refused by role is silent under RLS: read rowcount (`raw_update`); mutations BEFORE the default suite, and find the test that asserts a surviving mutation's rule; a defect the lab finds in an installed migration: drop the draft objects, fix, append the fingerprint again, migrate again; run the default suite in the background but WAIT in the foreground — never end a turn with the lock held); then the page, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; then AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 95 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r96-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | state line {len(STATE)} chars | lines {len(lines)} -> {len(new_lines)}")
