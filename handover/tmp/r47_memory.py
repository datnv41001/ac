"""Memory update after run 47: the consolidated state bullet of the project note is edited in place, three bullets with the run-47
record go after the run-46 «Next run order» bullet, and the «state» span of the index pointer is replaced.
Usage: r47_memory.py <memory dir> <ledger> <close HH:MM> <HEAD commit> <records commit> <test commit> <first test commit> <release HH:MM:SS> [--write]
The counters, the floor and the row-3 counts of the index pointer are read from the ledger rows, never typed. Without --write only the anchors are checked."""
import re
import sys
from pathlib import Path

folder, ledger, close, head, records, test, first, release = (Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:9])
write = "--write" in sys.argv
assert all(len(value) == 7 for value in (head, records, test, first)), (head, records, test, first)
note, index = folder / "amc-project-location-and-env-caveats.md", folder / "MEMORY.md"
text = note.read_text(encoding="utf-8")
rows = index.read_text(encoding="utf-8")
assert "\r" not in text and "\r" not in rows
lines = text.split("\n")
book = ledger.read_text(encoding="utf-8").replace("\r\n", "\n")


def counter(prefix):
    found = [row for row in book.split("\n") if row.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return int(found[0].split("|")[2].strip())


productive, nolock, since8, since32 = (counter(prefix) for prefix in (
    "| Trong đó có tiến triển | ", "| Lượt BUSY hoặc BLOCKED: không có khóa | ", "| Lượt có tiến triển từ review 8 gần nhất | ", "| Lượt có tiến triển từ lần rà 32 gần nhất | "))
if write:  # in dry mode, before the ledger close, the counters still hold the previous run
    assert (productive, since8, since32) == (47, 5, 14), (productive, nolock, since8, since32)
floor = [row for row in book.split("\n") if row.startswith("| Kiểm thử |")]
assert len(floor) == 1, len(floor)
numbers = floor[0].split("Mặc định ")[1].split(" subtest đạt")[0]
collected, passed, skipped, subtests = (int(value) for value in re.search(r"(\d+) phép thử trên SQLite: (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+)", numbers).groups())
working = [row for row in book.split("\n") if row.startswith("| Hạng mục đang làm |")]
book_rows = book.split("\n")
sheet = next(n for n, row in enumerate(book_rows) if row.startswith("### AD-05 "))  # several sheets have a field 10; the AD-05 one is meant
criteria = [row for row in book_rows[sheet:] if row.startswith("| 10. Acceptance criteria |")][:1]
assert len(working) == len(criteria) == 1, (len(working), len(criteria))
unchecked = int(re.search(r"(\d+) trường chưa đối chiếu với phép thử \(", working[0]).group(1))
unswept = int(re.search(r"còn (\d+) thao tác chưa có phép thử dòng 3 ghi trong ma trận", working[0]).group(1))
swept = int(re.findall(r"dòng 3 có (\d+) thao tác có phép thử", criteria[0])[-1])
# The fields of the next order are those in routes (swept ones and the partial route); the `distribution.*` fields wait for the worker-pool pipeline.
plan = [row for row in book_rows if row.startswith("| Việc kế |")]
assert len(plan) == 1, len(plan)
in_swept = int(re.search(r"\(1\) (\d+) trường chưa đối chiếu ở \d+ route đã quét", plan[0]).group(1))
in_partial = int(re.search(r"và (\d+) trường của `sandbox/commands`", plan[0]).group(1))
remaining = in_swept + in_partial
if write:
    assert (swept, unswept, unchecked, remaining) == (29, 6, 10, 7), (swept, unswept, unchecked, remaining)


def once(hay, needle, label):
    assert hay.count(needle) == 1, (label, hay.count(needle), needle[:70])
    return hay


def span(hay, start, end, replacement, label):
    """Replace the text from `start` (inclusive) up to the end of `end`; both must occur once."""
    once(hay, start, label + " start")
    once(hay, end, label + " end")
    at = hay.index(start)
    stop = hay.index(end, at) + len(end)
    return hay[:at] + replacement + hay[stop:]


STATE_PREFIX_OLD, STATE_PREFIX_NEW = "- Current state after run 46 (", "- Current state after run 47 ("
state_at = [i for i, row in enumerate(lines) if row.startswith(STATE_PREFIX_OLD)]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]
state = state.replace(STATE_PREFIX_OLD, STATE_PREFIX_NEW, 1)
OLD_HEAD = "state after run 46 (2026-12-12 17:26, HEAD `b9bf6e6`;"
state = once(state, OLD_HEAD, "state head").replace(OLD_HEAD, f"state after run 47 (2026-12-12 {close}, HEAD `{head}`;")
DETAILS = (
    "10 in the new routes = 9 untouched + the open one); run 47 (`" + test + "` tests, `" + records + "` records): the knowledge authorize group of row 3 is closed — "
    "`tests/test_knowledge_authorize_identifier_scope.py` (2 tests on both arms: `previous_receipt` = a real queue receipt of another tenant in a qa authorization → 404 «Knowledge resource not found» "
    "twice on one key, the answer a random id gets as well; control: the same key with the own receipt → 200, replay equal, then the bound key with the foreign receipt → 409 «Command key already used "
    "with different inputs»; `target.campaign_id`, `target.brief_id` (whole target, campaign only, brief only of another scope) on a campaign-bound preview → 409 «Snapshot target differs; a brand "
    "foundation receipt cannot authorize campaign work» twice on one key; control: the same key with the own target → 200 with `target.kind` `campaign_brief`); classification "
    "`$W/evidence/AD-05/row3-unchecked-fields-classification.json` (rebuilt in place by `$W/tmp/r47_classify.py <previous classification json> <out json>`; copy the previous file to tmp first): "
    "29 fields — 21 tested (17 by the run-46 file, 3 by the run-47 file, `claim` by the existing `tests/test_clarification_proposal_scope.py`), 1 reason, 7 OPEN: `intake_fields.id` of `engine/plans` "
    "(a Selections object handed to `business_intake.issue`, `app/campaign_planner_pack.py` line 111); `qualification_revision` of `content-evidence/research-instructions` and "
    "`content-evidence/resolutions` (`approved_mandate` in `app/c3_evidence_review.py` lines 125, 137, 287, 301) and of `studio/content-handoff` (`app/c3_strategy_handoff.py` lines 356, 394) — "
    "`approved_mandate` = scoped `store.get(KnowledgeRevision, id_)` (404), then approver, category and active-qualification checks (409); each route needs its own valid journey before a foreign id "
    "can be sent; `actor_key`, `details.schema_id`, `lines.allocation_id` of `sandbox/commands` (handler not read; the module is not `app/sandbox*.py`); plus the 3 `distribution.*` fields of "
    "`storyboard-edition` open since run 45. LOOKUPS of the authorize route (`app/business_knowledge.py` lines 216–249): the snapshot by scoped `s.get` (404); the pair (campaign, brief) of the "
    "snapshot compared with the target of the body BEFORE any lookup (409); the prior receipt by scoped `s.get(m.KnowledgeCommand, …)` (404), then operation, snapshot and digest checks (409 «Prior "
    "receipt covers a different operation or snapshot»); `describe(s, body.target, lock=True)` runs in prepare. MUTATIONS (7 runs, all reverted): the receipt lookup without its scope filter → red on "
    "SQLite (409 instead of 404) and GREEN on PostgreSQL, where `knowledge_commands` has row-level security enabled and forced (policy `knowledge_read`; catalog read in "
    "`$W/logs/AD-05ab-rls-catalog.log`, not traced at the lookup this run); the pair comparison removed (`if False`) → red on both arms (404 instead of 409: `describe` holds). Floor "
    + f"{collected} / {passed} / {skipped} / {subtests}" + " on `" + test + "`; row 3 after run 47: 29 operations with tests, 2 closed by reason, 1 not applicable, 1 partial, 6 without a row-3 test "
    "recorded in the matrix, 10 fields never compared with a test (4 in 4 swept routes, 3 in `sandbox/commands`, 3 `distribution.*`); a route or a field turns the inventory test red"
)
state = span(state, "10 in the new routes = 9 untouched + the open one);", "a route or a field turns the inventory test red", DETAILS, "run 46 details")
TOOLS = (
    "`$W/tmp/r47.json` is the latest model for test-adding runs (built by `$W/tmp/r47_spec.py <r46.json> <classification json> <repo> <W> <out>`; every «old» text of a swap is cut from the real ledger "
    "row at the previous records commit by `span(prefix, start, end)`; the generator asserts that its own copies exist in the evidence folder, so copy the scripts there BEFORE running it (a placeholder "
    "copy of the previous spec under the new name works); it asserts that every swap keeps the pipe count of its row — a span that ends at `| IN_PROGRESS |` includes the state cell, so cut it "
    "(`ITEM_KEEP[:-len(STATE)]`) and write the state once (`$W/tmp/r38_check_preview.py` reports `CHANGED [5] -> 7` otherwise; its «OLD ROW NOT FOUND» on the section 11 blocker row is a known false "
    "alarm); the generator reads the run tally and names the fires without a lock in the schedule row, as the closing tool adds them to the fourth counter; `test_run_close.py` accepts "
    "`expect.code_commits`; `summary_of` needs a line with «N passed» or «N failed» in EVERY arm log; mutations: `$W/tmp/code_mutate.py` for one change (SQLite), "
    "`$W/tmp/r40_mutate_multi.py <repo> <test> <log> <spec.json>...` for several (cumulative on one file is fine); the anchor block of the LAST function of a module ends with the file — "
    "`min()` over an empty list of marks crashes; a probe under a mutation = a throwaway `tests/_probe_*.py` given to the tool as the test file, deleted afterwards; a control must be checked on its "
    "positive side before it proves «nothing recorded»: the command key itself is the control (the own body is still accepted under the same key after the refusals; once recorded the key answers 409); "
    "`$W/tmp/code_mutate.py` strips `AMC_TEST_PG`: for the PostgreSQL arm use `$W/tmp/code_mutate_pg.py` (exists since run 35; listed in `tools-sha256.txt`, whose rows read `<hash> *<name>`) AND "
    "`export AMC_TEST_PG=1` in the same subshell — the env file does not set it, otherwise the run repeats the SQLite arm («1 failed, 1 passed, 2 skipped») under a `-pg` log name; a mutation spec must "
    "keep the not-found branch of the lookup it replaces: `s.get(T, key)` → `s.db.query(T).filter(T.id == key).scalar() or missing()` (plain `s.db.get` made a random id a 500 and the test red at "
    "the wrong line; read the failed test line in the log before a red counts); a mutation that stays green on PostgreSQL may be RLS (`knowledge_snapshots`, `knowledge_commands`: read the flags and "
    "policy names of `pg_class` and `pg_policies` through `DATABASE_URL` of the lab env, printing nothing else; trace with `$W/tmp/r45_probe_mutation.py`); in the default suite every function of a file "
    "that uses the `api` fixture adds one passed SQLite variant and one SKIPPED PostgreSQL variant (the dot line reads pass, skip, pass, skip: `.s.s` for two tests), so a two-test file is +2 passed "
    "and +2 skipped; `$W/tmp/r43_preview_rows.py <preview> <repo> <out>` prints only the changed span of each row; `doc_shape_check.py` and `doc_eol_check.py` take the repo path first and the four "
    "file names after them; native Python cannot open `/c/...` paths inside `-c` code — use `cygpath -m` (Git Bash converts path arguments, not strings embedded in code); in the memory scripts "
    "`span()` replaces its END anchor as well, so the replacement must re-write the heading or lead-in the following text needs, and a new memory script is checked in dry mode against the current "
    "note as soon as it is written, long before the close; the run tally is written by the agent when the prompt of a fire arrives, so fires that land inside a running turn are tallied only after it "
    "ends; after a context compaction in the middle of a run (what run 47 did — the agent's own reading of the protocol, not an owner decision): check that the ledger sha256 equals the one proven at "
    "the start of the run, re-read section 0 and the whole write preview, and say in the report that the full re-read was not repeated; THE SIX COUNTERS OF LEDGER SECTION 0 ARE DERIVED, NEVER TYPED:"
)
state = span(state, "`$W/tmp/r46.json` is the latest model for test-adding runs", "long before the close; THE SIX COUNTERS OF LEDGER SECTION 0 ARE DERIVED, NEVER TYPED:", TOOLS, "tools")
state = span(
    state,
    "NEXT: run 47 (lock item `AD-05`) starts directly with AD-05",
    "then the five unswept Studio production routes under ",  # the lead-in of the text that follows is written again below
    "NEXT: run 48 (lock item `AD-05`) starts directly with AD-05, no review opening (the fifth review was written in run 42; the sixth opens at run 50): the 7 unchecked identifier fields of row 3 — "
    "`intake_fields.id` of `engine/plans`; `qualification_revision` of `content-evidence/research-instructions`, `content-evidence/resolutions` (`approved_mandate` in `app/c3_evidence_review.py`) and "
    "`studio/content-handoff` (`app/c3_strategy_handoff.py`): a scoped `store.get` (404 for a revision of another scope), but each route needs its own valid journey before the foreign id can be sent; "
    "`actor_key`, `details.schema_id`, `lines.allocation_id` of `sandbox/commands` (handler not read yet; table: `$W/evidence/AD-05/row3-unchecked-fields-classification.json`, entries with status "
    "open): for each field read how its handler looks it up, send a REAL record of another scope (the whole parent and each child for a nested field), observe «nothing recorded» through the API with a "
    "control checked on its positive side, record a reason for fields that cannot select a record of another scope; the 3 `distribution.*` fields wait for the worker-pool pipeline with the five Studio "
    "production routes, then the five unswept Studio production routes under ",
    "next",
)
OLD_COUNTERS = ("counters «since review 8» is 4 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 13 (the next 32-run review opens at run 65; derived by script from the "
                "previous records commit since run 44);")
state = once(state, OLD_COUNTERS, "counters").replace(
    OLD_COUNTERS,
    f"counters «since review 8» is {since8} (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is {since32} (the next 32-run review opens at run 65; "
    "derived by script from the previous records commit since run 44);")
assert state.count("\n") == 0 and all(ord(ch) >= 32 for ch in state)

ANCHOR = "- Next run order written in the ledger after run 46: run 47 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- SUPERSEDED after run 47 (the three fields of `knowledge/authorize` have tests): the order written after run 46 had run 47 do the 10 unchecked fields of row 3. "
    "What happened: `previous_receipt`, `target.campaign_id`, `target.brief_id` have tests in `tests/test_knowledge_authorize_identifier_scope.py`; 7 fields stay open "
    "(4 in 4 swept routes + 3 in `sandbox/commands`); the 3 `distribution.*` fields still wait for the worker-pool pipeline.",
    f"- Forty-seventh scheduled run (lock item `AD-05`, token log `AD-05ab-run-begin.out`, 17:30:05 to {release} on 2026-12-12, ledger close {close}; commits `{test}` (tests), `{records}` (records); "
    f"no file under `app/` changed; no model call; HEAD `{head}`, backup equal). The ledger was proven by delta at the start of the run (`$W/tmp/r43_ledger_delta.py` against `b9bf6e6`: 20 of 20 "
    "changed lines keep their labels) and section 0 was read in full; the context was compacted in the middle of the run (after the second probe file was written, before it ran): the ledger sha256 "
    "was checked equal to the one of the lock moment, section 0 was re-read in full and the whole write preview was read — the full re-read after the compaction was NOT repeated. ROUTE AND FIXTURES: "
    "`POST …/knowledge/authorize` (`app/business_knowledge.py` lines 216–249); `lab(api, name)` and `queue()` of `tests/test_knowledge_authorize_scope.py` give a brand-foundation preview that its "
    "owner can queue (so a queue receipt exists); a campaign-bound preview: `campaign_target(api, actor, path)` = viewer account + `invite_member(role=\"client_viewer\")` + campaign + brief, the brief "
    "submitted by its viewer with `DATA` of `tests/test_workforce.py` (PUT `…/workforce/briefs/<id>/submission` → 200), then `/previews` with `claims=[claim id]` and `target`, then queue with the "
    "same target → 200; `path.split(\"/\")[3, 5, 7]` = tenant, client, brand; `Ref` is exactly 36 chars (a random id is `str(uuid4())`); a marketing manifest snapshot is not queueable through this "
    "route (404 even with its own target); with any target a brand-foundation preview answers 409 «Snapshot target differs…». TWO PROBES on the lab (`$W/logs/AD-05ab-probe1.log`, `AD-05ab-probe2.log`). "
    f"Default suite on `{test}`: {collected} collected, {passed} passed, {skipped} skipped, {subtests} subtests. Counters derived by script: 47 productive, {nolock} without lock, {since8} since review 8, "
    f"{since32} since review 32. Slips caught by assertions or checks, none reached the ledger: a typed 20 for the 17 run-46 fields in `r47_classify.py`; a wrong tuple order in `r47_spec.py`; a dry run "
    "whose sheet row had 7 pipes instead of 5 (state cell written twice); the first closing expectation said «skips unchanged» from a misread dot line — the suite measured 384.",
    "- Next run order written in the ledger after run 47: run 48 (lock item `AD-05`) starts directly with AD-05, no review opening (the sixth eight-run review opens at run 50): the 7 unchecked "
    "identifier fields of row 3 — `intake_fields.id` of `engine/plans`; `qualification_revision` of `content-evidence/research-instructions`, `content-evidence/resolutions`, `studio/content-handoff`; "
    "`actor_key`, `details.schema_id`, `lines.allocation_id` of `sandbox/commands`. Step 0: for each field read how its handler looks it up; write tests only for fields that select a record of another "
    "scope, with a real record of that scope; reasons in the matrix for the rest. Then the five Studio production routes and the three `distribution.*` fields (worker-pool pipeline); the rest of row 8; "
    "the third branch of `review_plan_context`; the workforce paths of rows 4 and 7; the approvals of row 2 and cross-tenant knowledge writes; then the M3 closing report against the five criteria of "
    "section 9; AD-54 and AD-53 stay open. Tools: test-adding runs close with `test_run_close.py` + JSON spec (model `$W/tmp/r47.json`, generator "
    "`$W/tmp/r47_spec.py <r46.json> <classification json> <repo> <W> <out>`, counters derived inside, swaps' old text cut from the ledger); mutations before the default suite, one log name per run, "
    "`export AMC_TEST_PG=1` for the PostgreSQL arm. Lab: `amc-auto-pg` running (schema 27), `amc-auto-model` absent; after a machine restart `up` then `migrate` first. "
    "Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for row in bullets:
    assert "\r" not in row and all(ord(ch) >= 32 for ch in row), "control character in a bullet"

START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 47 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — matrix row 3 has {swept} operations with tests, {unswept} without, {unchecked} identifier fields never compared "
    "with a test; next run 48 = the " + str(remaining) + " remaining unchecked fields of row 3 (intake_fields of engine/plans, three qualification_revision routes, sandbox/commands), no review opening (sixth eight-run "
    f"review opens at run 50, next 32-run review at run 65); counters {productive} productive, {nolock} without lock, {since8} since review 8, {since32} since review 32"
)
assert remaining == in_swept + in_partial and f"next run 48 = the {remaining} remaining" in NEW_STATE, NEW_STATE
once(rows, START, "index start")
pointer_at = rows.index(START)
pointer_end = rows.index(END, pointer_at)
assert rows[pointer_at:pointer_end].count("\n") == 0 and "«/state»" not in rows[pointer_at:pointer_end], "the state span must sit in one line"
assert "state after run 46 (2026-12-12 17:26, HEAD `b9bf6e6`)" in rows[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[state_at[0]] = state
    found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
    lines[found[0] + 1:found[0] + 1] = bullets
    note.write_text("\n".join(lines), encoding="utf-8", newline="")
    index.write_text(rows[:pointer_at] + NEW_STATE + rows[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | floor", collected, passed, skipped, subtests, "| row 3", swept, unswept, unchecked, "| nothing written")
