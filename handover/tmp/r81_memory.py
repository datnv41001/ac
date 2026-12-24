"""Run 81, the memory note. (1) One new compact state bullet replaces the bullet of run 80; its part about owner decisions, open
items, housekeeping, known inconsistencies and standing hazards is carried over verbatim. (2) The history line and the order line
of the run before are written again. (3) The index pointer moves to run 81; its standing part is carried over verbatim (the list of
closing models grows by one). Numbers come from the closing facts, the ledger rows, the labels file and Git.
Usage: r81_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <commit below it> [--write]"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, BELOW = sys.argv[6:8]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 80 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-3", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
CODE, PREV = FACTS["code"], FACTS["prev"]
assert last == [HEAD, BELOW, PREV] and BELOW == CODE and HEAD == backup, (last, HEAD, BELOW, CODE, PREV, backup)
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", HEAD).split("\n") if line.strip()]
FILES, ADDED, REMOVED = len(NUMSTAT), sum(int(row[0]) for row in NUMSTAT), sum(int(row[1]) for row in NUMSTAT)
ITEMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", CODE).split("\n") if line.strip()]
ITEM_FILES, ITEM_ADDED = len(ITEMSTAT), sum(int(row[0]) for row in ITEMSTAT)
assert FILES == 3 and ITEM_FILES == len(FACTS["files"]) == 10 and sorted(row[2] for row in ITEMSTAT) == sorted(FACTS["files"]) and sum(int(row[1]) for row in ITEMSTAT) == 0


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (81, 12, 7, 15) == tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5)), COUNTS
FAILED = counter("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng")
assert FAILED == 1 == FACTS["counters_after"][2] and FACTS["counters_before"] == [80, 79, 1, 12, 6, 14], (FAILED, FACTS["counters_before"])
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục \(AD-00 đến (AD-\d+)\): DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
assert items and (items.group(1), items.group(2), items.group(6)) == ("62", "AD-61", "3"), items.group(0)
ITEMS = (int(items.group(1)), int(items.group(3)), int(items.group(4)), int(items.group(5)), int(items.group(6)))
assert ITEMS == (62, 21, 37, 1, 3) and re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M) == ["AD-58"], ITEMS
assert any(line.startswith("### AD-58 · ") for line in LEDGER.split("\n")) and FACTS["run"] == 81 and FACTS["item"] == "AD-58" and CODE == "4b4d231" and PREV == "dd78d98"
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại", schedule).groups())
last_review = int(re.search(r"\(lần thứ (\d+)\), lần thứ \d+ mở ở đầu lượt", schedule).group(1))
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (last_review, review_no, review_run, next_r32) == (9, 10, 82, 97), (last_review, review_no, review_run, next_r32)
N, CALLS, D = FACTS["review"], FACTS["calls"]["calls"], FACTS["default"]
assert CALLS["used"] == 0 and FACTS["counters_after"] == [81, 80, 1, 12, 7, 15] and D["exit"] == 0 and (D["passed"], D["skipped"], D["subtests"]) == (720, 433, 43)
assert FACTS["lab"]["3"][1] == "8" and FACTS["green"]["6"][1:3] == ["4", "4"] and FACTS["fingerprint_count"] == 198 and len(FACTS["appends"]) == 1
assert "`enabled` 0, trạng thái `paused`" in schedule and f"ở đầu tám lượt 74, 75, 76, 77, 78, 79, 80 và {FACTS['run']} liên tiếp" in schedule and FACTS["gap"] == 12 and "Tám mươi mốt lượt định kỳ có khóa" in schedule
san = next(line for line in LEDGER.split("\n") if line.startswith("| Sàn test |"))
FLOOR = re.search(r"trên cây `([0-9a-f]{7})` \(thêm tệp phép thử của AD-58[^)]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtests? đạt \(([\d,]+) s\)", san)
assert FLOOR and FLOOR.group(1) == CODE and "Trước đó, lượt 00:36 ngày 14/12/2026 trên cây `00baf8e`" in san, (FLOOR and FLOOR.groups())
COLLECTED, PASSED, SKIPPED, SUBTESTS, SECONDS = FLOOR.group(2), FLOOR.group(3), FLOOR.group(4), FLOOR.group(5), FLOOR.group(6)
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and LABELS["AT"] == FACTS["at"], (LABELS, FACTS["at"])
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-58b-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"], (STARTED_FULL, LABELS["STARTED"])
assert datetime.strptime(LABELS["DAY"], "%Y-%m-%d").strftime("%d/%m/%Y") == FACTS["day"], "the records were written on another day than the lock was taken"
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert 10 <= held <= 60, held
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
assert [int(line.split(".")[0]) for line in lesson_rows if re.match(r"^\d+\. ", line)][-1] == 131, "lesson 131 is not in the project file"
assert (W / "logs" / "memory-before-r81").is_dir(), "back the memory directory up before writing"
LIB = (W / "tmp" / "run_close.py").read_text(encoding="utf-8")
assert LIB.count("for n, issue in aproblems]") == 1, "the closing library lost the fix of run 80"
SPOT = (W / "evidence" / "AD-58" / "spotcheck-81.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT == "RESULT: 46 ok, 0 failed", SPOT
NEXT = FACTS["run"] + 1
assert NEXT == 82 == N["next_run"] == review_run
FP = FACTS["fingerprint"]


def swap_once(text, old, new):
    assert text.count(old) == 1, (old[:60], text.count(old))
    return text.replace(old, new)


CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.rstrip().endswith("no model calls unless a budget is written first"), OLD_STATE[-120:]
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-58b`, item `AD-58`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} on {FACTS['day']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 80 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (eighth run in a row), so runs do arrive: "
    "reported to the owner again (section 10 of the ledger keeps the owner's row «Bật lại lịch tự động trên trang Automations» and, under its table, the note that this row was done once — the schedule was on before the check of 11/12/2026 at 10:48; the pause is reported again since run 74); never create a schedule; keep recording it on the «Lịch» row and reporting it each run. "
    f"ITEM IN_PROGRESS: AD-58 (the part of AGY-03, commercial in the sandbox, beyond its acceptance signal) — PART ONE HAS ITS CODE: item commit `{CODE}` ({ITEM_FILES} files, +{ITEM_ADDED}: `migrations/quotes/001_catalog.sql`, `migrations/quotes_contract.py`, `app/quote_models.py`, `app/quotes.py`, the registration in `migrations/apply.py`, `app/database.py`, `app/main.py`, two pins in `tests/test_body_identifier_inventory.py`, `tests/test_quotes.py`), committed before the guard; records commit `{HEAD}` ({FILES} files, +{ADDED}/-{REMOVED}). "
    "BEFORE any code the sheet was amended in fields 6, 8 and 10 (`r81_sheet.py`), which changed one design point: the SOW of an order is written by a STAFF member with a separate action, NOT inside the order request of the client. "
    "WHAT EXISTS (router prefix `/api/tenants/<tenant_id>/commercial`): (1) service catalog `GET`/`POST /service-items`, `PUT /service-items/<item_id>` (all staff read it, writers from role editor change it; client contacts get 404); "
    "(2) quotes `GET`/`POST /quotes`, `GET`/`PUT /quotes/<quote_id>` (PUT by `base_digest`; each edit of a draft is a new line version `line_version`), `POST /quotes/<quote_id>/send` (two lines at least), `/withdraw` (staff), `/decline` (the client contact of that client); states draft → sent → ordered or declined, or withdrawn; a sent quote never changes; "
    "(3) the order `POST /quotes/<quote_id>/orders` by the client contact naming the digest, with an optional `po_reference`: 201, a replay with the same digest returns 200 and the same order; "
    f"(4) the statement `POST /orders/<order_id>/statement` by staff (editor): price = quote total, scope = cover note + lines, `request_key` «order:<order id>»; 201 the first time, 200 with the same SOW on repeat; the client then signs on the AD-07 signoff path. Money is integer minor units; the digest is sha256 of the canonical JSON under policy `commercial-quote-order/1`. "
    "DECISIONS in archive part B for AD-58 (the newest on top): the EIGHTH is the staff-written statement, the database trigger `quote_step` as the referee of state transitions (the application answers 409 from the state it read), the order row inserted before the quote moves to 'ordered' (the INSERT policy of orders requires state 'sent'), versioned lines; the seven of run 80 below it (quote = proposal; lines snapshot the price; sent quotes immutable; the order names the digest; integer money; a separate migration line `migrations/quotes/` with its version table at level 1; contract and annex later). "
    f"TESTS of run {FACTS['run']}: `tests/test_quotes.py` 5 functions, 8 collected — SQLite 4 passed / 4 skipped; PostgreSQL lab 8 passed at the third run (the two first runs were red on the TEST helpers: reads through the API engine without an actor return 0 under RLS; a `%s` placeholder broke SQLite); "
    f"default-suite floor NOW {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on tree `{FLOOR.group(1)}` ({SECONDS} s; measured with the ledger alone uncommitted — the sheet amendment); the commercial tests on the new tree: lab 10 passed; "
    f"fingerprint `{FP}` ({FACTS['fingerprint_count']} keys), recorded before the lab migrate (the lab holds the quotes line at level 1); varchar widths measured by `r81_widths.py`: 0 too narrow; lesson 131 (read the INSERT policies of the adjacent closed module at design time; test helpers read through the migration owner on PostgreSQL). "
    f"The full PostgreSQL suite was last measured in run 73 on tree `3f627c5` (1123 passed, 3 known AD-44 failures, 4 skipped) and has not been re-run since the webhook and quote migrations were installed. "
    f"NEXT (run {NEXT}): it OPENS WITH REVIEW {review_no} (models `$W/tmp/r66.py` and `$W/tmp/r74.py`), which must also re-check with a script the numbers of the archive rows written before run 80 — `$W/tmp/run_close.py` never linted them until run 80 (fixed with one line; the copy without the fix is `$W/evidence/AD-56/run_close-r79.py`; LIMIT of that lint: a number is accepted without a fact when it stands within 24 characters after a number of an allowed shape, so count the phrases of a preview with a script too and DERIVE its expectations). "
    f"OWED FROM RUN {FACTS['run']} AND NOT YET IN THE SHEET (write it into fields 10 and 11 at the next closing, before anything else is claimed): field 11 asks one rival-insertion test per `except` branch of a write path (the lesson of AD-56), and `tests/test_quotes.py` has none for the five branches of `app/quotes.py` (service create, quote create, quote change, decline, order) — a grep of the test file finds no rival or mutation construct, and no mutation was run in run {FACTS['run']}, so it is not measured which branch is empty. Write them (a rival row through raw SQL between the read and the write, then 409 and nothing recorded) and run the mutation on the lab with `AMC_TEST_PG=1` BEFORE the item is closed. "
    f"Then the lock with `AD-58` and the rest of part one, in this order: (1) the page of part one for the right recipients in `app/static` — staff see the catalog, draft quotes, edit, send, withdraw and «lập SOW từ đơn hàng»; a client contact sees only the sent quotes of their client, declines or orders with the digest and the purchase-order reference; 1440, 820 and 390 px, light and dark, by keyboard, with a Chromium journey (models `$W/tmp/r78.py`, `r64.py`; import the `client` fixture of `tests/browser_c3_content_gate.py`); "
    "(2) the document of the part with the structure of `docs/PR16-ONBOARDING.md`; (3) contract and annex: extend the sheet in fields 6, 8 and 10 BEFORE code (the owner's questions are listed in the «Chờ chủ dự án» row and in field 15: who may sign for the agency; which fields a SOW needs to be legally valid; tax, currency, discounts; which provider for digital signatures — never decide them yourself); "
    "(4) walk the criteria of field 10, write «Thách thức dành cho người phản biện», close at L3 in the lab. Every change under `app/` or `migrations/`: `auto_runtime_lock.py check` then `append --reason` before the lab migrate; item files commit before the guard. "
    f"After AD-58: AD-57, AD-60, AD-59 (review {last_review}; proposal G-10 awaits the owner); AD-61 after that group; review {review_no} at the head of run {review_run} (each failed or lock-less run shifts it by one); the next 32-run review at the head of run {next_r32}. "
    f"CLOSING TOOLS OF RUN {FACTS['run']}: `$W/tmp/r81.py` (the model of a code run whose sheet was amended before the code in the same run: `c.pytest_log` WITHOUT `tree=` when the default suite ran with the ledger alone uncommitted — assert its first lines by hand; read the floor from the «Sàn test» row before comparing; the list of paused runs is built from the row's own numbers), "
    "`r81_facts.py` (verdicts and marks of every log, the sheet, the archive, the lessons), `r81_anchors.py` and `r81_anchors2.py`, `r81_check.py` (phrase counts of the preview, `--file` for a seeded copy; `r81_seed.py` proves it), `r81_diffpreview.py` (the real preview against the dry run that was read, clock stamps masked), `r81_spotcheck.py` (46 checks), `r81_labels.py`, `r81_evidence.py`; evidence `$W/evidence/AD-58/` (`summary-lines-81.txt` also lists the attempts that left no log of their own). "
    "TOOL FACTS: `r70_model_after.py <out>` WRITES to its first argument — in run 81 the before file was given to it at the end of the run and overwritten (same count 0, a later stamp): always pass the `-model-after.txt` path, never the before file; "
    "keep the guard's log WITHOUT a filter on the word «token» (run 81 kept it whole at `$W/evidence/AD-58/guard-81.log` and masked only the token value when showing it); "
    "never put backticks or non-ASCII inside a `python -c` string in Git Bash (run 81: a probe ran `4b4d231` as a command) — probes live in script files; the default-suite log names the uncommitted file on its SECOND line; "
    "print the facts behind a failed check before blaming the record (run 81: three of its check scripts failed first on their own wrong expectation, the record was right each time). "
    "STYLE DEBT: the measurement rows of runs 78 and 79 in archive part D write the fingerprint without code marks (review 10 may fix them in its records commit); the rows of run 81 use code marks. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} with the lock and no verified result, {COUNTS[1]} without the lock, {COUNTS[2]} since review {last_review}, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert "removed after run 80 (" in old_history and "memory-before-r80/" in old_history, old_history[:200]
HISTORY = old_history.replace("removed after run 80 (", f"removed after run {FACTS['run']} (").replace("memory-before-r80/", "memory-before-r81/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: run {NEXT} opens with review {review_no} (re-check with a script the numbers of the archive rows written before run 80), then takes the lock with `AD-58` (IN_PROGRESS: part one has its code in `{CODE}`, records `{HEAD}`), FIRST adds the rival-insertion tests of the five `except` branches of `app/quotes.py` that field 11 asks for (owed from run 81, not yet in the sheet) and runs the mutation on the lab, then builds the page of part one with a Chromium journey "
         "(import the `client` fixture of `tests/browser_c3_content_gate.py`; models `r78.py`, `r64.py`), then the document of the part, then contract and annex (extend the sheet before code), then close at L3 in the lab; "
         f"after AD-58: AD-57, AD-60, AD-59 (review {last_review}; G-10 awaits the owner), then AD-61; the next 32-run review at the head of run {next_r32}; "
         "if the app still reports the schedule paused at the head of the run, record it and report, never create a schedule")
DROP = ("- Superseded detail kept from ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 80 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger after run ") == 1 and text.count("\n- History kept below: ") == 1
assert f"took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE and "} '" not in STATE and "{{" not in STATE
assert not re.search(r"\{[A-Za-z_][A-Za-z_0-9]*\[|\{[A-Z_]+\}|\{len\(|\{FILES\}|\{SECONDS\}", STATE), "a segment of the state bullet lost its f prefix"
assert f"{COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests" in STATE and f"+{ADDED}/-{REMOVED}" in STATE and "{NEXT}" not in STATE and f"`{FP}`" in STATE
itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1, iline
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
assert re.match(r" state after run 80 \(" + re.escape(FACTS["day"]) + r" \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\): ", old_pointer), old_pointer[:120]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1
kept_pointer = old_pointer[old_pointer.index(STAND):]
assert "ledger section 10 is protected as a whole" in kept_pointer and "items 62, DONE 21 " in kept_pointer
kept_pointer = swap_once(kept_pointer, "`r80.py` of a run that opens an item by its sheet right after a closing run, with owed lessons and a restored sentence in the same records write)",
                         "`r80.py` of a run that opens an item by its sheet right after a closing run, with owed lessons and a restored sentence in the same records write; `r81.py` of a code run whose sheet was amended before the code in the same run, with the new floor and one fingerprint)")
POINTER = (
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-58 IN_PROGRESS — part one HAS ITS CODE (item commit `{CODE}`, records `{HEAD}`): service catalog → quote (lines snapshot the catalog price by version; a sent quote is immutable) → the client contact orders by naming the quote digest → a STAFF member writes SOW revision 1 from the order with one action (same SOW on repeat; not inside the order request: the closed AD-07 policies take staff authors only) → the AD-07 signoff path; contract and annex later; invoices, tax, digital signature wait for the owner (listed in the «Chờ chủ dự án» row); eight decisions in archive part B; "
    f"the app still reports the schedule PAUSED (`enabled: 0`) while runs arrive (eighth run in a row, {FACTS['gap']} minutes after the previous release) — report it every run, never create a schedule; default-suite floor: {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on tree `{FLOOR.group(1)}` (run {FACTS['run']}); "
    f"`$W/tmp/run_close.py` lints the archive rows since run 80 (it never did before); review {review_no} at the head of run {review_run} (it also re-checks the numbers of the archive rows written before run 80), 32-run review at run {next_r32}; proposal G-10 awaits the owner. "
    f"Run {NEXT} (review {review_no} first, then lock item `AD-58`): the page of part one with a Chromium journey (import the `client` fixture of `tests/browser_c3_content_gate.py`), then the document of the part, then contract and annex, then close at L3 in lab; then AD-57, AD-60, AD-59, then AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review {last_review}, {COUNTS[3]} since review 32; " + kept_pointer
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 80 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r81-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars (carried part {len(CARRIED)}) at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
