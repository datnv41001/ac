"""Memory update after run 49: the consolidated state bullet of the project note is edited in place, three bullets with the run-49
record go after the run-48 «Next run order» bullet, and the «state» span of the index pointer is replaced.
Usage: r49_memory.py <memory dir> <ledger> <close HH:MM> <HEAD commit> <records commit> <test commit> <first test commit> <release HH:MM:SS> [--write]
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
    assert (productive, since8, since32) == (49, 7, 16), (productive, nolock, since8, since32)
floor = [row for row in book.split("\n") if row.startswith("| Kiểm thử |")]
assert len(floor) == 1, len(floor)
numbers = floor[0].split("Mặc định ")[1].split(" subtest đạt")[0]
collected, passed, skipped, subtests = (int(value) for value in re.search(r"(\d+) phép thử trên SQLite: (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+)", numbers).groups())
working = [row for row in book.split("\n") if row.startswith("| Hạng mục đang làm |")]
book_rows = book.split("\n")
sheet = next(n for n, row in enumerate(book_rows) if row.startswith("### AD-05 "))  # several sheets have a field 10; the AD-05 one is meant
criteria = [row for row in book_rows[sheet:] if row.startswith("| 10. Acceptance criteria |")][:1]
plan = [row for row in book_rows if row.startswith("| Việc kế |")]
assert len(working) == len(criteria) == len(plan) == 1, (len(working), len(criteria), len(plan))
unchecked = int(re.search(r"(\d+) trường chưa đối chiếu với phép thử \(", working[0]).group(1))
unswept = int(re.search(r"còn (\d+) thao tác chưa có phép thử dòng 3 ghi trong ma trận", working[0]).group(1))
swept = int(re.findall(r"dòng 3 có (\d+) thao tác có phép thử", criteria[0])[-1])
# The only fields left for the next order are the `distribution.*` ones, which wait for the worker-pool pipeline.
remaining = int(re.search(r"và (\d+) trường `distribution\.\*` của `workforce/runs/<rid>/storyboard-edition`", plan[0]).group(1))
if write:
    assert (swept, unswept, unchecked, remaining) == (30, 6, 3, 3), (swept, unswept, unchecked, remaining)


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


STATE_PREFIX_OLD, STATE_PREFIX_NEW = "- Current state after run 48 (", "- Current state after run 49 ("
state_at = [i for i, row in enumerate(lines) if row.startswith(STATE_PREFIX_OLD)]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]
state = state.replace(STATE_PREFIX_OLD, STATE_PREFIX_NEW, 1)
OLD_HEAD = "state after run 48 (2026-12-12 18:35, HEAD `877bce1`;"
state = once(state, OLD_HEAD, "state head").replace(OLD_HEAD, f"state after run 49 (2026-12-12 {close}, HEAD `{head}`;")
DETAILS = (
    "10 in the new routes = 9 untouched + the open one); run 49 (`" + test + "` tests, `" + records + "` records): the field-level sweep of the swept routes and of `sandbox/commands` is CLOSED — "
    "`tests/test_vocabulary_identifier_scope.py` (1 test on both arms: the other tenant's real plan id named in `intake_fields[].id` of `engine/plans` → 422 at validation, no plan left; named in "
    "`details.schema_id` of a sandbox `rfq` command → 422, nothing under the request id; controls: the same request id with valid names is accepted — the plan's `intake_contract.selection` is `plan` "
    "with the field names the other tenant's plan lists, the valid quote is accepted); THE FOUR FIELDS ARE NOT RECORD SELECTORS: `IntakeField.id` is a `Literal` of seven form-field names "
    "(`app/business_intake.py`; keys of the static tables `FIELDS`, `LABELS`); `details.schema_id` is the discriminator of `CommercialDetails`, a `Literal` of three schemas "
    "(`app/campaign_operations_contracts.py`; key of `DETAIL_UNITS` in `app/campaign_operations_crm.py`); `actor_key` (`SessionEvent`) is a caller-supplied anonymous visitor label copied into the "
    "session event of this campaign; `lines[].allocation_id` (`MeterLine` of `ReconcileCost`) is an invoice-slice label that `verify()` in `app/campaign_operations_cost.py` compares inside this "
    "campaign's events (four distinct, none reused by another commissioned unit) — the last two carry a reason, no test. Classification "
    "`$W/evidence/AD-05/row3-unchecked-fields-classification.json` (rebuilt in place by `$W/tmp/r49_classify.py <previous json> <out json>`): 29 fields — 26 tested, 3 reason, 0 open. MUTATION: "
    "`Literal` → `str` on `IntakeField.id` → red on SQLite (the foreign id passes validation and the handler dies with `KeyError` in the field table: the type is the only layer). Floor "
    + f"{collected} / {passed} / {skipped} / {subtests}" + " on `" + test + "`; row 3 after run 49: 30 operations with tests, 2 closed by reason, 1 not applicable, 6 without a row-3 test recorded in the "
    "matrix (five Studio production routes + `storyboard-edition`), 3 fields never compared with a test (`distribution.*`); everything left on row 3 needs the worker-pool pipeline (fixture `pool` of "
    "`tests/test_registry.py`); a route or a field turns the inventory test red"
)
state = span(state, "10 in the new routes = 9 untouched + the open one);", "a route or a field turns the inventory test red", DETAILS, "run 48 details")
TOOLS = (
    "`$W/tmp/r49.json` is the latest model for test-adding runs (built by `$W/tmp/r49_spec.py <r48.json> <classification json> <repo> <W> <out>`; every «old» text of a swap is cut from the real ledger "
    "row at the previous records commit by `span(prefix, start, end)`; the generator asserts that its own copies exist in the evidence folder, so copy the scripts there BEFORE running it (a placeholder "
    "copy of the previous spec under the new name works); it asserts that every swap keeps the pipe count of its row — a span that ends at `| IN_PROGRESS |` includes the state cell, so cut it "
    "(`ITEM_KEEP[:-len(STATE)]`) and write the state once (`$W/tmp/r38_check_preview.py` reports `CHANGED [5] -> 7` otherwise; its «OLD ROW NOT FOUND» on the section 11 blocker row is a known false "
    "alarm); the generator reads the run tally and names the fires without a lock in the schedule row, as the closing tool adds them to the fourth counter; its log parser must tolerate a summary line "
    "without «failed» and compares the line without its « in N s» suffix; when a list in a carried-over template is renumbered, anchor on the text WITH its placeholders (`(2) {X[studio_routes]} thao tác`), "
    "not on the filled words; `spec[\"run\"]` is still the previous run's number while the facts are built and the new one after `spec.update` — `next_run` is built before, anchors after; "
    "`test_run_close.py` accepts `expect.code_commits`; `summary_of` needs a line with «N passed» or «N failed» in EVERY arm log; mutations: `$W/tmp/code_mutate.py` for one change (SQLite), "
    "`$W/tmp/r40_mutate_multi.py <repo> <test> <log> <spec.json>...` for several; a probe under a mutation = a throwaway `tests/_probe_*.py`, deleted afterwards; a control must be checked on its positive "
    "side before it proves «nothing recorded»; for the PostgreSQL arm use `$W/tmp/code_mutate_pg.py` AND `export AMC_TEST_PG=1` in the same subshell; a mutation spec must keep the not-found branch of "
    "the lookup it replaces; a mutation that stays green on PostgreSQL may be RLS; a journey whose fixture needs the runtime fingerprint (`commission_lab`, any `*_lab` fixture that loads an adapter) "
    "CANNOT be mutated by file on the PostgreSQL arm — mutate in memory (monkeypatch with a proxy store whose `get` is unfiltered) in a throwaway probe that imports its fixtures and calls the test "
    "function; the mutation tools do not pass `-s`, so a probe writes its trace to a file; before building a journey for a field whose name ends with `id`, read its TYPE in the contract: a `Literal` is a "
    "vocabulary name (the test is «a real id of another scope → 422»), a caller-supplied label is a reason with the handler position (lesson 85); in the default suite every function using the `api` "
    "fixture adds one passed SQLite variant and one SKIPPED PostgreSQL variant; a fixture imported from another test module and used as a parameter needs an alias (`x = x_fixture`), or ruff reports F811; "
    "`$W/tmp/r43_preview_rows.py <preview> <repo> <out>` prints only the changed span of each row, and the two accumulated brief fields (11, 14) can be read head-and-tail through a condensed copy; "
    "`doc_shape_check.py` and `doc_eol_check.py` take the repo path first and the four file names after them; native Python cannot open `/c/...` paths inside `-c` code — use `cygpath -m`; "
    "`tools-sha256.txt` rows read `<hash> *<name>`; a wrapped ledger over 400 lines does not fit one Read: read it in five Reads; long scripts are written with the file tool, not a shell heredoc; in the "
    "memory scripts `span()` replaces its END anchor as well, so the replacement must re-write the heading or lead-in the following text needs, and a new memory script is checked in dry mode against the "
    "current note as soon as it is written, long before the close; fires that land while a run still holds its OWN lock are BUSY as well: append one tally line per copy BEFORE generating the spec, then "
    "finish the run and answer the fires with «đang có lượt khác»; at the start of a run after a context compaction the ledger is read in full again; while the context is intact since a full read, prove "
    "the delta with `$W/tmp/r43_ledger_delta.py <repo> <commit read in full> <out section 0> <out journal row>` («removed N | added N», «N of N»); THE SIX COUNTERS OF LEDGER SECTION 0 ARE DERIVED, NEVER TYPED:"
)
state = span(state, "`$W/tmp/r48.json` is the latest model for test-adding runs", "say in the report that the full re-read was not repeated; THE SIX COUNTERS OF LEDGER SECTION 0 ARE DERIVED, NEVER TYPED:", TOOLS, "tools")
state = span(
    state,
    "NEXT: run 49 (lock item `AD-05`) starts directly with AD-05",
    "then the five unswept Studio production routes under ",  # the lead-in of the text that follows is written again below
    "NEXT: run 50 (lock item `AD-05`) OPENS WITH THE SIXTH EIGHT-RUN REVIEW (the fifth was written in run 42; counter «since review 8» is 7 before it), written to archive part A with the counter "
    "reset; then the rest of row 3, which all needs the worker-pool pipeline: five Studio production routes under `…/deliverables/<did>/studio/production/` and the 3 `distribution.*` fields of "
    "`workforce/runs/<rid>/storyboard-edition` (fixture `pool` of `tests/test_registry.py`; read how the earlier worker-pool tests bring the pool up); with each field send a REAL record of another "
    "scope, observe «nothing recorded» through the API with a control checked on its positive side; if the pool cannot be brought up in a run, record which route is missing and why; then ",
    "next",
)
OLD_COUNTERS = ("counters «since review 8» is 6 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 15 (the next 32-run review opens at run 65; derived by script from the "
                "previous records commit since run 44);")
state = once(state, OLD_COUNTERS, "counters").replace(
    OLD_COUNTERS,
    f"counters «since review 8» is {since8} (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is {since32} (the next 32-run review opens at run 65; "
    "derived by script from the previous records commit since run 44);")
assert state.count("\n") == 0 and all(ord(ch) >= 32 for ch in state)

ANCHOR = "- Next run order written in the ledger after run 48: run 49 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- SUPERSEDED after run 49 (the 29-field classification is closed: 26 tested, 3 reason, 0 open): the order written after run 48 had run 49 do the 4 unchecked fields of row 3. "
    "What happened: `intake_fields.id` and `details.schema_id` have a 422 test in `tests/test_vocabulary_identifier_scope.py`; `actor_key` and `lines.allocation_id` carry a reason; what is left of "
    "row 3 needs the worker-pool pipeline.",
    f"- Forty-ninth scheduled run (lock item `AD-05`, token log `AD-05ad-run-begin.out`, 18:49:36 to {release} on 2026-12-12, ledger close {close}; commits `{test}` (tests), `{records}` (records); "
    f"no file under `app/` changed; no model call; HEAD `{head}`, backup equal). The ledger was proven by delta against `c5565f3` (21 of 21 changed lines keep their labels; the full read was in run 48; after a context compaction in the middle of the run the sha256 was re-verified, section 0 re-read and the whole write preview read before writing). "
    "HANDLERS: `POST …/campaigns/<cid>/engine/plans` → `app/campaign_planner_pack.py` lines 101-113 (`intake_fields` only for an appointment or rfq plan with a selling unit, else 409) → "
    "`business_intake.issue`; `POST …/campaigns/<cid>/sandbox/commands` → `app/campaign_operations.py` (prefix line 28), contracts in `app/campaign_operations_contracts.py`. FIXTURES: `lab(api, name)` of "
    "`tests/test_sandbox_command_scope.py` → `(owner, base, campaign, client, brand, viewer)`; `commission(api, *lab(...))` → `(root, draft)` with an approved plan of CASES[1] (LANDING, "
    "`secondary_rfq`); `prepare_inputs(api, owner, viewer, client, brand, campaign, CASES[1], workflows=(c3_assets.LANDING,))` → `(snaps, _)`; a plan body = expected_revision 0, target_outcome "
    "CASES[1][\"kpi\"], budget_vnd 30000, duration_days 30, secondary_rfq True, manifest_ids; `GET <engine>/planner` → `active`, `proposed`; the sandbox `rfq` lead body is in that test. "
    f"Default suite on `{test}`: {collected} collected, {passed} passed, {skipped} skipped, {subtests} subtests. Counters derived by script: 49 productive, {nolock} without lock, {since8} since review 8, "
    f"{since32} since review 32. Slips caught by assertions, none reached the ledger: a typed next-run number, an order-list anchor typed with filled words instead of placeholders.",
    "- Next run order written in the ledger after run 49: run 50 (lock item `AD-05`) opens with the sixth eight-run review, then the part of row 3 that needs the worker-pool pipeline (five Studio "
    "production routes, three `distribution.*` fields of `storyboard-edition`). After that: the rest of row 8; the third branch of `review_plan_context`; the workforce paths of rows 4 and 7; the "
    "approvals of row 2 and cross-tenant knowledge writes; then the M3 closing report against the five criteria of section 9; AD-54 and AD-53 stay open. Tools: test-adding runs close with "
    "`test_run_close.py` + JSON spec (model `$W/tmp/r49.json`, generator `$W/tmp/r49_spec.py <r48.json> <classification json> <repo> <W> <out>`); mutations before the default suite, one log name "
    "per run. Lab: `amc-auto-pg` running (schema 27), `amc-auto-model` absent; after a machine restart `up` then `migrate` first. Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, "
    "G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for row in bullets:
    assert "\r" not in row and all(ord(ch) >= 32 for ch in row), "control character in a bullet"

START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 49 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — matrix row 3 has {swept} operations with tests, {unswept} without, {unchecked} identifier fields never compared "
    f"with a test (all of it behind the worker-pool pipeline); next run 50 opens with the sixth eight-run review, then the Studio production routes and the {remaining} distribution.* fields of "
    f"storyboard-edition; counters {productive} productive, {nolock} without lock, {since8} since review 8, {since32} since review 32"
)
if write:  # in dry mode before the ledger close, the working row still names the previous count
    assert unchecked == remaining and f"the {remaining} distribution.* fields" in NEW_STATE, NEW_STATE
once(rows, START, "index start")
pointer_at = rows.index(START)
pointer_end = rows.index(END, pointer_at)
assert rows[pointer_at:pointer_end].count("\n") == 0 and "«/state»" not in rows[pointer_at:pointer_end], "the state span must sit in one line"
assert "state after run 48 (2026-12-12 18:35, HEAD `877bce1`)" in rows[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[state_at[0]] = state
    found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
    lines[found[0] + 1:found[0] + 1] = bullets
    note.write_text("\n".join(lines), encoding="utf-8", newline="")
    index.write_text(rows[:pointer_at] + NEW_STATE + rows[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | floor", collected, passed, skipped, subtests, "| row 3", swept, unswept, unchecked, "| nothing written")
