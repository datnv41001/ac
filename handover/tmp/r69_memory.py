"""Run 69, the memory note. (1) One new compact state bullet replaces the bullet of run 68. (2) Lines that record finished
work are removed: the state bullets labelled superseded, the order lines of runs that are over, the «DONE in run» notes, and
the history line of the run before (each run's script adds one; run 68 had to remove three older ones by hand); their content
lives in the archive of the repo. The per-run notes and lessons of runs 3 to 59 stay. (3) One order bullet. (4) The index
pointer moves to run 69. (5) The feedback memory on browser journeys gets the two catches of this run (the clock of a module
set by a journey; `get_by_label` with `exact=True`). Numbers come from the closing facts, the ledger rows, the lessons file,
the labels file and Git.
Usage: r69_memory.py <memory dir> <W> <evidence json> <ledger> <labels file> <records commit> <docs commit> <module commit> <sheet commit> <previous records commit> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, DOCS, MODULE, SHEET, PREV = sys.argv[6], sys.argv[7], sys.argv[8], sys.argv[9], sys.argv[10]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
FEEDBACK = MEM / "feedback" / "amc-browser-journey-import-file-client-fixture.md"
note, index, feedback = NOTE.read_bytes(), INDEX.read_bytes(), FEEDBACK.read_bytes()
assert b"\r" not in note and b"\r" not in index and b"\r" not in feedback, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 68 ("), current


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-6", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
# The six newest commits: the records, the documents and the code of run 69, then the records, the code and the sheet of run 68.
assert last[:4] == [HEAD, DOCS, MODULE, PREV] and last[5] == SHEET and HEAD == backup and len({HEAD, DOCS, MODULE, PREV, SHEET}) == 5, (last, HEAD, backup)
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (69, 12, 3, 4) == tuple(FACTS["counters"][i] for i in (0, 3, 4, 5)), COUNTS
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục .*DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
ITEMS = tuple(int(value) for value in items.groups())
assert ITEMS == (58, 18, 37, 0, 3) and ITEMS[:2] == tuple(FACTS["items"].values()), (ITEMS, FACTS["items"])
assert re.search(r"^\| AD-08 \|.*\| DONE \|$", LEDGER, re.M) and not re.search(r"^\| (?:AD|XD)-\d+ \|.*\| IN_PROGRESS \|$", LEDGER, re.M)
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở lượt (\d+); lần rà 32", schedule).groups())
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (review_no, review_run, next_r32) == (9, 74, 97) and review_run > COUNTS[0] and next_r32 > COUNTS[0], (review_no, review_run, next_r32)
D, B, V, J, C = FACTS["default"], FACTS["journey"], FACTS["ui"], FACTS["attempts"], FACTS["module"]
FP, FPCOUNT, COLLECTED = FACTS["fingerprint"], FACTS["fingerprints"], FACTS["collected"]
assert (D["passed"], D["skipped"], D["failed"], COLLECTED, D["subtests"], B["passed"], V["readings"], V["shots"]) == (707, 416, 0, 1123, 43, 3, 36, 36), (D, B, V)
assert (C["tests"], C["events"], C["operations"], C["tables"], C["policies"], C["journey_stages"], J["attempts"], FPCOUNT) == (5, 4, 6, 4, 9, 6, 4, 191), (C, J, FPCOUNT)
assert f"`{FP}`" in LEDGER and f"`{MODULE}`" in LEDGER and SHEET == FACTS["sheet_commit"] and MODULE == FACTS["code"] and PREV == FACTS["prev_code"]
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and HEAD not in (DOCS, MODULE, SHEET) and FACTS["run"] == 69
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-08b-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"] and LABELS["AT"] == FACTS["at"] and f"{FACTS['day'][6:]}-{FACTS['day'][3:5]}-{FACTS['day'][:2]}" == LABELS["DAY"], (STARTED_FULL, LABELS, FACTS["day"])
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
numbered = [line for line in lesson_rows if re.match(r"^\d+\. ", line)]
L1, L2 = int(numbered[-2].split(".")[0]), int(numbered[-1].split(".")[0])
assert (L2 - L1, L1) == (1, 110) and "biến toàn cục" in numbered[-2] and "exact=True" in numbered[-1], (L1, L2)

STATE = (
    f"- Current state after run 69 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"lock of run 69 (`AD-08b`, item `AD-08`) taken {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}; commits `{MODULE}` (subscription page of SAA-05 for staff in the workspace with its Chromium journey "
    f"`tests/browser_billing.py` and the module doc lines), `{DOCS}` (the two module docs at the closing level) and `{HEAD}` (records); local `main` only, nothing pushed ({AHEAD} ahead of origin/main). "
    f"AD-08 (SAA-05 Subscription & Billing in the sandbox, no payment provider) is CLOSED at L3 in the lab in its second run (the page run, as AD-07): items {ITEMS[0]}, DONE {ITEMS[1]}, IN_PROGRESS {ITEMS[2]}; the sheet is in archive part E with «Kết quả» and «Thách thức dành cho người phản biện». "
    "The page (`app/static/billing-desk.js` + `.css`, nav «Thuê bao và mức dùng», screen `billing`, staff only: `screens.js` untouched because a staff member may open any route that has a nav link, and the client list did not get this one): plan catalogue, subscription card, subscribe / change plan / cancel for owner and admin, grant work from editor, no grant form once the subscription ended; "
    "409 and 403 make the page reload before anything else is offered; a draft keeps its request key until it is granted. "
    f"Default suite on `{MODULE}`: {D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests (collected {COLLECTED}, floor unchanged: journeys are not collected by default); three Chromium journeys pass; runtime fingerprint `{FP}` unchanged ({FPCOUNT} fingerprints; static files and docs do not move it). "
    f"NEXT: run {COUNTS[0] + 1} (lock item `AD-09`, no review at its head) opens AD-09 (MKT-14 PR & Influence in the sandbox: approve image rights, claims and KOL statements before handover) with its 15-field sheet in ledger section 8 committed before any code, then data, API and tests green on SQLite and on the PG lab, then the page with its journey at three widths light and dark by keyboard, the two module docs and the six-criteria check; "
    "then AD-56; the full PostgreSQL suite runs again only at the end of the stage (then AD-19). "
    "Templates for AD-09: the feedback memory on new tables (OPEN BEFORE WRITING CODE), the MKT-14 row of `docs/AMC-WORK-BREAKDOWN.md`, `$W/tmp/r68_brief.py` + `$W/tmp/r68.py` (opening a module), `$W/tmp/r69_patch.py` + `$W/tmp/r69_docs.py` + `$W/tmp/r69.py` (page, journey, docs, closing). "
    f"LESSONS OF RUN 69 (`docs/AMC-AUTO-DEV-LESSONS.md` {L1} to {L2}): in a page script a handler must not assign to a name it does not declare (sloppy mode creates a global and the caller's variable stays empty: the journey saw an empty notice; let the handler return the text); "
    "Playwright `get_by_label(..., exact=True)` misses a select wrapped in its label (look it up inside its form). "
    "Page-run gotchas met in run 69: a dry-run preview caught a missing space after a bold head (read every new line, not only the lint); a doc line written by run 67 had one sentence twice (fixed in the same file this run edited). "
    f"The next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}. "
    "Owner decisions still open: for AGY-03 who may sign on the agency side, the fields of a legally valid statement of work, tax and currency; for SAA-09 the committed SLA level and who confirms recovery in a one-staff tenant; "
    "for SAA-05 when a plan change takes effect and how proration works with a PSP, which dispatch paths must pass the work gate and what a tenant without a subscription means, the limits and prices of real plans. "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red. "
    "Housekeeping owed: the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/`; the fingerprint table of archive part D stopped at its seventh row (later fingerprints are in the measure rows); parts of AGY-03 and of SAA-05 outside their acceptance "
    "signals need their own items when that work starts. "
    "Known ledger inconsistencies (reported, not fixed): «Blocker | Không» against open rows in the section-11 table; AD-51 and AD-52 OPEN though they wait for the owner; AD-36 close time 00:11 against 00:10; archive part B mixes dd/mm/yyyy and ISO dates; the «Chờ chủ dự án» row of section 0 names XD-01 and XD-02 while the other lists name XD-02 only. "
    "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3`, derive counters by script, no model calls unless a budget is written first"
)
HISTORY = ("- History kept below: the per-run notes and lessons of runs 3 to 59 (read only when a task needs them). Orders of past runs, «DONE in run» notes, the state bullets labelled superseded and the history lines of earlier runs were "
           f"removed after run 69 (they are in the archive of the repo; the copy before the removal is `$W/logs/memory-before-r69/`). Remaining compaction: drop the lines of a run "
           "once its lessons are confirmed in `docs/AMC-AUTO-DEV-LESSONS.md` or in a feedback memory.")
ORDER = (f"- Next run order written in the ledger after run 69: run {COUNTS[0] + 1} (lock item `AD-09`, no review at its head) opens AD-09 (MKT-14 PR & Influence in the sandbox) with its 15-field sheet in ledger section 8 committed before any code, "
         "then data, API and tests green on SQLite and on the PG lab, then the page with its Chromium journey at three widths, light and dark, by keyboard, the two module documents and the six-criteria check (a module may open, get its page and close in fewer runs: AD-07 and AD-08 closed in the page run); "
         f"then AD-56; the full PostgreSQL suite runs again only at the end of the stage; the next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
assert sum(line.startswith("- History kept below: ") for line in removed) == 1 and "removed after run 68 (" in next(line for line in removed if line.startswith("- History kept below: ")), [line[:60] for line in removed if line.startswith("- History")]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 68 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger ") == 1 and text.count("\n- History kept below: ") == 1
assert f"taken {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1, amc
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert re.search(r"state after run 68 \(2026-12-13 \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\)", line[start:end]), line[start:end][:140]
POINTER = (
    f" state after run 69 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): AD-08 (SAA-05 Subscription & Billing in the sandbox, no payment provider) CLOSED at L3 in the lab in its page run (subscription page for staff with its Chromium journey; sheet in archive part E); no item is IN_PROGRESS; "
    f"run {COUNTS[0] + 1} (lock item `AD-09`) opens AD-09 (MKT-14 PR & Influence) with its sheet committed before code, then data, API, tests, page, docs and closing; then AD-56; the full PostgreSQL suite runs again only at the end of the stage; the next eight-run review opens at run {review_run}, the next 32-run review at run {next_r32}; "
    f"counters {COUNTS[0]} productive, {COUNTS[1]} without lock, {COUNTS[2]} since review 8, {COUNTS[3]} since review 32; "
    "before the first lab run of a new module: record the runtime fingerprint BEFORE `auto_lab.py migrate`, run the identifier inventory test alone, no parent-row lock on a client write path, a row policy cannot name OLD or NEW (use a trigger), a proof of identity lasts one transaction; "
    f"items {ITEMS[0]}, DONE {ITEMS[1]} "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
ftext = feedback.decode("utf-8")
rows = itext.split("\n")
fb = [n for n, row in enumerate(rows) if row.startswith("- [AMC browser journeys: import the file client fixture](")]
FB_HOOK = "the local server returns random 500s (run 64)"
FB_ADD = "; run 69: a journey can set the clock a module reads (the local API is a thread of the test process), and `get_by_label(..., exact=True)` misses a select wrapped in its label (look it up inside its form)"
assert len(fb) == 1 and rows[fb[0]].count(FB_HOOK) == 1 and FB_ADD not in rows[fb[0]], fb
feedback_line = rows[fb[0]].replace(FB_HOOK, FB_HOOK + FB_ADD)
itext = itext.replace(rows[fb[0]], feedback_line, 1)
OLD_DESCRIPTION = ("description: AMC browser journeys must import the file-based `client` fixture\n  from tests/browser_c3_content_gate.py, or the local server shares one SQLite\n  connection and fails at random\n")
NEW_DESCRIPTION = ("description: AMC browser journeys — import the file-based `client` fixture from tests/browser_c3_content_gate.py (else the local server fails at random); "
                   "a journey can set the clock a module reads; get_by_label with exact=True misses a select wrapped in its label\n")
assert ftext.count(OLD_DESCRIPTION) == 1 and ftext.count("**Why:**") == 1 and ftext.count("Related: [[amc-project-location-and-env-caveats]], [[amc-browser-journey-reduced-motion-measurement]].") == 1
RULES = ("A journey may set the clock a module reads: `monkeypatch.setattr(app.<module>, \"clock\", fake)` holds for the pages too, because the local uvicorn server of `local_api()` runs in a thread of the test process "
         "(run 69, 2026-12-13: the billing journey moves a thirty-day period with a fake `now`). Login tokens and sessions keep the real clock.\n\n"
         "`page.get_by_label(\"…\", exact=True)` does not find a `<select>` wrapped in its `<label>`: the label's text includes the option texts (run 69: one journey attempt). Look the control up inside its form "
         "(`form.get_by_label(\"Gói\")`), or set the value with `select_option`.\n\n")
ftext = ftext.replace(OLD_DESCRIPTION, NEW_DESCRIPTION, 1).replace("**Why:**", RULES + "**Why:**", 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 69 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext
assert itext.count("\n") == index.decode("utf-8").count("\n") and ftext.count("\n") == feedback.decode("utf-8").count("\n") + RULES.count("\n") - 2
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
    FEEDBACK.write_bytes(ftext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | feedback {len(feedback)} -> {len(ftext.encode('utf-8'))} bytes")
