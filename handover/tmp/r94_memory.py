"""Run 94, the memory note: replace the compact state bullet, move the history/order lines, and update the MEMORY.md
index pointer. Dry by default (writes r94-memory-dry.txt); --write applies.
Usage: r94_memory.py <memory dir> <W> <closing facts json> <labels file> <records commit> <commit below it> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 93 ("), current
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
assert len(CODESTAT) == len(FACTS["files"]) and sum(int(row[0]) for row in CODESTAT) == FACTS["insertions"] == 1134, CODESTAT

RUN = FACTS["run"]
COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (94, 20, 4, 28) and FAILED == 1 and FACTS["tally_delta"] == 0 and RUN == 94
assert FACTS["counters_before"] == [93, 92, 1, 20, 3, 27]
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0),
         FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
assert ITEMS == (62, 23, 35, 1, 3), ITEMS
D, COLLECTED, SUB = FACTS["default"], FACTS["collected"], FACTS["subtests"]
assert (D["passed"], D["skipped"], D["exit"], SUB, COLLECTED) == (746, 462, 0, 43, 1208), D
assert (FACTS["mutations"], FACTS["mutations_killed"], FACTS["mutations_held"], FACTS["widths"]) == (6, 4, 2, 21)
CC = FACTS["code_counts"]
assert CC == {"tables": 3, "policies": 7, "functions": 4, "triggers": 5, "guards": 14, "routes": 6, "excepts": 6, "test_funcs": 10}, CC
G10 = {n: FACTS["grown"][str(n)] for n in (10, 11)}
assert G10 == {10: 589, 11: 496} and G10[10] <= 700 and G10[11] <= 500, G10
FP, FPB, NKEYS = FACTS["fingerprint"], FACTS["fingerprint_before"], FACTS["fingerprint_count"]
assert (FP, FPB, NKEYS) == ("549535bc7415", "a6e3d0530902", 209)
OLD_FP = re.search(r"Fingerprint `([0-9a-f]+)` \((\d+) keys\) appended", OLD_STATE)
assert OLD_FP and (OLD_FP.group(1), int(OLD_FP.group(2))) == (FPB, 208), OLD_FP
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-60c-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r94").is_dir()
SPOT = (W / "evidence" / "AD-60" / "spotcheck-94.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 51 ok, 0 failed", SPOT
NEXT = RUN + 1

CARRIED_ANCHOR = "Owner decisions still open:"
KNOWN = "review 9 was held at run 74 after six productive runs, not eight (the review states it)."
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.count(KNOWN) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
CARRIED = CARRIED.replace(KNOWN, KNOWN + " Field 11 of the AD-60 sheet grew 496 of the 500 characters a run may add (1376 in total): the next parts keep field 11 to a pointer plus the essentials and put numbers in the measurement rows. "
                          "Two `except IntegrityError` branches (`revise_draft`, `check_draft` of `app/influence_execution.py`) cannot be told from the sibling `except DBAPIError` clause by status (run 94: 4 of 6 mutations killed) — owed in run 95: assert the detail text («already changed», «already found within scope») in the rival test before writing 6/6. "
                          "The scope check counts every figure, dates, phone numbers and addresses included, and a handed-over brief takes no new item: a letter with its own date is outside_scope unless the brief holds that date (decision row of run 94 in archive part B; revisit in part four). "
                          "The «Trước đó» link of the floor of run 93 in «Sàn test» lost the word «sạch» (run 94, wording only, reported).")
STATE = (
    f"- Current state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {RUN} (`AD-60c`, item `AD-60`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes), {FACTS['gap']} minutes after run 93; app reported `enabled: 1 | status: active` at pre-lock; no BUSY line; the default suite (1296 s) ran in the background and was waited for with a foreground poll, so the turn never ended with the lock held. "
    f"AD-60 IN_PROGRESS (MKT-14 outside its acceptance signal; 15-field sheet in ledger section 8; 7 design decisions in archive part B — the sixth holds each part's closing journey; 3 sources in part C): five sandbox parts following WF-15 (1 research + shortlist — CODE `7f27941`; 2 drafts + deterministic scope check — CODE `{CODE}`; 3 agreements `influence_agreements`; 4 event tasks `influence_event_tasks`; 5 outcomes `influence_outcomes`), records only on `handed_over` briefs (409 otherwise); owner-gated: model-written drafts (XD-02), real outreach, e-sign, payouts, price policy, consent forms per market, linking a brief to orders/deliverables/campaign commands; the item adds no AI capability. "
    f"PART TWO CODE at `{CODE}` ({len(FACTS['files'])} files, +{FACTS['insertions']}/-{CODEDEL}): `migrations/influence/003_drafts.sql` (`amc_acl.influence_versions` -> `[1, 2, 3]`; tables `influence_drafts` (kind outreach/press_release/statement, title, author, `current_revision` pointer, `request_key` idempotency, mark columns `checked_revision`/`checked_digest`/`checked_at`/`checked_by`), `influence_draft_revisions` (numbered, append-only) and `influence_scope_checks` (seq, revision, digest, result `within_scope`|`outside_scope`, findings JSON, append-only, partial unique index: one `within_scope` per revision); {CC['policies']} policies, {CC['functions']} trigger functions (fixed / pointer / mark, each step `IF wanted = 'nobody' OR (…)`), column-level UPDATE grant), `app/influence_execution_models.py` (+{CC['guards']} SQLite DRAFT_GUARDS), `app/influence_execution.py` (+{CC['routes']} routes under `/api/tenants/{{tenant_id}}/influence/briefs`: list, read, add 201, revisions 201, scope-checks 201, checked PUT; {CC['excepts']} `except` branches). "
    f"The rule (`scope_findings`): every «quote» and every figure `\\d+(?:[.,]\\d+)*%?` of a draft must be a substring of a current (approved) revision of a brief item, whitespace collapsed; findings listed once in order; a check is written once per request that says something new (replay writes nothing); the mark counts only while it names the current revision and only moves forward. "
    f"Verified: red on old code 4 failed / 5 passed / 10 skipped; SQLite 12 passed / 14 skipped; PostgreSQL lab 26 passed (6 of 7 lab runs were red because of the TEST's raw-SQL controls, none because of the product); mutations {FACTS['mutations_killed']} of {FACTS['mutations']} (`r94_mutate.py`; 2 held); 21 varchar widths ok; inventory 1 passed; ruff clean. "
    f"Default suite on the clean tree `{CODE}`: {COLLECTED} collected / {D['passed']} passed / {D['skipped']} skipped / {SUB} subtests, exit 0, {D['seconds']} s. Fingerprint `{FP}` ({NKEYS} keys) appended {FACTS['append_at']} before the first migrate (ok at the first attempt). "
    f"Records `{HEAD}` (ledger + archive + lessons, {FILES} files, +{ADDED}/-{REMOVED}; model `$W/tmp/r94.py`; sheet fields 10 and 11 grew {G10[10]} and {G10[11]} chars, caps 700/500 — field 11 is 4 chars under its cap for THIS run only; lesson 142 on raw-SQL controls). Checks: spot check 51 ok, guard clean, token scan clean; no phrase check and no seed proof in this run. "
    f"NEXT (run {NEXT}, lock `AD-60`): write the code of AD-60 part three per the checkpoint (agreements `influence_agreements` per prospect, append-only: consent-form reference + digest, contract `drafted` -> `sent_outside` -> `signed`, fee with currency and unit; each line approved by the client contact by revision + digest before `signed`; `migrations/influence/004_agreements.sql` -> `[1, 2, 3, 4]`): open the two feedback notes first, tests first (raw-SQL controls that depend on each other in ONE transaction via `raw_sequence`; positive controls name rows that do not yet carry what the refusal guards), add the owed message-level assertions to the rival test, SQLite/lab, mutations per `except` branch, ruff, item commit, default suite on a clean tree waited for in the foreground (models `$W/tmp/r94.py`, `r93.py`). "
    f"After part three: parts four and five, the page `#/influence`, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; then AD-59, AD-61; REVIEW 8 #12 at run 98; 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED-OWNER {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert old_history.count("removed after run 93 (") == 1 and old_history.count("memory-before-r93/") == 1, old_history[:200]
HISTORY = old_history.replace("removed after run 93 (", f"removed after run {RUN} (").replace("memory-before-r93/", "memory-before-r94/")
ORDER = (f"- Next run order written in the ledger after run {RUN}: code of AD-60 part two at `{CODE}` (records `{HEAD}`); "
         f"run {NEXT} takes the lock with `AD-60` and writes the code of part three (agreements `influence_agreements`, append-only, client approval by revision + digest before `signed`, "
         f"`migrations/influence/004_agreements.sql` -> `[1, 2, 3, 4]`; model `$W/tmp/r94.py`), plus the owed message-level assertions of the rival test; then parts four and five, the page `#/influence`, "
         f"`docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; after AD-60: AD-59, AD-61; REVIEW 8 #12 at run 98, 32-run review at run 97; schedule active (`enabled: 1`), never create a schedule")
DROP = ("- Next run order written in the ledger after ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 93 (")]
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
assert old_pointer.count(STAND) == 1 and "state after run 93 (" in old_pointer
kept_pointer = old_pointer[old_pointer.index(STAND):]
POINTER = (
    f" state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-60 IN_PROGRESS — code of part two committed `{CODE}` (drafts with numbered revisions `influence_drafts`, `influence_draft_revisions`, the rule-based scope check `influence_scope_checks` (every «quote» and figure must stand verbatim in an approved brief revision; one `within_scope` per revision) and the mark «đã kiểm» that only a pass of the current digest allows; migration influence v3, {CC['routes']} routes, {CC['policies']} policies, 4 trigger functions, {CC['guards']} SQLite guards), records `{HEAD}`; "
    f"default-suite floor {COLLECTED} collected / {D['passed']} passed / {D['skipped']} skipped / {SUB} subtests on `{CODE}`; fingerprint `{FP}` ({NKEYS} keys); "
    f"**REVIEW 8 #12 AT RUN 98**, 32-run review at run 97; review-10 caps active (<=700 field 10, <=500 field 11 per run — the `Closing` lint does NOT enforce them: measure field growth by script before the real write; field 11 of AD-60 is near its per-run cap: keep it to a pointer); G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-60`): write the code of AD-60 part three (agreements: tests first, `migrations/influence/004_agreements.sql` -> `[1, 2, 3, 4]`, `influence_agreements`; models `r94.py`/`r93.py`; open the new-table and clock/rollback feedback notes first; raw-SQL controls that depend on each other in ONE transaction; add the owed message-level assertions; run the default suite in the background but WAIT in the foreground — never end a turn with the lock held); then parts four and five, the page, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; then AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 93 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r94-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | state line {len(STATE)} chars | lines {len(lines)} -> {len(new_lines)}")
