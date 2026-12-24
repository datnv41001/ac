"""Memory after run 54 (records only: the six \"untested\" operations of row 3 reconciled with existing tests; the pool fixture needs no model).
Numbers come from the three test logs of the run and the ledger rows.
Usage: r54_memory.py <memory dir> <ledger> <W> <write HH:MM> <HEAD> <test commit> <release HH:MM:SS> [--write]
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
assert values[:3] == [54, 54, 0] and values[4] == 4, values
blocker = row("| Chín dòng thiếu của ma trận")
m = re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker)
tested_routes, all_routes, reason_routes = map(int, m.groups())
unswept = all_routes - tested_routes - reason_routes - 1
unchecked = int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker).group(1))
assert (tested_routes, all_routes, reason_routes, unswept, unchecked) == (31, 39, 5, 2, 4), (tested_routes, all_routes, reason_routes, unswept, unchecked)
assert re.search(r"phát hiện fixture `pool` không cần mô hình ở lượt 54 \(lượt (\d\d:\d\d)\)", blocker).group(1) == close, close
assert "không chạy lại bộ mặc định vì không đổi mã" in row("| Lượt trước |"), "the previous-run row does not say the default suite was not rerun"


def summary(name):
    line = [l for l in (W / "logs" / name).read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", l)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped)", line)}
    return {"passed": 0, "failed": 0, "skipped": 0, **counts}


sqlite, board, prod_lab = summary("AD-05ai-existing-sqlite.log"), summary("AD-05ai-existing-lab.log"), summary("AD-05ai-existing-production-lab.log")
assert (sqlite["passed"], sqlite["skipped"], board["passed"], prod_lab["passed"], prod_lab["failed"]) == (4, 3, 2, 5, 2), (sqlite, board, prod_lab)

state_at = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 53 (consolidated line:")]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]
DRY_LOGS = list((W / "logs").glob("AD-05ai-close-dry*.log"))
DRY_RUNS = len(DRY_LOGS)
UNCLEAN = sum(1 for path in DRY_LOGS if "Traceback" in path.read_text(encoding="utf-8", errors="replace") or "problems 0" not in path.read_text(encoding="utf-8", errors="replace"))
MATRIX_DRY = len(list((W / "logs").glob("AD-05ai-matrix-dry*.log")))
MATRIX_BAD = sum(1 for path in (W / "logs").glob("AD-05ai-matrix-dry*.log") if "nothing written" not in path.read_text(encoding="utf-8", errors="replace"))
EDITS = [
    ("state after run 53 (2026-12-12 20:59, HEAD `05dc4a7`;", f"state after run 54 (2026-12-12 {close}, HEAD `{head}`;"),
    ("(latest models: `$W/tmp/r53.py` for a run with tests,", f"(latest models: `$W/tmp/r53.py` for a run with tests, `$W/tmp/r54.py` for a records-only run (no code change: no default-suite run, the floor stays; {DRY_RUNS} dry runs, {UNCLEAN} not clean),"),
    ("the matrix by `$W/tmp/r53_matrix.py`;", "the matrix by `$W/tmp/r54_matrix.py` (numbers read from a JSON file built by a script);"),
    (f"counters «since review 8» is {values[4] - 1} (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is {values[5] - 1} (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)",
     f"counters «since review 8» is {values[4]} (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is {values[5]} (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)"),
]
for old, new in EDITS:
    assert state.count(old) == 1, (state.count(old), old[:70])
    state = state.replace(old, new)
# The run-53 segment is replaced by a run-54 segment that keeps the durable facts of runs 53 and 52 in short, so the bullet does not grow with every run.
START, END = "run 53 (`3ccffe8` tests, `05dc4a7` records):", "run 50 (`bef2fe5` records only, no new test, no default-suite run):"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END)
assert a < b and b - a < 6000, (a, b)
SEGMENT = (
    f"run 54 (`{head}` records only, no new test, no default-suite run; the default suite stays 691 / 395 / 43 on `3ccffe8`, 1086 collected): THE SIX \"UNTESTED\" OPERATIONS OF ROW 3 WERE OVERSTATED — "
    "`$W/tmp/r54_reconcile.py` wrote `$W/evidence/AD-05/row3-studio-reconciliation.json`: three Studio production operations (create package, approve, record a visit) name no record of another scope in the body "
    "(closed by reason; the existing `tests/test_production_studios.py::test_scoped_production` has only the SQLite arm: other tenant 404 on the list and on a file under a path rewritten to its tenant, self-approval 409, "
    "wrong digest 412, visit before approval 409); connecting a storyboard document to a landing package is covered by the existing `tests/test_storyboard_distribution.py::test_connected_distribution` "
    "(other customer 404, other tenant 404, another case named in the body 404 at release 2). OPEN: `visit_id` of the Landing submissions route and the three `distribution.*` fields of `workforce/runs/<rid>/storyboard-edition` "
    f"(row 3: {tested_routes} of {all_routes} tested, {reason_routes} closed by reason, 1 not applicable, {unswept} open; {unchecked} fields never compared with a test). "
    "KEY FACT: the `pool` fixture (`tests/test_registry.py`) needs NO model — `Worker.complete` in `tests/pool_lab.py` calls `call_model` from `tests/test_workforce.py`, a FAKE that builds the output from the response schema and calls no server; "
    "pool tests run on the PostgreSQL lab while the model container is off (the storyboard file: 2 passed in 70 s). On the lab `tests/test_production_studios.py` has 2 failures (`test_restricted_production[False]`, "
    "`test_predecessor_can_still_serve_approved_v1`): the known AD-44 problem (historical-revision code refuses to start on schema 27, through `tests/intake_previous_api.py`), not a regression. "
    "The ledger was last read in full at `523b8ef`; after the context compaction in the middle of run 54 it was verified by delta against that commit (20 changed lines) and the rows to edit were read verbatim, not read in full a second time. "
    "Run 53 (`3ccffe8` tests, `05dc4a7` records): row 2 on four approval paths and row 1 on knowledge writes between tenants, no real run needed (`tests/test_client_reviewer_other_approvals.py`, `tests/test_cross_tenant_resource_sweep.py`); "
    "FACTS: company objectives live under `/api/tenants/<t>/clients/<c>/company-objectives` (no brand segment) and their `subject` is a 36-character id; `require_tenant` answers 404 for a role below the required one; "
    "a member's client scope exists only as the `client_viewer` role, so staff approvals are tenant-wide by design. Run 52 (`0b6dd1f` tests, `082a221` records): row 9 has both branches at SQL level "
    "(`tests/test_review_plan_context_policy.py`; the run row is written by the test: the ORM insert of the queue path, then a worker-style UPDATE in an editor's session with `set_worker_scope` — assert `rowcount == 1`, "
    "the session context takes the ROW's tenant, `account()['tenant']` is not the owner's tenant); `commission_lab` of `tests/strategy_runtime_fixtures.py` makes a run WITHOUT a commission and in an internal workspace where sharing answers 409; "
    "`$W/tmp/r52_mutate.py` mutates a policy that lives in the lab database (re-run the migration minus one line, restore, compare `pg_policies`). Run 51 (`4821b76` tests, `523b8ef` records) closed the rest of row 8. "
)
state = state[:a] + SEGMENT + state[b:]
START, END = "NEXT: run 54 (lock item `AD-05`) starts directly with AD-05, no review at its head", "no model calls unless a budget is written first"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END) + len(END)
assert a < b
state = state[:a] + (
    "NEXT: run 55 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58; check the counter row before writing any countdown). "
    "Write the two remaining row-3 tests ON THE LAB with the `pool` fixture (fake model: no budget, the model container stays off; pattern `tests/test_storyboard_distribution.py::run_connected_distribution`: "
    "other customer `lab.cases[1]`, other tenant `lab.y`; a lab test takes about half a minute to a minute): (a) `visit_id` of another landing package or tenant in `POST …/deliverables/<did>/studio/production/<pid>/submissions` "
    "(the existing `tests/test_production_studios.py::test_scoped_production` has only the SQLite arm — read a pool-based test before writing the lab arm); (b) the three `distribution.*` fields of another landing or distribution in "
    "`POST …/workforce/runs/<rid>/storyboard-edition` (valid body at `tests/test_storyboard_distribution.py` lines 216–217; role refusal at `tests/test_video_storyboard.py` line 172). "
    "Then the four approval paths that need a run or a commissioned fixture (quote clarification `clarifications/approve`, Studio group approvals `studio/approvals`, production studio approve, storyboard distribution approve) with a client reviewer "
    "of another client — try `pool` first — and the workforce paths of rows 4 and 7; then the M3 closing report against the five criteria (archive part A: which lines are still missing and why). "
    "A model budget goes into sheet field 9 before any model call. One narrow mutation per test, green = «another layer holds» and stop; short records (field 14 = log prefix + non-log evidence names, field 11 = one sentence); "
    f"the counters of run 55 are the ledger rows plus one (expected «since review 8» = {values[4] + 1}, «since review 32» = {values[5] + 1}); this note is heavy (state bullet about 38k chars, per-run bullets since run 34): compact it when a run has spare minutes, "
    "never during a closing; after a context compaction verify the ledger by delta against `523b8ef` (`$W/tmp/r54_delta_rows.py <repo> <commit read in full> <out>` lists the changed lines) and read the rows to edit verbatim before typing anchors; "
    "no model calls unless a budget is written first") + state[b:]
# The order written after run 50 still says, in its item (4), that the pool fixture calls the model: corrected in place.
S4, E4 = "(4) ONE real-run pipeline for the rest of row 3", "then the M3 closing report;"
assert state.count(S4) == 1, state.count(S4)
s4 = state.index(S4)
e4 = state.index(E4, s4) + len(E4)
OLD4 = state[s4:e4]
assert "calls the model (`call_model`)" in OLD4 and "may need a model budget" in OLD4, OLD4
state = state[:s4] + (
    "(4) the rest of row 3 and the workforce paths of rows 4 and 7 — fixture `pool` of `tests/test_registry.py` builds `Lab` of `tests/pool_lab.py` whose `Worker.complete` calls `call_model` of "
    "`tests/test_workforce.py`, a FAKE model (taken for a real model until run 54), so this group needs no model budget; not checked whether the four approval paths can be reached with this fixture; then the M3 closing report;"
) + state[e4:]
assert "ONE real-run pipeline" not in state
assert all(ord(ch) >= 32 for ch in state) and state.count("\n") == 0
lines[state_at[0]] = "- Current state after run 54 (consolidated line:" + state[len("- Current state after run 53 (consolidated line:"):]
state = lines[state_at[0]]

ANCHOR = "- Next run order written in the ledger after run 53: run 54 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, l in enumerate(lines) if l.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- DONE in run 54 (the first item of the order written after run 53): the reconciliation of the six \"untested\" operations of row 3 — three closed by reason, one already covered by an existing test, two open — and the "
    "discovery that the `pool` fixture needs no model. What is left of that order: the two remaining row-3 tests on the lab, four approval paths and the workforce paths of rows 4 and 7, then the M3 closing report.",
    f"- Fifty-fourth scheduled run (lock item `AD-05`, token log `AD-05ai-run-begin.out`, 21:01:54 to {release} on 2026-12-12, ledger written {close}; commit `{head}` (records only: matrix, ledger, archive, lesson 89); no test and no file under `app/` changed; "
    f"no model call; the default suite was not rerun because nothing in the code changed). The ledger was proven by delta against the commit read in full `523b8ef` (20 changed lines; the rows to edit were read verbatim). "
    f"RESULTS: `tests/test_production_studios.py` SQLite {sqlite['passed']} passed / {sqlite['skipped']} skipped (47.52 s), lab {prod_lab['passed']} passed / {prod_lab['failed']} failed (the two failures are AD-44); "
    f"`tests/test_storyboard_distribution.py` lab {board['passed']} passed (70.21 s). SLIPS caught before the records: {MATRIX_BAD} of {MATRIX_DRY} dry runs of `r54_matrix.py` failed "
    "(a regex written over the JSON file as if it were the tool's printout, checks stored as pairs, an `@PG` marker assumed on the `pool` fixture, a lab log without a tree line). CLOSING: {DRY_RUNS} dry runs of `r54.py` ({UNCLEAN} not clean).",
    "- Next run order written in the ledger after run 54: run 55 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58): write the two remaining row-3 tests on the lab "
    "with `pool` (the `visit_id` of the Landing submissions route; the three `distribution.*` fields of the storyboard-edition route), then the four approval paths that need a run and the workforce paths of rows 4 and 7 "
    "(try `pool` first), then the M3 closing report. Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for text in bullets:
    assert "\r" not in text and all(ord(ch) >= 32 for ch in text), "control character in a bullet"
START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 54 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — rows 1, 2, 8 and 9 have tests for everything that needs no real run; row 3 after the reconciliation of run 54: "
    f"{tested_routes} of {all_routes} tested, {reason_routes} closed by reason, {unswept} open (`visit_id` of the Landing submissions route; three `distribution.*` fields of the storyboard-edition route) and {unchecked} fields never compared with a test; "
    "the `pool` fixture needs no model (fake `call_model`), so these are written on the lab without a budget; also left: four approval paths (quote clarification, Studio group approvals, production studio approve, storyboard distribution approve) "
    f"and the workforce paths of rows 4 and 7; next run 55 = the two row-3 tests with `pool` on the lab, then the M3 closing report; the seventh review opens at run 58; counters {values[0]} productive, {values[3]} without lock, "
    f"{values[4]} since review 8, {values[5]} since review 32"
)
assert index.count(START) == 1 and index.count(END) == 1
pointer_at, pointer_end = index.index(START), index.index(END)
assert "state after run 53 (2026-12-12 20:59, HEAD `05dc4a7`)" in index[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[found[0] + 1:found[0] + 1] = bullets
    note_path.write_text("\n".join(lines), encoding="utf-8", newline="")
    index_path.write_text(index[:pointer_at] + NEW_STATE + index[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | counters", values, "| dry runs", DRY_RUNS, UNCLEAN, "| matrix dry", MATRIX_DRY, MATRIX_BAD, "| nothing written")
