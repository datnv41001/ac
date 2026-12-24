"""Memory after run 56 (row 3 of the matrix is complete: the `visit_id` of the Landing form has a test with a real visit of another
customer's landing). Numbers come from the test logs of the run and the ledger rows.
Usage: r56_memory.py <memory dir> <ledger> <W> <write HH:MM> <HEAD> <test commit> <release HH:MM:SS> [--write]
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
assert values[:3] == [56, 56, 0] and values[4] == 6, values
blocker = row("| Chín dòng thiếu của ma trận")
m = re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", blocker)
tested_routes, all_routes, reason_routes = map(int, m.groups())
unchecked = int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", blocker).group(1))
assert (tested_routes, all_routes, reason_routes, unchecked) == (33, 39, 5, 0), (tested_routes, all_routes, reason_routes, unchecked)
assert "không thao tác nào còn thiếu phép thử âm cho trường mã trong thân" in blocker
assert re.search(r"trường `visit_id` của route gửi biểu mẫu Landing có phép thử với bản ghi thật của khách kia ở lượt 56 \(lượt (\d\d:\d\d)\)", blocker).group(1) == close, close


def summary(name):
    line = [l for l in (W / "logs" / name).read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", l)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped)", line)}
    return {"passed": 0, "failed": 0, "skipped": 0, **counts}


suite, lab, sqlite, probe = summary("AD-05ak-default.log"), summary("AD-05ak-lab.log"), summary("AD-05ak-sqlite.log"), summary("AD-05ak-probe.log")
assert (suite["passed"], suite["skipped"], lab["passed"], sqlite["skipped"], probe["failed"]) == (691, 397, 4, 4, 1), (suite, lab, sqlite, probe)
collected = suite["passed"] + suite["skipped"] + suite["failed"]

state_at = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 55 (consolidated line:")]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]


def dry(prefix):
    logs = list((W / "logs").glob(f"{prefix}-close-dry*.log"))
    return len(logs), sum(1 for path in logs if "Traceback" in path.read_text(encoding="utf-8", errors="replace") or "problems 0" not in path.read_text(encoding="utf-8", errors="replace"))


DRY54, DRY55, DRY = dry("AD-05ai"), dry("AD-05aj"), dry("AD-05ak")
assert DRY54 == (2, 0) and DRY55[0] == 3, (DRY54, DRY55)
EDITS = [
    ("state after run 55 (2026-12-12 21:54, HEAD `58ef23b`;", f"state after run 56 (2026-12-12 {close}, HEAD `{head}`;"),
    (f"(latest models: `$W/tmp/r55.py` for a run with tests ({DRY55[0]} dry runs, {DRY55[1]} not clean: the first tripped over the word form of 55), `$W/tmp/r54.py` for a records-only run (no code change: no default-suite run, the floor stays; {DRY54[0]} dry runs, {DRY54[1]} not clean),",
     f"(latest models: `$W/tmp/r56.py` for a run with tests ({DRY[0]} dry runs, {DRY[1]} not clean), `$W/tmp/r54.py` for a records-only run (no code change: no default-suite run, the floor stays),"),
    ("the matrix by `$W/tmp/r55_matrix.py` (numbers read from logs and the ledger's blocker row);", "the matrix by `$W/tmp/r56_matrix.py` (numbers read from logs and the ledger's blocker row);"),
    (f"counters «since review 8» is {values[4] - 1} (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is {values[5] - 1} (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)",
     f"counters «since review 8» is {values[4]} (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is {values[5]} (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)"),
]
for old, new in EDITS:
    assert state.count(old) == 1, (state.count(old), old[:70])
    state = state.replace(old, new)
# The run-55 segment is replaced by a run-56 segment that keeps the durable facts of run 55 in short, so the bullet does not grow with every run.
START, END = "run 55 (`338f7d8` tests, `58ef23b` records):", "Run 54 (`f1e4b7d` records only):"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END)
assert a < b, (a, b)
SEGMENT = (
    f"run 56 (`{test}` tests, `{head}` records): ROW 3 IS COMPLETE — `tests/test_storyboard_distribution.py::test_landing_form_names_only_a_visit_of_this_visitor` (lab only, about 41 s): a REAL visit of another customer's landing in the same "
    "tenant, another user's visit on the same distribution and an unknown id → 409, nothing recorded (the measurement still counts 1); the positive control is a replay of the flow's own form. "
    "FACTS: the second landing is built with `approved_destination` on `world[\"other_world\"]` (the flow's own second customer; `start` cannot run twice for one customer: its business profile already exists → 409); publishing the registry "
    "and activating the policy a second time for the other customer's campaign are accepted; a NEW request from the same visit is a duplicate lead (409; the lead id comes from `[landing-form, pid, visit_id]`); `handles` now also hands over "
    "`visit`, `campaign`, `measurement_plan_id`, `other_world`. In-memory mutation (drop `visit[\"visitor\"] != visitor` in `intake`): red `[409, 200, 409]` in one probe run (`$W/tmp/r56_probe_mutation.py` swaps the module attribute "
    f"`production_studios.intake`). Row 3: {tested_routes} of {all_routes} tested, {reason_routes} by reason, 1 not applicable. Default suite 691 / 397 / 43 on `{test}` ({collected} collected). "
    "The ledger was read in full (448 wrapped lines) by a read-only subagent in run 56 — its digest found no contradiction with the plan, but it mistyped one hash, so never copy hashes from a digest; I verified by delta and read the rows I edited. "
    "Run 55 (`338f7d8` tests, `58ef23b` records): the three `distribution.*` fields of the storyboard-edition route have a test (`test_storyboard_edition_names_only_its_own_distribution`: another customer's storyboard naming this landing and "
    "distribution → 404, etc.); METHOD FACTS: identifiers in a body must have the real shape to reach the lookup (36-character dashed UUID; 32 hex chars → 422); a FILE mutation under `app/` cannot test a `pool` journey (the fingerprint changes: "
    "\"Storyboard release differs from the installed capability\") — mutate IN MEMORY (exec the handler's source minus the check; a route is found through `fastapi.routing._iter_routes_with_context` because included routers are groups; or swap "
    "the module attribute the route calls). "
)
state = state[:a] + SEGMENT + state[b:]
START, END = "NEXT: run 56 (lock item `AD-05`) starts directly with AD-05, no review at its head", "no model calls unless a budget is written first"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END) + len(END)
assert a < b
state = state[:a] + (
    "NEXT: run 57 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58; check the counter row before writing any countdown). Row 3 is complete. "
    "(a) The four approval paths of row 2 that need a run or a commissioned fixture — quote clarification `clarifications/approve`, Studio group approvals `studio/approvals`, production studio approve, storyboard distribution approve — with a "
    "client reviewer who has decide rights: read each handler first; the Studio routes require the tenant admin role (`require_tenant` in `current` of `app/storyboard_distribution.py`), so the cheapest meaningful test is a client reviewer with "
    "decide rights posting to objects of customer 1 and of customer 2 → 404, with a staff positive control; worlds in hand: `run_connected_distribution(lab, 2, handles=world)` (`dist`, `qa`, `other_world`), "
    "`tests/test_production_studios.py::test_scoped_production` (Studio groups and production approve; SQLite arm), `commission_lab` of `tests/strategy_runtime_fixtures.py` for a run without a commission. "
    "(b) The workforce paths of rows 4 and 7 (try `pool` first). (c) Close M3: read ledger section 9 and section 7 and the «Khi đóng một milestone» paragraph in full, check the five criteria, write the eight-question report in archive part A, "
    "add items to section 7 if the charter re-check finds gaps. Mutations of pool journeys: in memory. A model budget goes into sheet field 9 before any model call. "
    "One narrow mutation per test, green = «another layer holds» and stop; short records (field 14 = log prefix + non-log evidence names, field 11 = one sentence); the counters of run 57 are the ledger rows plus one (expected «since review 8» = "
    f"{values[4] + 1}, «since review 32» = {values[5] + 1}); this note is heavy (state bullet about 40k chars, per-run bullets since run 34): compact it when a run has spare minutes, never during a closing; the ledger must be read in full every run: "
    "in a fresh context read it directly (wrap with `$W/tmp/r42_wrap.py`, 448 lines), otherwise let a read-only subagent read all of it and verify by delta, and say so in the report; apply an edit, read its result, THEN run; "
    "no model calls unless a budget is written first") + state[b:]
assert all(ord(ch) >= 32 for ch in state) and state.count("\n") == 0
lines[state_at[0]] = "- Current state after run 56 (consolidated line:" + state[len("- Current state after run 55 (consolidated line:"):]
state = lines[state_at[0]]

ANCHOR = "- Next run order written in the ledger after run 55: run 56 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, l in enumerate(lines) if l.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- DONE in run 56 (the first item of the order written after run 55): the last row-3 operation has a test with a real visit of another customer's landing; row 3 is complete "
    f"({tested_routes} of {all_routes} tested, {reason_routes} by reason, 1 not applicable). What is left of that order: four approval paths and the workforce paths of rows 4 and 7, then the M3 closing report.",
    f"- Fifty-sixth scheduled run (lock item `AD-05`, token log `AD-05ak-run-begin.out`, 22:00:16 to {release} on 2026-12-12, ledger written {close}; commit `{test}` (tests), `{head}` (records); no file under `app/` changed; no model call; "
    f"default suite {suite['passed']} passed / {suite['skipped']} skipped / 43 subtests on `{test}`, {collected} collected). RESULTS: the test file on lab {lab['passed']} passed (132.89 s), on SQLite {sqlite['skipped']} skipped; "
    "the in-memory mutation is red at the refusal assertion in its first run (the owner could submit on another user's visit). SLIPS caught before the records: two lab runs red (a second `start` for one customer; a positive control that sent "
    f"a new request from the same visit). CLOSING: {DRY[0]} dry runs of `r56.py` ({DRY[1]} not clean); one dry run of the matrix script (an anchor typed from memory). The ledger was read in full by a read-only subagent (about 5 minutes, in parallel with the read-only checks).",
    "- Next run order written in the ledger after run 56: run 57 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58): the four approval paths of row 2 that need a run (client reviewer "
    "with decide rights), the workforce paths of rows 4 and 7 (try `pool` first), then close M3 (five criteria, the «Khi đóng một milestone» paragraph, the eight-question report). "
    "Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for text in bullets:
    assert "\r" not in text and all(ord(ch) >= 32 for ch in text), "control character in a bullet"
START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 56 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — rows 1, 2, 8 and 9 have tests for everything that needs no real run, and row 3 is complete "
    f"({tested_routes} of {all_routes} operations tested, {reason_routes} closed by reason, 1 not applicable, {unchecked} fields uncompared); also left: four approval paths (quote clarification, Studio group approvals, production studio "
    "approve, storyboard distribution approve) and the workforce paths of rows 4 and 7; the `pool` fixture needs no model (fake `call_model`), so these are written on the lab without a budget; next run 57 = the four approval paths, then "
    f"the M3 closing report; the seventh review opens at run 58; counters {values[0]} productive, {values[3]} without lock, {values[4]} since review 8, {values[5]} since review 32"
)
assert index.count(START) == 1 and index.count(END) == 1
pointer_at, pointer_end = index.index(START), index.index(END)
assert "state after run 55 (2026-12-12 21:54, HEAD `58ef23b`)" in index[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[found[0] + 1:found[0] + 1] = bullets
    note_path.write_text("\n".join(lines), encoding="utf-8", newline="")
    index_path.write_text(index[:pointer_at] + NEW_STATE + index[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | counters", values, "| dry runs", DRY, "| nothing written")
