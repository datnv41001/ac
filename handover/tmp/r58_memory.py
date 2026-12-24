"""Memory after run 58 (the seventh eight-run review at the head of the run; no new test). Numbers come from the ledger and archive rows.
Usage: r58_memory.py <memory dir> <ledger> <archive> <W> <write HH:MM> <HEAD> <release HH:MM:SS> [--write]
Without --write only the anchors are checked."""
import re
import sys
from pathlib import Path

write = "--write" in sys.argv
M, ledger, archive, W = Path(sys.argv[1]), Path(sys.argv[2]).read_text(encoding="utf-8"), Path(sys.argv[3]).read_text(encoding="utf-8"), Path(sys.argv[4])
close, head, release = sys.argv[5:8]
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
assert values[:3] == [58, 58, 0] and values[4] == 0 and values[5] == 25, values
assert row("| Lượt trước |").startswith(f"| Lượt trước | Lượt định kỳ 2026-12-12, 22:58 đến {close}:"), close
assert "`AD-05`, từ lượt 59:" in row("| Việc kế |") and "lần thứ 8 mở ở lượt 66" in row("| Kế tiếp |") and "lần thứ 8 mở ở lượt 66" in row("| Lịch |")
assert archive.replace("\r\n", "\n").split("\n")[18].startswith(f"**Review quản trị sau tám lượt có tiến triển (lần thứ 7) · viết lúc {close} ngày 12/12/2026"), close
facts = __import__("json").loads((W / "evidence" / "AD-05" / "review8-7-facts.json").read_text(encoding="utf-8"))
assert (facts["checks"], facts["ad05_streak"], facts["test_total"]) == (10, 37, 10), (facts["checks"], facts["ad05_streak"], facts["test_total"])

state_at = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 57 (consolidated line:")]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]


def dry(prefix):
    logs = list((W / "logs").glob(f"{prefix}-close-dry*.log"))
    return len(logs), sum(1 for path in logs if "Traceback" in path.read_text(encoding="utf-8", errors="replace") or "problems 0" not in path.read_text(encoding="utf-8", errors="replace"))


DRY = dry("AD-05am")
assert DRY[0] >= 1, DRY  # the first dry run stopped at a KeyError of the script itself
MODELS = re.compile(r"\(latest models: `\$W/tmp/r57\.py` for a run with tests \((\d+) dry runs, (\d+) not clean\), `\$W/tmp/r54\.py`")
COUNTER = re.compile(r"counters «since review 8» is (\d+) \(the sixth eight-run review was written in run 50; the seventh opens at run 58\) and «since review 32» is (\d+) ")
assert len(MODELS.findall(state)) == 1 and len(COUNTER.findall(state)) == 1, (len(MODELS.findall(state)), len(COUNTER.findall(state)))
old_models, old_counter = MODELS.search(state), COUNTER.search(state)
assert (int(old_counter.group(1)), int(old_counter.group(2))) == (values[4] + 7, values[5] - 1), old_counter.groups()
EDITS = [
    ("state after run 57 (2026-12-12 22:53, HEAD `afd362d`;", f"state after run 58 (2026-12-12 {close}, HEAD `{head}`;"),
    (old_models.group(0), f"(latest models: `$W/tmp/r57.py` for a run with tests ({old_models.group(1)} dry runs, {old_models.group(2)} not clean), `$W/tmp/r58.py` for a review run ({DRY[0]} dry runs, {DRY[1]} not clean), `$W/tmp/r54.py`"),
    (old_counter.group(0), f"counters «since review 8» is {values[4]} (the seventh eight-run review was written in run 58; the eighth opens at run 66) and «since review 32» is {values[5]} "),
]
for old, new in EDITS:
    assert state.count(old) == 1, (state.count(old), old[:70])
    state = state.replace(old, new)
# The run-57 segment keeps only its durable facts; the run-58 review comes in front of it.
START, END = "run 57 (`749295a` tests, `afd362d` records):", "Run 56 (`b41a1d6` tests, `f7b1b6e` records):"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END)
assert a < b, (a, b)
SEGMENT = (
    f"run 58 (`{head}` records only): the SEVENTH eight-run review (runs 50 to 57) written at the head of the run — archive part A above the sixth review, one decision row in part B, lesson 93; "
    "facts `$W/evidence/AD-05/review8-7-facts.json` built by `$W/tmp/r58_facts.py`; model for a review run `$W/tmp/r58.py` (`c.review`, `c.decision`, since-8 counter set to 0), preview `$W/tmp/r58_spots.py`. "
    "Facts: 183.5 min of lock time in eight runs; 10 new negative tests in 6 files; 14 commits, none under `app/`, `migrations/` or `catalog/`; no product defect found; default suite 1070 → 1091 collected; "
    "ledger +32 660 chars (18%), the five brief fields +20 987 (36%) because since run 55 the same sentence was copied into five places; 49 closing dry runs (23 not clean); 24 try/probe rerun logs; 7 of 24 mutation logs were not evidence. "
    "DECISIONS: AD-05 ends within at most THREE more runs including the M3 closing report (rows 4 and 7 with `pool`; the reverse direction of the quote-clarification approval if it fits; the rest gets a stated reason in the report); "
    "record each run ONCE (description in the archive journal row; the section-0 rows, the section-7 row and brief fields 6, 10, 15 get one short sentence; fields 6, 10, 11, 14, 15 may grow by at most 1 500 chars per run, re-read at the eighth review); "
    "one shared in-memory probe tool taking a spec (write it the next time a mutation is needed) instead of a new probe script per run; no new sweep groups. The eighth review opens at run 66. AD-05 has been the item of 37 consecutive journal rows. "
    "A read-only subagent read the whole ledger (454 wrapped lines) in run 58 and found no contradiction. "
    "Run 57 (`749295a` tests, `afd362d` records): the four approval paths of row 2 have tests with a client reviewer (`test_client_reviewer_cannot_approve_the_unit_correction` in `tests/test_c3_clarification.py`, SQLite + lab, ONE direction only; "
    "`test_client_reviewer_cannot_approve_studio_work` in `tests/test_storyboard_distribution.py`, lab only, both customers); `approved_destination` takes the hooks `before_group_approvals(studio, saved, groups)` and `before_package_approve(url, landing)`; "
    "a client reviewer = `account` + `invite_member(role=\"client_viewer\", client_id=…)` + PUT `members/<id>/review-rights`. Both mutations stayed green = another layer holds (the explicit staff-role tuple in `business_workspace.Workspace.__init__`; "
    "the `staff_read` row policy on `deliverables` via `working_copy`). METHOD FACTS: a route inside a router group has TWO dependants — swap both and assert (`not <generator>` is always False); when a mutation stays green, trace by frames "
    "(wrap `HTTPException.__init__`) before naming the layer — code reading named the wrong one in run 57; a probe outside the repo loads `tests/conftest.py` fixtures via `pytest_plugins = [\"agency_fixtures\", \"conftest\"]`; a method's `inspect.getsource` is indented "
    "(`textwrap.dedent`); the lab driver is psycopg 3; count line endings with `read_bytes` (text mode hides CRLF). "
)
state = state[:a] + SEGMENT + state[b:]
START, END = "NEXT: run 58 (lock item `AD-05`) OPENS WITH THE SEVENTH EIGHT-RUN REVIEW", "no model calls unless a budget is written first"
assert state.count(START) == 1 and state.count(END) == 1, (state.count(START), state.count(END))
a, b = state.index(START), state.index(END) + len(END)
assert a < b
state = state[:a] + (
    "NEXT: run 59 (lock item `AD-05`) starts directly with AD-05, no review at its head (the eighth eight-run review opens at run 66; the counter «since review 8» is 0 after run 58, so run 59 writes 1). AD-05 ends within at most three runs including the M3 closing report: "
    "(a) run 59: the workforce paths of rows 4 and 7 with `pool` (it needs no model; if a path needs the model, write the budget in sheet field 9 first or state the reason); (b) the reverse direction of the quote-clarification approval (the other client's reviewer on this "
    "client's proposal; needs a second client of the same tenant in the fixture of `tests/test_c3_clarification.py`) if it fits the same run, otherwise a stated reason; (c) close M3: read ledger section 9 and section 7 and the «Khi đóng một milestone» paragraph in full, check the "
    "five criteria, write the eight-question report in archive part A (say which rows are still missing and why), add items to section 7 if the charter re-check finds gaps, move the sheet to archive part E. RECORD ONCE PER RUN: the description of the work goes in the archive journal row; "
    "«Hạng mục đang làm», «Lượt trước», the section-7 row and brief fields 6, 10, 15 get one short sentence pointing to it; fields 6, 10, 11, 14, 15 may grow by at most 1 500 chars per run; the checkpoint changes only where it changed. Mutations of pool journeys: in memory; the next time "
    "one is needed, write ONE shared probe tool that takes a spec (function or method, old text, new text, arm) with the frame trace built in, instead of a new probe script. The counters of run 59 come from the ledger rows (productive + 1, «since review 8» 1, «since rà 32» + 1); read them, never type them. "
    "This note is heavy (state bullet about 41k chars): compact it when a run has spare minutes, never during a closing; the ledger must be read in full every run: in a fresh context read it directly (wrap with `$W/tmp/r42_wrap.py`), otherwise let a read-only subagent read all of it and "
    "verify by delta, and say so in the report; apply an edit, read its result, THEN run; write the model-before file right after taking the lock (forgotten in run 58); no model calls unless a budget is written first") + state[b:]
assert all(ord(ch) >= 32 for ch in state) and state.count("\n") == 0
lines[state_at[0]] = "- Current state after run 58 (consolidated line:" + state[len("- Current state after run 57 (consolidated line:"):]
state = lines[state_at[0]]

ANCHOR = "- Next run order written in the ledger after run 57: run 58 (lock item `AD-05`) opens with the seventh eight-run review"
found = [i for i, l in enumerate(lines) if l.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- DONE in run 58: the seventh eight-run review (runs 50 to 57) in archive part A with a decision row in part B — AD-05 ends within at most three more runs including the M3 closing report; record once per run; one shared probe tool. "
    "No new test and no default suite (nothing under `tests/` or `app/` changed).",
    f"- Fifty-eighth scheduled run (lock item `AD-05`, token log `AD-05am-run-begin.out`, 22:58:03 to {release} on 2026-12-12, ledger written {close}; commit `{head}` (records only); no model call). "
    f"CLOSING: {DRY[0]} dry runs of `r58.py` ({DRY[1]} not clean); the facts script needed one more pass to classify the 24 mutation and probe logs (a pytest summary cannot tell a probe's own failure from the test's refusal). "
    "SLIPS: the model-before file was not written (only the after file); a one-decimal floor time and a stray space before a semicolon were caught in the preview. The ledger was read in full by a read-only subagent.",
    "- Next run order written in the ledger after run 58: run 59 (lock item `AD-05`) starts directly with AD-05, no review at its head (the eighth opens at run 66): the workforce paths of rows 4 and 7 with `pool`, the reverse direction of the quote-clarification approval if it fits, "
    "then close M3 (five criteria, the «Khi đóng một milestone» paragraph, the eight-question report). "
    "Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for text in bullets:
    assert "\r" not in text and all(ord(ch) >= 32 for ch in text), "control character in a bullet"
START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 58 (2026-12-12 {close}, HEAD `{head}`): the seventh eight-run review is written (runs 50 to 57: 10 negative tests, no product defect found, recording too heavy); AD-05 in progress and ends within at most three more runs including "
    "the M3 closing report — left: the workforce paths of rows 4 and 7 (`pool`, no model) and the reverse direction of the quote-clarification approval; rows 1, 2, 3, 8 and 9 have tests for everything that needs no real run; "
    f"record each run once (brief fields 6, 10, 11, 14, 15 grow by at most 1 500 chars per run); next run 59 starts directly with AD-05; the eighth review opens at run 66; counters {values[0]} productive, {values[3]} without lock, {values[4]} since review 8, {values[5]} since review 32"
)
assert index.count(START) == 1 and index.count(END) == 1
pointer_at, pointer_end = index.index(START), index.index(END)
assert "state after run 57 (2026-12-12 22:53, HEAD `afd362d`)" in index[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[found[0] + 1:found[0] + 1] = bullets
    note_path.write_text("\n".join(lines), encoding="utf-8", newline="")
    index_path.write_text(index[:pointer_at] + NEW_STATE + index[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | counters", values, "| dry runs", DRY, "| nothing written")
