"""Memory after run 53 (row 2 on four other approval paths, row 1 on knowledge writes between tenants). Numbers come from the test logs,
the default-suite log and the ledger rows.
Usage: r53_memory.py <memory dir> <ledger> <W> <write HH:MM> <HEAD> <test commit> <release HH:MM:SS> [--write]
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
assert values[:3] == [53, 53, 0] and values[4] == 3, values
m = re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", row("| Chín dòng thiếu của ma trận"))
tested_routes, all_routes, reason_routes = map(int, m.groups())
unswept = all_routes - tested_routes - reason_routes - 1
unchecked = int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", row("| Chín dòng thiếu của ma trận")).group(1))
assert (tested_routes, unswept, unchecked) == (30, 6, 3), (tested_routes, unswept, unchecked)
assert "phần ghi và duyệt còn thiếu không cần run thật" in row("| Chín dòng thiếu của ma trận"), "the blocker row does not carry the run-53 wording"


def summary(name):
    line = [l for l in (W / "logs" / name).read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", l)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped)", line)}
    return {"passed": 0, "failed": 0, "skipped": 0, **counts}


suite, sqlite, lab, red = summary("AD-05ah-default.log"), summary("AD-05ah-sqlite.log"), summary("AD-05ah-postgres.log"), summary("AD-05ah-mutation-action-role-2.log")
assert (suite["passed"], suite["skipped"], sqlite["passed"], sqlite["skipped"], lab["passed"], red["failed"]) == (691, 395, 3, 3, 6, 1), (suite, sqlite, lab, red)
collected = suite["passed"] + suite["skipped"] + suite["failed"]

state_at = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 52 (consolidated line:")]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]
DRY_LOGS = list((W / "logs").glob("AD-05ah-close-dry*.log"))
DRY_RUNS = len(DRY_LOGS)
UNCLEAN = sum(1 for path in DRY_LOGS if "Traceback" in path.read_text(encoding="utf-8", errors="replace") or "problems 0" not in path.read_text(encoding="utf-8", errors="replace"))
EDITS = [
    ("state after run 52 (2026-12-12 20:37, HEAD `082a221`;", f"state after run 53 (2026-12-12 {close}, HEAD `{head}`;"),
    ("(latest models: `$W/tmp/r52.py` for a run with tests,", "(latest models: `$W/tmp/r53.py` for a run with tests,"),
    ("the matrix by `$W/tmp/r52_matrix.py`;", "the matrix by `$W/tmp/r53_matrix.py`;"),
    (f"counters «since review 8» is 2 (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is 19 (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)",
     f"counters «since review 8» is {values[4]} (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is {values[5]} (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)"),
]
for old, new in EDITS:
    assert state.count(old) == 1, (state.count(old), old[:70])
    state = state.replace(old, new)
# The run-52 segment is replaced by a run-53 segment that keeps the durable facts of run 52 in short, so the bullet does not grow with every run.
START, END = "run 52 (`0b6dd1f` tests, `082a221` records):", "run 50 (`bef2fe5` records only, no new test, no default-suite run):"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END)
assert a < b and b - a < 6000, (a, b)
SEGMENT = (
    f"run 53 (`{test}` tests, `{head}` records): ROWS 1 AND 2 have their parts that need no real run — `tests/test_client_reviewer_other_approvals.py::test_client_reviewer_cannot_decide_on_the_other_approval_paths` "
    "(a client reviewer with decide rights: campaign plan approval, knowledge revision event, company objective event, action request review on the second client's objects → 404 on each, nothing recorded, "
    "staff decide the same four with the same bodies) and `tests/test_cross_tenant_resource_sweep.py::test_user_of_another_tenant_cannot_write_this_tenants_knowledge_with_a_valid_body` "
    "(an outsider's four knowledge writes under this tenant's path → 404, the owner's same four bodies accepted). FACTS: company objectives live under `/api/tenants/<t>/clients/<c>/company-objectives` "
    "(no brand segment) and their `subject` is a 36-character id; `require_tenant` answers 404 for a role below the required one; a member's client scope exists only as the `client_viewer` role "
    "(`PUT …/members/{uid}/client-scope`), so staff approvals are tenant-wide by design. Mutations: lowering the action-review role turns that pair to 200; removing the knowledge store's `require_tenant` "
    "stays green (the membership-role check right after it holds). What is left of AD-05 all needs ONE real-run pipeline: six row-3 operations (five Studio production routes and "
    f"`workforce/runs/<rid>/storyboard-edition` with its three `distribution.*` fields), four approval paths (quote clarification, Studio group approvals, production studio approve, storyboard distribution approve) "
    "and the workforce paths of rows 4 and 7. Default suite 691 / 395 / 43 on `" + test + f"` ({collected} collected). "
    "Run 52 (`0b6dd1f` tests, `082a221` records): row 9 has both branches at SQL level (`tests/test_review_plan_context_policy.py`; the run row is written by the test: the ORM insert of the queue path, then a "
    "worker-style UPDATE in an editor's session with `set_worker_scope` — assert `rowcount == 1`, the session context takes the ROW's tenant, `account()['tenant']` is not the owner's tenant); `commission_lab` of "
    "`tests/strategy_runtime_fixtures.py` makes a run WITHOUT a commission and in an internal workspace where sharing answers 409; a real commissioned run exists without the model only in the AD-02 journeys; "
    "`$W/tmp/r52_mutate.py` mutates a policy that lives in the lab database (re-run the migration minus one line, restore, compare `pg_policies`). Run 51 (`4821b76` tests, `523b8ef` records) closed the rest of row 8 "
    "with three tests in `tests/test_error_response_hygiene.py`. "
)
state = state[:a] + SEGMENT + state[b:]
START, END = "NEXT: run 53 (lock item `AD-05`) starts directly with AD-05, no review at its head", "no model calls unless a budget is written first"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END) + len(END)
assert a < b
state = state[:a] + (
    "NEXT: run 54 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58; check the counter row before writing any countdown): build ONE real-run "
    "pipeline and use it for what is left. (a) Row 3: the five Studio production routes under `…/deliverables/<did>/studio/production/` and `workforce/runs/<rid>/storyboard-edition` with its three "
    "`distribution.*` fields — try them first on documents of two `commission_lab` contexts (a real run with an approved document on PostgreSQL, no model, about 10 s per lab; pattern "
    "`tests/test_reviewer_qualification_scope.py`), read the existing tests of these routes and classify the identifier fields by what they reference before writing. (b) The four approval paths that need a run or a "
    "commissioned fixture (quote clarification `clarifications/approve`, Studio group approvals `studio/approvals`, production studio approve, storyboard distribution approve) with a client reviewer of another client. "
    "(c) The workforce paths of rows 4 and 7 (a registry-bound run with a scripted worker, as in `commission_lab`). A model budget goes into sheet field 9 before any model call. Then the M3 closing report against the "
    "five criteria (archive part A: which lines are still missing and why). One narrow mutation per test, green = «another layer holds» and stop; short records (field 14 = log prefix + non-log evidence names, field 11 = one "
    f"sentence); the counters of run 54 are the ledger rows plus one (expected «since review 8» = {values[4] + 1}, «since review 32» = {values[5] + 1}); this note is heavy (state bullet about 37k chars, per-run bullets "
    "since run 34): compact it when a run has spare minutes, never during a closing; no model calls unless a budget is written first") + state[b:]
assert all(ord(ch) >= 32 for ch in state) and state.count("\n") == 0
lines[state_at[0]] = "- Current state after run 53 (consolidated line:" + state[len("- Current state after run 52 (consolidated line:"):]
state = lines[state_at[0]]

ANCHOR = "- Next run order written in the ledger after run 52: run 53 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, l in enumerate(lines) if l.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- DONE in run 53 (the first item of the order written after run 52): row 2 on four other approval paths and row 1 on knowledge writes between tenants with a valid body. What is left of that order: "
    "one real-run pipeline for the rest of row 3, four approval paths and the workforce paths of rows 4 and 7, then the M3 closing report.",
    f"- Fifty-third scheduled run (lock item `AD-05`, token log `AD-05ah-run-begin.out`, 20:40:35 to {release} on 2026-12-12, ledger written {close}; commit `{test}` (tests), `{head}` (records); no file under `app/` changed; "
    f"no model call; default suite {suite['passed']} passed / {suite['skipped']} skipped / 43 subtests on `{test}`, {collected} collected). The ledger was proven by delta against the commit read in full (20 of 20). "
    f"RESULTS: the two files SQLite {sqlite['passed']} passed / {sqlite['skipped']} skipped, lab {lab['passed']} passed; mutation on the action review red at its pair, mutation on the knowledge store green (another layer holds). "
    "SLIPS caught before the records: three earlier versions of the tests failed on SQLite (the objectives path has no brand segment; a new objective needs a 36-character `subject`; a new revision of an objective "
    f"invalidates a pending decision's expected sequence), one of them only in the positive control. CLOSING: {DRY_RUNS} dry runs of `r53.py` ({UNCLEAN} not clean).",
    "- Next run order written in the ledger after run 53: run 54 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58): build one real-run pipeline "
    "(try `commission_lab` documents first; maybe a model budget) for the rest of row 3, the four approval paths that need a run and the workforce paths of rows 4 and 7, then the M3 closing report. "
    "Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for text in bullets:
    assert "\r" not in text and all(ord(ch) >= 32 for ch in text), "control character in a bullet"
START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 53 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — rows 1, 2, 8 and 9 have tests for everything that needs no real run (row 8 closed in run 51, row 9 both branches in run 52, "
    f"rows 1 and 2 in run 53); what is left needs ONE real-run pipeline: {unswept} row-3 operations (five Studio production routes and the storyboard-edition route with {unchecked} `distribution.*` fields), four approval "
    "paths (quote clarification, Studio group approvals, production studio approve, storyboard distribution approve) and the workforce paths of rows 4 and 7; next run 54 = build that pipeline (try `commission_lab` documents "
    f"first, no model), then the M3 closing report; the seventh review opens at run 58; counters {values[0]} productive, {values[3]} without lock, {values[4]} since review 8, {values[5]} since review 32"
)
assert index.count(START) == 1 and index.count(END) == 1
pointer_at, pointer_end = index.index(START), index.index(END)
assert "state after run 52 (2026-12-12 20:37, HEAD `082a221`)" in index[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[found[0] + 1:found[0] + 1] = bullets
    note_path.write_text("\n".join(lines), encoding="utf-8", newline="")
    index_path.write_text(index[:pointer_at] + NEW_STATE + index[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | counters", values, "| dry runs", DRY_RUNS, UNCLEAN, "| nothing written")
