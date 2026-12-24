"""Memory after run 52 (the SQL-level acceptance branch of the plan policy). Numbers come from the test logs, the default-suite log and the ledger rows.
Usage: r52_memory.py <memory dir> <ledger> <W> <write HH:MM> <HEAD> <test commit> <release HH:MM:SS> [--write]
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
assert values[:3] == [52, 52, 0] and values[4] == 2, values
m = re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", row("| Chín dòng thiếu của ma trận"))
tested_routes, all_routes, reason_routes = map(int, m.groups())
unswept = all_routes - tested_routes - reason_routes - 1
unchecked = int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", row("| Chín dòng thiếu của ma trận")).group(1))
assert (tested_routes, unswept, unchecked) == (30, 6, 3), (tested_routes, unswept, unchecked)
assert "đã có cho cả hai nhánh" in row("| Chín dòng thiếu của ma trận"), "the blocker row does not carry the run-52 wording"


def summary(name):
    line = [l for l in (W / "logs" / name).read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", l)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped)", line)}
    return {"passed": 0, "failed": 0, "skipped": 0, **counts}


suite, sqlite, lab, red = summary("AD-05ag-default.log"), summary("AD-05ag-sqlite.log"), summary("AD-05ag-postgres.log"), summary("AD-05ag-mutation-digest-2-mutated.log")
assert (suite["passed"], suite["skipped"], sqlite["skipped"], lab["passed"], red["failed"]) == (689, 393, 2, 2, 1), (suite, sqlite, lab, red)
collected = suite["passed"] + suite["skipped"] + suite["failed"]
report = (W / "logs" / "AD-05ag-mutation-digest-2.log").read_text(encoding="utf-8")
assert "('another digest', 'None')" in report and "definition restored equal: True" in report, report

state_at = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 51 (consolidated line:")]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]
DRY_LOGS = list((W / "logs").glob("AD-05ag-close-dry*.log"))
DRY_RUNS = len(DRY_LOGS)
UNCLEAN = sum(1 for path in DRY_LOGS if "Traceback" in path.read_text(encoding="utf-8", errors="replace") or "problems 0" not in path.read_text(encoding="utf-8", errors="replace"))
EDITS = [
    ("state after run 51 (2026-12-12 20:06, HEAD `523b8ef`;", f"state after run 52 (2026-12-12 {close}, HEAD `{head}`;"),
    ("(latest models: `$W/tmp/r51.py` for a run with tests, `$W/tmp/r50.py` for a review run, facts `$W/tmp/r50_facts.py`;",
     "(latest models: `$W/tmp/r52.py` for a run with tests, `$W/tmp/r50.py` for a review run, facts `$W/tmp/r50_facts.py`; the matrix by `$W/tmp/r52_matrix.py`; a policy that lives in the lab database is mutated by "
     "`$W/tmp/r52_mutate.py`: change it, run the test, restore by re-running the migration file, compare `pg_policies`;"),
    (f"counters «since review 8» is 1 (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is 18 (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)",
     f"counters «since review 8» is {values[4]} (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is {values[5]} (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)"),
]
for old, new in EDITS:
    assert state.count(old) == 1, (state.count(old), old[:70])
    state = state.replace(old, new)
# The run-51 segment is replaced by a run-52 segment, so the bullet does not grow with every run.
START, END = "run 51 (`4821b76` tests, `523b8ef` records):", "run 50 (`bef2fe5` records only, no new test, no default-suite run):"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END)
assert a < b and b - a < 6000, (a, b)
SEGMENT = (
    f"run 52 (`{test}` tests, `{head}` records): ROW 9 HAS BOTH BRANCHES AT SQL LEVEL — `tests/test_review_plan_context_policy.py::test_insert_policy_accepts_the_block_of_the_commission_of_a_run_of_this_document` "
    "(PostgreSQL only). The run-26 test only ever refused blocks against a document with NO run, so the five comparisons with the run's commission had never executed. The new test stores a run that carries "
    "`knowledge.campaign_commission` by the queue path's ORM insert (the insert policy `run_queue` demands state queued and no deliverable), binds the document with an UPDATE in an editor's session that has "
    "`set_worker_scope` (assert `rowcount == 1`; the session context takes the ROW's tenant — `account()['tenant']` is not the owner's tenant, and the first attempt updated 0 rows silently), then a raw copy is accepted "
    f"with the commissioned block and refused 42501 for each of five near-miss blocks. MEASURED DEAD ENDS: `commission_lab` of `tests/strategy_runtime_fixtures.py` makes a run WITHOUT a commission (`plan_context` returns None) "
    "and in an internal workspace where sharing answers 409 (`Internal Marketing drafts require independent QA and cannot be shared through the client portal`); a real commissioned run exists without the model only in the AD-02 journeys. "
    "MUTATION of a database policy: `$W/tmp/r52_mutate.py` re-runs migration 027 minus one comparison line, expects red, restores by re-running the file and compares `pg_policies` (digest comparison removed → exactly the "
    f"«another digest» pair accepted). Default suite {suite['passed']} / {suite['skipped']} / 43 on `{test}` ({collected} collected). A long pytest traceback prints fixture accounts' bearer tokens into the log: use `--tb=short`. "
    "Run 51 (`4821b76` tests, `523b8ef` records) closed the rest of row 8 with three tests in `tests/test_error_response_hygiene.py` (four logged-in secret routes, the nested router, the `/static` mount). "
)
state = state[:a] + SEGMENT + state[b:]
START, END = "NEXT: run 52 (lock item `AD-05`) starts directly with AD-05, no review at its head", "no model calls unless a budget is written first)"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END) + len(END)
assert a < b
state = state[:a] + (
    "NEXT: run 53 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58; check the counter row before writing any countdown): "
    "(1) other approval paths of row 2 (plan approval, handoff) and knowledge writes between tenants with a valid request body — read `tests/test_client_decision_scope.py` and `tests/test_cross_tenant_resource_sweep.py` first, "
    "classify the identifier fields by what they reference before writing; (2) ONE real-run pipeline for the rest of row 3 (five Studio production routes under `…/deliverables/<did>/studio/production/` and the three "
    "`distribution.*` fields of `workforce/runs/<rid>/storyboard-edition`) and the workforce paths of rows 4 and 7: try the five Studio routes on documents of two `commission_lab` contexts first (a real run with an approved "
    "document, no model; pattern `tests/test_reviewer_qualification_scope.py`); a model budget goes into sheet field 9 before any model call; then the M3 closing report against the five criteria; one narrow mutation per test, "
    "green = stop; short records (field 14 = log prefix + non-log evidence names, field 11 = one sentence); the counters of run 53 are the ledger rows plus one (expected «since review 8» = "
    f"{values[4] + 1}, «since review 32» = {values[5] + 1}); this note is heavy (state bullet about 37k chars, per-run bullets since run 34): compact it when a run has spare minutes, never during a closing; "
    "no model calls unless a budget is written first") + state[b:]
assert all(ord(ch) >= 32 for ch in state) and state.count("\n") == 0
lines[state_at[0]] = "- Current state after run 52 (consolidated line:" + state[len("- Current state after run 51 (consolidated line:"):]
state = lines[state_at[0]]

ANCHOR = "- Next run order written in the ledger after run 51: run 52 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, l in enumerate(lines) if l.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- DONE in run 52 (the first item of the order written after run 51): the «correct block accepted» branch of the plan policy at SQL level, with the five bound fields. What is left of that order: row 2 approvals "
    "and cross-tenant knowledge writes, one real-run pipeline, then the M3 closing report.",
    f"- Fifty-second scheduled run (lock item `AD-05`, token log `AD-05ag-run-begin.out`, 20:13:24 to {release} on 2026-12-12, ledger written {close}; commits `{test}` (tests), `{head}` (records, lesson 88); no file under `app/` changed; "
    f"no model call; default suite {suite['passed']} passed / {suite['skipped']} skipped / 43 subtests on `{test}`, {collected} collected). The ledger was read in full after a context compaction (five Reads of the wrapped copy). "
    f"RESULTS: `tests/test_review_plan_context_policy.py` lab {lab['passed']} passed, SQLite {sqlite['skipped']} skipped; mutation red at the «another digest» pair, restored green. SLIPS caught before the records: three earlier shapes of the new test "
    "failed on the lab (share of an internal document answered 409; `commission_lab` run without a commission; a worker-style UPDATE touching 0 rows because the session context used the account's `tenant`), one diagnostic run; "
    f"the first mutation run crashed in its final report line AFTER the restore (rerun with a corrected line, both logs kept). CLOSING: {DRY_RUNS} dry runs of `r52.py` ({UNCLEAN} not clean).",
    "- Next run order written in the ledger after run 52: run 53 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58): other approval paths of row 2 and knowledge "
    "writes between tenants, then one real-run pipeline for the rest of row 3 and the workforce paths of rows 4 and 7 (try `commission_lab` documents first; maybe a model budget), then the M3 closing report. "
    "Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for text in bullets:
    assert "\r" not in text and all(ord(ch) >= 32 for ch in text), "control character in a bullet"
START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 52 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — row 8 of the matrix closed in run 51; row 9 (the SQL plan policy) has tests for both branches since run 52; row 3 has {tested_routes} operations with tests, "
    f"{unswept} without, {unchecked} identifier fields never compared with a test (need a real-run pipeline; `commission_lab` builds a real run with an approved document on PostgreSQL without the model, but without a commission and in an "
    f"internal workspace); next run 53 = other approval paths of row 2 and cross-tenant knowledge writes, then one pipeline for row 3 and the workforce paths of rows 4 and 7; the seventh review opens at run 58; counters {values[0]} productive, "
    f"{values[3]} without lock, {values[4]} since review 8, {values[5]} since review 32"
)
assert index.count(START) == 1 and index.count(END) == 1
pointer_at, pointer_end = index.index(START), index.index(END)
assert "state after run 51 (2026-12-12 20:06, HEAD `523b8ef`)" in index[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[found[0] + 1:found[0] + 1] = bullets
    note_path.write_text("\n".join(lines), encoding="utf-8", newline="")
    index_path.write_text(index[:pointer_at] + NEW_STATE + index[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | counters", values, "| dry runs", DRY_RUNS, UNCLEAN, "| nothing written")
