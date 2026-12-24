"""Run 71, the memory note. (1) One new compact state bullet replaces the bullet of run 70. (2) The order line and the history
line of the run before are removed and written again. (3) The index pointer moves to run 71. (4) A new feedback memory records
what the schedule can do to a running turn. Numbers come from the closing facts, the ledger rows, the lessons file, the labels
file and Git.
Usage: r71_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <previous records commit> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, PREV = sys.argv[6], sys.argv[7]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
STALL = MEM / "feedback" / "amc-schedule-arrivals-stall-a-running-turn.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
assert not STALL.exists(), "the feedback memory of the stall exists already; update it instead"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 70 ("), current


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-3", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
# The three newest commits: the records of run 71, then the records and the module of run 70.
assert last == [HEAD, PREV, "73eebe9"] and HEAD == backup and len({HEAD, PREV}) == 2, (last, HEAD, backup)
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (71, 12, 4, 5) == tuple(FACTS["counters"][i] for i in (0, 3, 4, 5)), COUNTS
FAILED = counter("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng")
assert FAILED == 1 == FACTS["counters"][2], FAILED
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục .*DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
ITEMS = tuple(int(value) for value in items.groups())
assert ITEMS == (58, 18, 36, 1, 3), ITEMS
assert len(re.findall(r"^\| (?:AD|XD)-\d+ \|.*\| IN_PROGRESS \|$", LEDGER, re.M)) == 1 and re.search(r"^\| AD-09 \|.*\| IN_PROGRESS \|$", LEDGER, re.M)
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở lượt (\d+); lần rà 32", schedule).groups())
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (review_no, review_run, next_r32) == (9, 74, 97), (review_no, review_run, next_r32)
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and FACTS["run"] == 71 and FACTS["held"] == 62, (LABELS, FACTS["held"])
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-09b-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"] and LABELS["AT"] == FACTS["at"] and f"{FACTS['day'][6:]}-{FACTS['day'][3:5]}-{FACTS['day'][:2]}" == LABELS["DAY"]
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
numbered = [line for line in lesson_rows if re.match(r"^\d+\. ", line)]
L1 = int(numbered[-1].split(".")[0])
assert L1 == 117 and "Đọc `date` ngay sau khi lấy khóa" in numbered[-1], (L1, numbered[-1][:60])

STATE = (
    f"- Current state after run 71 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 71 (`AD-09b`, item `AD-09`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} WITH NO VERIFIED RESULT and no code change: after the lock and the ledger read the turn stood still from about 12:14 to 13:10 while the next scheduled activations arrived in the same conversation (62 minutes from the lock to the resume marker, `$W/logs/AD-09b-resume.log`), so it stopped by the two-hour rule before the page work; records `{HEAD}`; local `main` only, nothing pushed ({AHEAD} ahead of origin/main). "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} with the lock and no verified result (the first), {COUNTS[1]} without the lock, {COUNTS[2]} since review 8, {COUNTS[3]} since review 32. "
    f"AD-09 (MKT-14 PR & Influence in the sandbox) is still IN_PROGRESS at the data-and-API step (data, API and tests landed in run 70: `73eebe9`): items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}. "
    f"Default floor (run 70, tree `73eebe9`): 710 passed, 420 skipped, 43 subtests, 1130 collected; runtime fingerprint `17de091a4f70` (193). "
    f"NEXT: run {COUNTS[0] + 1} (lock item `AD-09`, no review at its head) builds the page of the influence module for staff (create brief, add items of three kinds, revise, hand over) and for the client contact who approves (read each revision, approve the current one by its digest) with its Chromium journey at 1440/820/390 px light and dark by keyboard, then the two module docs, the six-criteria check and closing AD-09 at L3 in the lab; then AD-56; the full PostgreSQL suite runs again only at the end of the stage. "
    "Templates: `app/static/commercial-desk.js` and `tests/browser_commercial.py` (a page both staff and a client contact use), `$W/tmp/r69_patch.py` + `$W/tmp/r69_docs.py` + `$W/tmp/r69.py` (page, journey, docs, closing), `app/influence.py` (7 routes under `/api/tenants/{tenant_id}/influence/briefs`). Wiring points of a page: `app.js` (factory + `scope(...)` in the render), `design-system.css` lines 81–83 (nav classes per access), `index.html` (two link/script lines, one nav link, one section), `interface-icons.svg` (one symbol), and for a page a client contact may open: the route list of `client_viewer` in `screens.js` line 26. "
    f"LESSON OF RUN 71 (`docs/AMC-AUTO-DEV-LESSONS.md` {L1}): read `date` right after taking the lock, before each write and before a multi-file change; when the clock has jumped far, close early and release rather than start work that cannot be finished — see [[amc-schedule-arrivals-stall-a-running-turn]]. "
    f"The next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}. "
    "Owner decisions still open: for MKT-14 who approves in a tenant without client contacts (in-house), whether an internal agency approval step is needed, who approves statement templates and «giữ đúng phạm vi»; for AGY-03 who may sign on the agency side, the fields of a legally valid statement of work, tax and currency; for SAA-09 the committed SLA level and who confirms recovery in a one-staff tenant; for SAA-05 when a plan change takes effect and how proration works with a PSP, which dispatch paths must pass the work gate and what a tenant without a subscription means, the limits and prices of real plans; whether the schedule may skip an activation while the conversation already runs a turn (section 11). "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red. "
    "Housekeeping owed: the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/`; the fingerprint table of archive part D stopped at its seventh row; parts of AGY-03 and SAA-05 outside their acceptance signals need their own items; two ledger rows still say the full PostgreSQL suite takes «khoảng 43 phút» while the latest run measured 2830 s; `run_guard.py` accepts only runs with progress (a run without a verified result uses `$W/tmp/r71_guard_failed.py`, the same checks with the failed count as an argument). "
    "Known ledger inconsistencies (reported, not fixed): «Blocker | Không» against open rows in the section-11 table; AD-51 and AD-52 OPEN though they wait for the owner; AD-36 close time 00:11 against 00:10; archive part B mixes dd/mm/yyyy and ISO dates; the «Chờ chủ dự án» row of section 0 names XD-01 and XD-02 while the other lists name XD-02 only. "
    "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3`, derive counters by script, no model calls unless a budget is written first"
)
HISTORY = ("- History kept below: the per-run notes and lessons of runs 3 to 59 (read only when a task needs them). Orders of past runs, «DONE in run» notes, the state bullets labelled superseded and the history lines of earlier runs were "
           f"removed after run 71 (they are in the archive of the repo; the copy before the removal is `$W/logs/memory-before-r71/`). Remaining compaction: drop the lines of a run "
           "once its lessons are confirmed in `docs/AMC-AUTO-DEV-LESSONS.md` or in a feedback memory.")
ORDER = (f"- Next run order written in the ledger after run 71: run {COUNTS[0] + 1} (lock item `AD-09`, no review at its head) builds the page of the influence module (staff and the approving client contact) with its Chromium journey at three widths, light and dark, by keyboard, "
         "then the two module documents, the six-criteria check and closing AD-09 at L3 in the lab (a module may open, get its page and close in fewer runs: AD-07 and AD-08 closed in the page run); "
         f"then AD-56; the full PostgreSQL suite runs again only at the end of the stage; the next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
assert sum(line.startswith("- History kept below: ") for line in removed) == 1 and "removed after run 70 (" in next(line for line in removed if line.startswith("- History kept below: ")), [line[:60] for line in removed if line.startswith("- History")]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 70 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger ") == 1 and text.count("\n- History kept below: ") == 1
assert f"took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1, amc
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert re.search(r"state after run 70 \(2026-12-13 \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\)", line[start:end]), line[start:end][:140]
POINTER = (
    f" state after run 71 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): run 71 had the lock and no verified result (the turn stood still about an hour while scheduled activations arrived; no code change; first failed counter = 1); AD-09 (MKT-14 PR & Influence in the sandbox) IN_PROGRESS at the data-and-API step (data, API and tests green on SQLite and on the PG lab; sheet in ledger section 8); "
    f"run {COUNTS[0] + 1} (lock item `AD-09`) builds its page for staff and for the approving client contact with its Chromium journey, then the two module docs, the six-criteria check and closing at L3; then AD-56; the full PostgreSQL suite runs again only at the end of the stage; the next eight-run review opens at run {review_run}, the next 32-run review at run {next_r32}; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 8, {COUNTS[3]} since review 32; "
    "READ `date` RIGHT AFTER TAKING THE LOCK and before each write: scheduled activations can stall a running turn while the lock ages; before the first lab run of a new module: OPEN the feedback memory on new tables, record the runtime fingerprint BEFORE `auto_lab.py migrate`, run the identifier inventory test alone, no parent-row lock on a client write path, a row policy cannot name OLD or NEW (use a trigger), a proof of identity lasts one transaction, size varchar columns by the longest value; "
    f"items {ITEMS[0]}, DONE {ITEMS[1]} "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 71 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext
STALL_TEXT = (
    "---\n"
    "name: amc-schedule-arrivals-stall-a-running-turn\n"
    "description: AMC — a scheduled activation arriving while a run's turn is still working can stall that turn for most of an hour while the run lock keeps aging; read `date` after taking the lock and before each write, and close early when the clock has jumped\n"
    "metadata:\n"
    "  type: feedback\n"
    "---\n\n"
    "In the AMC automation loop (one conversation, a prompt every 15 minutes, a run lock with a two-hour limit) the work of a run can stand still without any error: in run 71 (2026-12-13) the lock was taken at 12:09, the ledger was read, and the next tool call of the same turn only ran at 13:09:58, after three scheduled prompts had been appended to the conversation. "
    "The lock had aged 62 minutes with no work done. A lock older than two hours makes the next activation report «BLOCKED — khóa cũ cần xác nhận thu hồi» and the loop waits for the owner, so the run was closed as «had the lock, no verified result» instead of starting the page work. "
    "This is my own reading of one event; the cause inside the scheduler is not known to me.\n\n"
    "Rules that follow:\n"
    "- Run `date` right after `run-begin` returns 0, before each write to the repo or the ledger, and before starting a change that touches several files. Keep the last reading in mind.\n"
    "- If the clock has jumped by more than about thirty minutes since the previous reading, do not start a multi-file change: write the records (counters: lock +1, failed +1 when nothing verifiable was produced), commit, release the lock with the run's own token.\n"
    "- `run_guard.py` accepts only runs with progress; a run without a verified result is checked by `$W/tmp/r71_guard_failed.py` (same checks, the failed count as an argument). Do not edit `run_guard.py` in the run it would judge.\n"
    "- Reading the ledger in full with a read-only subagent costs about three minutes; do it right after the lock, and take the template files in the same step.\n\n"
    "**Why:** a stale lock stops the whole loop until a person confirms it, which costs more than one run without progress.\n\n"
    "**How to apply:** at the head of every run, after the lock: `date`; before the first edit: `date`; if the item needs more than one file and less than about forty minutes remain before the two-hour mark, close the run instead. Related: [[amc-project-location-and-env-caveats]], [[amc-closing-library-gotchas]].\n"
)
INDEX_LINE = ("- [AMC schedule arrivals stall a running turn](feedback/amc-schedule-arrivals-stall-a-running-turn.md) — a scheduled prompt arriving mid-turn can stall the run for most of an hour while the lock ages; "
              "read `date` after taking the lock and before each write; clock jumped > 30 min → close the run, count it failed, release; a lock over two hours blocks the loop until the owner confirms; `run_guard.py` accepts only runs with progress")
itext = itext.rstrip("\n") + "\n" + INDEX_LINE + "\n"
assert itext.count("\n- [AMC schedule arrivals stall a running turn](") == 1
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
    STALL.write_bytes(STALL_TEXT.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | new feedback {len(STALL_TEXT)} chars")
