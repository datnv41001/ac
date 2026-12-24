"""Run 95, the memory note: replace the compact state bullet, move the history/order lines, and update the MEMORY.md
index pointer. Dry by default (writes r95-memory-dry.txt); --write applies.
Usage: r95_memory.py <memory dir> <W> <closing facts json> <labels file> <records commit> <commit below it> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 94 ("), current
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
assert len(CODESTAT) == len(FACTS["files"]) and sum(int(row[0]) for row in CODESTAT) == FACTS["insertions"] == 1188, CODESTAT

RUN = FACTS["run"]
COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (95, 20, 5, 29) and FAILED == 1 and FACTS["tally_delta"] == 0 and RUN == 95
assert FACTS["counters_before"] == [94, 93, 1, 20, 4, 28]
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0),
         FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
assert ITEMS == (62, 23, 35, 1, 3), ITEMS
D, COLLECTED, SUB = FACTS["default"], FACTS["collected"], FACTS["subtests"]
assert (D["passed"], D["skipped"], D["exit"], SUB, COLLECTED) == (750, 466, 0, 43, 1216), D
assert (FACTS["mutations"], FACTS["mutations_killed"], FACTS["mutations_held"], FACTS["widths"]) == (6, 6, 0, 23)
assert (FACTS["lab_tries"], FACTS["lab_failed"], FACTS["sqlite_tries"], FACTS["sqlite_failed"]) == (2, 1, 4, 2)
CC = FACTS["code_counts"]
assert CC == {"tables": 3, "policies": 7, "functions": 4, "triggers": 5, "guards": 14, "routes": 6, "excepts": 4, "test_funcs": 14}, CC
G10 = {n: FACTS["grown"][str(n)] for n in (10, 11)}
assert G10 == {10: 604, 11: 311} and G10[10] <= 700 and G10[11] <= 500, G10
FP, FPB, NKEYS = FACTS["fingerprint"], FACTS["fingerprint_before"], FACTS["fingerprint_count"]
# The two fingerprints are read from the committed lock file by script, never typed from a preview.
KEYS = [key[:12] for key in json.loads((W / "main" / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]]
assert (KEYS[-1], KEYS[-2], len(KEYS), NKEYS) == (FP, FPB, 210, 210) and FPB == "549535bc7415" and FP != FPB, KEYS[-3:]
OLD_FP = re.search(r"Fingerprint `([0-9a-f]+)` \((\d+) keys\) appended", OLD_STATE)
assert OLD_FP and (OLD_FP.group(1), int(OLD_FP.group(2))) == (FPB, 209), OLD_FP
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-60d-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r95").is_dir()
SPOT = (W / "evidence" / "AD-60" / "spotcheck-95.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
SPOTN = re.search(r"RESULT: (\d+) ok, 0 failed", SPOT)
assert SPOTN, SPOT
NEXT = RUN + 1

CARRIED_ANCHOR = "Owner decisions still open:"
KNOWN = "review 9 was held at run 74 after six productive runs, not eight (the review states it)."
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.count(KNOWN) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
OWED = ("Two `except IntegrityError` branches (`revise_draft`, `check_draft` of `app/influence_execution.py`) cannot be told from the sibling `except DBAPIError` clause by status (run 94: 4 of 6 mutations killed) — owed in run 95: "
        "assert the detail text («already changed», «already found within scope») in the rival test before writing 6/6. ")
FIELD11 = "Field 11 of the AD-60 sheet grew 496 of the 500 characters a run may add (1376 in total): the next parts keep field 11 to a pointer plus the essentials and put numbers in the measurement rows. "
assert CARRIED.count(OWED) == 1 and CARRIED.count(FIELD11) == 1, (CARRIED.count(OWED), CARRIED.count(FIELD11))
CARRIED = CARRIED.replace(OWED, "Paid in run 95: the rival test of part two asserts the detail text, so all 6 mutations of parts two and three are killed; the routes of part three use ONE `except DBAPIError` branch each, told apart by `isinstance(error, IntegrityError)` — keep that shape for new routes. ")
CARRIED = CARRIED.replace(FIELD11, "Field 11 of the AD-60 sheet grew 311 of the 500 characters a run may add in run 95 (1687 in total; 496 in run 94): keep field 11 to a pointer plus the essentials and put numbers in the measurement rows. ")
STATE = (
    f"- Current state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {RUN} (`AD-60d`, item `AD-60`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes), {FACTS['gap']} minutes after run 94; app reported `enabled: 1 | status: active` at pre-lock; no BUSY line; the default suite ({D['seconds']} s) ran in the background and was waited for with a foreground poll, so the turn never ended with the lock held. "
    f"AD-60 IN_PROGRESS (MKT-14 outside its acceptance signal; 15-field sheet in ledger section 8; 7 design decisions in archive part B — the seventh is the agreement file of run 95; 3 sources in part C): five sandbox parts following WF-15 (1 research + shortlist — CODE `7f27941`; 2 drafts + deterministic scope check — CODE `08940d2`; 3 agreements `influence_agreements` — CODE `{CODE}`; 4 event tasks `influence_event_tasks`; 5 outcomes `influence_outcomes`), records only on `handed_over` briefs (409 otherwise); owner-gated: model-written drafts (XD-02), real outreach, e-sign, payouts, price policy, consent forms per market, linking a brief to orders/deliverables/campaign commands; the item adds no AI capability. "
    f"PART THREE CODE at `{CODE}` ({len(FACTS['files'])} files, +{FACTS['insertions']}/-{CODEDEL}): `migrations/influence/004_agreements.sql` (`amc_acl.influence_versions` -> `[1, 2, 3, 4]`; tables `influence_agreements` (per prospect of a handed-over brief: author, `current_revision` pointer, `contract` `drafted`|`sent_outside`|`signed`, `request_key` idempotency; UPDATE grant on the pointer, the contract and `updated_at` only), `influence_agreement_revisions` (numbered, append-only: `consent_form`, `consent_digest`, `fee_amount` written in digits without separators, `fee_currency` three capitals, `fee_unit`) and `influence_agreement_approvals` (append-only, one per revision: the client contact approves by revision + digest)); {CC['policies']} policies, {CC['functions']} trigger functions (fixed / pointer / contract: `signed` needs an approval of the current revision with its digest, a step never goes back), {CC['guards']} SQLite AGREEMENT_GUARDS, `app/influence_execution.py` (+{CC['routes']} routes under `/api/tenants/{{tenant_id}}/influence/briefs`: list, read, add 201, revisions 201, approvals 201 (client_viewer only, no audit event), contract PUT; {CC['excepts']} `except DBAPIError` branches, one per route, told apart by `isinstance`); a signed line takes no revision, no approval and no step back. "
    f"Verified: red on old code 4 failed / 0 passed / 4 skipped (two selections); SQLite 16 passed / 18 skipped (2 of 4 runs red because of the TEST: a fee with thousands separators, a tuple that sent all four requests when three are forbidden); PostgreSQL lab 34 passed (1 of 2 runs red because of the TEST: an UPDATE by the wrong role under RLS is SILENT, 0 rows and no SQLSTATE — the helper `raw_update` reads rowcount); mutations {FACTS['mutations_killed']} of {FACTS['mutations']} (`r95_mutate.py`: 4 branches of part three + the 2 `except IntegrityError` branches of part two, killed because the rival test asserts the detail text); {FACTS['widths']} varchar widths ok; inventory 1 passed (`prospect_id` of the new POST pinned in `tests/test_body_identifier_inventory.py`); ruff clean. "
    f"Default suite on the clean tree `{CODE}`: {COLLECTED} collected / {D['passed']} passed / {D['skipped']} skipped / {SUB} subtests, exit 0, {D['seconds']} s. Fingerprint `{FP}` ({NKEYS} keys) appended {FACTS['append_at']} before the first migrate (ok at the first attempt). "
    f"Records `{HEAD}` (ledger + archive + lessons, {FILES} files, +{ADDED}/-{REMOVED}; model `$W/tmp/r95.py`; sheet fields 10 and 11 grew {G10[10]} and {G10[11]} chars, caps 700/500; lesson 143 on the silent RLS update). Checks: spot check {SPOTN.group(1)} ok, guard clean, token scan clean; no phrase check and no seed proof in this run. Stale ledger rows reported, not changed: the Milestone row of section 0 still names AD-56 as remaining; the matrix cell of section 11 opens with a sentence that its own cell contradicts. "
    f"NEXT (run {NEXT}, lock `AD-60`): write the code of AD-60 part four per the checkpoint (event tasks `influence_event_tasks` per brief: `todo` -> `done`, deadlines with timezone, three tasks with two done and the overdue one computed at read, client reads only and a client edit answers 404; next migration -> `[1, 2, 3, 4, 5]`): open the two feedback notes first, tests first (raw-SQL controls that depend on each other in ONE transaction via `raw_sequence`; positive controls name rows that do not yet carry what the refusal guards; a raw UPDATE refused by role is silent: use `raw_update`), one `except DBAPIError` branch per route, SQLite/lab, mutations BEFORE the default suite (the tool edits and reverts a file of the tree), ruff, item commit, default suite on a clean tree waited for in the foreground (models `$W/tmp/r95.py`, `r94.py`). "
    f"After part four: part five, the page `#/influence`, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; then AD-59, AD-61; REVIEW 8 #12 at run 98; 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED-OWNER {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert old_history.count("removed after run 94 (") == 1 and old_history.count("memory-before-r94/") == 1, old_history[:200]
HISTORY = old_history.replace("removed after run 94 (", f"removed after run {RUN} (").replace("memory-before-r94/", "memory-before-r95/")
ORDER = (f"- Next run order written in the ledger after run {RUN}: code of AD-60 part three at `{CODE}` (records `{HEAD}`); "
         f"run {NEXT} takes the lock with `AD-60` and writes the code of part four (event tasks `influence_event_tasks` per brief, `todo` -> `done`, deadlines with timezone, the overdue one computed at read, "
         f"next migration -> `[1, 2, 3, 4, 5]`; model `$W/tmp/r95.py`); then part five, the page `#/influence`, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; after AD-60: AD-59, AD-61; "
         f"REVIEW 8 #12 at run 98, 32-run review at run 97; schedule active (`enabled: 1`), never create a schedule")
DROP = ("- Next run order written in the ledger after ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 94 (")]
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
assert old_pointer.count(STAND) == 1 and "state after run 94 (" in old_pointer
kept_pointer = old_pointer[old_pointer.index(STAND):]
POINTER = (
    f" state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-60 IN_PROGRESS — code of part three committed `{CODE}` (the agreement file `influence_agreements` per prospect with numbered append-only revisions `influence_agreement_revisions` (consent form + digest, fee with currency and unit) and one client approval per revision `influence_agreement_approvals`; the contract `drafted` -> `sent_outside` -> `signed`, `signed` only with an approval of the current revision; migration influence v4, {CC['routes']} routes, {CC['policies']} policies, {CC['functions']} trigger functions, {CC['guards']} SQLite guards; one `except DBAPIError` branch per route), records `{HEAD}`; "
    f"default-suite floor {COLLECTED} collected / {D['passed']} passed / {D['skipped']} skipped / {SUB} subtests on `{CODE}`; fingerprint `{FP}` ({NKEYS} keys); "
    f"**REVIEW 8 #12 AT RUN 98**, 32-run review at run 97; review-10 caps active (<=700 field 10, <=500 field 11 per run — the `Closing` lint does NOT enforce them: measure field growth by script before the real write; keep field 11 of AD-60 to a pointer); G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-60`): write the code of AD-60 part four (event tasks: tests first, next migration -> `[1, 2, 3, 4, 5]`, `influence_event_tasks`; models `r95.py`/`r94.py`; open the new-table and clock/rollback feedback notes first; raw-SQL controls that depend on each other in ONE transaction; a raw UPDATE refused by role is silent under RLS: read rowcount (`raw_update`); mutations BEFORE the default suite; run the default suite in the background but WAIT in the foreground — never end a turn with the lock held); then part five, the page, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; then AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 94 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r95-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | state line {len(STATE)} chars | lines {len(lines)} -> {len(new_lines)}")
