"""Run 70, the memory note. (1) One new compact state bullet replaces the bullet of run 69. (2) Lines that record finished
work are removed: the state bullets labelled superseded, the order lines of runs that are over, the «DONE in run» notes, and
the history line of the run before. (3) One order bullet. (4) The index pointer moves to run 70. (5) The feedback memory on new
tables gets the catches of this run (the varchar width repeated, the raw-SQL negative test, the parameter merge, the same-second
timestamp, the lab mutation flag). Numbers come from the closing facts, the ledger rows, the lessons file, the labels file and Git.
Usage: r70_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <module commit> <sheet commit> <previous records commit> [--write]"""
import json
import re
import subprocess
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, MODULE, SHEET, PREV = sys.argv[6], sys.argv[7], sys.argv[8], sys.argv[9]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
FEEDBACK = MEM / "feedback" / "amc-new-table-sqlite-vs-postgres.md"
note, index, feedback = NOTE.read_bytes(), INDEX.read_bytes(), FEEDBACK.read_bytes()
assert b"\r" not in note and b"\r" not in index and b"\r" not in feedback, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 69 ("), current


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-5", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
# The five newest commits: the records, the module and the sheet of run 70, then the records and the documents of run 69.
assert last[:4] == [HEAD, MODULE, SHEET, PREV] and HEAD == backup and len({HEAD, MODULE, SHEET, PREV}) == 4, (last, HEAD, backup)
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (70, 12, 4, 5) == tuple(FACTS["counters"][i] for i in (0, 3, 4, 5)), COUNTS
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục .*DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
ITEMS = tuple(int(value) for value in items.groups())
assert ITEMS == (58, 18, 36, 1, 3) and ITEMS == tuple(FACTS["items"]), (ITEMS, FACTS["items"])
assert re.search(r"^\| AD-09 \|.*\| IN_PROGRESS \|$", LEDGER, re.M) and len(re.findall(r"^\| (?:AD|XD)-\d+ \|.*\| IN_PROGRESS \|$", LEDGER, re.M)) == 1
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở lượt (\d+); lần rà 32", schedule).groups())
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (review_no, review_run, next_r32) == (9, 74, 97) and review_run > COUNTS[0] and next_r32 > COUNTS[0], (review_no, review_run, next_r32)
D, LAB, BROWSER, C, FP = FACTS["default"], FACTS["lab"], FACTS["browser"], FACTS["code"], FACTS["fingerprint"]
COLLECTED = D["collected"]
assert (D["passed"], D["skipped"], D["failed"], COLLECTED, D["subtests"], LAB["passed"], BROWSER["passed"]) == (710, 420, 0, 1130, 43, 33, 3), (D, LAB, BROWSER)
assert (C["tests"], C["events"], C["operations"], C["tables"], C["policies"], C["triggers"], C["guards"], FP["count"], C["kind_width"], C["kind_width_before"]) == (4, 4, 7, 4, 10, 4, 14, 193, 16, 8), (C, FP)
assert f"`{FP['short']}`" in LEDGER and f"`{MODULE}`" in LEDGER and SHEET == FACTS["commits"]["sheet"] and MODULE == FACTS["commits"]["module"] and PREV == FACTS["commits"]["prev"]
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and HEAD not in (MODULE, SHEET) and FACTS["run"] == 70
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-09a-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"] and LABELS["AT"] == FACTS["at"] and f"{FACTS['day'][6:]}-{FACTS['day'][3:5]}-{FACTS['day'][:2]}" == LABELS["DAY"], (STARTED_FULL, LABELS, FACTS["day"])
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
numbered = [line for line in lesson_rows if re.match(r"^\d+\. ", line)]
L1, L5 = int(numbered[-5].split(".")[0]), int(numbered[-1].split(".")[0])
assert (L5 - L1, L1) == (4, 112) and "soát độ rộng" in numbered[-5] and "AMC_TEST_PG" in numbered[-1], (L1, L5, [line[:60] for line in numbered[-5:]])

STATE = (
    f"- Current state after run 70 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"lock of run 70 (`AD-09a`, item `AD-09`) taken {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}; commits `{SHEET}` (the 15-field sheet of AD-09 before any code), `{MODULE}` (data, API and tests of the influence module: `app/influence.py`, `app/influence_models.py`, `migrations/influence/001_briefs.sql`, `tests/test_influence.py`, wiring, the pinned route, two runtime fingerprints) and `{HEAD}` (records); local `main` only, nothing pushed ({AHEAD} ahead of origin/main). "
    f"AD-09 (MKT-14 PR & Influence in the sandbox) is IN_PROGRESS at the data-and-API step: items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}; its sheet is in ledger section 8 with progress in fields 6, 10, 11, 14 and 15. "
    "The module: a communication brief of one client (`influence_briefs`), items of three kinds image / claim / statement (`influence_items`, pointer `current_revision`), numbered revisions and client approvals as insert-only tables; the client contact approves by revision number and digest, only for the current revision; staff (editor and up) write and never approve (403); handover once every item is approved at its current revision, kept by a trigger on both branches; 10 row policies and 4 triggers on PostgreSQL, 14 SQLite guards; 7 routes under `/api/tenants/{tenant_id}/influence/briefs`; 4 audit events for staff writes only. "
    f"Default suite on `{MODULE}`: {D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests (collected {COLLECTED}; +{D['passed'] - FACTS['floor_before']['passed']} passed, +{D['skipped'] - FACTS['floor_before']['skipped']} skipped); four module files on the PG lab {LAB['passed']} passed; three Chromium journeys pass; runtime fingerprint `{FP['short']}` ({FP['count']} fingerprints). "
    f"NEXT: run {COUNTS[0] + 1} (lock item `AD-09`, no review at its head) builds the page of the influence module for staff (create brief, add items, revise, hand over) and for the client contact who approves (read each revision, approve the current one by its digest) with its Chromium journey at 1440/820/390 px light and dark by keyboard, then the two module docs (`docs/IMPLEMENTATION_STATUS.md`, `docs/PR9-TRACEABILITY.md` row MKT-14), the six-criteria check and closing AD-09 at L3 in the lab; "
    f"then AD-56; the full PostgreSQL suite runs again only at the end of the stage (then AD-19). Templates: `$W/tmp/r69_patch.py` + `$W/tmp/r69_docs.py` + `$W/tmp/r69.py` (page, journey, docs, closing), `$W/tmp/r70.py` + `$W/tmp/r70_brief.py` (opening a module), `app/influence.py` (the view an item and a brief read). "
    f"LESSONS OF RUN 70 (`docs/AMC-AUTO-DEV-LESSONS.md` {L1} to {L5}): the lab caught `kind varchar(8)` against `statement` (500) that SQLite let through — the feedback memory already said it and was not opened before the code; in a raw-SQL negative test never count a person of the scope itself among the other scopes (their valid approval is the control); do not merge parameter dicts that repeat keys (`raw | values` sent the control to the wrong record); SQLite `CURRENT_TIMESTAMP` has second resolution (a same-second rewrite does not trigger); a lab mutation needs `AMC_TEST_PG=1`; a mutation that stays green on PostgreSQL means another layer holds (the scope mutation: red on SQLite; on the lab 48 HTTP errors — eleven places answered 404, among them `fetch` that no longer filtered, one place the application's role gate answered 403). "
    f"The next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}. "
    "Owner decisions still open: for MKT-14 who approves in a tenant without client contacts (in-house), whether an internal agency approval step is needed, who approves statement templates and «giữ đúng phạm vi»; for AGY-03 who may sign on the agency side, the fields of a legally valid statement of work, tax and currency; for SAA-09 the committed SLA level and who confirms recovery in a one-staff tenant; "
    "for SAA-05 when a plan change takes effect and how proration works with a PSP, which dispatch paths must pass the work gate and what a tenant without a subscription means, the limits and prices of real plans. "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red. "
    "Housekeeping owed: the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/`; the fingerprint table of archive part D stopped at its seventh row; parts of AGY-03 and SAA-05 outside their acceptance signals need their own items; two ledger rows still say the full PostgreSQL suite takes «khoảng 43 phút» while the latest run measured 2830 s. "
    "Known ledger inconsistencies (reported, not fixed): «Blocker | Không» against open rows in the section-11 table; AD-51 and AD-52 OPEN though they wait for the owner; AD-36 close time 00:11 against 00:10; archive part B mixes dd/mm/yyyy and ISO dates; the «Chờ chủ dự án» row of section 0 names XD-01 and XD-02 while the other lists name XD-02 only. "
    "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3`, derive counters by script, no model calls unless a budget is written first"
)
HISTORY = ("- History kept below: the per-run notes and lessons of runs 3 to 59 (read only when a task needs them). Orders of past runs, «DONE in run» notes, the state bullets labelled superseded and the history lines of earlier runs were "
           f"removed after run 70 (they are in the archive of the repo; the copy before the removal is `$W/logs/memory-before-r70/`). Remaining compaction: drop the lines of a run "
           "once its lessons are confirmed in `docs/AMC-AUTO-DEV-LESSONS.md` or in a feedback memory.")
ORDER = (f"- Next run order written in the ledger after run 70: run {COUNTS[0] + 1} (lock item `AD-09`, no review at its head) builds the page of the influence module (staff and the approving client contact) with its Chromium journey at three widths, light and dark, by keyboard, "
         "then the two module documents, the six-criteria check and closing AD-09 at L3 in the lab (a module may open, get its page and close in fewer runs: AD-07 and AD-08 closed in the page run); "
         f"then AD-56; the full PostgreSQL suite runs again only at the end of the stage; the next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
assert sum(line.startswith("- History kept below: ") for line in removed) == 1 and "removed after run 69 (" in next(line for line in removed if line.startswith("- History kept below: ")), [line[:60] for line in removed if line.startswith("- History")]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 69 (")]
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
assert re.search(r"state after run 69 \(2026-12-13 \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\)", line[start:end]), line[start:end][:140]
POINTER = (
    f" state after run 70 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): AD-09 (MKT-14 PR & Influence in the sandbox) IN_PROGRESS at the data-and-API step (briefs, numbered item revisions, client approvals by revision and digest, a guarded handover; tests green on SQLite and on the PG lab; sheet in ledger section 8); "
    f"run {COUNTS[0] + 1} (lock item `AD-09`) builds its page for staff and for the approving client contact with its Chromium journey, then the two module docs, the six-criteria check and closing at L3; then AD-56; the full PostgreSQL suite runs again only at the end of the stage; the next eight-run review opens at run {review_run}, the next 32-run review at run {next_r32}; "
    f"counters {COUNTS[0]} productive, {COUNTS[1]} without lock, {COUNTS[2]} since review 8, {COUNTS[3]} since review 32; "
    "before the first lab run of a new module: OPEN the feedback memory on new tables, record the runtime fingerprint BEFORE `auto_lab.py migrate`, run the identifier inventory test alone, no parent-row lock on a client write path, a row policy cannot name OLD or NEW (use a trigger), a proof of identity lasts one transaction, size varchar columns by the longest value; "
    f"items {ITEMS[0]}, DONE {ITEMS[1]} "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
rows = itext.split("\n")
fb = [n for n, row in enumerate(rows) if row.startswith("- [AMC new tables: SQLite vs PostgreSQL](")]
FB_OLD, FB_ADD = "(AD-09 is the next to open)", "(AD-07, AD-08 and AD-09 were opened this way)"
assert len(fb) == 1 and rows[fb[0]].count(FB_OLD) == 1 and FB_ADD not in rows[fb[0]], fb
FB_HOOK = "run the acceptance test on SQLite before the first lab migrate"
FB_NOTE = "; run 70: the varchar miss repeated because this file was not opened before the code, a raw-SQL negative test must not list a person of the scope itself, a lab mutation needs AMC_TEST_PG=1, a mutation that stays green on PostgreSQL means another layer holds"
assert rows[fb[0]].count(FB_HOOK) == 1, rows[fb[0]][:200]
feedback_line = rows[fb[0]].replace(FB_OLD, FB_ADD).replace(FB_HOOK, FB_HOOK + FB_NOTE)
itext = itext.replace(rows[fb[0]], feedback_line, 1)
ftext = feedback.decode("utf-8")
OLD_DESCRIPTION = "description: AMC — adding a module with new tables (AD-07 and AD-08 done this way; AD-09 is next): order of operations around the runtime fingerprint and `auto_lab.py migrate`, and the things SQLite does not catch that the PostgreSQL lab does\n"
NEW_DESCRIPTION = "description: AMC — adding a module with new tables (AD-07, AD-08 and AD-09 were opened this way): order of operations around the runtime fingerprint and `auto_lab.py migrate`, the things SQLite does not catch that the PostgreSQL lab does, and the test-writing traps of a raw-SQL negative test\n"
assert ftext.count(OLD_DESCRIPTION) == 1 and ftext.count("**Why:**") == 1 and ftext.count("Related: [[feedback/amc-rls-writes-and-db-policy-tests]], [[feedback/amc-read-a-valid-caller-first]], [[derive-counters-and-silent-checks]].") == 1
RULES = ("- **SQLite ignores varchar width — again** (run 70, AD-09, 2026-12-13): `kind varchar(8)` refused `statement` with a 500 on the lab while SQLite was green. This file already said it and was not opened before the code was written. "
         "Before the first lab migrate, list every varchar column of the new migration next to the longest value the code can write (a script, not a glance).\n"
         "- **A raw-SQL negative test must not count a person of the scope itself among the other scopes** (run 70): the client contact of the brief is refused only for a wrong revision or digest; their valid approval is the control. List each (person, statement, reason refused) before writing the loop.\n"
         "- **Parameter dictionaries**: never merge a scope dict with a dict that repeats the same keys with the old values (`raw | values` sent the control to the wrong record and the trigger got the blame); the shared dict holds only new keys, the scope keys are merged last.\n"
         "- **SQLite `CURRENT_TIMESTAMP` has second resolution**: an UPDATE that writes the same second does not make a `WHEN … IS NOT …` guard fire; use a value that differs.\n"
         "- **A lab mutation needs `AMC_TEST_PG=1`** in the environment of the probe; without it the PostgreSQL variant is skipped and the log reads like a SQLite run. **A mutation that stays green on PostgreSQL means another layer holds** (run 70: removing the application's client filter was red on SQLite and held by the row policies on the lab, 48 × 404): write «lớp khác giữ» with the trace, do not bend the test.\n\n")
ftext = ftext.replace(OLD_DESCRIPTION, NEW_DESCRIPTION, 1).replace("**Why:**", RULES + "**Why:**", 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 70 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext
assert itext.count("\n") == index.decode("utf-8").count("\n") and ftext.count("\n") == feedback.decode("utf-8").count("\n") + RULES.count("\n"), (RULES.count("\n"),)
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
    FEEDBACK.write_bytes(ftext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | feedback {len(feedback)} -> {len(ftext.encode('utf-8'))} bytes")
