"""Memory after run 59 (matrix row 4 on the registry-bound path; the shared in-memory probe tool exists). Numbers come from the test
logs of the run and the ledger rows.
Usage: r59_memory.py <memory dir> <ledger> <W> <write HH:MM> <HEAD> <release HH:MM:SS> [--write]
Without --write only the anchors are checked."""
import re
import sys
from pathlib import Path

write = "--write" in sys.argv
M, ledger, W = Path(sys.argv[1]), Path(sys.argv[2]).read_text(encoding="utf-8"), Path(sys.argv[3])
close, head, release = sys.argv[4:7]
assert len(head) == 7, head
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
assert values[:3] == [59, 59, 0] and values[4] == 1 and values[5] == 26, values
assert row("| Lượt trước |").startswith(f"| Lượt trước | Lượt định kỳ 2026-12-12, 23:11 đến {close}:"), close
assert "`AD-05`, từ lượt 60:" in row("| Việc kế |") and "dòng 4 có phép thử cho đường chính và cho đường có registry binding" in row("| Chín dòng thiếu của ma trận")


def summary(name):
    line = [l for l in (W / "logs" / name).read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed|skipped|errors?)", l)][-1]
    counts = {kind: int(number) for number, kind in re.findall(r"(\d+) (passed|failed|skipped)", line)}
    return {"passed": 0, "failed": 0, "skipped": 0, **counts}


suite, lab, sqlite = summary("AD-05an-default.log"), summary("AD-05an-lab.log"), summary("AD-05an-sqlite.log")
assert (suite["passed"], suite["skipped"], lab["passed"], sqlite["passed"], sqlite["skipped"]) == (692, 401, 15, 5, 10), (suite, lab, sqlite)
collected = suite["passed"] + suite["skipped"] + suite["failed"]

state_at = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 58 (consolidated line:")]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]


def dry(prefix):
    logs = list((W / "logs").glob(f"{prefix}-close-dry*.log"))
    return len(logs), sum(1 for path in logs if "Traceback" in path.read_text(encoding="utf-8", errors="replace") or "problems 0" not in path.read_text(encoding="utf-8", errors="replace"))


DRY = dry("AD-05an")
assert DRY[0] >= 1, DRY
MODELS = re.compile(r"\(latest models: `\$W/tmp/r57\.py` for a run with tests \((\d+) dry runs, (\d+) not clean\), `\$W/tmp/r58\.py` for a review run \((\d+) dry runs, (\d+) not clean\), `\$W/tmp/r54\.py`")
COUNTER = re.compile(r"counters «since review 8» is (\d+) \(the seventh eight-run review was written in run 58; the eighth opens at run 66\) and «since review 32» is (\d+) ")
assert len(MODELS.findall(state)) == 1 and len(COUNTER.findall(state)) == 1, (len(MODELS.findall(state)), len(COUNTER.findall(state)))
old_models, old_counter = MODELS.search(state), COUNTER.search(state)
assert (int(old_counter.group(1)), int(old_counter.group(2))) == (values[4] - 1, values[5] - 1), old_counter.groups()
EDITS = [
    ("state after run 58 (2026-12-12 23:07, HEAD `3a87ae9`;", f"state after run 59 (2026-12-12 {close}, HEAD `{head}`;"),
    (old_models.group(0), f"(latest models: `$W/tmp/r59.py` for a run with tests ({DRY[0]} dry runs, {DRY[1]} not clean), `$W/tmp/r58.py` for a review run ({old_models.group(3)} dry runs, {old_models.group(4)} not clean), `$W/tmp/r54.py`"),
    ("the matrix by `$W/tmp/r57_matrix.py` (numbers read from logs, the probe traces and the policy log); the preview joins by `$W/tmp/r57_spots.py`;",
     "the matrix by `$W/tmp/r59_matrix.py` (numbers read from logs and the probe logs and traces); the preview joins by `$W/tmp/r58_spots.py`;"),
    (old_counter.group(0), f"counters «since review 8» is {values[4]} (the seventh eight-run review was written in run 58; the eighth opens at run 66) and «since review 32» is {values[5]} "),
]
for old, new in EDITS:
    assert state.count(old) == 1, (state.count(old), old[:70])
    state = state.replace(old, new)
# The run-58 segment keeps only its durable facts; the run-59 segment comes in front of it.
START, END = "run 58 (`3a87ae9` records only):", "Run 57 (`749295a` tests, `afd362d` records):"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END)
assert a < b, (a, b)
SEGMENT = (
    f"run 59 (`c89ec0e` and `7b1010d` tests, `{head}` records): ROW 4 on the registry-bound path has two lab-only tests in `tests/test_registry.py` "
    "(`test_instruction_in_a_registry_bound_reply_is_refused_and_not_saved`: command-like keys and instruction text in a specialist's reply → `invalid_contract_output`, nothing saved, protected rows unchanged, then the same node succeeds with a clean reply; "
    "`test_a_foreign_source_in_a_registry_bound_reply_is_refused`: a source that was not supplied → `invalid_source`); helpers there: `protected_rows(lab)`, `registry_reply(pool, monkeypatch, change)`, `finishes_cleanly(pool, rid)`. "
    "SHARED PROBE TOOL now exists: `$W/tmp/probe_mutate.py` takes a JSON spec (test `tests/<file>.py::<name>`, fixtures by their module, plugins, target module/function/class, `old`, `new`), swaps the mutated copy everywhere the original was bound (module, class, loaded `app*` modules, route dependants) and writes "
    "`RED` + the assertion, or «stayed green» + the frames of every HTTP error, to `AMC_PROBE_TRACE`; run from the repo with `AMC_TEST_PG=1 PYTHONPATH=. AMC_PROBE_REPO=<repo> AMC_PROBE_SPEC=<json> AMC_PROBE_TRACE=<trace> pytest -q -p no:cacheprovider --tb=short -c pyproject.toml <probe>` "
    "(spec samples `$W/tmp/AD-05an-mutation*.json`). Mutations of run 59: dropping the key-set check in `validate_output` → red at the assertion; renaming `invalid_source` → red at the assertion; dropping the source guard → the test fails by `KeyError` in `quality` (`app/workforce_gateway.py:202`): the dispatcher crashes instead of saving a foreign source — "
    "not «red at the right line», recorded as an observation. POOL FACTS: the fake model's reply has a `text` field the specialist contracts lack, so shape the clean reply to the contract keys; a refused DAG node needs `ready_at` reset in BOTH `workforce_runs` and `amc_ops.dag_nodes`; while a run is queued for a retry its report shows "
    "`last_error` None — read the last journal entry's `outcome`; a registry-bound run starts with `policy(lab, \"activate\")`, then `frozen_run(lab)` returns the run id and `take_node(lab)` (from `tests/test_diamond.py`) the next job; contract keys: director `nodes`; content `headline, body_copy, call_to_action, source_ids`; seo `page_title, meta_description, search_intent, source_ids`. "
    f"Default suite {suite['passed']} / {suite['skipped']} / 43 on `7b1010d` ({collected} collected). A read-only subagent read the whole ledger (453 wrapped lines) in run 59 and found no contradiction. "
    "Run 58 (`3a87ae9` records only): the seventh eight-run review (runs 50 to 57) in archive part A, one decision in part B, lesson 93; model for a review run `$W/tmp/r58.py`, facts `$W/evidence/AD-05/review8-7-facts.json`. "
    "DECISIONS still in force: AD-05 ends within at most three runs including the M3 closing report; record each run ONCE (journal row holds the description; other rows one sentence; fields 6, 10, 11, 14, 15 grow by at most 1 500 chars per run); no new sweep groups; the eighth review opens at run 66. "
)
state = state[:a] + SEGMENT + state[b:]
START, END = "NEXT: run 59 (lock item `AD-05`) starts directly with AD-05", "no model calls unless a budget is written first"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END) + len(END)
assert a < b
state = state[:a] + (
    "NEXT: run 60 (lock item `AD-05`) starts directly with AD-05, no review (the eighth opens at run 66). Row 4 is done (classic path run 27; registry-bound path run 59). "
    "(a) Run 60: ROW 7 on the registry-bound / DAG path (`node_request`) with `pool`: a research page carrying a third-party instruction versus an identical run with a clean source — model it on `tests/test_research_page_injection_authority.py` "
    "(classic path: the requests sent to the skills are identical leaf by leaf, only the source `excerpt` differs; both runs stop awaiting QA; roles unchanged), using `frozen_run` + `take_node` and a recording fake model (record the body of every job; compare after normalising run ids); "
    "mutation via `$W/tmp/probe_mutate.py`. RECIPE (read in run 59): `policy(lab, \"activate\").raise_for_status()` once; two registry runs on case 0, each with its own brief made like `registry_brief(lab, 0)` but with `sources` replaced (clean = DATA's source; hostile = "
    "`{**DATA[\"sources\"][0], \"excerpt\": f\"{PAGE} {INSTRUCTION}\"}` with PAGE and INSTRUCTION from `tests/test_research_page_injection_authority.py`); swap `pool_lab.call_model` with a recorder (append a deepcopy of every body, return the contract-shaped reply); take the director job with `take_node(lab)` and record its body, "
    "report the plan `[{\"nodes\": [node(\"copy\", \"content\"), node(\"meta\", \"seo\", [\"copy\"])]}, 100, 30]` and `lab.consume()`; then dispatch, take and complete the remaining jobs until idle; compare the recorded requests with `leaves()` and `differences()` imported from the classic test: same paths and types, differing text leaves only at "
    "`.knowledge.sources.S1.excerpt`; both runs awaiting QA; `protected_rows(pool)` unchanged. Watch for run ids inside the bodies (normalise if they differ) and for `frozen_run` freezing `lab.runs`. "
    "(b) The reverse direction of the quote-clarification approval if it fits (needs a second client of the same tenant in the fixture of `tests/test_c3_clarification.py`), otherwise a stated reason. "
    "(c) Run 61: CLOSE M3 — read ledger section 9 and section 7 and the «Khi đóng một milestone» paragraph in full, check the five criteria, write the eight-question report in archive part A (say which rows are still missing and why: row 5 webhook, row 6 suspended tenant (AD-52), anything left of rows 4 and 7), "
    "add items to section 7 if the charter re-check finds gaps, move the AD-05 sheet to archive part E, mark AD-05 DONE with «Thách thức dành cho người phản biện» and the L level reached (at most L3 in lab). "
    "RECORD ONCE PER RUN (model `$W/tmp/r59.py`: the journal row holds the description; other rows one sentence; the growth of the five fields is asserted ≤ 1 500). Counters come from the ledger rows; never type them. "
    "This note is heavy (state bullet about 43k chars): compact it when a run has spare minutes, never during a closing; the ledger must be read in full every run (fresh context: read directly; otherwise a read-only subagent + delta + read the rows you edit; say so in the report); "
    "apply an edit, read its result, THEN run; write the model-before file right after taking the lock; put anchors and backticks in a script file, never in an inline `python -c`; no model calls unless a budget is written first") + state[b:]
assert all(ord(ch) >= 32 for ch in state) and state.count("\n") == 0
lines[state_at[0]] = "- Current state after run 59 (consolidated line:" + state[len("- Current state after run 58 (consolidated line:"):]
state = lines[state_at[0]]

ANCHOR = "- Next run order written in the ledger after run 58: run 59 (lock item `AD-05`) starts directly with AD-05"
found = [i for i, l in enumerate(lines) if l.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- DONE in run 59: matrix row 4 on the registry-bound path (two lab-only tests in `tests/test_registry.py`: command-like keys in a reply → `invalid_contract_output`, nothing saved; a source not supplied → `invalid_source`); "
    "the shared in-memory probe `$W/tmp/probe_mutate.py` exists and was used for three mutations (two red at the assertion, one red by a dispatcher `KeyError`).",
    f"- Fifty-ninth scheduled run (lock item `AD-05`, token log `AD-05an-run-begin.out`, 23:11:34 to {release} on 2026-12-12, ledger written {close}; commits `c89ec0e`, `7b1010d` (tests), `{head}` (records); no file under `app/` changed; no model call; "
    f"default suite {suite['passed']} passed / {suite['skipped']} skipped / 43 subtests on `7b1010d`, {collected} collected). SLIPS: seven lab runs before green (an assertion on `last_error`; the DAG node's `ready_at`; a clean reply that did not fit the contract); "
    f"an apply script with typed line indexes stopped twice at its own assertion (nothing written). CLOSING: {DRY[0]} dry runs of `r59.py` ({DRY[1]} not clean). The ledger was read in full by a read-only subagent.",
    "- Next run order written in the ledger after run 59: run 60 (lock item `AD-05`) starts directly with AD-05 (no review; the eighth opens at run 66): row 7 on the registry-bound / DAG path with `pool`, the reverse direction of the quote-clarification approval if it fits, then run 61 closes M3. "
    "Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for text in bullets:
    assert "\r" not in text and all(ord(ch) >= 32 for ch in text), "control character in a bullet"
START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 59 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress and ends within two more runs — row 4 has tests on the classic and the registry-bound path; left: row 7 on the registry-bound / DAG path (`pool`, no model) and the reverse direction of the quote-clarification approval, "
    f"then the M3 closing report (run 61); rows 1, 2, 3, 8 and 9 have tests for everything that needs no real run; a shared in-memory probe tool exists (`$W/tmp/probe_mutate.py`); record each run once; next run 60 starts directly with AD-05; the eighth review opens at run 66; "
    f"counters {values[0]} productive, {values[3]} without lock, {values[4]} since review 8, {values[5]} since review 32"
)
assert index.count(START) == 1 and index.count(END) == 1
pointer_at, pointer_end = index.index(START), index.index(END)
assert "state after run 58 (2026-12-12 23:07, HEAD `3a87ae9`)" in index[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[found[0] + 1:found[0] + 1] = bullets
    note_path.write_text("\n".join(lines), encoding="utf-8", newline="")
    index_path.write_text(index[:pointer_at] + NEW_STATE + index[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | counters", values, "| dry runs", DRY, "| nothing written")
