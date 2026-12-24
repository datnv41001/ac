"""Run 115: replace the «Current state» bullet of the project memory note (one long line) by the state after run 115: a new head
(run 115, AD-59 opened, review 14, self-inflicted overwrite of two model files, next run) followed by the kept tail of the old bullet
with five asserted replacements. Backups of the memory files are in $W/logs/memory-before-r115/.
Usage: r115_memory.py <memory dir>"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [n for n, line in enumerate(lines) if line.startswith("- Current state after run 114 (")]
assert len(hits) == 1, len(hits)
old = lines[hits[0]]
MARK = "(5) LESSONS OF THE TURN"
assert old.count(MARK) == 1 and len(old) > 15000, (old.count(MARK), len(old))
tail = old[old.index(MARK):]
HOW = "read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`"
assert HOW in old, "the reading instruction moved"
head = (
    "- Current state after run 115 (15/12/2026 23:15, HEAD `462654e`; compact line; " + HOW + "): RUN 115 (`AD-59a`, item `AD-59`) WROTE REVIEW 8 #14 AND OPENED AD-59 BY ITS SHEET: NO CODE, NO TEST, NO MODEL CALL. "
    "Records commit `462654e` (parent `33e1031`; 3 record documents; lock 23:14:13 -> 23:15:55 = 102 seconds; backup == HEAD; guard ok; token scan clean; spot check 25 ok, seeded copy 7 red). "
    "**AD-59 IS IN_PROGRESS (opened before any code)**: its 15-field sheet is in ledger section 8 after the sheet of AD-35 (field 10 697 characters, field 11 485: the caps 700/500 apply whole to a NEW sheet), 8 design decisions at the top of archive part B "
    "(`c.decision` inserts at the top: call it on the REVERSED list so the first decision reads on top; the rows of parts B and C are dated day-first, 15/12/2026, older rows ISO) and 3 sources at the top of part C (Stripe «Prorations», Stripe «How subscriptions work», GOV.UK VAT invoices; quotes fetched again by me). "
    "The sheet splits AD-59 into THREE SANDBOX PARTS — (1) assumed prices on the three sandbox plans, invoices with lines, tax as tenant data (`billing_tax_rates`), migration `migrations/billing/002_invoicing.sql` (versions `[1, 2]`), `tests/test_billing_invoicing.py`, a «Hóa đơn» section on `#/billing`; "
    "(2) a proration PREVIEW that writes nothing, `trial_days`/`trial_end`, a credit ledger (`003_balance.sql`); (3) an in-process sandbox payment port decided by `simulated_outcome` (no network, no secret), payments with request keys, refunds, a deterministic dunning schedule (`past_due` -> `unpaid`), provider events only through the webhook receiver of AD-56 (`004_payments.sql`) — "
    "and TWO PARTS THAT WAIT FOR THE OWNER: the `/operator/*` plan console (no operator identity exists in the app) and wiring the work gate into the real orchestration (frozen sources). Each part closes by a fixed acceptance journey written into field 10 when the part is made. "
    "Counters [115, 113, 2, 27, 0, 16]; items 62: DONE 25, OPEN 33, IN_PROGRESS 1 (AD-59), BLOCKED-OWNER 3 (AD-35, AD-49, AD-50). AD-60 was closed at L3 in lab in run 114 (documents `e432c6a`, records `33e1031`); last measures: default suite 1238/761/477/43 on `4161326`, full PostgreSQL suite 1229 passed, 3 known AD-44 failures, 6 skipped on `ec7f755` (run 113), lab journeys 37 files 49/3/4. "
    "Run 115 also REPAIRED one sentence of the ra-32 block of ledger section 9 (the 1212 minutes and the mean 38 belong to the 32 lock-holding runs 66..97; the 31 runs with progress hold 1148 minutes, mean 37). "
    "REVIEW 14 FACTS (window 107..114, all under AD-60): 299 minutes by the journal rows (302 from lock to release), mean 37, longest 78 (109), shortest 1 (114), 15 commits (2 code), 217 new helper scripts (176 in the window before), 63 dry runs of closing scripts, 0 model calls; the turn of run 114 stood 366 minutes BEFORE its lock and the gaps between runs ran up to 423 minutes. "
    "REVIEW 14 FINDINGS: (a) three record errors in eight runs (the schedule row of 107, the «Lịch» label of 98, the 5-cell journal row of 113) because `Closing` neither counts the cells of a row inserted into an archive table nor checks the schedule arithmetic — promised for run 116: put both into `run_close.py` (cell count per inserted row; review run + 8); "
    "(b) the «chars» keys of every review-facts file (review13, review14) are UTF-8 BYTES (`size()` encodes before `len`) and the reviews up to 13 called them characters: write bytes AND characters; "
    "(c) the numbers of a review need a SECOND script that shares no code with the first (`$W/tmp/r115_verify.py` -> `evidence/AD-59/verify-115.json` caught the unit, the per-commit versus net line count (341 versus 210 under `docs/`), and the shapes of the facts file). "
    "SELF-INFLICTED IN RUN 115: `$W/tmp/r106_lockcopy.py` refuses every item but AD-60, and `$W/tmp/r114_model.py` writes `AD-60u-model-*.txt` whatever the run is, so calling it at the head of the lock OVERWROTE the two model files of run 114 (values still 0; timestamps now of run 115; written into the journal row and «Lượt trước»). "
    "Rule: before a lock, copy every lock-phase tool with the label of the run inside (`r115_lockcopy.py`, `r115_model.py`) AND run them in the rehearsal; `r115_a.sh` still calls the two old tools. "
    "(1) OPEN RECORD DEFECT THAT NEEDS THE OWNER (unchanged): the journal row of run 113 in `docs/AMC-AUTO-DEV-ARCHIVE.md` (part F) has FIVE cells for six columns and STAYS SO: the guard `$W/tmp/r72_guard.py` requires the archive's numstat to start «0 removed» (the archive only gains lines), so run 114 added an ERRATUM ROW directly above it (order now: run 114, erratum, run 113); repairing the row itself needs the owner's permission to change one committed archive line. "
    "Never plan to edit a committed archive line; write an erratum row (`c.journal` twice: the erratum first, then the run's row). "
    "(2) Read-only agents of run 115: the ledger reader (Explore) read 475 wrapped lines (946709 tokens, 11 tool uses; its `metadata.json` is overwritten when the agent is resumed: copy it first); three remarks checked by command (`$W/tmp/r115_remarks.py`): review 9 explains its own early date (no defect), the 366-minute stall is right by two clock readings with seconds (no defect), the ra-32 sentence was real (repaired). "
    "Two general-purpose helpers: the billing inventory (`$W/tmp/r115-ad59-inventory.txt`: 6 routes, 4 model classes, 5 tables, 9 policies, 5 PostgreSQL triggers, 10 SQLite triggers, 5 test functions, 1 Chromium journey; no PSP, invoice, tax, refund, proration, dunning, trial, credit or `/operator/*` code; 5171624 tokens, 73 tool uses) and the facts script (`$W/tmp/r115_review_facts.py <repo> <W> <out> <own label>` -> `evidence/AD-60/review14-facts.json`; 2104986 tokens, 31 tool uses; I corrected its model-file regex (runs n..t print «after» in both files) and a trailing newline before use). "
    "(3) NEXT (run 116): take the lock as `AD-59` and write the CODE OF PART ONE per the sheet in section 8 — tests first (`tests/test_billing_invoicing.py` red on the old code), migration `migrations/billing/002_invoicing.sql`, `migrations/billing_contract.py` to `[1, 2]`, SQLite triggers in `install_sqlite_guards`, "
    "`auto_runtime_lock.py check` then `append --reason` BEFORE `auto_lab.py migrate`, the runtime fingerprint, the identifier inventory of every POST with an `_id` field, mutations on the lab, ruff, the default suite with AMC_TEST_PG unset; models `$W/tmp/r77.py` (code of an opened item) and `$W/tmp/r92.py` (first part of an item); the sheet's field 8 names the routes. Then the page of part one, parts two and three, then AD-61. Review 8 #15 at the head of run 123; ra 32 #4 at the head of run 131. "
    "(4) Tools of run 115 in `$W/tmp`: `r115.py <repo> <W> [--dry]` (review + item opening; sheet, decisions and sources in `r115_sheet.py`), `r115_a.sh` (lock, checks, dry run; replace its two old lock-phase tools before reuse), `r115_b.sh` (write, shape, guard `115 113 2 27 0 16 62 25`, messages, records commit, backup, release; `REHEARSAL=1` with `R=<clone> WS=<temporary W>`), `r115_messages.py records`, "
    "`r115_rehearse_setup.py` (temporary W `tmp/r115-w`: tools, public logs, a fictitious lock), `r115_rehearse.sh <n>`, `r115_rehearse_b.sh`, `r115_verify.py`, `r115_remarks.py`, `r115_rows.py` and `r115_rows2.py` (print the rows a run will edit, from HEAD), `r115_readsel.py` (the rendered-value parts of a reading copy), `r115_spotcheck.py <repo> <evidence dir> [--seeded]`, `r115_seeded.py`, `r115_tokenscan.py <repo> <W> <memory dir>`, `r115_evidence.py`, `r115_cut.py <file> <from> <to> <width>` (read long-lined scripts in ranges). "
    "Rehearsal of run 115: 17 dry runs before the lock (11 stopped on tool faults), whole part B on the clone (commit `019b84e` on the clone only), then 3 dry runs under the lock (the first stopped on a missing model file). "
)
REPL = [
    ("Spot check of the committed records: 43 ok, 0 red (seeded copies: 5 red = the five checks fed by four seeds). Counters now 114 with the lock, 112 with progress, 2 failed (runs 71 and 98), 27 without the lock, 7 since review 13, 15 since ra 32 #3.",
     "Counters now 115 with the lock, 113 with progress, 2 failed (runs 71 and 98), 27 without the lock, 0 since review 14, 16 since ra 32 #3."),
    ("Review findings to carry: review 13 (window 99 to 106, numbers by script):",
     "Review findings to carry: review 14 (window 107 to 114, numbers by one script and checked by a second): 299 minutes over eight runs, mean 37, 302 minutes of lock inside a 16.3-hour clock window (one 366-minute stall before a lock, gaps up to 423 minutes), 217 new helper scripts, 63 dry runs of the closing scripts, two code runs against six documentation and measuring runs for one item; review 13 (window 99 to 106, numbers by script):"),
    ("items 62, DONE 24. Owner decisions still open:", "items 62, DONE 25, IN_PROGRESS 1 (AD-59). Owner decisions still open:"),
    ("gives 1212 minutes over 31 runs as «trung bình 38» (39,1 by division; maybe 32 runs were meant).",
     "gives 1212 minutes over 31 runs as «trung bình 38» (39,1 by division; resolved at run 115: 1212 is the total of the 32 lock-holding runs, run 71 with 64 minutes included; the sentence of ledger section 9 was repaired by a checked swap, the archive text of run 98 stays)."),
    ("the limits and prices of real plans;", "the limits, prices and refund policy of real plans, and the scope of the `/operator/*` console with an operator identity (asked again by AD-59 at run 115);"),
]
for a, b in REPL:
    assert tail.count(a) == 1, (a[:60], tail.count(a))
    tail = tail.replace(a, b)
new = head + tail
assert "\n" not in new, "the bullet must stay one line"
assert new.count("  ") == old.count("  "), (new.count("  "), old.count("  "))
lines[hits[0]] = new
note.write_bytes(eol.join(lines).encode("utf-8"))
print(f"state bullet replaced: {len(old)} -> {len(new)} characters; five tail replacements; eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'}")
