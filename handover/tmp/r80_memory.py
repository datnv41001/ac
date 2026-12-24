"""Run 80, the memory note. (1) One new compact state bullet replaces the bullet of run 79; its part about owner decisions, open
items, housekeeping, known inconsistencies and standing hazards is carried over verbatim. (2) The history line and the order line
of the run before are written again. (3) The index pointer moves to run 80; its standing part is carried over verbatim (the list of
closing models grows by one). Numbers come from the closing facts, the ledger rows, the labels file and Git.
Usage: r80_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <previous records commit> [--write]"""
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
HEAD, PREV = sys.argv[6:8]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 79 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-2", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, PREV] and HEAD == backup and HEAD != PREV, (last, HEAD, backup)
NUMSTAT = [line.split("\t") for line in git("show", "--numstat", "--format=", HEAD).split("\n") if line.strip()]
FILES, ADDED, REMOVED = len(NUMSTAT), sum(int(row[0]) for row in NUMSTAT), sum(int(row[1]) for row in NUMSTAT)
assert FILES == 3 and REMOVED == 15, (FILES, REMOVED)


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (80, 12, 6, 14) == tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5)), COUNTS
FAILED = counter("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng")
assert FAILED == 1 == FACTS["counters_after"][2] and FACTS["counters_before"] == [79, 78, 1, 12, 5, 13], (FAILED, FACTS["counters_before"])
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục \(AD-00 đến (AD-\d+)\): DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
assert items and (items.group(1), items.group(2), items.group(6)) == ("62", "AD-61", "3"), items.group(0)
ITEMS = (int(items.group(1)), int(items.group(3)), int(items.group(4)), int(items.group(5)), int(items.group(6)))
assert ITEMS == (62, 21, 37, 1, 3) and re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M) == ["AD-58"], ITEMS
assert any(line.startswith("### AD-58 · ") for line in LEDGER.split("\n")) and FACTS["run"] == 80 and FACTS["item"] == "AD-58" and FACTS["code"] is None and FACTS["prev"] == PREV
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại", schedule).groups())
last_review = int(re.search(r"\(lần thứ (\d+)\), lần thứ \d+ mở ở đầu lượt", schedule).group(1))
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (last_review, review_no, review_run, next_r32) == (9, 10, 82, 97), (last_review, review_no, review_run, next_r32)
N, CALLS = FACTS["review"], FACTS["calls"]["calls"]
assert CALLS["used"] == 0 and FACTS["inventory"] == {"routes": 0, "tables": 0} and FACTS["decisions"] == 7 and FACTS["sources"] == 3, (FACTS["inventory"], FACTS["decisions"])
assert FACTS["lessons"] == [128, 129, 130] and FACTS["library_fixed"] is True and FACTS["counters_after"] == [80, 79, 1, 12, 6, 14]
assert "`enabled` 0, trạng thái `paused`" in schedule and f"ở đầu bảy lượt 74, 75, 76, 77, 78, 79 và {FACTS['run']} liên tiếp" in schedule and FACTS["gap"] == 10 and "Tám mươi lượt định kỳ có khóa" in schedule
san = next(line for line in LEDGER.split("\n") if line.startswith("| Sàn test |"))
FLOOR = re.search(r"trên cây `([0-9a-f]{7})` \(đóng AD-56[^)]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtests? đạt \(([\d,]+) s\)", san)
assert FLOOR and FLOOR.group(1) == FACTS["floor_code"] and "trên cây `9fa285f`" in san, (FLOOR and FLOOR.groups())
COLLECTED, PASSED, SKIPPED, SUBTESTS, SECONDS = FLOOR.group(2), FLOOR.group(3), FLOOR.group(4), FLOOR.group(5), FLOOR.group(6)
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and LABELS["AT"] == FACTS["at"], (LABELS, FACTS["at"])
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-58a-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"], (STARTED_FULL, LABELS["STARTED"])
assert datetime.strptime(LABELS["DAY"], "%Y-%m-%d").strftime("%d/%m/%Y") == FACTS["day"], "the records were written on another day than the lock was taken"
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert 10 <= held <= 60, held
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
assert [int(line.split(".")[0]) for line in lesson_rows if re.match(r"^\d+\. ", line)][-1] == FACTS["lessons"][-1], "the lessons of run 80 are not in the project file"
assert (W / "logs" / "memory-before-r80").is_dir(), "back the memory directory up before writing"
LIB = (W / "tmp" / "run_close.py").read_text(encoding="utf-8")
assert LIB.count("for n, issue in aproblems]") == 1, "the closing library lost the fix of run 80"
SPOT = (W / "evidence" / "AD-58" / "spotcheck-80.txt").read_text(encoding="utf-8").strip().split("\n")[-1]
assert SPOT.endswith(" 0 failed") and SPOT.startswith("RESULT: 43 ok"), SPOT
NEXT = FACTS["run"] + 1
assert NEXT == 81 == N["next_run"]


def swap_once(text, old, new):
    assert text.count(old) == 1, (old[:60], text.count(old))
    return text.replace(old, new)


CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.rstrip().endswith("no model calls unless a budget is written first"), OLD_STATE[-120:]
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN {FACTS['run']} (`AD-58a`, item `AD-58`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} on {FACTS['day']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 79 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (seventh run in a row), so runs do arrive: "
    "reported to the owner again (section 10 of the ledger keeps the owner's row «Bật lại lịch tự động trên trang Automations» and, under its table, the note that this row was done once — the schedule was on before the check of 11/12/2026 at 10:48; the pause is reported again since run 74); never create a schedule; keep recording it on the «Lịch» row and reporting it each run. "
    f"ITEM IN_PROGRESS: AD-58 (the part of AGY-03, commercial in the sandbox, beyond its acceptance signal) IS OPEN BY ITS SHEET — fifteen fields in ledger section 8, written BEFORE any code, records commit `{HEAD}` ({FILES} files, +{ADDED}/-{REMOVED}); no code yet. "
    "PART ONE TO BUILD (runs 81 and later): (1) service catalog, one per tenant (name, description, unit, unit price in minor units, currency, active or stopped; staff from role editor edit it; client contacts do not read it) → (2) quote, which is the charter's proposal: one document with a cover note and priced lines; each line snapshots the name, unit and unit price of a catalog item and multiplies by an integer quantity; the server computes every total in integer minor units; draft → sent → the client orders or declines, or the agency withdraws; a sent quote is never edited — withdraw it and create a new one; quotes have no numbered revisions; "
    "(3) the client contact ORDERS a sent quote by naming its digest, with an optional purchase-order reference; one order per quote; ordering creates SOW revision 1 (price = quote total, scope = cover note + lines) and one order row; that SOW continues on the AD-07 signoff path. "
    "LATER PARTS of AD-58: contract (a print text generated from a signed SOW; no legal force in the sandbox) and annexes (text folded into the scope of a revision so the digest formula of AD-07 stays). "
    "OUT OF AD-58'S SANDBOX PART, WAITING FOR THE OWNER (now listed in the «Chờ chủ dự án» row of the ledger): invoices, tax, discounts, amount in words, digital signature, two-party or multi-signer signing, legal templates and records, external notifications — who may sign for the agency; which fields a SOW needs to be legally valid; tax, currency, discounts; which provider for digital signatures. "
    f"SEVEN DESIGN DECISIONS in archive part B (the first on top): quote = proposal; lines snapshot the price; sent quotes are immutable; the order names the digest and creates the SOW and an order row; integer money, no tax, no discount, the quote total must fit the SOW price limit; a SEPARATE migration line `migrations/quotes/` with its own version table at level 1 and `migrations/quotes_contract.py`, code in NEW files `app/quotes.py` and `app/quote_models.py` (the closed contract of AD-07 stays untouched; `migrations/apply.py` and the startup gate in `app/database.py` — where `commercial_installed` and `webhooks_installed` are checked — are where a line is registered); contract and annex as above. "
    f"INVENTORY on tree `{PREV}` by command: {FACTS['inventory']['routes']} route and {FACTS['inventory']['tables']} table for quote, proposal, invoice, order, contract; to reuse: `app/commercial.py` (3 tables, 7 policies, 5 operations), members with internal and client roles, audit events, the duplicate-request key. "
    f"NEXT (run {NEXT}, lock item `AD-58`): write the code of part one per the sheet and the seven decisions, in this order: (1) BEFORE any code open the two feedback memories (new tables: SQLite vs PostgreSQL; ordering under a coarse clock and expired objects after rollback) and read the policies of `migrations/commercial/001_sow.sql`; "
    "(2) red test first, `tests/test_quotes.py`: the acceptance chain of field 10 plus the cross-tenant and cross-client negatives (API twice with a control, raw SQL on PostgreSQL); (3) `migrations/quotes/001_catalog.sql` and `quotes_contract.py`, four tables with forced RLS; `auto_runtime_lock.py check` → `append --reason`, record the runtime fingerprint BEFORE `auto_lab.py migrate` of the lab; "
    "(4) `app/quotes.py` and `app/quote_models.py`; routes with identifiers in the body (`client_id`, `service_item_id`) pinned in `tests/test_body_identifier_inventory.py`, the inventory test run alone; (5) the test file on SQLite and with `AMC_TEST_PG=1`; ruff on four folders; the default suite (the floor grows: reason in field 11); (6) commit the item files before the guard. "
    f"Not finished in one run → stop at a consistent state, note it in field 15, stay IN_PROGRESS. Then the page of part one with a Chromium journey (run {review_run} opens with review {review_no}), then contract and annex; after AD-58: AD-57, AD-60, AD-59 (review {N['review_no']}; proposal G-10 awaits the owner); AD-61 after that group; review {review_no} opens at the head of run {review_run} (each failed or lock-less run shifts it by one); the next 32-run review at the head of run {next_r32}. "
    f"REVIEW {review_no} MUST ALSO re-check the numbers of the archive rows of the earlier runs with a script: `$W/tmp/run_close.py` NEVER linted the archive until run {FACTS['run']} (it computed `aproblems` and dropped them, so «problems 0» covered only the ledger and the lessons); fixed with one line (the copy without the fix is `$W/evidence/AD-56/run_close-r79.py`; proof with a seeded number, `r80_seed2.py`: one problem per file). LIMIT of that lint: a number is accepted without a fact when it stands within 24 characters after a number of an allowed shape (item code, date, time, commit, section number, list marker) — so count the phrases of a preview with a script too, and DERIVE its expectations (run 80 typed seven wrong ones while the text was right: print each occurrence with `r80_check.py --where` first). "
    f"TESTS: no test ran in run {FACTS['run']} (no code changed); the default-suite floor stays {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on tree `{FLOOR.group(1)}` ({SECONDS} s), and the «Sàn test» chain names the floor of run 78 again (tree `9fa285f`), which the closing of run 79 had dropped. The full PostgreSQL suite was last measured in run 73 on tree `3f627c5` (1123 passed, 3 known AD-44 failures, 4 skipped) and has not been re-run since the webhook migration was installed. "
    "LESSONS: the two lessons run 79 owed are in the project file (128 ordering under a coarse clock; 129 ORM objects expire at rollback) with lesson 130 on the lint that never read the archive. "
    f"CLOSING TOOLS OF RUN {FACTS['run']}: `$W/tmp/r80.py` (the model of a run that opens an item by its sheet right after a closing run: `c.add_brief(lines)` puts the sheet after the sheet of AD-35, decisions and sources are inserted with `reversed(...)` so the first is on top, section 7 OPEN → IN_PROGRESS, the «Chờ chủ dự án» row grows by `c.pipe`, lessons by `c.lesson`, one sentence put back by `c.swap`), `r80_anchors.py` (print every row a closing script will edit, from the real file, BEFORE the first dry run), `r80_check.py` (phrase counts of the preview), `r80_seed2.py`, `r80_diffscan.py`, `r80_spotcheck.py` (43 checks), `r80_labels.py` (the needle reads «(IN_PROGRESS), không gọi mô hình» for an opening run), `r80_evidence.py`; evidence `$W/evidence/AD-58/` (`summary-lines-80.txt` also lists the attempts that left no log of their own). "
    "TOOL FACTS: keep the guard's log WITHOUT a filter on the word «token» — the filter of run 80 dropped the guard's own secret-scan line (re-measured by `r80_diffscan.py`); keep a log for every probe the first time it runs (the first seeded proof and the first dry runs of run 80 were not logged). "
    "STYLE DEBT of runs 78 and 79: the measurement row of archive part D writes the fingerprint without code marks (still owed). "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} with the lock and no verified result, {COUNTS[1]} without the lock, {COUNTS[2]} since review {last_review}, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert "removed after run 79 (" in old_history and "memory-before-r79/" in old_history, old_history[:200]
HISTORY = old_history.replace("removed after run 79 (", f"removed after run {FACTS['run']} (").replace("memory-before-r79/", "memory-before-r80/")
ORDER = (f"- Next run order written in the ledger after run {FACTS['run']}: run {NEXT} takes the lock with `AD-58` (IN_PROGRESS: opened by its fifteen-field sheet in run {FACTS['run']}, records `{HEAD}`, no code yet) and writes the code of part one per the sheet — service catalog, quote, the client's order that creates SOW revision 1: "
         "open the two feedback memories first, red test first, a separate migration line `migrations/quotes/`, the runtime fingerprint before the lab migrate, body identifiers pinned, the default suite; then the page (run 82 opens with review 10, which also re-checks the numbers of the earlier archive rows); "
         f"after AD-58: AD-57, AD-60, AD-59 (review {last_review}; G-10 awaits the owner), then AD-61; review {review_no} opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}; "
         "if the app still reports the schedule paused at the head of the run, record it and report, never create a schedule")
DROP = ("- Superseded detail kept from the state after ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 79 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger after run ") == 1 and text.count("\n- History kept below: ") == 1
assert f"took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE and "} '" not in STATE and "{{" not in STATE
assert not re.search(r"\{[A-Za-z_][A-Za-z_0-9]*\[|\{[A-Z_]+\}|\{len\(|\{FILES\}|\{SECONDS\}", STATE), "a segment of the state bullet lost its f prefix"
assert f"{COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests" in STATE and f"+{ADDED}/-{REMOVED}" in STATE and "{NEXT}" not in STATE
itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1, iline
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
assert re.match(r" state after run 79 \(" + re.escape(FACTS["day"]) + r" \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\): ", old_pointer), old_pointer[:120]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1
kept_pointer = old_pointer[old_pointer.index(STAND):]
assert "ledger section 10 is protected as a whole" in kept_pointer and "items 62, DONE 21 " in kept_pointer
kept_pointer = swap_once(kept_pointer, "`r79.py` of a run that closes an opened item after its code and page, with fixes found on re-run)",
                         "`r79.py` of a run that closes an opened item after its code and page, with fixes found on re-run; `r80.py` of a run that opens an item by its sheet right after a closing run, with owed lessons and a restored sentence in the same records write)")
POINTER = (
    f" state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`): AD-58 IN_PROGRESS — opened by its fifteen-field sheet before any code (records `{HEAD}`, no code yet): part one = service catalog → quote (the charter's proposal; lines snapshot the catalog price; a sent quote is immutable) → the client contact orders by naming the quote digest → SOW revision 1 plus an order row → the AD-07 signoff path; contract and annex later; invoices, tax, digital signature wait for the owner (listed in the «Chờ chủ dự án» row); seven decisions in archive part B; "
    f"the app still reports the schedule PAUSED (`enabled: 0`) while runs arrive (seventh run in a row, {FACTS['gap']} minutes after the previous release) — report it every run, never create a schedule; default-suite floor unchanged: {COLLECTED} collected / {PASSED} passed / {SKIPPED} skipped / {SUBTESTS} subtests on tree `{FLOOR.group(1)}` (no test ran in run {FACTS['run']}); "
    f"`$W/tmp/run_close.py` lints the archive rows since run {FACTS['run']} (it never did before); review {review_no} at the head of run {review_run}, 32-run review at run {next_r32}; proposal G-10 awaits the owner. "
    f"Run {NEXT} (lock item `AD-58`): write the code of part one per the sheet (open the two feedback memories first; red test first; `migrations/quotes/`; fingerprint before the lab migrate; pin body identifiers; default suite); then AD-57, AD-60, AD-59, then AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review {last_review}, {COUNTS[3]} since review 32; " + kept_pointer
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run {FACTS['run']} ({FACTS['day']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 79 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r80-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars (carried part {len(CARRIED)}) at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")
