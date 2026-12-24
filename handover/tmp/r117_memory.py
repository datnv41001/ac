"""Run 117: replace the «Current state» bullet of the project memory note (one long line) by the state after run 117: a new head
(run 117, page of part one of AD-59, lock, tests, fingerprint, repairs, next run, tools, lessons) followed by the kept tail of the
old bullet from «(5) LESSONS OF THE TURN» with asserted replacements. Backups: $W/logs/memory-before-r117/.
Usage: r117_memory.py <memory dir>"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [n for n, line in enumerate(lines) if line.startswith("- Current state after run 116 (")]
assert len(hits) == 1, len(hits)
old = lines[hits[0]]
MARK = "(5) LESSONS OF THE TURN"
assert old.count(MARK) == 1 and len(old) > 15000, (old.count(MARK), len(old))
tail = old[old.index(MARK):]
HOW = "read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`"
assert HOW in old, "the reading instruction moved"
head = (
    "- Current state after run 117 (16/12/2026 01:48, HEAD `3e48298`; compact line; " + HOW + "): RUN 117 (`AD-59c`, item `AD-59`) DREW THE PAGE OF PART ONE OF AD-59 ON LOCAL `main`; NO MODEL CALL. "
    "Commits: `5f73371` (sheet: fields 8 and 11 written before the page — `GET /plans` returns `price_minor` and `price_kind`; the «Hóa đơn» section), "
    "`802bb3b` (item, 7 files: `app/billing.py` (two answer fields of `list_plans`), `app/static/billing-desk.js`, `app/static/billing-desk.css`, `app/static/index.html`, "
    "`tests/browser_billing.py` (second journey `test_owner_enters_a_tax_rate_issues_and_voids_invoices_through_the_page`; the clock fixture patches `app.billing_invoicing.clock` too), "
    "`tests/test_billing_invoicing.py` (prices through `/plans`), `migrations/registry-runtime.lock.json`), `3e48298` (records: ledger 21 lines, archive +5, lesson 165). "
    "Lock 2026-12-16 01:30:16 -> 01:42:39 (743 seconds); backup == HEAD; guard ok; token scan clean (40429 files); spot check 34 ok, six seeds each caught. "
    "**AD-59 STAYS IN_PROGRESS**: part one has its code (run 116) and its page (run 117: assumed prices beside each plan in the catalogue with the label «giá giả định của sandbox», the rates list with a form to add one, "
    "invoices per period with «Phát hành» on a draft and «Vô hiệu» with a reason on an issued one; `viewer` reads, `editor` has no section although the API lets an editor read, a client contact gets 404). "
    "NOT made: the mutations of the `except` branches of the writing routes, part two (`003_balance.sql`), part three (`004_payments.sql`). "
    "Floor 1253/769/484/43 unchanged, last measured on `802bb3b` (432.87 s); targeted tests SQLite 12 passed 11 skipped, PostgreSQL lab 23 passed; the journey was red on the old page (1 failed) then green under the lock (2 passed, 24.01 s; 60 pictures and two observation files in `evidence/AD-59/screens-117/`). "
    "Runtime fingerprint no. 219 = `e63a9293b3a9` (APPROVED; `app/billing.py` is in its scope, `app/static` and the tests are not); the lab billing line stays at level 2. "
    "Counters [117, 115, 2, 27, 2, 18]; items 62: DONE 25, OPEN 33, IN_PROGRESS 1 (AD-59), BLOCKED-OWNER 3 (AD-35, AD-49, AD-50). Review 8 #15 at the head of run 123; ra 32 #4 at run 131. "
    "Run 117 also made three repairs asked by the full read (the sentence «Chưa có người chấm.» once in «Chất lượng đầu ra»; «không tự tạo lịch mới» once in the checkpoint; «Việc kế» names parts two AND three) and appended the OPEN risk row of the billing journey (still open: root not found; both stale-page steps answered 409 in this run). "
    "Agents of run 117 (copy each `metadata.json` the moment the agent finishes): ledger reader 503 wrapped lines (653963 tokens, 13 tool uses); records agent (26239488 tokens, 180 tool uses; wrote `r117.py`, the shell scripts and the post-release tools and rehearsed five passes). "
    "The PAGE and the JOURNEY were written by the main session on `$W/tmp/r117-clone` (with the new page: seven red runs before the green one — four on the test side, three on the page side — all logs kept in `evidence/AD-59/journey-clone-runs-117.log`). "
    "(1) OPEN RECORD DEFECTS (reported, not edited): the journal row of run 113 has five cells (erratum rows sit above it); the four-cell blocker row of section 11; the wording «ghi ở lượt» with a time; the closed sheet of AD-34 says «10 brief đóng băng»; "
    "new from the read of run 117: the «Milestone» row still says «M2 · năng lực AI đang làm» while the rest of M2 waits for the owner; the billing-journey risk row names AD-08 (DONE) as its decider; the section 10 row «Thanh toán: PSP, hóa đơn, thuế» is stale (protected). "
    "(2) PAGE FACTS of `#/billing`: money is written with two decimals and NO currency (`1.990,00` is 199000 minor units) under the label «giá giả định của sandbox»; the invoice section writes moments day first and zero-padded («01/01/2026 00:00») while the subscription card of AD-08 keeps «09:00 5/1/26» (two formats on one page: reported, not fixed); "
    "a rate's effective moment is typed in a `datetime-local` field, read in the browser's zone and sent as UTC; the rates and the invoices are listed latest first (server order); the section learns a new period only when the page is next read; a 409 reads the page again, any other refusal keeps what was typed. "
    "(3) NEXT (run 118): take the lock as `AD-59`; measure the mutations of the `except` branches of the writing routes of part one (tax rate add, issue, void) on the lab BEFORE the default suite; write the FIXED ACCEPTANCE JOURNEY of part one into field 10 and archive part B (decision of 15/12/2026: each part closes with one); then part two per the sheet; "
    "models `$W/tmp/r117.py` (page run: sheet commit + item commit + one fingerprint + unchanged floor — keep the patched file), `$W/tmp/r116.py` (code run with a migration), `$W/tmp/r95*.py` / `$W/tmp/probe_mutate.py` (mutations); the guard of a run that changes no item status: `118 116 2 27 3 19 62 25`. "
    "(4) Tools of run 117 in `$W/tmp`: `r117.py <repo> <W> [--dry] [--suite-running]` (patched after the agent by `r117_patch1.py` to `r117_patch5.py`: no doubled passage, the real author, the remarks, red runs split by side, stage names of a list, the sheet time read from Git), `r117_sheet.py`, `r117_messages.py`, `r117_title.py`, "
    "`r117_a.sh`, `r117_lab.sh`, `r117_commit.sh`, `r117_journey.sh` (journey BEFORE the default suite: timing-sensitive), `r117_default.sh`, `r117_c.sh` (guard numbers inside), `r117_rehearse_mine.sh <finished|running>` (the agent's rehearsal with the REAL input shape: no code agent, the clone-run counts), "
    "`r117_suite_rehearse.sh` (the default suite on a copy of the page clone with the fingerprint recorded in the copy: about 7.5 minutes), `r117_dupecheck.py <repo> <commit>` (phrase counts parent -> commit; a doubled passage shows as +1), `r117_showrows.py`, `r117_previewrows.py` (key rows of a preview), "
    "`r117_cmpdiff.py` (where two masked preview lines differ), `r117_snippets.py <file> <width> <needle>…`, `r117_grepf.py` (UTF-8 safe grep -n), `r117_obsview.py`, `r117_evidence.py` (refuses a second run once files were added: move its three lists away and rerun), `r117_spotcheck.py`, `r117_labels.py`; "
    "inputs `r117-item-files.txt`, `r117-item-tests.txt`, `r117-journey-clone.json`, `r117-fp-reason.txt`. "
    "Evidence: `$W/evidence/AD-59/` (133 entries; run 117: `closing-facts-117.json`, `summary-lines-117.txt`, `labels-117.txt`, `screens-117/`, `journey-clone-runs-117.log`, `rehearsal-117.log`, `compare-rehearsal-real-117.txt`, `preview-key-rows-117.txt`). "
    "LESSONS OF RUN 117: (a) the rehearsal preview of the agent read clean to the agent; my own reading found a doubled passage in the checkpoint (the new text ended with the words that begin the kept suffix), a sentence naming the wrong author, and a count that lumped two causes — read the agent's preview yourself and count phrases parent -> commit by script; "
    "(b) four faults showed only under the lock: an unrehearsed shell script with an undefined variable, the first dry run before the after-measure, a parser that had never seen a REAL observation file (the placeholder had another shape), and the write time used as the time of the sheet commit — rehearse every lock-phase script with at least `bash -n` and a real output file from the clone; "
    "(c) journey: compute a test's expected amounts from the same formula as the page (199000 minor units is 1.990,00), `get_by_label(\"…\")` with partial text must be a true substring of the label, `toLocaleString('vi-VN')` gives «00:00 1/1/26» (write dates with padded parts), the server decides the order of a list, `timezone_id=\"UTC\"` on `new_page` makes a typed and a read instant equal; "
    "(d) a journey sets the clock of every module that imported it under its own name; (e) the reader (0.65 M tokens) and the records agent (26.2 M tokens) are the whole agent cost of a page run: writing the page in the main session held the lock to 12 minutes. "
)
REPL = [
    ("Counters now 116 with the lock, 114 with progress, 2 failed (runs 71 and 98), 27 without the lock, 1 since review 14, 17 since ra 32 #3.",
     "Counters now 117 with the lock, 115 with progress, 2 failed (runs 71 and 98), 27 without the lock, 2 since review 14, 18 since ra 32 #3."),
    ("`r81.py` (sheet amended before code), `r116.py` (code run of an opened part with a migration: one or two fingerprints, `r116_fixes.py` for repairs a ledger read asks),",
     "`r81.py` (sheet amended before code), `r116.py` (code run of an opened part with a migration: one or two fingerprints, `r116_fixes.py` for repairs a ledger read asks), `r117.py` (page run of an opened part: sheet commit, item commit, one fingerprint, floor unchanged; the patched file is the model),"),
    ("(asked again by AD-59 at run 115; the assumed prices and the tax-as-data model of part one were written in run 116 without them);",
     "(asked again by AD-59 at run 115; the assumed prices and the tax-as-data model of part one were written in run 116 without them, and the page shows the prices without a currency name because none was chosen);"),
]
for a, b in REPL:
    assert tail.count(a) == 1, (a[:60], tail.count(a))
    tail = tail.replace(a, b)
new = head + tail
assert "\n" not in new, "the bullet must stay one line"
lines[hits[0]] = new
note.write_bytes(eol.join(lines).encode("utf-8"))
print(f"state bullet replaced: {len(old)} -> {len(new)} characters; {len(REPL)} tail replacements; eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'}; one bullet: {sum(1 for line in lines if line.startswith('- Current state after run'))}")
