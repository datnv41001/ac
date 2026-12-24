"""Memory update after run 48: the consolidated state bullet of the project note is edited in place, three bullets with the run-48
record go after the run-47 «Next run order» bullet, and the «state» span of the index pointer is replaced.
Usage: r48_memory.py <memory dir> <ledger> <close HH:MM> <HEAD commit> <records commit> <test commit> <first test commit> <release HH:MM:SS> [--write]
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
    assert (productive, since8, since32) == (48, 6, 15), (productive, nolock, since8, since32)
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
    assert (swept, unswept, unchecked, remaining) == (29, 6, 7, 4), (swept, unswept, unchecked, remaining)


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


STATE_PREFIX_OLD, STATE_PREFIX_NEW = "- Current state after run 47 (", "- Current state after run 48 ("
state_at = [i for i, row in enumerate(lines) if row.startswith(STATE_PREFIX_OLD)]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]
state = state.replace(STATE_PREFIX_OLD, STATE_PREFIX_NEW, 1)
OLD_HEAD = "state after run 47 (2026-12-12 17:53, HEAD `c5565f3`;"
state = once(state, OLD_HEAD, "state head").replace(OLD_HEAD, f"state after run 48 (2026-12-12 {close}, HEAD `{head}`;")
DETAILS = (
    "10 in the new routes = 9 untouched + the open one); run 48 (`" + test + "` tests, `" + records + "` records): the `qualification_revision` group of row 3 is closed — "
    "`tests/test_reviewer_qualification_scope.py` (route `content-evidence/resolutions` on SQLite through the content gate lab; routes `content-evidence/research-instructions` and "
    "`studio/content-handoff` on PostgreSQL lab through two `commission_lab` commissions: a real restricted qualification of another tenant named in the body → 404 «Knowledge resource not found» "
    "on every send and nothing recorded; controls: the same body with the reviewer's own qualification is accepted — the resolution is listed, the instruction decision names the reviewer, the "
    "handoff names the listed recipient); LOOKUP: `approved_mandate(store, id_, actor, category)` in `app/c3_evidence_review.py` = scoped `store.get(KnowledgeRevision, id_)` (404), then kind, "
    "approver, category and active approver (409 «The reviewer needs an active qualification for this claim category»), then the knowledge store checks the authority again when the command is "
    "recorded (409 «Revision lacks current approved authority»); classification `$W/evidence/AD-05/row3-unchecked-fields-classification.json` (rebuilt in place by "
    "`$W/tmp/r48_classify.py <previous json> <out json>`): 29 fields — 24 tested (17 + 3 + 3 + `claim`), 1 reason, 4 OPEN: `intake_fields.id` of `engine/plans` (a Selections object handed to "
    "`business_intake.issue`, `app/campaign_planner_pack.py` line 111); `actor_key`, `details.schema_id`, `lines.allocation_id` of `sandbox/commands` (handler not read; the module is not "
    "`app/sandbox*.py`); plus the 3 `distribution.*` fields of `storyboard-edition` open since run 45. MUTATIONS (7 runs): the lookup without its scope filter → red on SQLite (409 instead of 404); "
    "scope filter and approver check removed together → still red (409 from the knowledge store when recording; 0 decisions); the same file mutation with `AMC_TEST_PG=1` → the SQLite variant red, "
    "the PostgreSQL test red for the WRONG reason (the commission fixture needs the runtime fingerprint, which any file under `app/` changes: «Unsupported adapter, role or skill version for "
    "director»); in-memory mutation (monkeypatch of `approved_mandate` with a proxy whose `get` is unfiltered) → GREEN on PostgreSQL with a trace at the lookup: 6 foreign lookups return nothing, "
    "5 own lookups find the row (RLS holds). Floor " + f"{collected} / {passed} / {skipped} / {subtests}" + " on `" + test + "`; row 3 after run 48: 29 operations with tests, 2 closed by reason, "
    "1 not applicable, 1 partial, 6 without a row-3 test recorded in the matrix, 7 fields never compared with a test (1 in `engine/plans`, 3 in `sandbox/commands`, 3 `distribution.*`); a route or "
    "a field turns the inventory test red"
)
state = span(state, "10 in the new routes = 9 untouched + the open one);", "a route or a field turns the inventory test red", DETAILS, "run 47 details")
TOOLS = (
    "`$W/tmp/r48.json` is the latest model for test-adding runs (built by `$W/tmp/r48_spec.py <r47.json> <classification json> <repo> <W> <out>`; every «old» text of a swap is cut from the real ledger "
    "row at the previous records commit by `span(prefix, start, end)`; the generator asserts that its own copies exist in the evidence folder, so copy the scripts there BEFORE running it (a placeholder "
    "copy of the previous spec under the new name works); it asserts that every swap keeps the pipe count of its row — a span that ends at `| IN_PROGRESS |` includes the state cell, so cut it "
    "(`ITEM_KEEP[:-len(STATE)]`) and write the state once (`$W/tmp/r38_check_preview.py` reports `CHANGED [5] -> 7` otherwise; its «OLD ROW NOT FOUND» on the section 11 blocker row is a known false "
    "alarm); the generator reads the run tally and names the fires without a lock in the schedule row, as the closing tool adds them to the fourth counter; its log parser must tolerate a summary line "
    "without «failed» (`summary_of` raises StopIteration on a «1 error» line) and compares the line without its « in N s» suffix; `test_run_close.py` accepts `expect.code_commits`; `summary_of` needs a "
    "line with «N passed» or «N failed» in EVERY arm log; mutations: `$W/tmp/code_mutate.py` for one change (SQLite), `$W/tmp/r40_mutate_multi.py <repo> <test> <log> <spec.json>...` for several "
    "(cumulative on one file is fine); the anchor block of the LAST function of a module ends with the file; a probe under a mutation = a throwaway `tests/_probe_*.py` given to the tool as the test "
    "file, deleted afterwards; a control must be checked on its positive side before it proves «nothing recorded»; `$W/tmp/code_mutate.py` strips `AMC_TEST_PG`: for the PostgreSQL arm use "
    "`$W/tmp/code_mutate_pg.py` AND `export AMC_TEST_PG=1` in the same subshell (the env file does not set it); a mutation spec must keep the not-found branch of the lookup it replaces "
    "(`s.get(T, key)` → `s.db.query(T).filter(T.id == key).scalar() or missing()`); a mutation that stays green on PostgreSQL may be RLS (`knowledge_snapshots`, `knowledge_commands`: flags and policy "
    "names of `pg_class` and `pg_policies` through `DATABASE_URL` of the lab env; trace with `$W/tmp/r45_probe_mutation.py`); a journey whose fixture needs the runtime fingerprint (`commission_lab`, "
    "any `*_lab` fixture that loads an adapter) CANNOT be mutated by file on the PostgreSQL arm — the fixture breaks («Unsupported adapter, role or skill version for director») and the test is red for "
    "the wrong reason: mutate in memory instead (monkeypatch the function under test with a wrapper that passes a proxy store whose `get` is unfiltered and whose `__getattr__` delegates) in a throwaway "
    "probe that imports the fixtures it needs into its own namespace and calls the test function directly; the mutation tools do not pass `-s`, so a probe writes its trace to a file; in the default "
    "suite every function using the `api` fixture adds one passed SQLite variant and one SKIPPED PostgreSQL variant, and a `@pg` test without `api` is one skipped item; a fixture imported from another "
    "test module and used as a parameter needs an alias (`x = x_fixture`), or ruff reports F811; `$W/tmp/r43_preview_rows.py <preview> <repo> <out>` prints only the changed span of each row; "
    "`doc_shape_check.py` and `doc_eol_check.py` take the repo path first and the four file names after them; native Python cannot open `/c/...` paths inside `-c` code — use `cygpath -m`; "
    "`tools-sha256.txt` rows read `<hash> *<name>`; a wrapped ledger over 400 lines does not fit one Read (25 000 tokens): read it in five Reads; long scripts are written with the file tool, not with a "
    "shell heredoc (a 14 KB heredoc was cut in run 48); in the memory scripts `span()` replaces its END anchor as well, so the replacement must re-write the heading or lead-in the following text needs, "
    "and a new memory script is checked in dry mode against the current note as soon as it is written, long before the close; the run tally is written by the agent when the prompt of a fire arrives, so "
    "fires that land while a run still holds its OWN lock are BUSY as well (run 48: the turn was paused for about 20 minutes after the default suite and received two copies of the call in one message): "
    "append one tally line per copy BEFORE generating the spec (the generator names the total in the schedule row and the closing tool adds the unfolded count to the fourth counter), then finish the run "
    "and answer the fires with «đang có lượt khác»; at the start of a run after a context compaction the ledger is read in full again (run 48 did: 429 wrapped lines); when a "
    "compaction hits in the middle of a run, check that the ledger sha256 equals the one proven at the start, re-read section 0 and the whole write preview, and say in the report that the full re-read "
    "was not repeated; THE SIX COUNTERS OF LEDGER SECTION 0 ARE DERIVED, NEVER TYPED:"
)
state = span(state, "`$W/tmp/r47.json` is the latest model for test-adding runs", "say in the report that the full re-read was not repeated; THE SIX COUNTERS OF LEDGER SECTION 0 ARE DERIVED, NEVER TYPED:", TOOLS, "tools")
state = span(
    state,
    "NEXT: run 48 (lock item `AD-05`) starts directly with AD-05",
    "then the five unswept Studio production routes under ",  # the lead-in of the text that follows is written again below
    "NEXT: run 49 (lock item `AD-05`) starts directly with AD-05, no review opening (the fifth review was written in run 42; the sixth opens at run 50): the 4 unchecked identifier fields of row 3 — "
    "`intake_fields.id` of `engine/plans` (a Selections object handed to `business_intake.issue`, `app/campaign_planner_pack.py` line 111; read the handler of `POST …/campaigns/<cid>/engine/plans` "
    "first); `actor_key`, `details.schema_id`, `lines.allocation_id` of `sandbox/commands` (handler not read yet; the module is not `app/sandbox*.py` — find it by the router prefix; the route was "
    "swept for `plan` and `action` only in run 37, see `tests/test_sandbox_command_scope.py`): for each field read how its handler looks it up, send a REAL record of another scope (the whole parent "
    "and each child for a nested field), observe «nothing recorded» through the API with a control checked on its positive side, record a reason for fields that cannot select a record of another "
    "scope; the 3 `distribution.*` fields wait for the worker-pool pipeline with the five Studio production routes, then the five unswept Studio production routes under ",
    "next",
)
OLD_COUNTERS = ("counters «since review 8» is 5 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 14 (the next 32-run review opens at run 65; derived by script from the "
                "previous records commit since run 44);")
state = once(state, OLD_COUNTERS, "counters").replace(
    OLD_COUNTERS,
    f"counters «since review 8» is {since8} (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is {since32} (the next 32-run review opens at run 65; "
    "derived by script from the previous records commit since run 44);")
assert state.count("\n") == 0 and all(ord(ch) >= 32 for ch in state)

ANCHOR = "- Next run order written in the ledger after run 47: run 48 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- SUPERSEDED after run 48 (the three `qualification_revision` fields have tests): the order written after run 47 had run 48 do the 7 unchecked fields of row 3. "
    "What happened: `qualification_revision` of `content-evidence/resolutions`, `content-evidence/research-instructions` and `studio/content-handoff` has tests in "
    "`tests/test_reviewer_qualification_scope.py`; 4 fields stay open (`intake_fields.id` of `engine/plans` + 3 in `sandbox/commands`); the 3 `distribution.*` fields still wait for the "
    "worker-pool pipeline.",
    f"- Forty-eighth scheduled run (lock item `AD-05`, token log `AD-05ac-run-begin.out`, 17:59:46 to {release} on 2026-12-12, ledger close {close}; commits `{test}` (tests), `{records}` (records); "
    f"no file under `app/` changed; no model call; HEAD `{head}`, backup equal). The ledger was read in full at the start of the run (`$W/tmp/r42_wrap.py <ledger> <out>`: 429 wrapped lines, read in "
    "five Reads). ROUTES AND FIXTURES: `POST …/deliverables/<did>/content-evidence/resolutions` and `…/research-instructions` → `decide_span` of `app/c3_evidence_review.py` (admin of the tenant, "
    "submitted document, independent reviewer, 412 when the revision or digest moved, 409 when the statement is not unresolved; the instruction route needs a Research commission); "
    "`POST …/deliverables/<did>/studio/content-handoff` → `app/c3_strategy_handoff.py` line 394; all three call `approved_mandate`. FIXTURES: `content_lab` of `tests/test_c3_content_gate.py` "
    "(SQLite only; alias `content_lab` and `workforce` in the test module) → `(owner, viewer, editor, path, data, snap)`; `reader(api, owner, \"admin\")` of `tests/test_claim_desk.py`; a qualification = "
    "`revision(api, actor, path, \"content-mandate\", \"qualification\", {\"approver_id\", \"category\": \"unclassified\", \"basis\", \"valid_until\"}, visibility=\"restricted\")` (works for a fresh "
    "`account()` owner with its own `scope()`); `submit_copy(api, path, editor, text)` → the terms of the resolution body; `GET path + \"/content-evidence\"` → `statements` and `decisions`; "
    "`sqlite_gate_only` of `tests/test_evidence_statement_scope.py` skips the PostgreSQL variant; `commission_lab(api)` (PostgreSQL only, `api_for_research`) → ctx with `doc`, `studio`, "
    "`reviewer`, `mandate`, `recipient`; `submit(api, ctx, EN)` → `(saved, report)`; `request_body(ctx, report, row)`; `prepare_review(api, ctx)`; `terms` of "
    "`tests/test_strategy_runtime_handoff.py` builds the handoff body from `GET …/studio/content-handoff`. MUTATIONS: specs `r48-mutation-mandate-*.json`; file runs on SQLite red at the right "
    "place; the file run with the PostgreSQL flag broke the commission fixture (wrong reason, log kept); the in-memory probe monkeypatches `app.c3_evidence_review.approved_mandate`. "
    f"Default suite on `{test}`: {collected} collected, {passed} passed, {skipped} skipped, {subtests} subtests. Counters derived by script: 48 productive, {nolock} without lock, {since8} since "
    f"review 8, {since32} since review 32. Slips caught by assertions, none reached the ledger: a typed skip count (3 for the real 2), a typed trace length (12 for the real 11), an exact comparison "
    "of a summary line that carries « in N s», a `re.search(...).group()` on a line without «failed», ruff F811 on an imported fixture, a probe without its fixture, a cut heredoc. "
    "TWO FIRES landed while this run still held its own lock (two copies of the call in one message, about 18:14 and 18:29 by the cadence; the turn resumed at 18:34): both tallied BUSY with two lines "
    "stamped with the recording time, folded into the fourth counter by the closing tool (10 → 12), and answered with «đang có lượt khác».",
    "- Next run order written in the ledger after run 48: run 49 (lock item `AD-05`) starts directly with AD-05, no review opening (the sixth eight-run review opens at run 50): the 4 unchecked "
    "identifier fields of row 3 — `intake_fields.id` of `engine/plans`; `actor_key`, `details.schema_id`, `lines.allocation_id` of `sandbox/commands`. Step 0: for each field read how its handler "
    "looks it up; write tests only for fields that select a record of another scope, with a real record of that scope; reasons in the matrix for the rest. Then the five Studio production routes and "
    "the three `distribution.*` fields (worker-pool pipeline); the rest of row 8; the third branch of `review_plan_context`; the workforce paths of rows 4 and 7; the approvals of row 2 and "
    "cross-tenant knowledge writes; then the M3 closing report against the five criteria of section 9; AD-54 and AD-53 stay open. Tools: test-adding runs close with `test_run_close.py` + JSON spec "
    "(model `$W/tmp/r48.json`, generator `$W/tmp/r48_spec.py <r47.json> <classification json> <repo> <W> <out>`, counters derived inside, swaps' old text cut from the ledger); mutations before "
    "the default suite, one log name per run, `export AMC_TEST_PG=1` for the PostgreSQL arm, in memory when the fixture needs the runtime fingerprint. Lab: `amc-auto-pg` running (schema 27), "
    "`amc-auto-model` absent; after a machine restart `up` then `migrate` first. Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment "
    "to measure.",
]
for row in bullets:
    assert "\r" not in row and all(ord(ch) >= 32 for ch in row), "control character in a bullet"

START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 48 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — matrix row 3 has {swept} operations with tests, {unswept} without, {unchecked} identifier fields never compared "
    "with a test; next run 49 = the " + str(remaining) + " remaining unchecked fields of row 3 (intake_fields of engine/plans, sandbox/commands), no review opening (sixth eight-run "
    f"review opens at run 50, next 32-run review at run 65); counters {productive} productive, {nolock} without lock, {since8} since review 8, {since32} since review 32"
)
assert remaining == in_swept + in_partial and f"next run 49 = the {remaining} remaining" in NEW_STATE, NEW_STATE
once(rows, START, "index start")
pointer_at = rows.index(START)
pointer_end = rows.index(END, pointer_at)
assert rows[pointer_at:pointer_end].count("\n") == 0 and "«/state»" not in rows[pointer_at:pointer_end], "the state span must sit in one line"
assert "state after run 47 (2026-12-12 17:53, HEAD `c5565f3`)" in rows[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[state_at[0]] = state
    found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
    lines[found[0] + 1:found[0] + 1] = bullets
    note.write_text("\n".join(lines), encoding="utf-8", newline="")
    index.write_text(rows[:pointer_at] + NEW_STATE + rows[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | floor", collected, passed, skipped, subtests, "| row 3", swept, unswept, unchecked, "| nothing written")
