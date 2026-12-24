"""Run 97, the memory note: replace the compact state bullet, move the history/order lines, and update the MEMORY.md
index pointer. Dry by default (writes r97-memory-dry.txt); --write applies.
Usage: r97_memory.py <memory dir> <W> <closing facts json> <labels file> <records commit> <commit below it> <spot check ok count> [--write]"""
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
SPOT_OK = sys.argv[7]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 96 ("), current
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
assert len(CODESTAT) == len(FACTS["files"]) and sum(int(row[0]) for row in CODESTAT) == FACTS["insertions"] == 783 and CODEDEL == 16, CODESTAT

RUN = FACTS["run"]
COUNTS = tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5))
FAILED = FACTS["counters_after"][2]
assert COUNTS == (97, 20, 7, 31) and FAILED == 1 and FACTS["tally_delta"] == 0 and RUN == 97
assert FACTS["counters_before"] == [96, 95, 1, 20, 6, 30]
ITEMS = (FACTS["items"]["total"], FACTS["items"]["done"], FACTS["items"]["tally"].get("OPEN", 0), FACTS["items"]["tally"].get("IN_PROGRESS", 0),
         FACTS["items"]["tally"].get("BLOCKED-OWNER", 0))
assert ITEMS == (62, 23, 35, 1, 3), ITEMS
D, COLLECTED, SUB = FACTS["default"], FACTS["collected"], FACTS["subtests"]
assert (D["passed"], D["skipped"], D["exit"], SUB, COLLECTED) == (758, 474, 0, 43, 1232), D
assert (FACTS["mutations"], FACTS["mutations_killed"], FACTS["mutations_except"], FACTS["mutations_summary"], FACTS["widths"]) == (4, 4, 3, 1, 13)
assert (FACTS["lab_tries"], FACTS["lab_failed"], FACTS["sqlite_tries"], FACTS["sqlite_failed"]) == (2, 1, 4, 3)
assert (FACTS["sqlite"][1], FACTS["sqlite"][2], FACTS["lab"][1], FACTS["red"][0], FACTS["red"][2]) == ("25", "26", "50", "4", "4")
CC = FACTS["code_counts"]
assert CC == {"tables": 1, "policies": 3, "functions": 3, "triggers": 3, "guards": 9, "routes": 5, "excepts": 2, "test_funcs": 22}, CC
G10 = {int(n): FACTS["grown"][str(n)] for n in ("10", "11")}
assert G10[10] <= 700 and G10[11] <= 500, G10
LEDGER_LINES = git("show", f"{HEAD}:docs/AMC-AUTO-DEV-LEDGER.md").split("\n")
H60 = next(n for n, line in enumerate(LEDGER_LINES) if line.startswith("### AD-60 · "))
FIELD11_ROW = next(line for line in LEDGER_LINES[H60:] if line.startswith("| 11. Test requirements |"))
assert FIELD11_ROW.rstrip().endswith(f"fingerprint `{FACTS['fingerprint']}`. |"), FIELD11_ROW[-60:]
FP, FPB, NKEYS = FACTS["fingerprint"], FACTS["fingerprint_before"], FACTS["fingerprint_count"]
# The fingerprints are read from the committed lock file by script, never typed from a preview.
KEYS = [key[:12] for key in json.loads((W / "main" / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]]
assert (KEYS[-1], KEYS[-2], len(KEYS), NKEYS) == (FP, FPB, 213, 213) and FP != FPB, KEYS[-3:]
OLD_FP = re.search(r"Fingerprint `([0-9a-f]+)` \((\d+) keys\) appended", OLD_STATE)
assert OLD_FP and (OLD_FP.group(1), int(OLD_FP.group(2))) == (FPB, 212), OLD_FP
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-60f-lock.txt").read_text(encoding="utf-8")).group(1)
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert (W / "logs" / "memory-before-r97").is_dir()
SPOT = (W / "evidence" / "AD-60" / "spotcheck-97.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
SPOTN = re.search(r"RESULT: (\d+) ok, 0 failed", SPOT)
assert SPOTN and SPOTN.group(1) == SPOT_OK == "54", SPOT
RV = FACTS["review"]
assert RV["next_review_run"] == RV["next_r32"] == 98 and RV["r32_stale"] == 97, RV
NEXT = RUN + 1

CARRIED_ANCHOR = "Owner decisions still open:"
KNOWN = "review 9 was held at run 74 after six productive runs, not eight (the review states it)."
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.count(KNOWN) == 1
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
OLD_FIELD11 = "Field 11 of the AD-60 sheet grew 400 of the 500 characters a run may add in run 96 (2087 in total; 311 in run 95, 496 in run 94): keep field 11 to a pointer plus the essentials and put numbers in the measurement rows. "
assert CARRIED.count(OLD_FIELD11) == 1
CARRIED = CARRIED.replace(OLD_FIELD11, f"Field 11 of the AD-60 sheet grew {G10[11]} of the 500 characters a run may add in run 97 ({len(FIELD11_ROW)} in total; 400 in run 96, 311 in run 95, 496 in run 94): keep field 11 to a pointer plus the essentials and put numbers in the measurement rows. ")
SWAPS = (
    ("AD-36 close time 00:11 against 00:10; ",
     "AD-36 close time 00:11 against 00:10 (the Milestone row against the M2 line of section 9); the AGY-03 and SAA-05 rows of section 11 do not say that AD-58 closed and that AD-59 exists; old «Sàn test» sentences cite the sheets AD-57 and AD-58 «ở mục 8» although they moved to archive part E (these three listed in the checkpoint of run 97 for the reviews); the matrix blocker row of section 11 was corrected in run 97 (one row without a test, not two); "),
    ("the «Chờ chủ dự án» row of section 0 names XD-01 and XD-02 while the other lists name XD-02 only (the owner list of «Việc kế» corrected in run 96); ",
     "the «Chờ chủ dự án» row of section 0 names XD-01 and XD-02 while «Kế tiếp» named XD-02 only (the owner list of «Việc kế» corrected in run 96, that of «Kế tiếp» in run 97); "),
    ("(decision row of run 94 in archive part B; not revisited in part four, which has no letter; revisit in part five)",
     "(decision row of run 94 in archive part B; not revisited in parts four and five, which have no letter; revisit when the page of part two is built)"),
)
for old, new in SWAPS:
    assert CARRIED.count(old) == 1, (old[:50], CARRIED.count(old))
    CARRIED = CARRIED.replace(old, new)
STATE = (
    f"- Current state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {RUN} (`AD-60f`, item `AD-60`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes), {FACTS['gap']} minutes after run 96; app reported `enabled: 1 | status: active` at pre-lock; no BUSY line; the default suite ({D['seconds']} s) and the final lab run ({FACTS['lab'][4]} s) ran in the background and were waited for in the foreground, so the turn never ended with the lock held. "
    f"AD-60 IN_PROGRESS (MKT-14 outside its acceptance signal; 15-field sheet in ledger section 8; 9 design decisions in archive part B — the ninth is the outcomes of run 97; 3 sources in part C): five sandbox parts following WF-15, ALL FIVE NOW HAVE CODE (1 research + shortlist — CODE `7f27941`; 2 drafts + deterministic scope check — CODE `08940d2`; 3 agreements — CODE `2d4fb97`; 4 event tasks — CODE `ecc2f15`; 5 outcomes — CODE `{CODE}`), records only on `handed_over` briefs (409 otherwise); owner-gated: model-written drafts (XD-02), real outreach, e-sign, payouts, price policy, consent forms per market, linking a brief to orders/deliverables/campaign commands; the item adds no AI capability; no page and no module doc yet. "
    f"PART FIVE CODE at `{CODE}` ({len(FACTS['files'])} files, +{FACTS['insertions']}/-{CODEDEL}): `migrations/influence/006_outcomes.sql` (`amc_acl.influence_versions` -> `[1, 2, 3, 4, 5, 6]`; table `influence_outcomes` per handed-over brief: exactly one of `prospect_id`/`draft_id` (CHECK and the insert policy both keep it), `post_address` as text and never loaded, `posted_on`, four non-negative counts reach/views/interactions/reposts, `source` non-blank and `source_date` with `source_date >= posted_on`, `status` `declared`|`reconciled` with `receipt_digest` (64 lower-case hex), `reconciled_at` and `reconciled_by` all present iff reconciled, `version`, request key + digest; UPDATE grant on the status, receipt, version and `updated_at` columns only); {CC['policies']} policies; {CC['functions']} trigger functions in alphabetical name order `influence_outcome_fixed` / `_reconcile` / `_step` (55000 for fixed columns, nothing changed, a change to a reconciled row, a receipt without the status change, a version step other than +1; 42501 when nobody reconciles); {CC['guards']} SQLite OUTCOME_GUARDS; `app/influence_execution.py` (+{CC['routes']} routes: GET list, GET `summary` computed at read with `computed_at`, reconciled apart from declared, GET one, POST 201, PUT `…/receipt`; {CC['excepts']} `except DBAPIError` branches, one per write route; the model is imported under the alias `Measure` because part one has a pydantic `class Outcome`). "
    "Verified: red on old code 4 failed / 0 passed / 4 skipped; SQLite 25 passed / 26 skipped (3 of 4 runs red before green: one cause in the PRODUCT — the read route of one outcome was missing — the others in the tests); PostgreSQL lab 50 passed (1 of 2 runs red: the test expected 23514 where the INSERT row policy refuses first with 42501); mutations 4 of 4 (`r97_mutate.py`: 3 on the 2 except branches, 1 on the split of the summary, each killed by its intended test); 13 varchar widths ok; inventory 1 passed (`prospect_id`, `draft_id` of the new route pinned); ruff clean. "
    f"Default suite on the clean tree `{CODE}`: {COLLECTED} collected / {D['passed']} passed / {D['skipped']} skipped / {SUB} subtests, exit 0, {D['seconds']} s. Fingerprint `{FP}` ({NKEYS} keys) appended {FACTS['append_at']} before the only migrate (current at the first attempt). "
    f"Records `{HEAD}` (ledger + archive + lessons, {FILES} files, +{ADDED}/-{REMOVED}; model `$W/tmp/r97.py`; sheet fields 10 and 11 grew {G10[10]} and {G10[11]} chars, caps 700/500; lesson 145: on INSERT the WITH CHECK policy is evaluated before the CHECK constraints). Three stale ledger places corrected with asserted swaps: the date of the next 32-run review in «Lịch» and «Việc kế» (97 -> 98 by the rule written in the row itself: the failed run 71 moves it by one run), the opening of the matrix blocker row of section 11 (one row without a test), the owner list of «Kế tiếp». Reading the provisional preview caught four wrong statements before the write (a run number from arithmetic, the number of the next review in the caps rule, a raw-SQL helper name, «red SQLite runs because of the tests»); three stale-row claims of the run-96 summary did not hold under a command and were not written. Checks: spot check {SPOTN.group(1)} ok (one typed expectation of the check corrected), guard clean, token scan clean; no phrase check and no seed proof in this run. The two feedback notes were not re-opened as files in run 97 (their content was in context). "
    f"NEXT (run {NEXT}, lock `AD-60`): opens with TWO reviews — review 8 #12 (model `$W/tmp/r82.py`: review by the numbers of a script, re-check the archive, fix stale rows of section 0, item work may ride along) and the third 32-run review (model `$W/tmp/r65.py`: re-read the roadmap of section 9, ask what created value for users, what important function is missing — the page of the five parts — and whether the work is too complicated; update section 9 if needed); reset the counters only after each review; THEN the page `#/influence` of all five parts (Chromium journeys at 1440/820/390 px, light and dark, keyboard; import the `client` fixture of `tests/browser_c3_content_gate.py`; wait for animations under reduced motion), `docs/INFLUENCE-OPERATIONS.md` after `docs/PR16-ONBOARDING.md`, close AD-60 at L3 in lab (models `$W/tmp/r79.py`, `r86.py`); owed design question to decide before the page: no path to correct a declared figure before it is reconciled (sheet field 15) — amend the sheet before code if a route is added. "
    f"After AD-60: AD-59, AD-61. Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} failed, {COUNTS[1]} without the lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED-OWNER {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert old_history.count("removed after run 96 (") == 1 and old_history.count("memory-before-r96/") == 1, old_history[:200]
HISTORY = old_history.replace("removed after run 96 (", f"removed after run {RUN} (").replace("memory-before-r96/", "memory-before-r97/")
ORDER = (f"- Next run order written in the ledger after run {RUN}: code of AD-60 part five at `{CODE}` (records `{HEAD}`); "
         f"run {NEXT} takes the lock with `AD-60` and OPENS WITH TWO REVIEWS (review 8 #12 and the third 32-run review — its date corrected in run 97 from 97 to 98: the failed run 71 moves it by one run; "
         f"models `$W/tmp/r82.py` and `r65.py`), then the page `#/influence` of the five parts, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; after AD-60: AD-59, AD-61; "
         f"schedule active (`enabled: 1`), never create a schedule")
DROP = ("- Next run order written in the ledger after ", "- History kept below: ")
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 96 (")]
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
assert old_pointer.count(STAND) == 1 and "state after run 96 (" in old_pointer
kept_pointer = old_pointer[old_pointer.index(STAND):]
# The tail of the pointer was carried from older runs and still said DONE 22; the item counts come from the facts.
ITEM_TAIL = "items 62, DONE 22 "
assert kept_pointer.endswith(ITEM_TAIL) and kept_pointer.count(ITEM_TAIL) == 1 and ITEMS[0] == 62 and ITEMS[1] == 23, kept_pointer[-90:]
kept_pointer = kept_pointer[: -len(ITEM_TAIL)] + f"items {ITEMS[0]}, DONE {ITEMS[1]} "
POINTER = (
    f" state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-60 IN_PROGRESS — code of part five committed `{CODE}` (outcomes `influence_outcomes` per handed-over brief: about one prospect or one draft, post address as text, posted date, four declared figures, source and source date; `declared` -> `reconciled` only with a receipt digest, then closed to change; totals computed at read, reconciled apart from declared; migration influence v6 `[1, 2, 3, 4, 5, 6]`; {CC['routes']} routes, {CC['policies']} policies, {CC['functions']} trigger functions, {CC['guards']} SQLite guards; one `except DBAPIError` branch per write route; owed design question: no path to correct a declared figure before reconcile), records `{HEAD}`; "
    f"default-suite floor {COLLECTED} collected / {D['passed']} passed / {D['skipped']} skipped / {SUB} subtests on `{CODE}`; fingerprint `{FP}` ({NKEYS} keys); "
    f"**RUN {NEXT} OPENS WITH TWO REVIEWS: REVIEW 8 #12 AND THE THIRD 32-RUN REVIEW** (the date of the latter was corrected in run 97 from 97 to 98: the failed run 71 moves it by one run, by the rule written in the «Lịch» row); review-10 caps active (<=700 field 10, <=500 field 11 per run — the `Closing` lint does NOT enforce them: measure field growth by script before the real write; keep field 11 of AD-60 to a pointer); G-10 awaits owner. "
    f"Run {NEXT} (lock `AD-60`): the two reviews first (review by the numbers of a script, re-check the archive, fix stale rows of section 0, item work may ride along; the 32-run review re-reads the roadmap of section 9 and the counters are reset only after it), then the page `#/influence` of the five parts, `docs/INFLUENCE-OPERATIONS.md`, close at L3 in lab; then AD-59, AD-61; after a context compaction every stale-row finding of a summary is a claim until a command shows the snippet (run 97: three of seven did not hold); "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 11, {COUNTS[3]} since review 32; " + kept_pointer
)
itext = itext.replace(line, line[:start] + POINTER + line[end:], 1)
assert f"state after run {RUN} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 96 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r97-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | note {len(note)} -> {len(text.encode('utf-8'))} bytes | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | state line {len(STATE)} chars | lines {len(lines)} -> {len(new_lines)}")
