"""Memory update after run 45: the consolidated state bullet of the project note is edited in place, three bullets with the run-45
record go after the run-44 «Next run order» bullet, and the «state» span of the index pointer is replaced.
Usage: r45_memory.py <memory dir> <ledger> <close HH:MM> <HEAD commit> <records commit> <test commit> <first test commit> <release HH:MM:SS> [--write]
The counters of the index pointer are read from the ledger rows (section 0), never typed. Without --write only the anchors are checked."""
import sys
from pathlib import Path

folder, ledger, close, head, records, test, first, release = (Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:9])
write = "--write" in sys.argv
assert all(len(value) == 7 for value in (head, records, test, first)), (head, records, test, first)
note, index = folder / "amc-project-location-and-env-caveats.md", folder / "MEMORY.md"
text = note.read_text(encoding="utf-8")
rows = index.read_text(encoding="utf-8")
assert "\r" not in text and "\r" not in rows
if len(sys.argv) > 9 and sys.argv[9] != "--write":
    # The run-44 script left its placeholder in the run-44 bullet: fill it with the release time read from that run's release log.
    import re
    assert text.count("{release}") == 1, text.count("{release}")
    previous_release = max(re.findall(r"\d\d:\d\d:\d\d", Path(sys.argv[9]).read_text(encoding="utf-8", errors="replace")))
    assert previous_release == "16:28:54", previous_release
    text = text.replace("{release}", previous_release)
lines = text.split("\n")
book = ledger.read_text(encoding="utf-8").replace("\r\n", "\n")


def counter(prefix):
    found = [row for row in book.split("\n") if row.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return int(found[0].split("|")[2].strip())


productive, nolock, since8, since32 = (counter(prefix) for prefix in (
    "| Trong đó có tiến triển | ", "| Lượt BUSY hoặc BLOCKED: không có khóa | ", "| Lượt có tiến triển từ review 8 gần nhất | ", "| Lượt có tiến triển từ lần rà 32 gần nhất | "))
assert (productive, since8, since32) == (45, 3, 12), (productive, nolock, since8, since32)
floor = [row for row in book.split("\n") if row.startswith("| Kiểm thử |")]
assert len(floor) == 1, len(floor)
numbers = floor[0].split("Mặc định ")[1].split(" subtest đạt")[0]
import re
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


STATE_PREFIX_OLD, STATE_PREFIX_NEW = "- Current state after run 44 (", "- Current state after run 45 ("
state_at = [i for i, row in enumerate(lines) if row.startswith(STATE_PREFIX_OLD)]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]
state = state.replace(STATE_PREFIX_OLD, STATE_PREFIX_NEW, 1)
OLD_HEAD = "state after run 44 (2026-12-12 16:28, HEAD `5135465`;"
state = once(state, OLD_HEAD, "state head").replace(OLD_HEAD, f"state after run 45 (2026-12-12 {close}, HEAD `{head}`;")
DETAILS = (
    "10 in the new routes = 9 untouched + the open one); run 45 (`" + first + "` first version, `" + test + "` final tests, `" + records + "` records): the workforce group of row 3 is half closed — "
    "`tests/test_workforce_identifier_scope.py` (1 test on two arms. PostgreSQL arm: queueing a brief whose `knowledge_manifest.id` is a manifest captured for another tenant → 404 "
    "«Knowledge resource not found» on both sends, run list `GET …/workforce/runs` empty before and after; control: the brief's own manifest passes the lookup and stops at the registry pin, "
    "409 «Required workflow skills are unavailable», because a fresh lab tenant is outside the worker pool — so this run has NO positive control of a run appearing in the list. SQLite arm: "
    "the route answers 409 «Dynamic planning requires the PostgreSQL worker pool» before the manifest lookup, same for a foreign and for the own manifest, no run); classification "
    "`$W/evidence/AD-05/row3-workforce-group-classification.json` (`$W/tmp/r45_classify.py <v3 json> <out>`): 4 fields — 1 tested, 0 reasoned, 3 OPEN (`distribution.distribution_id`, "
    "`distribution.landing_did`, `distribution.landing_pid` of `workforce/runs/<rid>/storyboard-edition`: one query by tenant + command id + operation + landing document and package in "
    "`app/storyboard_distribution.py current`, then `scope()`, then the scoped `store.get`, then the run/deliverable match in `edit_storyboard`; the route-level journey needs a storyboard run "
    "with a deliverable, which only the worker-pool pipeline produces — fixture `pool` of `tests/test_registry.py`, needs `AMC_MIGRATION_DSN`, the same fixture as the five Studio production routes; "
    "never tried in this automation); mutations: 5 runs, 0 red, 4 green, 1 wrong reason — removing the scope from the snapshot get in `c3_projection.unpack` stays green on PostgreSQL because "
    "RLS holds (trace written at the lookup: the unscoped get returns None twice for the foreign manifest and the row for the own; `knowledge_snapshots` has relrowsecurity and relforcerowsecurity true), "
    "and on SQLite the lookup is unreachable, so no single-layer mutation can turn this test red; the wrong-reason run was my trace query raising (500); floor "
    + f"{collected} / {passed} / {skipped} / {subtests}" + " on `" + test + "`; row 3 after run 45: 29 operations with tests, 2 closed by reason, 1 not applicable, 1 partial, 6 without a row-3 test "
    "recorded in the matrix (five Studio production routes + `storyboard-edition`), 32 fields never compared with a test (26 in 8 swept routes, 3 in `sandbox/commands`, 3 in `storyboard-edition`); "
    "a route or a field turns the inventory test red"
)
state = span(
    state,
    "10 in the new routes = 9 untouched + the open one);",
    "a route or a field turns the inventory test red",
    DETAILS,
    "run 44 details",
)
state = span(
    state,
    "`$W/tmp/r44.json` is the latest model for test-adding runs",
    "COUNTERS OF LEDGER SECTION 0 ARE DERIVED",
    "`$W/tmp/r45.json` is the latest model for test-adding runs (built by `$W/tmp/r45_spec.py <r44.json> <classification json> <repo> <W> <out>`; every «old» text of a swap is cut from the real "
    "ledger row at the previous records commit by `span(prefix, start, end)`, never typed; `test_run_close.py` accepts `expect.code_commits` when a run has more than one test commit; "
    "a fragment that follows a period needs `sentence()`; `words()` reads 45 as «bốn mươi lăm»; `summary_of` needs a line with «N passed» or «N failed» in EVERY arm log, so a test must not be "
    "skipped on an arm — assert the dialect refusal there instead; `$W/tmp/code_mutate.py` strips `AMC_TEST_PG` (SQLite only): a test whose scope assertion lives on the PostgreSQL arm is mutated "
    "with `$W/tmp/code_mutate_pg.py <repo> <test file> <spec.json> <log>` (the same tool minus the env filter; it has existed since run 35 and is listed in `$W/evidence/AD-05/tools-sha256.txt` — "
    "after the context compaction of run 45 I forgot it and wrote the duplicate `r45_mutate_pg.py`: read the hash list before writing any new tool); a mutation that stays green on PostgreSQL may be held "
    "by RLS — prove it with "
    "`$W/tmp/r45_probe_mutation.py <repo> <out spec> <trace file>` (a trace line written AT the lookup inside a try/except helper), never by adding application layers blindly; "
    "`$W/tmp/r43_preview_rows.py <preview> <repo> <out>` prints only the changed span of each row; `doc_shape_check.py` and `doc_eol_check.py` print nothing unless the file names are passed; "
    "`run_guard.py` asserts the archive is among the changed files, so it does not fit a correction commit; a mutation spec must compile and every run keeps its own log name; ",
    "tools",
)
state = span(
    state,
    "NEXT: run 45 (lock item `AD-05`) starts directly with AD-05",
    "then the five unswept Studio production routes under ",
    "NEXT: run 46 (lock item `AD-05`) starts directly with AD-05, no review opening (the fifth review was written in run 42; the sixth opens at run 50): the unchecked identifier fields of row 3 — "
    "26 fields in the 8 swept routes and 3 in `sandbox/commands` (list `$W/evidence/AD-05/review8-5-facts.json`, key `extra`): for each field read how its handler looks it up, send a REAL record "
    "of another scope (a random id also gets 404 but proves nothing), observe «nothing recorded» through the API with a positive control, record a reason for fields that cannot select a record of "
    "another scope; notes in brief fields 6, 10, 15 hold only what changed; the three `distribution.*` fields wait for the worker-pool pipeline with the five Studio production routes; ",
    "next",
)
OLD_COUNTERS = ("counters «since review 8» is 2 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 11 (the next 32-run review opens at run 65; "
                "derived by script from the previous records commit since run 44);")
state = once(state, OLD_COUNTERS, "counters").replace(
    OLD_COUNTERS,
    "counters «since review 8» is 3 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 12 (the next 32-run review opens at run 65; derived by script from the "
    "previous records commit since run 44);")
assert state.count("\n") == 0 and all(ord(ch) >= 32 for ch in state)

ANCHOR = "- Next run order written in the ledger after run 44: run 45 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, row in enumerate(lines) if row.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- SUPERSEDED after run 45 (one of the two workforce routes is closed): the order written after run 44 had run 45 do the workforce group of row 3. "
    "What happened: `workforce/briefs/<bid>/run` has its negative test in `tests/test_workforce_identifier_scope.py`; the three `distribution.*` fields of "
    "`workforce/runs/<rid>/storyboard-edition` stay open (the journey needs the worker-pool pipeline); the field-level sweep of the 26 + 3 unchecked fields moves to run 46.",
    f"- Forty-fifth scheduled run (lock item `AD-05`, token log `AD-05z-run-begin.out`, 16:30:34 to {release} on 2026-12-12, ledger close {close}; commits `{first}` (first test version), "
    f"`{test}` (final test version), `{records}` (records); no file under `app/` changed; no model call; HEAD `{head}`, backup equal). The ledger was read in full at the start of the run, BEFORE the "
    "context compaction of that run; after the compaction its sha256 was compared with the hash taken at the lock (`3fa9de79…`, 390 lines, unchanged) and section 0 was re-read from the wrapped copy. "
    "THE RUN ROUTE (`app/workforce.py queue`, order of refusals): storyboard releases need zero budget; `backed != bool(body.knowledge_manifest)` → 422; brief 404 «Brief unavailable»; an internal-task "
    "brief without `sources` needs a `registry_workflow` in `TASK_RELEASES`, else 409; a registry workflow needs `workflow: dynamic-v1`, else 422; dynamic planning on SQLite → 409 «Dynamic planning "
    "requires the PostgreSQL worker pool» BEFORE the manifest lookup; a prior run of the brief → 409 unless the same terms; THEN `c3_boundaries.checked(db, user, b, manifest, workflow, \"queue\")` → "
    "`c3_projection.recheck` → `unpack`: `s.get(m.KnowledgeSnapshot, id_)` scoped by tenant, client and brand → 404; same scope but another campaign or brief → 409 «Manifest does not match this workflow "
    "and campaign brief» (read from the code); THEN `registry.pin` → `amc_ops.registry_pin(:t,:c,:w)` → 409 «Required workflow skills are unavailable» for a tenant outside the pool. "
    "FIXTURE THAT WORKS: `internal_task(api)` = `fixture` of `tests/c3_task_fixtures.py` returns `(owner, base, client, brand, campaign, task, brief, state, guide)`, a scope WITHOUT a price fact; "
    "`capture(api, owner, state)` gives a manifest there (`state[\"params\"][\"workflow\"]` = `WF-13/landing-seo-draft@6`, a TASK release); body `{\"knowledge_manifest\": {id, digest}, \"registry_workflow\": "
    "that workflow, \"workflow\": \"dynamic-v1\", \"budget_microusd\": 0}` to `base + \"/workforce/briefs/\" + brief[\"id\"] + \"/run\"`; runs list `base + \"/workforce/runs\"`. The 20 holdout "
    "unit-recovery cases (`service-01`, `inhouse-01`, …) use the unit «service», so `capture` fails there with «Approve a price or applicability revision with an exact selling unit …» until the unit "
    "correction is approved. The `api` fixture (`tests/agency_fixtures.py`) is parametrized `sqlite` and `postgres`; with `AMC_TEST_PG=1` both arms run, and the arm is read with "
    "`request.node.callspec.params[\"api\"]`. STORYBOARD-EDITION: `app/storyboard_distribution.py current` = one query by tenant, command id, operation, landing document and package → 404, then "
    "`scope()` through `studio.scope`, the scoped `store.get`, and in `edit_storyboard` the match of run and deliverable with the path → 404 «Distribution unavailable for this storyboard»; "
    "`tests/test_storyboard_distribution.py` and `tests/test_video_storyboard.py` post to it only with their own paths. MUTATIONS (logs `AD-05z-mutation-*`): `unpack` snapshot get unscoped → green "
    "(2 passed, 9,57 s); the same with a trace → green (8,45 s), trace `$W/logs/AD-05z-mutation-snapshot-trace.txt`: «unscoped get … -> False; rls (True, True)» twice for the foreign manifest and "
    "-> True for the own; first trace attempt → 500 because my flag query ran through a second connection (wrong reason). The first test version skipped the SQLite arm (0 passed, 2 skipped) and "
    "`summary_of` cannot read such a log, so the arm now asserts the dialect refusal; the first default-suite run was stopped and renamed `AD-05z-default-stopped-c447bf1.log`. Tooling slips of this run: `code_mutate_pg.py` already existed (run 35) and I wrote the duplicate `r45_mutate_pg.py`; `words(45)` is «bốn mươi lăm», "
    "so build the words of the «Lịch» row with `words()`; the generator's assertion about its own evidence copies needs the copies to exist first. "
    f"Default suite on `{test}`: {collected} collected, {passed} passed, {skipped} skipped, {subtests} subtests. Counters derived by script: 45 productive, {nolock} without lock (BUSY fires of this run included), 3 since review 8, 12 since review 32.",
    "- Next run order written in the ledger after run 45: run 46 (lock item `AD-05`) starts directly with AD-05, no review opening (the sixth eight-run review opens at run 50): the unchecked "
    "identifier fields of row 3 — 26 fields in the 8 swept routes and 3 in `sandbox/commands` (list: `$W/evidence/AD-05/review8-5-facts.json`, key `extra`). Step 0: for each field read how its "
    "handler looks it up; write tests only for fields that select a record of another scope, with a real record of that scope; reasons in the matrix for the rest. Then the five Studio production "
    "routes and the three `distribution.*` fields (worker-pool pipeline); the rest of row 8; the third branch of `review_plan_context`; the workforce paths of rows 4 and 7; the approvals of row 2 "
    "and cross-tenant knowledge writes; then the M3 closing report against the five criteria of section 9; AD-54 and AD-53 stay open. Tools: test-adding runs close with `test_run_close.py` + JSON spec "
    "(model `$W/tmp/r45.json`, generator `$W/tmp/r45_spec.py <r44.json> <classification json> <repo> <W> <out>`, counters derived inside, swaps' old text cut from the ledger; mutations before the "
    "default suite, one log name per run; `doc_shape_check.py` and `doc_eol_check.py` need the file names. Lab: `amc-auto-pg` running (schema 27), `amc-auto-model` absent; after a machine restart "
    "`up` then `migrate` first. Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for row in bullets:
    assert "\r" not in row and all(ord(ch) >= 32 for ch in row), "control character in a bullet"

START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 45 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — matrix row 3 has 29 operations with tests, 6 without, 32 identifier fields never compared with a test; "
    "next run 46 = unchecked fields of row 3 (26 in 8 swept routes + 3 in `sandbox/commands`), no review opening (sixth eight-run review opens at run 50, next 32-run review at run 65); "
    f"counters 45 productive, {nolock} without lock, 3 since review 8, 12 since review 32"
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
