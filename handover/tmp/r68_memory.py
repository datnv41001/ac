"""Run 68, the memory note. (1) One new compact state bullet replaces the bullet of run 67. (2) Lines that record finished
work are removed: the state bullets labelled superseded, the order lines of runs that are over, the «DONE in run» notes;
their content lives in the archive of the repo. The per-run notes and lessons of runs 3 to 59 stay. (3) One order bullet.
(4) The index pointer moves to run 68 and the index line of the feedback memory on new tables names the catches of this run.
Numbers come from the closing facts, the ledger rows, the labels file and Git.
Usage: r68_memory.py <memory dir> <W> <evidence json> <ledger> <labels file> <records commit> <module commit> <sheet commit> <previous records commit> [--write]"""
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
NOTE, INDEX, FEEDBACK = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md", MEM / "feedback" / "amc-new-table-sqlite-vs-postgres.md"
note, index, feedback = NOTE.read_bytes(), INDEX.read_bytes(), FEEDBACK.read_bytes()
assert b"\r" not in note and b"\r" not in index and b"\r" not in feedback, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 67 ("), current


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-4", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, MODULE, SHEET, PREV] and HEAD == backup and len(set(last)) == 4, (last, HEAD, backup)
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (68, 12, 2, 3) == tuple(FACTS["counters"][i] for i in (0, 3, 4, 5)), COUNTS
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục .*DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
ITEMS = tuple(int(value) for value in items.groups())
assert ITEMS == (58, 17, 37, 1, 3) == tuple(FACTS["items"]), ITEMS
assert "| AD-08 |" in LEDGER and re.search(r"^\| AD-08 \|.*\| IN_PROGRESS \|$", LEDGER, re.M)
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở lượt (\d+); lần rà 32", schedule).groups())
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).group(1))
assert (review_no, review_run, next_r32) == (9, 74, 97) == (COUNTS[2] + 7, COUNTS[0] + 6, COUNTS[0] + 29), (review_no, review_run, next_r32)
D, B, L, FP, C = FACTS["default"], FACTS["browser"], FACTS["lab"], FACTS["fingerprint"], FACTS["code"]
assert (D["passed"], D["skipped"], D["failed"], D["collected"], D["subtests"], B["passed"], L["passed"]) == (707, 416, 0, 1123, 43, 2, 26), (D, B, L)
assert (C["tests"], C["api_tests"], C["events"], C["operations"], C["tables"], C["policies"]) == (5, 3, 4, 6, 4, 9) and FP["count"] == 191, (C, FP)
assert f"`{FP['short']}`" in LEDGER and f"`{MODULE}`" in LEDGER and SHEET == FACTS["commits"]["sheet"] and MODULE == FACTS["commits"]["module"]
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and HEAD not in (MODULE, SHEET) and FACTS["run"] == 68
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-08a-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"], (STARTED_FULL, LABELS["STARTED"])

STATE = (
    f"- Current state after run 68 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"lock of run 68 (`AD-08a`, item `AD-08`) taken {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}; commits `{SHEET}` (the 15-field sheet of AD-08, ledger only, before any code), "
    f"`{MODULE}` (billing module of SAA-05 in the sandbox: an independent migration line with {C['tables']} tables and {C['policies']} row policies, {C['operations']} routes, startup fence, tests, two fingerprint records) and `{HEAD}` (records); local `main` only, nothing pushed ({AHEAD} ahead of origin/main). "
    "AD-08 (SAA-05 Subscription & Billing in the sandbox, no payment provider) is IN_PROGRESS: data and API are green on SQLite and on the PG lab; left: the page with its Chromium journey, the two module documents, the six-criteria check and the closing at L3 in the lab (one run may be enough, as for AD-07). "
    "Design decisions (archive part B): a plan change takes effect from the next period and a cancellation keeps the entitlement until the period ends (no proration: no PSP); the work gate (`POST /api/tenants/<tenant_id>/billing/grants`, request key, a replay is not counted twice) is a unit of the module and is NOT wired into the real dispatch paths; "
    "an editor may only make the moves the clock makes (kept in the trigger, not in a row policy); `plan_code` stays outside the inventory of body identifier fields. "
    f"Default suite on `{MODULE}`: {D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests (collected {D['collected']}); PG lab: three module files {L['passed']} passed; both Chromium journeys pass. Runtime fingerprint `{FP['short']}` APPROVED ({FP['count']} fingerprints; the first record of the run was superseded within the run). "
    f"NEXT: run {COUNTS[0] + 1} (lock item `AD-08`, no review at its head) builds the page of the billing module for staff (read the plan, the current period and the entitlement; owner and admin subscribe, change the plan, cancel; staff from editor grant work), journey at 1440, 820 and 390 px light and dark by keyboard; "
    "then the six criteria, the two module documents and the closing (the sheet moves to archive part E with «Kết quả» and «Thách thức dành cho người phản biện»). Templates: `$W/tmp/r67.py` (page, journey, closing), `tests/browser_commercial.py` and `app/static/commercial-desk.js` (a page and a journey of this stage), "
    "`$W/tmp/r68.py` and `$W/tmp/r68_brief.py` (opening a module). "
    "LESSONS OF RUN 68 (`docs/AMC-AUTO-DEV-LESSONS.md` 107 to 109): a PostgreSQL row policy cannot name `OLD`/`NEW` in WITH CHECK (the lab migrate stops: put a rule on the old and the new row in a trigger); a proof of identity (`sign_actor`) lasts one transaction (after a rollback open a new session and sign again, or the next raw statement sees no row and the test says «DID NOT RAISE»); "
    "run the acceptance test on SQLite before the first lab migrate and check each sentence of field 8 against each policy and trigger (the sheet said a cancelled subscription keeps its entitlement while the guard allowed `active` only). "
    f"Then AD-09 (MKT-14 PR & Influence), then AD-56; the full PostgreSQL suite runs again only at the end of the stage; the next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}. "
    "Owner decisions still open: for AGY-03 who may sign on the agency side, the fields of a legally valid statement of work, tax and currency; for SAA-09 the committed SLA level and who confirms recovery in a one-staff tenant; "
    "for SAA-05 when a plan change takes effect and how proration works with a PSP, which dispatch paths must pass the work gate and what a tenant without a subscription means, the limits and prices of real plans. "
    "Still open for the owner: XD-02, AD-35, AD-49, AD-50, AD-51, AD-52, G-7, G-8, G-9; AD-53 needs Linux; AD-44 keeps the three historical-revision tests red. "
    "Housekeeping owed: the AD-05 hash list names six shared tools absent from `$W/evidence/AD-05/`; the fingerprint table of archive part D stopped at its seventh row (later fingerprints are in the measure rows); parts of AGY-03 outside its acceptance "
    "signal (proposal, catalog, quote, order, contract, appendix, invoices, tax, notifications when a revision changes) need their own item when that work starts. "
    "Known ledger inconsistencies (reported, not fixed): «Blocker | Không» against open rows in the section-11 table; AD-51 and AD-52 OPEN though they wait for the owner; AD-36 close time 00:11 against 00:10; archive part B mixes dd/mm/yyyy and ISO dates; the «Chờ chủ dự án» row of section 0 names XD-01 and XD-02 while the other lists name XD-02 only. "
    "Standing hazards: never leave `env` alone on a line, release the lock only with the run's own token and never end a turn with it held, no `python3`, derive counters by script, no model calls unless a budget is written first"
)
HISTORY = ("- History kept below: the per-run notes and lessons of runs 3 to 59 (read only when a task needs them). Orders of past runs, «DONE in run» notes and the state bullets labelled "
           "superseded were removed after run 68 (they are in the archive of the repo; the copy before the removal is `$W/logs/memory-before-r68/`). Remaining compaction: drop the lines of a run "
           "once its lessons are confirmed in `docs/AMC-AUTO-DEV-LESSONS.md` or in a feedback memory.")
ORDER = (f"- Next run order written in the ledger after run 68: run {COUNTS[0] + 1} (lock item `AD-08`, no review at its head) builds the page of the billing module (SAA-05 in the sandbox) for staff with its Chromium journey at three widths, light and dark, by keyboard, "
         "then checks the six stage criteria, updates the two module documents and closes AD-08 at L3 in the lab when the evidence is complete; then AD-09 (MKT-14), then AD-56; the full PostgreSQL suite runs again only at the end of the stage; "
         f"the next eight-run review opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 67 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger ") == 1 and not any(line.startswith(DROP) for line in new_lines if line != ORDER)
assert f"taken {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE and " or … " not in STATE
itext = index.decode("utf-8")
amc = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(amc) == 1, amc
line = itext.split("\n")[amc[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
assert f"state after run 67 (2026-12-13 09:45, HEAD `{PREV}`)" in line[start:end], line[start:end][:140]
POINTER = (
    f" state after run 68 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): AD-08 (SAA-05 Subscription & Billing in the sandbox, no payment provider) IN_PROGRESS: data and API green on SQLite and the PG lab (sheet committed before code; page, module docs and closing left); "
    f"run {COUNTS[0] + 1} (lock item `AD-08`) builds the page with its journey, then checks the six criteria and closes; then AD-09 (MKT-14), then AD-56; the next eight-run review opens at run {review_run}, the next 32-run review at run {next_r32}; "
    f"counters {COUNTS[0]} productive, {COUNTS[1]} without lock, {COUNTS[2]} since review 8, {COUNTS[3]} since review 32; "
    "before the first lab run of a new module: record the runtime fingerprint BEFORE `auto_lab.py migrate`, run the identifier inventory test alone, no parent-row lock on a client write path, a row policy cannot name OLD or NEW (use a trigger), a proof of identity lasts one transaction; "
    f"items {ITEMS[0]}, DONE {ITEMS[1]} "
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
ftext = feedback.decode("utf-8")
OLD_HEAD = "OPEN BEFORE WRITING CODE of a module (AD-08, AD-09): "
NEW_HEAD = "OPEN BEFORE WRITING CODE of a module (AD-09 is the next to open): "
fb = [n for n, row in enumerate(itext.split("\n")) if row.startswith("- [AMC new tables: SQLite vs PostgreSQL](")]
assert len(fb) == 1 and itext.split("\n")[fb[0]].count(OLD_HEAD) == 1 and ftext.count("(AD-07 to AD-09 follow AD-06)") == 1
feedback_line = itext.split("\n")[fb[0]].replace(OLD_HEAD, NEW_HEAD).rstrip() + "; run 68: a row policy cannot name OLD or NEW in WITH CHECK (put the rule in a trigger), a proof of identity lasts one transaction, run the acceptance test on SQLite before the first lab migrate"
itext = itext.replace(itext.split("\n")[fb[0]], feedback_line, 1)
ftext = ftext.replace("(AD-07 to AD-09 follow AD-06)", "(AD-07 and AD-08 done this way; AD-09 is next)", 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 68 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and OLD_HEAD not in itext
assert itext.count("\n") == index.decode("utf-8").count("\n") and ftext.count("\n") == feedback.decode("utf-8").count("\n")
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
    FEEDBACK.write_bytes(ftext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes | feedback {len(feedback)} -> {len(ftext.encode('utf-8'))} bytes")
