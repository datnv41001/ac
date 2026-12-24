"""Memory after run 51 (the rest of matrix row 8 closed). Numbers come from the test logs, the default-suite log and the ledger rows.
Usage: r51_memory.py <memory dir> <ledger> <W> <write HH:MM> <HEAD> <test commit> <release HH:MM:SS> [--write]
Without --write only the anchors are checked."""
import re
import sys
from pathlib import Path

write = "--write" in sys.argv
M, ledger, W = Path(sys.argv[1]), Path(sys.argv[2]).read_text(encoding="utf-8"), Path(sys.argv[3])
close, head, test, release = sys.argv[4:8]
assert len(head) == len(test) == 7, (head, test)
note_path, index_path = M / "amc-project-location-and-env-caveats.md", M / "MEMORY.md"
note, index = note_path.read_text(encoding="utf-8"), index_path.read_text(encoding="utf-8")
assert "\r" not in note and "\r" not in index
lines = note.split("\n")
rows = ledger.replace("\r\n", "\n").split("\n")


def row(prefix):
    found = [r for r in rows if r.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]


COUNTERS = ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
            "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")
values = [int(row(f"| {label} |").split("|")[2].strip()) for label in COUNTERS]
assert values[:3] == [51, 51, 0] and values[4] == 1, values
m = re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", row("| Chín dòng thiếu của ma trận"))
tested_routes, all_routes, reason_routes = map(int, m.groups())
unswept = all_routes - tested_routes - reason_routes - 1
unchecked = int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", row("| Chín dòng thiếu của ma trận")).group(1))
assert (tested_routes, unswept, unchecked) == (30, 6, 3), (tested_routes, unswept, unchecked)


def summary(name):
    line = [l for l in (W / "logs" / name).read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed)", l)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped)", line)}
    return {"passed": 0, "failed": 0, "skipped": 0, **counts}


suite, sqlite, lab, mutation = summary("AD-05af-default.log"), summary("AD-05af-sqlite.log"), summary("AD-05af-postgres.log"), summary("AD-05af-mutation-validation-tuple.log")
assert (suite["passed"], suite["skipped"], sqlite["passed"], lab["passed"], mutation["failed"]) == (689, 392, 16, 31, 4), (suite, sqlite, lab, mutation)
collected = suite["passed"] + suite["skipped"] + suite["failed"]
inventory = (W / "evidence" / "AD-05" / "row8-rest-inventory.json").read_text(encoding="utf-8")
body_routes, secret_routes = (int(re.search(rf'"{key}": (\d+)', inventory).group(1)) for key in ("routes_with_body", "routes_with_a_secret_field"))
assert (body_routes, secret_routes) == (69, 6)

state_at = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 50 (consolidated line:")]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]
assert state.count("\n") == 0
DRY_LOGS = list((W / "logs").glob("AD-05af-close-dry*.log"))
DRY_RUNS = len(DRY_LOGS)
UNCLEAN = sum(1 for path in DRY_LOGS if "Traceback" in path.read_text(encoding="utf-8", errors="replace") or "problems 0" not in path.read_text(encoding="utf-8", errors="replace"))
assert (DRY_RUNS, UNCLEAN) == (9, 5), (DRY_RUNS, UNCLEAN)
EDITS = [
    ("state after run 50 (2026-12-12 19:40, HEAD `bef2fe5`;", f"state after run 51 (2026-12-12 {close}, HEAD `{head}`;"),
    ("run 50 (`bef2fe5` records only, no new test, no default-suite run):",
     f"run 51 (`{test}` tests, `{head}` records): THE REST OF ROW 8 IS CLOSED — three tests in `tests/test_error_response_hygiene.py`: (c) `test_secret_of_a_logged_in_route_is_not_echoed_by_an_invalid_body` "
     f"over `SECRET_ROUTES` (verify-email, invitation-link, invitation-link/accept, reauthenticate: wrong-typed field plus a synthetic secret under the other secret's name → 422 whose errors carry only "
     f"`loc` `body` and «Invalid authentication input»; control = a well-formed body reaches the route: 400, 401 or 404); (a) `test_router_included_outside_main_answers_through_the_app_validation_handler` "
     f"(the only router included outside `app/main.py` is `c3_strategy_handoff.router` via `c3_studio_routes.py`; POST `…/studio/content-handoff` with an empty JSON body under a session → standard 422; without a session → 401) and "
     f"`test_static_mount_answers_a_missing_file_without_a_traceback` (no fixture, one run: existing file 200, missing file bare 404). INVENTORY by script `$W/tmp/r51_row8_inventory.py` → "
     f"`$W/evidence/AD-05/row8-rest-inventory.json`: {body_routes} body routes, {secret_routes} with a secret-like field (SecretStr or a secret name), all {secret_routes} named by the `RequestValidationError` handler of "
     f"`app/main.py` and all tested; only register and login take a body without a session; FastAPI 0.165 keeps included routers as `_IncludedRouter` groups — walk them with `_iter_routes_with_context` as that script does. "
     f"MUTATION: the tuple of the handler narrowed to `(register, login)` → exactly the {mutation['failed']} new variants red, everything else green. Default suite {suite['passed']} / {suite['skipped']} / 43 on `{test}` "
     f"({collected} collected). LIMIT of the inventory: a secret under an unrelated field name and not typed `SecretStr` is not seen. "
     f"CLOSING METHOD THAT WORKED: one script per run on `run_close.Closing` (`$W/tmp/r51.py`, copy in the evidence folder) — numbers from the logs, counters read from the ledger rows, real write time as label; "
     f"the matrix by a separate CRLF-keeping script (`$W/tmp/r51_matrix.py`); dry-run until «problems 0», read the whole preview; run 50 (`bef2fe5` records only, no new test, no default-suite run):"),
    ("review runs close with `$W/tmp/run_close.py` + a per-run script (latest model `$W/tmp/r50.py`, facts `$W/tmp/r50_facts.py`, copies in `$W/evidence/AD-05/`;",
     "runs close with `$W/tmp/run_close.py` + a per-run script (latest models: `$W/tmp/r51.py` for a run with tests, `$W/tmp/r50.py` for a review run, facts `$W/tmp/r50_facts.py`; copies in `$W/evidence/AD-05/`; "
     "`c.pytest_log(name, tree)` needs a first line «tree <commit> uncommitted=0» and a line «pytest exit=N», returns no `failed` key and hands the seconds over as a string; `c.head()` shows the backup of the PREVIOUS records commit; "
     "the floor row = one head sentence + one comparison + the closing sentence, all replaced together; the mutation tool `code_mutate.py` anchors on the `def` line, never on the decorator;"),
    (f"counters «since review 8» is 0 (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is 17 (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)",
     f"counters «since review 8» is {values[4]} (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is {values[5]} (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)"),
]
for old, new in EDITS:
    assert state.count(old) == 1, (state.count(old), old[:70])
    state = state.replace(old, new)
START, END = "NEXT: run 51 (lock item `AD-05`) starts directly with AD-05, no review at its head", "no model calls unless a budget is written first)"
assert state.count(START) == 1 and state.count(END) == 1
a, b = state.index(START), state.index(END) + len(END)
assert a < b
state = state[:a] + (
    f"NEXT: run 52 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58; check the counter row before writing any countdown): "
    f"(1) the «correct block accepted» branch of the `review_plan_context` insert policy at SQL level — `tests/test_review_plan_context_policy.py` (PostgreSQL only; since run 26: two controls accepted, five wrong blocks refused) "
    f"and migration 027; read both first: if the existing controls already cover that branch, record the reason in the matrix, otherwise add the positive SQL test with the negative ones beside it; "
    f"(2) other approval paths of row 2 and knowledge writes between tenants; (3) ONE real-run pipeline for the rest of row 3 ({unswept - 1} Studio production routes and the {unchecked} `distribution.*` fields of "
    f"`workforce/runs/<rid>/storyboard-edition`) and the workforce paths of rows 4 and 7 — read the existing tests of these routes first and write a model budget in sheet field 9 before any model call if the pipeline needs the model "
    f"(fixture `pool` of `tests/test_registry.py` builds `Lab` of `tests/pool_lab.py`, whose `Worker.complete` calls the model); then the M3 closing report against the five criteria; one narrow mutation per test, green = stop; "
    f"short records (field 14 = log prefix + non-log evidence names, field 11 = one sentence); the counters of run 52 are the ledger rows plus one (expected «since review 8» = {values[4] + 1}, «since review 32» = {values[5] + 1}); "
    f"no model calls unless a budget is written first)") + state[b:]
assert all(ord(ch) >= 32 for ch in state) and state.count("\n") == 0
lines[state_at[0]] = "- Current state after run 51 (consolidated line:" + state[len("- Current state after run 50 (consolidated line:"):]
state = lines[state_at[0]]

ANCHOR = "- Next run order written in the ledger after run 50: run 51 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, l in enumerate(lines) if l.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- DONE in run 51 (the first item of the order written after run 50): the rest of row 8. What is left of that order: the plan-policy branch, row 2 approvals and cross-tenant knowledge writes, one real-run pipeline, "
    "then the M3 closing report.",
    f"- Fifty-first scheduled run (lock item `AD-05`, token log `AD-05af-run-begin.out`, 19:49:43 to {release} on 2026-12-12, ledger written {close}; commits `{test}` (tests), `{head}` (records, lesson 87); no file under `app/` changed; "
    f"no model call; default suite {suite['passed']} passed / {suite['skipped']} skipped / 43 subtests on `{test}`, {collected} collected). The ledger was proven by delta against the commit read in full (16 of 16 changed lines keep their labels). "
    f"RESULTS: `tests/test_error_response_hygiene.py` SQLite {sqlite['passed']} passed / {sqlite['skipped']} skipped, lab {lab['passed']} passed; mutation {mutation['failed']} failed (the four new variants) / {mutation['passed']} passed. "
    f"SLIPS caught before writing, none reached the ledger: {DRY_RUNS} dry runs of `r51.py` were needed ({UNCLEAN} of them not clean) — a hand-typed collected count (1077 for {collected}: six new variants plus five skipped ones), `pytest_log` has no `failed` key, "
    f"the backup holds the previous records commit, the suite seconds arrive as a string, GLUED on `run_close.Closing`; four wording slips found only by reading the preview (a doubled «còn», a result stated twice in one sentence, "
    f"a stale tool note in the plan row, and a wrong reading of the floor row: its one comparison sentence belongs to the latest run and is replaced with the head). One mutation call broke at the tool's assert (anchor on the decorator line). "
    f"READ `date`: the wait loop prints its time BEFORE waiting, so a suite that reports 470 s cannot have finished in 286 s.",
    f"- Next run order written in the ledger after run 51: run 52 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58): the «correct block accepted» branch of the "
    f"`review_plan_context` insert policy at SQL level, then other approval paths of row 2 and knowledge writes between tenants, then one real-run pipeline for the rest of row 3 and the workforce paths of rows 4 and 7 (maybe a model budget first), "
    f"then the M3 closing report. Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for text in bullets:
    assert "\r" not in text and all(ord(ch) >= 32 for ch in text), "control character in a bullet"
START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 51 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — row 8 of the matrix has no missing part any more (closed in run 51); row 3 has {tested_routes} operations with tests, {unswept} without, "
    f"{unchecked} identifier fields never compared with a test (behind a real-run pipeline that may need the model); next run 52 = the «correct block accepted» branch of the review_plan_context policy at SQL level, then row 2 approvals "
    f"and cross-tenant knowledge writes, then one pipeline for row 3 and the workforce paths of rows 4 and 7; the seventh review opens at run 58; counters {values[0]} productive, {values[3]} without lock, {values[4]} since review 8, {values[5]} since review 32"
)
assert index.count(START) == 1 and index.count(END) == 1
pointer_at, pointer_end = index.index(START), index.index(END)
assert "state after run 50 (2026-12-12 19:40, HEAD `bef2fe5`)" in index[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[found[0] + 1:found[0] + 1] = bullets
    note_path.write_text("\n".join(lines), encoding="utf-8", newline="")
    index_path.write_text(index[:pointer_at] + NEW_STATE + index[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | counters", values, "| suite", suite["passed"], suite["skipped"], collected, "| nothing written")
