"""Memory after run 57 (the four approval paths of matrix row 2 have tests with a client reviewer; both mutations stayed green and
were traced). Numbers come from the test logs and traces of the run and the ledger rows.
Usage: r57_memory.py <memory dir> <ledger> <W> <write HH:MM> <HEAD> <test commit> <release HH:MM:SS> [--write]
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
assert values[:3] == [57, 57, 0] and values[4] == 7, values
blocker = row("| Chín dòng thiếu của ma trận")
m = re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker)
tested_routes, all_routes, reason_routes = map(int, m.groups())
unchecked = int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker).group(1))
assert (tested_routes, all_routes, reason_routes, unchecked) == (33, 39, 5, 0), (tested_routes, all_routes, reason_routes, unchecked)
assert re.search(r"và cho bốn đường duyệt còn lại \(lượt (\d\d:\d\d) ngày 12/12/2026, lượt 57\)", blocker).group(1) == close, close
assert re.search(r"bốn đường duyệt còn lại của dòng 2 có phép thử với người duyệt của khách ở lượt 57 \(lượt (\d\d:\d\d)\)", blocker).group(1) == close, close
assert re.search(r"Lượt định kỳ 2026-12-12, 22:21 đến " + re.escape(close) + ":", row("| Lượt trước |")), close


def summary(name):
    line = [l for l in (W / "logs" / name).read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", l)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped)", line)}
    return {"passed": 0, "failed": 0, "skipped": 0, **counts}


suite, lab, sqlite, probe = summary("AD-05al-default.log"), summary("AD-05al-lab-files.log"), summary("AD-05al-sqlite-files.log"), summary("AD-05al-probe-5.log")
assert (suite["passed"], suite["skipped"], lab["passed"], sqlite["passed"], sqlite["skipped"], probe["failed"]) == (692, 399, 64, 36, 28, 1), (suite, lab, sqlite, probe)
collected = suite["passed"] + suite["skipped"] + suite["failed"]
seconds = lambda log: re.search(r"in ([\d.]+)s", [l for l in (W / "logs" / log).read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed|skipped)", l)][-1]).group(1)  # noqa: E731
trace = (W / "tmp" / "r57-probe-trace-5.txt").read_text(encoding="utf-8")
groups = [int(count) for count, chain in re.findall(r"^(\d+) x (.+)$", trace, flags=re.M) if chain.startswith("not_found:53 <- working_copy:70 <- scoped:46 <- review_asset:")]
assert groups == [24], groups

state_at = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 56 (consolidated line:")]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]


def dry(prefix):
    logs = list((W / "logs").glob(f"{prefix}-close-dry*.log"))
    return len(logs), sum(1 for path in logs if "Traceback" in path.read_text(encoding="utf-8", errors="replace") or "problems 0" not in path.read_text(encoding="utf-8", errors="replace"))


DRY = dry("AD-05al")
assert DRY[1] == 0 and DRY[0] >= 1, DRY

MODELS = re.compile(r"\(latest models: `\$W/tmp/r56\.py` for a run with tests \(\d+ dry runs, \d+ not clean\), `\$W/tmp/r54\.py` for a records-only run \(no code change: no default-suite run, the floor stays\),")
COUNTER = re.compile(r"counters «since review 8» is (\d+) \(the sixth eight-run review was written in run 50; the seventh opens at run 58\) and «since review 32» is (\d+) \(the next 32-run review opens at run 65;")
assert len(MODELS.findall(state)) == 1 and len(COUNTER.findall(state)) == 1, (len(MODELS.findall(state)), len(COUNTER.findall(state)))
old_models, old_counter = MODELS.search(state), COUNTER.search(state)
assert (int(old_counter.group(1)), int(old_counter.group(2))) == (values[4] - 1, values[5] - 1), old_counter.groups()
old_models = old_models.group(0)
EDITS = [
    ("state after run 56 (2026-12-12 22:18, HEAD `f7b1b6e`;", f"state after run 57 (2026-12-12 {close}, HEAD `{head}`;"),
    (old_models, f"(latest models: `$W/tmp/r57.py` for a run with tests ({DRY[0]} dry runs, {DRY[1]} not clean), `$W/tmp/r54.py` for a records-only run (no code change: no default-suite run, the floor stays),"),
    ("the matrix by `$W/tmp/r56_matrix.py` (numbers read from logs and the ledger's blocker row);",
     "the matrix by `$W/tmp/r57_matrix.py` (numbers read from logs, the probe traces and the policy log); the preview joins by `$W/tmp/r57_spots.py`;"),
    (old_counter.group(0), old_counter.group(0).replace(f"«since review 8» is {values[4] - 1} ", f"«since review 8» is {values[4]} ", 1).replace(f"«since review 32» is {values[5] - 1} ", f"«since review 32» is {values[5]} ", 1)),
]
for old, new in EDITS:
    assert state.count(old) == 1, (state.count(old), old[:70])
    state = state.replace(old, new)
# The run-56 segment is replaced by a run-57 segment that keeps the durable facts of runs 55 and 56 in short, so the bullet does not grow with every run.
START, END = "run 56 (`b41a1d6` tests, `f7b1b6e` records):", "Run 54 (`f1e4b7d` records only):"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END)
assert a < b, (a, b)
SEGMENT = (
    f"run 57 (`{test}` tests, `{head}` records): ROW 2 — the four approval paths that needed a run have tests with a client reviewer who has decide rights: "
    "`tests/test_c3_clarification.py::test_client_reviewer_cannot_approve_the_unit_correction` (SQLite + lab: the reviewer of this client posts the staff's valid decision → 404, the proposal stays a draft; the staff decision is accepted) and "
    "`tests/test_storyboard_distribution.py::test_client_reviewer_cannot_approve_studio_work` (lab only: two client reviewers, one per customer of the tenant, post the staff's valid decisions to Studio group approvals, the production package approve and the "
    "storyboard distribution approve → all 404). `approved_destination` takes the hooks `before_group_approvals(studio, saved, groups)` and `before_package_approve(url, landing)`; a client reviewer = `account(api, label)` + "
    "`invite_member(..., role=\"client_viewer\", client_id=…)` + PUT `members/<id>/review-rights` with `{can_comment, can_decide}`. SCOPE LIMIT: the clarification path is measured in ONE direction (the client's own reviewer); the reverse direction "
    "(the other client's reviewer on this client's proposal) is untested and is listed in the ledger as still missing. BOTH MUTATIONS STAYED GREEN = «another layer holds», traced by frames (the probe wraps `HTTPException.__init__` and records function:line): "
    "(a) the write role lowered in `business_workspace.Workspace.__init__` (by file, reverted; and in memory) → 404 from the explicit staff-role tuple on the next line; (b) `review_asset`'s `scoped(…, \"admin\")` lowered to \"viewer\" in memory → the "
    f"{groups[0]} group-approval requests get 404 in `working_copy` (`SELECT … FOR UPDATE` finds no row): on the lab `deliverables` has FORCED RLS and its only runtime read policy is `staff_read` (viewer, editor, admin, owner), so a `client_viewer` sees no row "
    "(`pg_policies`, `$W/tmp/r57_policies.py`). METHOD FACTS: a route inside a router group has TWO dependants (the route's own and the group context's) — swap both and assert it (`not <generator>` is always False: use `list(...)`); my first explanation of (b) by "
    "code reading named the wrong layer (the knowledge-store `Workspace`), the frame trace corrected it; a probe file outside the repo gets the fixtures of `tests/conftest.py` through `pytest_plugins = [\"agency_fixtures\", \"conftest\"]`; a method's `inspect.getsource` "
    "is indented (`textwrap.dedent` before `compile`); the lab driver is psycopg 3 (`psycopg.connect`; no psycopg2 installed); text-mode reads hide CRLF — count line endings with `read_bytes`. "
    f"Default suite {suite['passed']} / {suite['skipped']} / 43 on `{test}` ({collected} collected). The ledger was read in full (wrapped with `$W/tmp/r42_wrap.py`) by a read-only subagent in run 57 — no contradiction found; I verified by delta and read the rows I edited. "
    f"Row 3: {tested_routes} of {all_routes} tested, {reason_routes} by reason, 1 not applicable. "
    "Run 56 (`b41a1d6` tests, `f7b1b6e` records): the `visit_id` of the Landing form has a test with a real visit of another customer's landing (the positive control is a replay of the flow's own form; a new request from the same visit is a duplicate lead → 409); "
    "`handles` hands over `visit`, `campaign`, `measurement_plan_id`, `other_world`. "
    "Run 55 (`338f7d8` tests, `58ef23b` records): the three `distribution.*` fields of the storyboard-edition route have a test; identifiers in a body must have the real shape (36-character dashed UUID; 32 hex chars → 422); a FILE mutation under `app/` cannot test a "
    "`pool` journey (the runtime fingerprint changes) — mutate IN MEMORY (`$W/tmp/r57_probe_mutation.py` swaps `dependant.call`; `$W/tmp/r57_probe_mutation_a.py` swaps a method on its class). "
)
state = state[:a] + SEGMENT + state[b:]
START, END = "NEXT: run 57 (lock item `AD-05`) starts directly with AD-05, no review at its head", "no model calls unless a budget is written first"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END) + len(END)
assert a < b
state = state[:a] + (
    "NEXT: run 58 (lock item `AD-05`) OPENS WITH THE SEVENTH EIGHT-RUN REVIEW (archive part A; reset only the «since review 8» counter — the «Lịch» and «Kế tiếp» rows have said since run 50 that the seventh opens at run 58; read the counter rows and the rule's "
    "wording in the instructions before writing any countdown; the model of a review run is `$W/tmp/r50.py` with its facts `$W/tmp/r50_facts.py`, the sixth review is in archive part A), then AD-05: (a) the workforce paths of rows 4 and 7 (try `pool` first: it needs no model; a model budget goes into sheet field 9 before any model call); (b) the reverse direction of the quote-clarification "
    "approval (the other client's reviewer on this client's proposal; needs a second client of the same tenant in the fixture of `tests/test_c3_clarification.py` — do it if it fits one run, otherwise state the reason); (c) close M3: read ledger section 9 and section 7 "
    "and the «Khi đóng một milestone» paragraph in full, check the five criteria, write the eight-question report in archive part A (say which rows are still missing and why), add items to section 7 if the charter re-check finds gaps. Mutations of pool journeys: in memory; "
    "when a mutation stays green, trace it by frames before naming the holding layer; one narrow mutation per test, green = «another layer holds» and stop. The counters of run 58 come from the ledger rows (read them, never type them; the review resets «since review 8»). "
    "This note is heavy (state bullet about 40k chars): compact it when a run has spare minutes, never during a closing; the ledger must be read in full every run: in a fresh context read it directly (wrap with `$W/tmp/r42_wrap.py`), otherwise let a read-only subagent "
    "read all of it and verify by delta, and say so in the report; apply an edit, read its result, THEN run; no model calls unless a budget is written first") + state[b:]
assert all(ord(ch) >= 32 for ch in state) and state.count("\n") == 0
lines[state_at[0]] = "- Current state after run 57 (consolidated line:" + state[len("- Current state after run 56 (consolidated line:"):]
state = lines[state_at[0]]

ANCHOR = "- Next run order written in the ledger after run 56: run 57 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, l in enumerate(lines) if l.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    f"- DONE in run 57: the four approval paths of row 2 that needed a run have tests with a client reviewer (`{test}`): quote clarification `clarifications/approve` (SQLite + lab), Studio group approvals, production package approve and storyboard distribution "
    "approve (lab). Scope limit: the clarification path is measured in one direction only. Both mutations stayed green and were traced (the explicit staff-role tuple; the `staff_read` row policy on `deliverables`). Left of AD-05: that reverse direction, the workforce paths "
    "of rows 4 and 7, then the M3 closing report.",
    f"- Fifty-seventh scheduled run (lock item `AD-05`, token log `AD-05al-run-begin.out`, 22:21:02 to {release} on 2026-12-12, ledger written {close}; commit `{test}` (tests), `{head}` (records); no file under `app/` changed; no model call; "
    f"default suite {suite['passed']} passed / {suite['skipped']} skipped / 43 subtests on `{test}`, {collected} collected). RESULTS: both test files on lab {lab['passed']} passed ({seconds('AD-05al-lab-files.log')} s), on SQLite {sqlite['passed']} passed / {sqlite['skipped']} skipped. "
    "SLIPS caught before the records: probe (b) needed 5 runs and probe (a) 3 (a typed anchor; a swap that was not asserted; `not` on a generator; a missing conftest fixture; an indented method source); a first explanation of a green mutation by code reading was wrong. "
    f"CLOSING: {DRY[0]} dry runs of `r57.py` ({DRY[1]} not clean); one dry run of the matrix script (a count that ignored the unnumbered first probe log). The ledger was read in full by a read-only subagent (in parallel with the read-only checks).",
    "- Next run order written in the ledger after run 57: run 58 (lock item `AD-05`) opens with the seventh eight-run review, then the workforce paths of rows 4 and 7 (try `pool` first), the reverse direction of the quote-clarification approval, then close M3 "
    "(five criteria, the «Khi đóng một milestone» paragraph, the eight-question report). "
    "Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for text in bullets:
    assert "\r" not in text and all(ord(ch) >= 32 for ch in text), "control character in a bullet"
START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 57 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — rows 1, 2, 8 and 9 have tests for everything that needs no real run, and row 3 is complete "
    f"({tested_routes} of {all_routes} operations tested, {reason_routes} closed by reason, 1 not applicable, {unchecked} fields uncompared); also left: the reverse direction of the quote-clarification approval (the other client's reviewer on this client's "
    f"proposal; untested) and the workforce paths of rows 4 and 7; the `pool` fixture needs no model (fake `call_model`), so these are written on the lab without a budget; next run 58 OPENS WITH the seventh eight-run review, then those paths, then "
    f"the M3 closing report; counters {values[0]} productive, {values[3]} without lock, {values[4]} since review 8, {values[5]} since review 32"
)
assert index.count(START) == 1 and index.count(END) == 1
pointer_at, pointer_end = index.index(START), index.index(END)
assert "state after run 56 (2026-12-12 22:18, HEAD `f7b1b6e`)" in index[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[found[0] + 1:found[0] + 1] = bullets
    note_path.write_text("\n".join(lines), encoding="utf-8", newline="")
    index_path.write_text(index[:pointer_at] + NEW_STATE + index[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | counters", values, "| dry runs", DRY, "| nothing written")
