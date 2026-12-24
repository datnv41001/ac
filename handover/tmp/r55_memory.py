"""Memory after run 55 (row 3 has a test for the three `distribution.*` fields of the storyboard-edition route; the `visit_id` of a real
landing of another scope stays open). Numbers come from the test logs of the run and the ledger rows.
Usage: r55_memory.py <memory dir> <ledger> <W> <write HH:MM> <HEAD> <test commit> <release HH:MM:SS> [--write]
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
assert values[:3] == [55, 55, 0] and values[4] == 5, values
blocker = row("| Chín dòng thiếu của ma trận")
m = re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker)
tested_routes, all_routes, reason_routes = map(int, m.groups())
unswept = all_routes - tested_routes - reason_routes - 1
unchecked = int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker).group(1))
assert (tested_routes, all_routes, reason_routes, unswept, unchecked) == (32, 39, 5, 1, 1), (tested_routes, all_routes, reason_routes, unswept, unchecked)
assert re.search(r"3 trường `distribution\.\*` của route sửa storyboard có phép thử ở lượt 55 \(lượt (\d\d:\d\d)\)", blocker).group(1) == close, close


def summary(name):
    line = [l for l in (W / "logs" / name).read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", l)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped)", line)}
    return {"passed": 0, "failed": 0, "skipped": 0, **counts}


suite, lab, sqlite, probe = summary("AD-05aj-default.log"), summary("AD-05aj-lab.log"), summary("AD-05aj-sqlite.log"), summary("AD-05aj-mutation-storyboard-memory-3.log")
assert (suite["passed"], suite["skipped"], lab["passed"], sqlite["skipped"], probe["failed"]) == (691, 396, 3, 3, 1), (suite, lab, sqlite, probe)
collected = suite["passed"] + suite["skipped"] + suite["failed"]

state_at = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 54 (consolidated line:")]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]


def dry(prefix):
    logs = list((W / "logs").glob(f"{prefix}-close-dry*.log"))
    return len(logs), sum(1 for path in logs if "Traceback" in path.read_text(encoding="utf-8", errors="replace") or "problems 0" not in path.read_text(encoding="utf-8", errors="replace"))


DRY54, DRY = dry("AD-05ai"), dry("AD-05aj")
assert DRY54 == (2, 0) and DRY[0] == 3, (DRY54, DRY)
EDITS = [
    ("state after run 54 (2026-12-12 21:25, HEAD `f1e4b7d`;", f"state after run 55 (2026-12-12 {close}, HEAD `{head}`;"),
    (f"(latest models: `$W/tmp/r53.py` for a run with tests, `$W/tmp/r54.py` for a records-only run (no code change: no default-suite run, the floor stays; {DRY54[0]} dry runs, {DRY54[1]} not clean),",
     f"(latest models: `$W/tmp/r55.py` for a run with tests ({DRY[0]} dry runs, {DRY[1]} not clean: the first tripped over the word form of 55), `$W/tmp/r54.py` for a records-only run (no code change: no default-suite run, the floor stays; {DRY54[0]} dry runs, {DRY54[1]} not clean),"),
    ("the matrix by `$W/tmp/r54_matrix.py` (numbers read from a JSON file built by a script);", "the matrix by `$W/tmp/r55_matrix.py` (numbers read from logs and the ledger's blocker row);"),
    (f"counters «since review 8» is {values[4] - 1} (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is {values[5] - 1} (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)",
     f"counters «since review 8» is {values[4]} (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is {values[5]} (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)"),
]
for old, new in EDITS:
    assert state.count(old) == 1, (state.count(old), old[:70])
    state = state.replace(old, new)
# The run-54 segment is replaced by a run-55 segment that keeps the durable facts of run 54 in short, so the bullet does not grow with every run.
START, END = "run 54 (`f1e4b7d` records only, no new test, no default-suite run; the default suite stays 691 / 395 / 43 on `3ccffe8`, 1086 collected):", "Run 53 (`3ccffe8` tests, `05dc4a7` records):"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END)
assert a < b, (a, b)
SEGMENT = (
    f"run 55 (`{test}` tests, `{head}` records): ROW 3 HAS A TEST FOR THE THREE `distribution.*` FIELDS OF THE STORYBOARD-EDITION ROUTE — "
    "`tests/test_storyboard_distribution.py::test_storyboard_edition_names_only_its_own_distribution` (lab only, about half a minute; `run_connected_distribution(lab, 2, handles=world)` hands the world over while the connected "
    "distribution still cites the current revision: after the flow's own final edit the distribution is STALE and `resolve` answers 409): another customer's storyboard naming this landing and distribution → 404; the run's own storyboard naming "
    "another scope's landing document, or a landing package or a distribution that exists nowhere → 404; another tenant's user and the other customer's user → 404; positive control accepted. Same test: the Landing form with an unknown `visit_id` → 409. "
    "OPEN: a REAL `visit_id` of another customer's or tenant's landing (it needs a second landing with a visit). METHOD FACTS: identifiers in a body must have the real shape to reach the lookup (36-character dashed UUID; 32 hex chars → 422); "
    "a FILE mutation under `app/` cannot test a `pool` journey (the fingerprint changes: \"Storyboard release differs from the installed capability\", red after 5.8 s) — mutate IN MEMORY with `$W/tmp/r55_probe_mutation.py` (exec the handler's source minus "
    "the check, swap `dependant.call` of the route found through `fastapi.routing._iter_routes_with_context`, because included routers are groups); result: red at the refusal assertion `[412, 404, 404, 404, 404, 404]` "
    "(the next layer holds: 412 \"Distribution does not cite the baseline revision under review\"). "
    f"Default suite 691 / 396 / 43 on `{test}` ({collected} collected). Run 54 (`f1e4b7d` records only): the six \"untested\" row-3 operations were reconciled — three Studio production operations closed by reason (no field names a record of another "
    "scope), storyboard-distributions covered by the existing `test_connected_distribution`; KEY FACT found there: the `pool` fixture (`tests/test_registry.py`) needs NO model (`Worker.complete` in `tests/pool_lab.py` calls the fake `call_model` of "
    "`tests/test_workforce.py`); on the lab `tests/test_production_studios.py` has 2 failures that belong to AD-44. The ledger was last read in full at `523b8ef`; in runs 54 and 55 it was verified by delta against that commit "
    "(`$W/tmp/r54_delta_rows.py`) with the rows to edit read verbatim, and that was reported as a limit. "
)
state = state[:a] + SEGMENT + state[b:]
START, END = "NEXT: run 55 (lock item `AD-05`) starts directly with AD-05, no review at its head", "no model calls unless a budget is written first"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END) + len(END)
assert a < b
state = state[:a] + (
    "NEXT: run 56 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58; check the counter row before writing any countdown). "
    "The instructions ask for the ledger to be read in full every run; it was last read in full at `523b8ef` — do the full read in a fresh context before taking the lock when the context allows it (about half the ledger is section 8), otherwise "
    "delta + verbatim reads of the rows to edit, reported as a limit. (a) The last row-3 operation: a REAL `visit_id` of another scope in `POST …/deliverables/<did>/studio/production/<pid>/submissions` — by code the visit is looked up among the events "
    "of the run's campaign (`operations.entries(store, run.campaign_id)` in `intake` of `app/production_studios.py`; unknown → 409), so a landing with a visit in another customer's scope is needed: try a second landing via `approved_destination` of "
    "`tests/test_storyboard_distribution.py` on `other = copy(lab)` with swapped cases (NOT checked whether publishing the registry and activating the policy a second time in the same tenant is accepted); the world in hand: "
    "`run_connected_distribution(lab, 2, handles=world)` gives `dist`, `form`, `owner`, `base`. (b) Then the four approval paths that need a run or a commissioned fixture (quote clarification `clarifications/approve`, Studio group approvals "
    "`studio/approvals`, production studio approve, storyboard distribution approve) with a client reviewer of another client — try `pool` first — and the workforce paths of rows 4 and 7; then the M3 closing report against the five criteria "
    "(read ledger section 9 in full for it; archive part A: which lines are still missing and why). Mutations of pool journeys: in memory (`$W/tmp/r55_probe_mutation.py` is the pattern). A model budget goes into sheet field 9 before any model call. "
    "One narrow mutation per test, green = «another layer holds» and stop; short records (field 14 = log prefix + non-log evidence names, field 11 = one sentence); the counters of run 56 are the ledger rows plus one (expected «since review 8» = "
    f"{values[4] + 1}, «since review 32» = {values[5] + 1}); this note is heavy (state bullet about 39k chars, per-run bullets since run 34): compact it when a run has spare minutes, never during a closing; apply an edit, read its result, THEN run "
    "(run 55 wasted a lab run by chaining the run after an edit that had not applied); no model calls unless a budget is written first") + state[b:]
assert all(ord(ch) >= 32 for ch in state) and state.count("\n") == 0
lines[state_at[0]] = "- Current state after run 55 (consolidated line:" + state[len("- Current state after run 54 (consolidated line:"):]
state = lines[state_at[0]]

ANCHOR = "- Next run order written in the ledger after run 54: run 55 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, l in enumerate(lines) if l.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- DONE in run 55 (the first item of the order written after run 54): the three `distribution.*` fields of the storyboard-edition route have a lab test; the Landing form with an unknown `visit_id` is measured (409). "
    "What is left of that order: a real `visit_id` of another scope, four approval paths and the workforce paths of rows 4 and 7, then the M3 closing report.",
    f"- Fifty-fifth scheduled run (lock item `AD-05`, token log `AD-05aj-run-begin.out`, 21:31:40 to {release} on 2026-12-12, ledger written {close}; commit `{test}` (tests), `{head}` (records); no file under `app/` changed; no model call; "
    f"default suite {suite['passed']} passed / {suite['skipped']} skipped / 43 subtests on `{test}`, {collected} collected). RESULTS: the test file on lab {lab['passed']} passed (96.47 s), on SQLite {sqlite['skipped']} skipped; "
    "the file mutation was red for the wrong reason (fingerprint) and was reverted; the in-memory mutation is red at the refusal assertion (412 from the next layer). "
    f"SLIPS caught before the records: two lab runs red because the unknown identifiers had the wrong shape (422), the second one ran before the edit that fixed it had applied; the probe needed three runs (route lookup through router groups, then "
    f"`exc.value`). CLOSING: {DRY[0]} dry runs of `r55.py` ({DRY[1]} not clean: the word form of 55; the section-7 sentence first landed in the status cell and was moved before it).",
    "- Next run order written in the ledger after run 55: run 56 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58): write the last row-3 test (a real `visit_id` of another "
    "customer's or tenant's landing in the Landing form) on the lab with `pool`, then the four approval paths that need a run and the workforce paths of rows 4 and 7 (try `pool` first), then the M3 closing report. "
    "Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for text in bullets:
    assert "\r" not in text and all(ord(ch) >= 32 for ch in text), "control character in a bullet"
START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 55 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — rows 1, 2, 8 and 9 have tests for everything that needs no real run; row 3: {tested_routes} of {all_routes} tested, {reason_routes} closed by reason, "
    f"{unswept} open (a real `visit_id` of another customer's or tenant's landing in the Landing form; an unknown id is measured at 409) and {unchecked} field never compared with a real record; the `pool` fixture needs no model (fake `call_model`), "
    "so this is written on the lab without a budget; also left: four approval paths (quote clarification, Studio group approvals, production studio approve, storyboard distribution approve) and the workforce paths of rows 4 and 7; "
    f"next run 56 = that last row-3 test with `pool` on the lab, then the M3 closing report; the seventh review opens at run 58; counters {values[0]} productive, {values[3]} without lock, {values[4]} since review 8, {values[5]} since review 32"
)
assert index.count(START) == 1 and index.count(END) == 1
pointer_at, pointer_end = index.index(START), index.index(END)
assert "state after run 54 (2026-12-12 21:25, HEAD `f1e4b7d`)" in index[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[found[0] + 1:found[0] + 1] = bullets
    note_path.write_text("\n".join(lines), encoding="utf-8", newline="")
    index_path.write_text(index[:pointer_at] + NEW_STATE + index[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | counters", values, "| dry runs", DRY, "| nothing written")
