"""Memory update after run 44: the consolidated state bullet of the project note is edited in place (it moved there from the index after run 43),
three bullets with the run-44 record go after the run-43 «Next run order» bullet, and the «state» span of the index pointer is replaced.
Usage: r44_memory.py <memory dir> <ledger close HH:MM> <HEAD commit> <records commit> <test commit> <release time HH:MM:SS> [--write]
(without --write it only checks that every anchor is found once)"""
import sys
from pathlib import Path

folder, close, head, records, test, release = (Path(sys.argv[1]), *sys.argv[2:7])
write = "--write" in sys.argv
assert all(len(value) == 7 for value in (head, records, test)), (head, records, test)
note, index = folder / "amc-project-location-and-env-caveats.md", folder / "MEMORY.md"
text = note.read_text(encoding="utf-8")
rows = index.read_text(encoding="utf-8")
assert "\r" not in text and "\r" not in rows
lines = text.split("\n")


def once(hay, needle, label):
    assert hay.count(needle) == 1, (label, hay.count(needle), needle[:70])
    return hay


def span(hay, start, end, replacement, label):
    """Replace the text from `start` (inclusive) up to `end` (exclusive); both must occur once."""
    once(hay, start, label + " start")
    once(hay, end, label + " end")
    at = hay.index(start)
    stop = hay.index(end, at)
    return hay[:at] + replacement + hay[stop:]


STATE_PREFIX_OLD, STATE_PREFIX_NEW = "- Current state after run 43 (", "- Current state after run 44 ("
state_at = [i for i, row in enumerate(lines) if row.startswith(STATE_PREFIX_OLD)]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]
state = state.replace(STATE_PREFIX_OLD, STATE_PREFIX_NEW, 1)
state = once(state, "state after run 43 (2026-12-12 15:56, HEAD `b911835`;", "state head").replace(
    "state after run 43 (2026-12-12 15:56, HEAD `b911835`;", f"state after run 44 (2026-12-12 {close}, HEAD `{head}`;")
DETAILS = (
    "10 in the new routes = 9 untouched + the open one); run 44 (`" + test + "` test, `" + records + "` records): the workspace group of row 3 is closed — `tests/test_workspace_identifier_scope.py` "
    "(3 tests: a workspace brief's `selections` naming a revision of another tenant → 422; a unit-correction approval whose `proposal` or `qualification_revision` belongs to another tenant → 404 "
    "on the approval route and on the knowledge event route; a campaign desk grant whose `subject` has no internal role of this tenant → 404; nothing recorded, observed through the API with positive "
    "controls; SQLite 3 passed, lab 6 passed; 9 mutation runs: 4 red at the refusal line, 2 green because other layers hold (one and three scoped gets of the approval route; four removed → 409), "
    "3 red for the wrong reason because my mutation spec did not compile — the spec generator now compiles every change; classification "
    "`$W/evidence/AD-05/row3-workspace-group-classification.json` (`$W/tmp/r44_classify.py <v3 json> <out>`): 5 fields — 4 tested, 1 reasoned (`key` of the grants route is the caller's own command key), "
    "0 open; the field left open in run 43 (`qualification_revision` of the events route) is closed by the same test because `change_state` shares the lookup); floor 1055 / 676 / 379 / 43 on `" + test + "`; "
    "row 3 after run 44: 28 operations with tests, 2 closed by reason, 1 not applicable, 1 partial, 7 without a row-3 test recorded in the matrix (five Studio production routes + two workforce routes), "
    "33 fields never compared with a test (26 in 8 swept routes, 3 in `sandbox/commands`, 4 in the two workforce routes); a route or a field turns the inventory test red"
)
state = once(state, "10 in the new routes = 9 untouched + the open one); a route or a field turns the inventory test red", "run 43 details end").replace(
    "10 in the new routes = 9 untouched + the open one); a route or a field turns the inventory test red", DETAILS)
state = span(
    state,
    "`$W/tmp/r43.json` is the latest model for test-adding runs",
    "COUNTERS OF LEDGER SECTION 0 ARE DERIVED",
    "`$W/tmp/r44.json` is the latest model for test-adding runs (built by `$W/tmp/r44_spec.py <r43.json> <classification json> <repo> <W> <out>`; a fragment that follows a period needs `sentence()`; "
    "`$W/tmp/r43_preview_rows.py <preview> <repo> <out>` prints only the changed span of each row (its «OLD ROW NOT FOUND» on the §11 blocker row is a false alarm: that row's first cell itself changes); "
    "`doc_shape_check.py` and `doc_eol_check.py` print nothing unless the file names are passed; `run_guard.py` asserts the archive is among the changed files, so it does not fit a correction commit; "
    "a mutation spec must compile: `$W/tmp/r44_mutations.py <repo> <out>` compiles each change and writes one JSON file per change (both mutation tools take one change a file; in a module that does not "
    "import `select` use `Session.query`), and every run keeps its own log name — a rerun with the same name overwrites the evidence; ",
    "tools",
)
state = span(
    state,
    "NEXT: run 44 (lock item `AD-05`) starts directly with AD-05",
    "then the five unswept Studio production routes under ",
    "NEXT: run 45 (lock item `AD-05`) starts directly with AD-05, no review opening (the fifth review was written in run 42; the sixth opens at run 50): the workforce group of row 3 — "
    "`workforce/briefs/<bid>/run` (the text search finds no POST call site) and `workforce/runs/<rid>/storyboard-edition` (`tests/test_video_storyboard.py` and `tests/test_storyboard_distribution.py` post; "
    "heavy fixtures: `pool` of `tests/test_registry.py` needs `AMC_MIGRATION_DSN`) — step 0: read each handler and classify the identifier fields by their lookup in a table like "
    "`$W/evidence/AD-05/row3-workspace-group-classification.json`; test only fields that select a record of another scope, and use a REAL record of the other scope in the test (a random id also gets 404 "
    "but proves nothing about scope); observe «nothing recorded» through the API with a positive control; record reasons in the matrix for the rest; notes in brief fields 6, 10, 15 hold only what changed; "
    "then the 26 unchecked fields of the 8 swept routes and the 3 of `sandbox/commands` (list: `$W/evidence/AD-05/review8-5-facts.json`, key `extra`), ",
    "next",
)
state = once(state, "counters «since review 8» is 1 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 10 (the next 32-run review opens at run 65; run 43 first wrote 9, "
                    "the value after run 42, and corrected it in the same turn — `b911835`);", "counters").replace(
    "counters «since review 8» is 1 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 10 (the next 32-run review opens at run 65; run 43 first wrote 9, "
    "the value after run 42, and corrected it in the same turn — `b911835`);",
    "counters «since review 8» is 2 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 11 (the next 32-run review opens at run 65; derived by script from the "
    "previous records commit since run 44);")
assert state.count("\n") == 0 and all(ord(ch) >= 32 for ch in state)

ANCHOR = "- Next run order written in the ledger after run 43: run 44 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- SUPERSEDED after run 44 (the workspace group and the open field are closed): the order written after run 43 had run 44 do the workspace group of row 3 and then the workforce group. "
    "What happened: all three routes have a negative test in `tests/test_workspace_identifier_scope.py`; the field left open in run 43 is closed by the same test; the workforce group moves to run 45.",
    f"- Forty-fourth scheduled run (lock item `AD-05`, token log `AD-05y-run-begin.out`, 16:07:20 to {{release}} on 2026-12-12, ledger close {close}; commits `{test}` (test), `{records}` (records); no file under `app/` "
    f"changed; no model call; HEAD `{head}`, backup equal). The ledger was read in full at the start of the run through a wrapped copy (`$W/tmp/r42_wrap.py <ledger> <out>`, 420 wrapped lines, four reads). "
    "The three handlers: `business-workspace/briefs` (`app/business_workspace.py` `DraftBrief` → `app/brief_knowledge.py pin`: `selectable(store)` is the scoped `Store.query`, refusal 422), "
    "`marketing/clarifications/approve` (`app/c3_projection.py` → `app/c3_clarification.py approve`: `s.get(m.KnowledgeCommand, body.proposal)`, refusal 404; `qualification_revision` reaches "
    "`app/knowledge_authority.py change_state` only for a claim of a sensitive category approved by someone other than its author), `business-desk/grants` (`app/campaign_role_desk.py set_grant`: "
    "`db.get(Membership, {tenant_id, user_id})`, the subject needs an internal role of this tenant, refusal 404; disabling a grant for a former member stays accepted by design). EXISTING COVERAGE read first: "
    "`tests/test_brief_knowledge.py` (another client's revision, a restricted one, a wrong slot → 422), `tests/test_campaign_role_desk.py` (a user of another customer → 404), "
    "`tests/test_c3_clarification.py::test_guided_unit_recovery` (approve with the right mandate, 409 for the author) — status codes only, without «nothing recorded». FIXTURES: the unit-correction flow is "
    "`internal_workspace(api)` of `tests/c3_task_fixtures.py` + `start_recovery(api, case, owner, base, client, brand, campaign)` + `attestation(case, issue)` of `tests/evaluation/c3/recovery_fixture.py` "
    "(2 to 3 seconds a flow on SQLite, no model call; `s[\"mandates\"][category]` holds a real approved qualification of that tenant, `s[\"commercial_reviewer\"]` the reviewer); the id of a unit proposal is not in "
    "the propose result, it is `items[0][\"proposal\"][\"id\"]` of the reviewer's inbox; the reviewer's inbox lists drafts only, so read the proposal once before the approval; `dict(a=1, **{\"a\": 2})` raises "
    "TypeError — build the body with `|`. MUTATIONS: `pin` unscoped → red (201); `approve` one scoped get removed → green, three → green, four → red (409 from the scoped event history); "
    "`change_state` mandate lookup unscoped → red (409: the mandate of the other tenant belongs to another approver); grants member lookup without the tenant → red (200). Three wrong-reason runs of `pin` "
    "(extra paren, `select` not imported in that module, lost paren); logs `AD-05y-mutation-pin-nameerror.log`, `-pin-unbalanced.log`. Default suite on `" + test + "`: 1055 collected, 676 passed, "
    "379 skipped, 43 subtests. Counters derived by script: 44 productive, 10 without lock, 2 since review 8, 11 since review 32.",
    "- Next run order written in the ledger after run 44: run 45 (lock item `AD-05`) starts directly with AD-05, no review opening (the sixth eight-run review opens at run 50): the workforce group of row 3 — "
    "`workforce/briefs/<bid>/run`, `workforce/runs/<rid>/storyboard-edition`. Step 0: read each handler, classify the identifier fields by their lookup in a table like "
    "`$W/evidence/AD-05/row3-workspace-group-classification.json`; write tests only for fields that select a record of another scope, with a real record of that scope; reasons in the matrix for the rest. "
    "Then the 26 unchecked fields of the 8 swept routes and the 3 of `sandbox/commands` (list: `$W/evidence/AD-05/review8-5-facts.json`, key `extra`); the five Studio production routes; the rest of row 8; "
    "the third branch of `review_plan_context`; the workforce paths of rows 4 and 7; the approvals of row 2 and cross-tenant knowledge writes; then the M3 closing report against the five criteria of section 9; "
    "AD-54 and AD-53 stay open. Tools: test-adding runs close with `test_run_close.py` + JSON spec (model `$W/tmp/r44.json`, generator `$W/tmp/r44_spec.py <r43.json> <classification json> <repo> <W> <out>`, "
    "counters derived inside; `matrix_names_test: true` when the test file is already named); mutations before the default suite, one log name per run; `doc_shape_check.py` and `doc_eol_check.py` need the "
    "file names. Lab: `amc-auto-pg` running (schema 27), `amc-auto-model` absent; after a machine restart `up` then `migrate` first. Floor 1055 / 676 / 379 / 43 on `" + test + "`. Owner decisions open: XD-02, "
    "AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for row in bullets:
    assert "\r" not in row and all(ord(ch) >= 32 for ch in row), "control character in a bullet"

START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 44 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — matrix row 3 has 28 operations with tests, 7 without, 33 identifier fields never compared with a test; "
    "next run 45 = workforce group (`workforce/briefs/<bid>/run`, `workforce/runs/<rid>/storyboard-edition`), no review opening (sixth eight-run review opens at run 50, next 32-run review at run 65); "
    "counters 44 productive, 10 without lock, 2 since review 8, 11 since review 32"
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
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | nothing written")
