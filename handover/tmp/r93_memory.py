"""Run 93, the memory note: replace the compact state bullet, move the history/order lines, and update the MEMORY.md
index pointer. Dry by default (writes r93-memory-dry.txt); --write applies.
Usage: r93_memory.py <memory dir> <W> <closing facts json> <labels file> <records commit> <commit below it> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 92 ("), current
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

RUN = FACTS["run"]
COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (93, 20, 3, 27) and FAILED == 1 and FACTS["tally_delta"] == 3 and RUN == 93
assert FACTS["counters_before"] == [92, 91, 1, 17, 2, 26]
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0),
         FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
assert ITEMS == (62, 23, 35, 1, 3), ITEMS
D, COLLECTED, SUB = FACTS["default"], FACTS["collected"], FACTS["subtests"]
assert (D["passed"], D["skipped"], D["exit"], SUB, COLLECTED) == (742, 458, 0, 43, 1200), D
assert (FACTS["mutations"], FACTS["mutations_killed"], FACTS["widths"], FACTS["crossed"]) == (5, 5, 27, 14)
CC = FACTS["code_counts"]
assert CC == {"tables": 2, "policies": 5, "functions": 2, "triggers": 2, "routes": 7, "excepts": 5, "guards": 12, "test_funcs": 6}, CC
G10 = {n: FACTS["grown"][str(n)] for n in (10, 11)}
assert G10 == {10: 437, 11: 408} and G10[10] <= 700 and G10[11] <= 500, G10
FP, FP1, FPB, NKEYS = FACTS["fingerprint"], FACTS["fingerprint_first"], FACTS["fingerprint_before"], FACTS["fingerprint_count"]
assert (FP, FP1, FPB, NKEYS) == ("a6e3d0530902", "965093d92aac", "9e5565ce9e6b", 208)
CODESTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", CODE).split("\n") if line.strip()]
CODEDEL = sum(int(row[1]) for row in CODESTAT)
assert len(CODESTAT) == len(FACTS["files"]) and sum(int(row[0]) for row in CODESTAT) == FACTS["insertions"] == 1180, CODESTAT
OLD_FP = re.search(r"Fingerprint `([0-9a-f]+)` \((\d+) keys\) unchanged", OLD_STATE)
assert OLD_FP and (OLD_FP.group(1), int(OLD_FP.group(2))) == (FPB, 206), OLD_FP
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-60b-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r93").is_dir()
SPOT = (W / "evidence" / "AD-60" / "spotcheck-93.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 51 ok, 0 failed", SPOT
NEXT = RUN + 1

CARRIED_ANCHOR = "Owner decisions still open:"
KNOWN = "review 9 was held at run 74 after six productive runs, not eight (the review states it)."
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.count(KNOWN) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
CARRIED = CARRIED.replace(KNOWN, KNOWN + " The phrase check and the seed proof of the preview were not run in run 93 (closed under the two-hour rule); the SQLite arm injects failures on 4 of 5 `except` branches of `app/influence_execution.py` (the decision branch is lab-only).")
STATE = (
    f"- Current state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {RUN} (`AD-60b`, item `AD-60`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes: the default suite was started in the background at 12:04 and ended 12:16, but no tool call of the turn ran from 12:10 to 13:32 while three scheduled activations were queued, so the lock was past the two-hour mark when work resumed; the three were recorded as BUSY lines and folded), {FACTS['gap']} minutes after run 92; app reported `enabled: 1 | status: active` at pre-lock. "
    f"AD-60 IN_PROGRESS (MKT-14 outside its acceptance signal; 15-field sheet in ledger section 8 written before code; 6 design decisions in archive part B, the sixth holds each part's closing journey; 3 sources in part C): five sandbox parts following WF-15 (1 research + shortlist — CODE DONE; 2 drafts with the deterministic scope check `influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`; 3 agreements `influence_agreements`; 4 event tasks `influence_event_tasks`; 5 outcomes `influence_outcomes`), records only on `handed_over` briefs (409 otherwise); owner-gated: model-written drafts (XD-02), real outreach, e-sign, payouts, price policy, consent forms per market, linking a brief to orders/deliveries/campaign commands; the item adds no AI capability. "
    f"PART ONE CODE at `{CODE}` ({len(FACTS['files'])} files, +{FACTS['insertions']}/-{CODEDEL}): `migrations/influence/002_execution.sql` (`amc_acl.influence_versions` -> `[1, 2]`; tables `influence_prospects` (kind kol/koc/media, 9 content fields, status researched<->shortlisted, version +1 per change, outcome NULL->contacted->agreed|declined, request_key idempotency, content_digest) and `influence_prospect_decisions` (seq per prospect, approved|rejected, bound to the content digest, reason required for rejected, append-only); {CC['policies']} policies, 2 trigger functions with `IF wanted = 'nobody' OR (…)`; column-level UPDATE grant), `app/influence_execution_models.py` ({CC['guards']} SQLite GUARDS), `app/influence_execution.py` ({CC['routes']} routes under `/api/tenants/{{tenant_id}}/influence/briefs`: list, read, add 201, edit, status, decisions 201, outcome; {CC['excepts']} `except` branches; no parent `FOR UPDATE` on any path), startup gate at version 2, `tests/test_influence_execution.py` ({CC['test_funcs']} functions, 11 collected). "
    f"Verified: red on old code 5 failed / 6 skipped; SQLite 8 passed / 10 skipped; PostgreSQL lab 18 passed; 5/5 mutations (`r93_mutate.py`); 27 varchar widths ok; inventory 1 passed; ruff clean. The first draft install caught a real defect on the lab: a CHECK passes on NULL (`length(trim(NULL)) > 0`), fixed with `coalesce(length(trim(reason)), 0) > 0` before the commit (draft objects dropped by `r93_reinstall.py`, second fingerprint, re-migrate). "
    f"Default suite on the clean tree `{CODE}`: {COLLECTED} collected / {D['passed']} passed / {D['skipped']} skipped / {SUB} subtests, exit 0, {D['seconds']} s. Fingerprint `{FP}` ({NKEYS} keys) appended {FACTS['append_at']} before the second migrate; `{FP1}` ({NKEYS - 1} keys) at {FACTS['append1']} before the first. "
    f"Records `{HEAD}` (ledger + archive + lessons, {FILES} files, +{ADDED}/-{REMOVED}; model `$W/tmp/r93.py`; sheet fields 10 and 11 grew {G10[10]} and {G10[11]} chars, caps 700/500; lesson 141 on CHECK/NULL). Checks: spot check 51 ok, guard clean, token scan clean, code cross-check 14/14; no phrase check and no seed proof in this run. "
    f"NEXT (run {NEXT}, lock `AD-60`): write the code of AD-60 part two per the checkpoint (drafts `outreach`/`press_release`/`statement` with numbered revisions and digests; deterministic scope check: every «quote» and figure must appear verbatim in an approved brief revision; result `outside_scope`|`within_scope` append-only and bound to revision + digest; mark «đã kiểm» only with `within_scope` of that digest; `migrations/influence/003_drafts.sql` -> `[1, 2, 3]`): open the two feedback notes first, tests first, SQLite/lab, mutations per `except` branch, ruff, item commit, default suite on a clean tree — run the suite in the FOREGROUND (until-loop, never end the turn with the lock held; models `$W/tmp/r88.py`, `r89.py`, `r93.py`). "
    f"After part two: parts three to five, the page `#/influence`, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; then AD-59, AD-61; REVIEW 8 #12 at run 98; 32-run review at run 97. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED-OWNER {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert old_history.count("removed after run 92 (") == 1 and old_history.count("memory-before-r92/") == 1, old_history[:200]
HISTORY = old_history.replace("removed after run 92 (", f"removed after run {RUN} (").replace("memory-before-r92/", "memory-before-r93/")
ORDER = (f"- Next run order written in the ledger after run {RUN}: code of AD-60 part one at `{CODE}` (records `{HEAD}`); "
         f"run {NEXT} takes the lock with `AD-60` and writes the code of part two (drafts + deterministic scope check, `influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`, "
         f"`migrations/influence/003_drafts.sql` -> `[1, 2, 3]`; model `$W/tmp/r93.py`, `r88.py`/`r89.py`), then parts three to five, the page `#/influence`, "
         f"`docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; after AD-60: AD-59, AD-61; REVIEW 8 #12 at run 98, 32-run review at run 97; schedule active (`enabled: 1`), never create a schedule")
DROP = ("- Next run order written in the ledger after ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 92 (")]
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
assert old_pointer.count(STAND) == 1 and "state after run 92 (" in old_pointer
kept_pointer = old_pointer[old_pointer.index(STAND):]
POINTER = (
    f" state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-60 IN_PROGRESS — code of part one committed `{CODE}` (research list + shortlist on a handed-over brief: `influence_prospects`, `influence_prospect_decisions`, client decisions bound to the content digest, outcomes contacted -> agreed|declined, migration influence v2, {CC['routes']} routes, {CC['policies']} policies, 2 triggers, {CC['guards']} SQLite guards; 15-field sheet in ledger section 8 with 6 design decisions in archive part B), records `{HEAD}`; "
    f"default-suite floor {COLLECTED} collected / {D['passed']} passed / {D['skipped']} skipped / {SUB} subtests on `{CODE}`; fingerprint `{FP}` ({NKEYS} keys); "
    f"**REVIEW 8 #12 AT RUN 98**, 32-run review at run 97; review-10 caps active (<=700 field 10, <=500 field 11 per run — the `Closing` lint does NOT enforce them: measure field growth by script before the real write); G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-60`): write the code of AD-60 part two (drafts + deterministic scope check: tests first, `migrations/influence/003_drafts.sql` -> `[1, 2, 3]`, `influence_drafts`, `influence_draft_revisions`, `influence_scope_checks`; models `r93.py`/`r88.py`/`r89.py`; open the new-table and clock/rollback feedback notes first; run the default suite in the FOREGROUND (until-loop) and never end a turn with the lock held — run 93 lost 82 minutes that way); then parts three to five, the page, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; then AD-59, AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 92 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r93-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | state line {len(STATE)} chars | lines {len(lines)} -> {len(new_lines)}")
