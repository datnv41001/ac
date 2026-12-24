"""Memory update after run 46: the consolidated state bullet of the project note is edited in place, three bullets with the run-46
record go after the run-45 «Next run order» bullet, and the «state» span of the index pointer is replaced.
Usage: r46_memory.py <memory dir> <ledger> <close HH:MM> <HEAD commit> <records commit> <test commit> <first test commit> <release HH:MM:SS> [--write]
The counters and the floor of the index pointer are read from the ledger rows (section 0 and section 12), never typed. Without --write only the anchors are checked."""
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
    assert (productive, since8, since32) == (46, 4, 13), (productive, nolock, since8, since32)
floor = [row for row in book.split("\n") if row.startswith("| Kiểm thử |")]
assert len(floor) == 1, len(floor)
numbers = floor[0].split("Mặc định ")[1].split(" subtest đạt")[0]
collected, passed, skipped, subtests = (int(value) for value in re.search(r"(\d+) phép thử trên SQLite: (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+)", numbers).groups())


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


STATE_PREFIX_OLD, STATE_PREFIX_NEW = "- Current state after run 45 (", "- Current state after run 46 ("
state_at = [i for i, row in enumerate(lines) if row.startswith(STATE_PREFIX_OLD)]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]
state = state.replace(STATE_PREFIX_OLD, STATE_PREFIX_NEW, 1)
OLD_HEAD = "state after run 45 (2026-12-12 17:01, HEAD `af7e2d3`;"
state = once(state, OLD_HEAD, "state head").replace(OLD_HEAD, f"state after run 46 (2026-12-12 {close}, HEAD `{head}`;")
DETAILS = (
    "10 in the new routes = 9 untouched + the open one); run 46 (`" + first + "` first version, `" + test + "` final tests, `" + records + "` records): the field-level sweep of the three Marketing "
    "workspace routes of row 3 is closed — `tests/test_marketing_selection_scope.py` (2 tests on both arms: `market`, `kpi`, `claims`, `guidelines`, `target` (whole, campaign only, brief only) as real "
    "records of another tenant → 404 «Knowledge resource not found» twice on `marketing/readiness` and `marketing/manifests`; on `clarifications/propose` the same for `market`, `kpi`, `claims`, `target`; "
    "controls: own readiness 200 «ready», own manifest 201, then the same key with other inputs → 409 «Command key already used with different inputs» (the proof that the refusals left no command under "
    "the key); own proposal 201 and listed once); classification `$W/evidence/AD-05/row3-unchecked-fields-classification.json` (`$W/tmp/r46_classify.py <review8-5-facts.json> <out>`; the list of "
    "unchecked fields lives at `row3.extra` of `review8-5-facts.json`, not at a top-level `extra`): 29 fields — 18 tested (17 new + `claim` of the proposal by the existing "
    "`tests/test_clarification_proposal_scope.py`), 1 reason (`guidelines` of the proposal: refused with 409 before lookup for a Marketing release), 10 OPEN: `intake_fields.id` of `engine/plans` "
    "(a Selections object handed to `business_intake.issue`, `app/campaign_planner_pack.py` line 111); `previous_receipt`, `target.brief_id`, `target.campaign_id` of `knowledge/authorize` (not read); "
    "`qualification_revision` of `content-evidence/research-instructions` and `content-evidence/resolutions` (`approved_mandate` in `app/c3_evidence_review.py` lines 125, 137, 287, 301) and of "
    "`studio/content-handoff` (`app/c3_strategy_handoff.py` lines 356, 394); `actor_key`, `details.schema_id`, `lines.allocation_id` of `sandbox/commands` (not read; the module is not `app/sandbox*.py`); "
    "plus the 3 `distribution.*` fields of `storyboard-edition` open since run 45. LOOKUPS: `app/c3_projection.py materialize` → `select_row` (scoped `s.get`) for market, kpi, guidelines; "
    "`resolved(s, claims, at)` of `app/business_knowledge.py`; `app/knowledge_target.py describe`: brief by tenant, client, brand, campaign and id (404), campaign by tenant and brand (404), the recipient "
    "must hold a role of this tenant (409; readiness answers needs_input), then in materialize the objective and KPI must belong to the campaign of the target (409). MUTATIONS on SQLite: `select_row` "
    "unscoped → red (readiness 200 needs_input); `resolved` of claims unscoped → red on manifests (409), the proposal stays green; one target layer → green; two layers → red only because the final test "
    "sends the WHOLE foreign target (the first version sent each half only and stayed green); four layers → red at the objective/KPI layer. Floor "
    + f"{collected} / {passed} / {skipped} / {subtests}" + " on `" + test + "`; row 3 after run 46: 29 operations with tests, 2 closed by reason, 1 not applicable, 1 partial, 6 without a row-3 test recorded "
    "in the matrix, 13 fields never compared with a test (7 in 5 swept routes, 3 in `sandbox/commands`, 3 `distribution.*`); a route or a field turns the inventory test red"
)
state = span(state, "10 in the new routes = 9 untouched + the open one);", "a route or a field turns the inventory test red", DETAILS, "run 45 details")
state = span(
    state,
    "`$W/tmp/r45.json` is the latest model for test-adding runs",
    "every run keeps its own log name; , NEVER TYPED:",  # the run-45 script consumed the heading before this fragment; it is restored here
    "`$W/tmp/r46.json` is the latest model for test-adding runs (built by `$W/tmp/r46_spec.py <r45.json> <classification json> <repo> <W> <out>`; every «old» text of a swap is cut from the real ledger "
    "row at the previous records commit by `span(prefix, start, end)`; the generator asserts that its own copies exist in the evidence folder, so copy the scripts there BEFORE running it; "
    "`test_run_close.py` accepts `expect.code_commits`; `summary_of` needs a line with «N passed» or «N failed» in EVERY arm log; mutations: `$W/tmp/code_mutate.py` for one change (SQLite), "
    "`$W/tmp/r40_mutate_multi.py <repo> <test> <log> <spec.json>...` for several (cumulative on one file is fine); the anchor block of the LAST function of a module ends with the file — "
    "`min()` over an empty list of marks crashes; a probe under a mutation = a throwaway `tests/_probe_*.py` given to the tool as the test file, deleted afterwards; a control must be checked on its "
    "positive side before it proves «nothing recorded»: `GET …/business-workspace/commands/<key>` is 404 even after a marketing manifest exists (it does not see marketing commands) — the command key "
    "itself is the control; `$W/tmp/code_mutate.py` strips `AMC_TEST_PG`: for the PostgreSQL arm use `$W/tmp/code_mutate_pg.py` (exists since run 35; listed in `tools-sha256.txt`); a mutation that "
    "stays green on PostgreSQL may be RLS — trace it with `$W/tmp/r45_probe_mutation.py`; `$W/tmp/r43_preview_rows.py <preview> <repo> <out>` prints only the changed span of each row; "
    "`doc_shape_check.py` and `doc_eol_check.py` print nothing unless the file names are passed; in the memory scripts `span()` replaces its END anchor as well, so the replacement must re-write the "
    "heading or lead-in the following text needs (the run-45 script left two dangling fragments in this bullet, restored in run 46) and a new memory script is checked in dry mode against the current "
    "note as soon as it is written, long before the close; THE SIX COUNTERS OF LEDGER SECTION 0 ARE DERIVED, NEVER TYPED:",
    "tools",
)
state = span(
    state,
    "NEXT: run 46 (lock item `AD-05`) starts directly with AD-05",
    "the three `distribution.*` fields wait for the worker-pool pipeline with the five Studio production routes; ",  # the lead-in of the text that follows is written again below
    "NEXT: run 47 (lock item `AD-05`) starts directly with AD-05, no review opening (the fifth review was written in run 42; the sixth opens at run 50): the 10 unchecked identifier fields of row 3 — "
    "`previous_receipt`, `target.brief_id`, `target.campaign_id` of `knowledge/authorize`; `qualification_revision` of `content-evidence/research-instructions`, `content-evidence/resolutions` "
    "(`approved_mandate` in `app/c3_evidence_review.py`) and `studio/content-handoff` (`app/c3_strategy_handoff.py`); `intake_fields.id` of `engine/plans`; `actor_key`, `details.schema_id`, "
    "`lines.allocation_id` of `sandbox/commands` (table: `$W/evidence/AD-05/row3-unchecked-fields-classification.json`, entries with status open): for each field read how its handler looks it up, "
    "send a REAL record of another scope (the whole parent and each child for a nested field), observe «nothing recorded» through the API with a control checked on its positive side, record a reason "
    "for fields that cannot select a record of another scope; the 3 `distribution.*` fields wait for the worker-pool pipeline with the five Studio production routes, then the five unswept Studio production routes under ",
    "next",
)
OLD_COUNTERS = ("counters «since review 8» is 3 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 12 (the next 32-run review opens at run 65; derived by script from the "
                "previous records commit since run 44);")
state = once(state, OLD_COUNTERS, "counters").replace(
    OLD_COUNTERS,
    "counters «since review 8» is 4 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 13 (the next 32-run review opens at run 65; derived by script from the "
    "previous records commit since run 44);")
assert state.count("\n") == 0 and all(ord(ch) >= 32 for ch in state)

ANCHOR = "- Next run order written in the ledger after run 45: run 46 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- SUPERSEDED after run 46 (the 19 fields of the three Marketing workspace routes are classified): the order written after run 45 had run 46 do the unchecked fields of row 3. "
    "What happened: `marketing/readiness`, `marketing/manifests` and `marketing/clarifications/propose` have field-level tests in `tests/test_marketing_selection_scope.py`; 10 fields stay open "
    "(5 swept routes + `sandbox/commands`); the 3 `distribution.*` fields still wait for the worker-pool pipeline.",
    f"- Forty-sixth scheduled run (lock item `AD-05`, token log `AD-05aa-run-begin.out`, 17:06:02 to {release} on 2026-12-12, ledger close {close}; commits `{first}` (first test version), "
    f"`{test}` (final test version), `{records}` (records); no file under `app/` changed; no model call; HEAD `{head}`, backup equal). The ledger was read in full at the start of the run "
    "(`$W/tmp/r42_wrap.py <ledger> <out>`: 426 wrapped lines, 161 655 chars, four Reads). THE LIST: `$W/evidence/AD-05/review8-5-facts.json` → `row3.extra` (dict route → fields, 9 routes, 29 fields): "
    "engine/plans `intake_fields.id`; sandbox/commands `actor_key`, `details.schema_id`, `lines.allocation_id`; clarifications/propose `claim`, `claims`, `guidelines`, `kpi`, `market`, `target.brief_id`, "
    "`target.campaign_id`; marketing/manifests and marketing/readiness `claims`, `guidelines`, `kpi`, `market`, `target.brief_id`, `target.campaign_id`; knowledge/authorize `previous_receipt`, "
    "`target.brief_id`, `target.campaign_id`; content-evidence/research-instructions, content-evidence/resolutions, studio/content-handoff `qualification_revision`. FIXTURES: `internal_task(api)` "
    "(`tests/c3_task_fixtures.py`) → `[0]` owner, `[7]` state with `state[\"marketing\"]` (the Marketing path), `state[\"ui\"]` and `state[\"params\"]` (keys channel, claims, guidelines, key, kpi, locale, "
    "market, region, target, workflow, workspace_brief_id); readiness with own params → 200 `{\"status\":\"ready\",\"guidance\":[]}`; manifests → 201 with id and digest; the same body again → the same id; "
    "`workspace_with_price_issue(api)` of `tests/test_clarification_proposal_scope.py` → `(owner, s, issue)` with a proposal journey (own propose → 201 with original_claim, offer, …; list "
    "`GET s[\"marketing\"] + \"/clarifications\"` with `workspace_brief_id`). Both arms give the same statuses. FIRST VERSIONS: v1 asserted `GET …/business-workspace/commands/<key>` 200 after the "
    "manifest — a vacuous control, the route does not see marketing commands (logs `AD-05aa-*-v1-vacuous-control.log`); v2 lacked the whole-foreign-target variant (logs `…-v2-without-whole-target.log`). "
    f"Default suite on `{test}`: {collected} collected, {passed} passed, {skipped} skipped, {subtests} subtests. Counters derived by script: 46 productive, {nolock} without lock, 4 since review 8, 13 since review 32.",
    "- Next run order written in the ledger after run 46: run 47 (lock item `AD-05`) starts directly with AD-05, no review opening (the sixth eight-run review opens at run 50): the 10 unchecked "
    "identifier fields of row 3 — `previous_receipt`, `target.brief_id`, `target.campaign_id` of `knowledge/authorize`; `qualification_revision` of `content-evidence/research-instructions`, "
    "`content-evidence/resolutions`, `studio/content-handoff`; `intake_fields.id` of `engine/plans`; `actor_key`, `details.schema_id`, `lines.allocation_id` of `sandbox/commands`. Step 0: for each "
    "field read how its handler looks it up; write tests only for fields that select a record of another scope, with a real record of that scope; reasons in the matrix for the rest. Then the five "
    "Studio production routes and the three `distribution.*` fields (worker-pool pipeline); the rest of row 8; the third branch of `review_plan_context`; the workforce paths of rows 4 and 7; the "
    "approvals of row 2 and cross-tenant knowledge writes; then the M3 closing report against the five criteria of section 9; AD-54 and AD-53 stay open. Tools: test-adding runs close with "
    "`test_run_close.py` + JSON spec (model `$W/tmp/r46.json`, generator `$W/tmp/r46_spec.py <r45.json> <classification json> <repo> <W> <out>`, counters derived inside, swaps' old text cut from the "
    "ledger); mutations before the default suite, one log name per run. Lab: `amc-auto-pg` running (schema 27), `amc-auto-model` absent; after a machine restart `up` then `migrate` first. "
    "Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for row in bullets:
    assert "\r" not in row and all(ord(ch) >= 32 for ch in row), "control character in a bullet"

START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 46 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — matrix row 3 has 29 operations with tests, 6 without, 13 identifier fields never compared with a test; "
    "next run 47 = the 10 remaining unchecked fields of row 3 (knowledge/authorize, three qualification_revision routes, engine/plans, sandbox/commands), no review opening (sixth eight-run review opens at run 50, "
    f"next 32-run review at run 65); counters 46 productive, {nolock} without lock, 4 since review 8, 13 since review 32"
)
once(rows, START, "index start")
pointer_at = rows.index(START)
pointer_end = rows.index(END, pointer_at)
assert rows[pointer_at:pointer_end].count("\n") == 0 and "«/state»" not in rows[pointer_at:pointer_end], "the state span must sit in one line"

if write:
    lines[state_at[0]] = state
    found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
    lines[found[0] + 1:found[0] + 1] = bullets
    note.write_text("\n".join(lines), encoding="utf-8", newline="")
    index.write_text(rows[:pointer_at] + NEW_STATE + rows[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | floor", collected, passed, skipped, subtests, "| nothing written")
