"""Memory after run 50 (the sixth eight-run review). Every number comes from review8-6-facts.json or from the ledger rows at the records commit.
Usage: r50_memory.py <memory dir> <ledger> <facts json> <write HH:MM> <HEAD> <records> <release HH:MM:SS> [--write]
Without --write only the anchors are checked."""
import json
import re
import sys
from pathlib import Path

write = "--write" in sys.argv
M, ledger, facts = Path(sys.argv[1]), Path(sys.argv[2]).read_text(encoding="utf-8"), json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
close, head, records, release = sys.argv[4:8]
assert len(head) == len(records) == 7, (head, records)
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
assert values[:3] == [50, 50, 0] and values[4] == 0, values
m = re.search(r"dòng 3 có phép thử cho (\d+) trên (\d+) thao tác nhận mã từ thân, (\d+) thao tác đóng bằng lý do", row("| Chín dòng thiếu của ma trận"))
tested_routes, all_routes, reason_routes = map(int, m.groups())
unswept = all_routes - tested_routes - reason_routes - 1
unchecked = int(re.search(r"và (\d+) trường chưa từng đối chiếu với phép thử", row("| Chín dòng thiếu của ma trận")).group(1))
assert (tested_routes, all_routes, unswept, unchecked) == (30, 39, 6, 3), (tested_routes, all_routes, unswept, unchecked)
S = facts["status_effective"]
assert (S["tested"], S["reason"], S["open"]) == (38, 13, 3) and facts["mutation_outcomes"] == {"red": 29, "green": 14, "no summary line": 2, "trace": 3, "error": 1}, facts["mutation_outcomes"]
ran = facts["mutation_outcomes"]["red"] + facts["mutation_outcomes"]["green"] + facts["mutation_outcomes"]["error"]
assert ran == 44 and facts["commits"] == 18 and facts["test_total"] == 15 and facts["test_files"] == 7, (ran, facts["commits"], facts["test_total"])
minutes = f"{facts['real_total']:.1f}".replace(".", ",")

state_at = [i for i, l in enumerate(lines) if l.startswith("- Current state after run 49 (consolidated line:")]
assert len(state_at) == 1, len(state_at)
state = lines[state_at[0]]
assert state.count("\n") == 0
EDITS = [
    ("state after run 49 (2026-12-12 19:02, HEAD `56bc3e8`;", f"state after run 50 (2026-12-12 {close}, HEAD `{head}`;"),
    ("run 49 (`c6b89d3` tests, `56bc3e8` records):",
     f"run 50 (`{records}` records only, no new test, no default-suite run): the SIXTH eight-run review is written to archive part A with a decision in part B "
     f"(runs 42 to 49: {minutes} minutes by the real lock clock, {facts['test_total']} negative tests in {facts['test_files']} files, {facts['commits']} commits none touching `app/`, "
     f"{S['tested']} fields of row 3 compared / {S['reason']} reasoned / {S['open']} open, {ran} mutation runs with a pytest result = 29 red / 14 green / 1 error and 249 seconds in all, "
     f"0 defects found); counter «since review 8» reset to 0, the seventh review opens at run 58; THE ORDER CHANGED from run 51 — the light gaps of the matrix first: "
     f"(1) the rest of row 8 (422 of unauthenticated routes: `test_invalid_authentication_input_is_not_echoed` covers only `register` and `login`; the `RequestValidationError` handler at the end of "
     f"`app/main.py` sanitizes six endpoints `register, login, preview_link, accept_link, verify_email, reauthenticate`; first step = enumerate by script every body route without authentication "
     f"(`app.routes` holds `_IncludedRouter` objects for the business routers — walk them as `$W/tmp/r41_inventory.py` does) and what sits outside `app/main.py` (`c3_strategy_handoff.router` via "
     f"`c3_studio_routes.py`, the `/static` mount); (2) the «correct block accepted» branch of `review_plan_context` at SQL level; (3) other approval paths of row 2 and knowledge writes between tenants; "
     f"(4) ONE real-run pipeline for the rest of row 3 and the workforce paths of rows 4 and 7 — fixture `pool` of `tests/test_registry.py` builds `Lab` of `tests/pool_lab.py` whose `Worker.complete` "
     f"calls the model (`call_model`), so this group may need a model budget in sheet field 9 (NOT checked whether the five Studio production routes can be reached with seeded data); then the M3 closing report; "
     f"METHOD from run 51: one narrow file mutation per test on the arm where it bites, green = record «another layer holds» and stop (no peeling, no in-memory probes), field 14 = log prefix + non-log "
     f"evidence names only, field 11 = one sentence per run, time labels = real write time; evidence corrected: `kind` of four entries of `row3-unchecked-fields-classification.json` set from the handler "
     f"(`$W/tmp/r50_fix_kinds.py`, before-copy `row3-unchecked-fields-classification.before-r50.json`); run 49 (`c6b89d3` tests, `56bc3e8` records):"),
    ("review runs close with `$W/tmp/run_close.py` + a per-run script (model `$W/tmp/r42.py`, facts `$W/tmp/r42_facts.py`)",
     "review runs close with `$W/tmp/run_close.py` + a per-run script (latest model `$W/tmp/r50.py`, facts `$W/tmp/r50_facts.py`, copies in `$W/evidence/AD-05/`; `Closing.automation()` returns a dict with the key `app` "
     "and every `c.fact(...)` result must be stored in a name — six dry runs of run 50 failed on hand-typed keys; a review-only run leaves the floor row and section 11 untouched; the cell checker's «CHANGED 3 -> 7» "
     "on a new decision row is a false alarm)"),
    ("counters «since review 8» is 7 (the fifth eight-run review was written in run 42; the sixth opens at run 50) and «since review 32» is 16 (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)",
     f"counters «since review 8» is {values[4]} (the sixth eight-run review was written in run 50; the seventh opens at run 58) and «since review 32» is {values[5]} (the next 32-run review opens at run 65; derived by script from the previous records commit since run 44)"),
    ("fires without a lock so far: 10 by the counter table of ledger section 0", f"fires without a lock so far: {values[3]} by the counter table of ledger section 0"),
]
for old, new in EDITS:
    assert state.count(old) == 1, (state.count(old), old[:70])
    state = state.replace(old, new)
START, END = "NEXT: run 50 (lock item `AD-05`) OPENS WITH THE SIXTH EIGHT-RUN REVIEW", "check the counter row before writing any countdown)"
assert state.count(START) == 1 and state.count(END) == 1
a, b = state.index(START), state.index(END) + len(END)
assert a < b
state = state[:a] + (
    f"NEXT: run 51 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58; check the counter row before writing any countdown): "
    f"(1) the rest of row 8 exactly as the ledger row «Việc kế» says — enumerate body routes without authentication and routers outside `app/main.py` by script, test each or record the reason in the matrix; "
    f"(2) the «correct block accepted» branch of `review_plan_context` at SQL level (PostgreSQL only); (3) other approval paths of row 2 and knowledge writes between tenants; (4) one real-run pipeline for the rest of row 3 "
    f"({unswept - 1} Studio production routes and the {unchecked} `distribution.*` fields of `workforce/runs/<rid>/storyboard-edition`) and the workforce paths of rows 4 and 7 — read the existing tests of these routes first "
    f"and write a model budget in sheet field 9 before any model call if the pipeline needs the model; then the M3 closing report against the five criteria; one narrow mutation per test, green = stop; short records; "
    f"the spec generator of run 51 must show «since review 8» = 1 and «since review 32» = {values[5] + 1}; templates `tests/test_sandbox_command_scope.py` (SQLite-capable), `tests/test_handoff_recipient_scope.py` (PostgreSQL-only); "
    f"a new route with body identifiers turns `tests/test_body_identifier_inventory.py` red — sweep it or record why, then update `PINNED`; no model calls unless a budget is written first)") + state[b:]
assert all(ord(ch) >= 32 for ch in state) and state.count("\n") == 0

ANCHOR = "- Next run order written in the ledger after run 49: run 50 (lock item `AD-05`) opens with the sixth eight-run review"
found = [i for i, l in enumerate(lines) if l.startswith(ANCHOR)]
assert len(found) == 1, ("note anchor", len(found))
bullets = [
    "- SUPERSEDED after run 50 (the sixth eight-run review changed the order of what is left of AD-05): the order written after run 49 had run 50 build the worker-pool pipeline after the review. "
    "What happened: the review only, no new test; the pipeline was not attempted because the fixture calls the model and it was not checked whether seeded data suffices.",
    f"- Fiftieth scheduled run (lock item `AD-05`, token log `AD-05ae-run-begin.out`, 19:20:03 to {release} on 2026-12-12, ledger written {close}; one commit `{records}` (records: ledger, archive, lesson 86); no file under `app/` or `tests/` "
    f"changed; no model call; default suite not re-run, floor 1070 / 683 / 387 / 43 on `c6b89d3`). The ledger was read in full after the context compaction (437 wrapped lines). SIXTH REVIEW (runs 42 to 49, by script "
    f"`$W/tmp/r50_facts.py` → `$W/evidence/AD-05/review8-6-facts.json`): {minutes} minutes by the real lock clock (mean {facts['real_mean']}, longest {facts['real_longest']}); default suite 7 runs, 3251 seconds = 27%; "
    f"{facts['test_total']} negative tests in {facts['test_files']} files; {S['tested']} fields compared, {S['reason']} reasoned, {S['open']} open; {facts['commits']} commits, none touching `app/`; {facts['mutation_logs']} files named "
    f"like mutations: {ran} pytest results = 29 red / 14 green / 1 error, 3 trace files, one generator listing, one run broken at import; the ledger and the five brief fields grew by 29188 and 22125 characters; lessons 74 → 85. "
    f"Conclusions: records still heavy, mutation runs cheap in time, AD-05 is the item of 29 consecutive runs, no defect found in the cycle. SLIPS caught before writing, none reached the ledger: six failed dry runs of `r50.py`, all "
    f"hand-typed references (a fact registered but not stored under a name, `Closing.automation()` returning `{{'app': …}}`, a constant used before its definition, floats and four-digit numbers printed through `num()` as "
    f"«1 070» and «474,3» where the ledger writes «1070» and «474,26»); one sentence corrected in the preview (one of the five files without a pytest result is the generator's listing `AD-05y-mutations.log`, not a broken run); "
    f"my own time sense was off by about 40 minutes — read `date`, never estimate. LESSON for review runs: write the facts script first, read every value from the stored dict, dry-run until «problems 0», read the whole preview.",
    f"- Next run order written in the ledger after run 50: run 51 (lock item `AD-05`) starts directly with AD-05, no review at its head (the seventh eight-run review opens at run 58): the rest of row 8 first (422 of unauthenticated "
    f"routes, then routers outside `app/main.py`), then the «correct block accepted» branch of `review_plan_context`, then other approval paths of row 2 and knowledge writes between tenants, then one real-run pipeline for the rest of "
    f"row 3 and the workforce paths of rows 4 and 7 (maybe a model budget first), then the M3 closing report. One narrow mutation per test, green = stop; field 14 = log prefix only, field 11 = one sentence; real write time as label. "
    f"Owner decisions open: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8 and G-9; AD-53 needs a Linux environment to measure.",
]
for text in bullets:
    assert "\r" not in text and all(ord(ch) >= 32 for ch in text), "control character in a bullet"
    assert "{{" not in text and "}}" not in text

START, END = "«state» ", " «/state»"
NEW_STATE = (
    f"«state» state after run 50 (2026-12-12 {close}, HEAD `{head}`): AD-05 in progress — matrix row 3 has {tested_routes} operations with tests, {unswept} without, {unchecked} identifier fields never compared with a test "
    f"(the rest of row 3 needs a real-run pipeline that may need the model); the sixth eight-run review is written and the order changed: next run 51 = the rest of row 8 (422 of unauthenticated routes), then the plan-policy branch, "
    f"row 2 approvals and cross-tenant knowledge writes, then one pipeline for row 3 and the workforce paths of rows 4 and 7; the seventh review opens at run 58; counters {values[0]} productive, {values[3]} without lock, "
    f"{values[4]} since review 8, {values[5]} since review 32"
)
assert index.count(START) == 1 and index.count(END) == 1
pointer_at, pointer_end = index.index(START), index.index(END)
assert "state after run 49 (2026-12-12 19:02, HEAD `56bc3e8`)" in index[pointer_at:pointer_end], "the pointer still names another state"

if write:
    lines[state_at[0]] = state
    found = [i for i, l in enumerate(lines) if l.startswith(ANCHOR)]
    lines[found[0] + 1:found[0] + 1] = bullets
    note_path.write_text("\n".join(lines), encoding="utf-8", newline="")
    index_path.write_text(index[:pointer_at] + NEW_STATE + index[pointer_end:], encoding="utf-8", newline="")
    print("written: state bullet at line", state_at[0] + 1, "| 3 bullets after line", found[0] + 1, "| index pointer state", len(NEW_STATE), "chars")
else:
    print("anchors ok | state bullet", len(state), "chars | pointer state", len(NEW_STATE), "chars | counters", values, "| row 3", tested_routes, unswept, unchecked, "| nothing written")
