"""Run 116: replace the «Current state» bullet of the project memory note (one long line) by the state after run 116: a new head
(run 116, part one of AD-59 coded, the red lab arms, the repairs of the ledger read, next run, tools, lessons) followed by the
kept tail of the old bullet from «(5) LESSONS OF THE TURN» with asserted replacements. Backups: $W/logs/memory-before-r116/.
Usage: r116_memory.py <memory dir>"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
note = MEM / "amc-project-location-and-env-caveats.md"
raw = note.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
lines = raw.decode("utf-8").split(eol)
hits = [n for n, line in enumerate(lines) if line.startswith("- Current state after run 115 (")]
assert len(hits) == 1, len(hits)
old = lines[hits[0]]
MARK = "(5) LESSONS OF THE TURN"
assert old.count(MARK) == 1 and len(old) > 15000, (old.count(MARK), len(old))
tail = old[old.index(MARK):]
HOW = "read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then `$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`"
assert HOW in old, "the reading instruction moved"
head = (
    "- Current state after run 116 (16/12/2026 00:31, HEAD `a41a73b`; compact line; " + HOW + "): RUN 116 (`AD-59b`, item `AD-59`) WROTE THE CODE OF PART ONE OF AD-59 ON LOCAL `main`; NO MODEL CALL. "
    "Commits: `c42ed19` (sheet amended before the code: the two tax-rate routes into field 8), `b9b207c` (item, 9 files), `a41a73b` (records: ledger 20 lines, archive +7, lesson 164). "
    "Lock 2026-12-16 00:13:35 -> 00:30:49 (1034 seconds); backup == HEAD; guard ok; token scan clean; spot check 33 ok, six seeded faults each caught. "
    "**AD-59 STAYS IN_PROGRESS**: part one has its code — migration `migrations/billing/002_invoicing.sql` (billing line `[1, 2]`: assumed prices 199000/799000/2990000 minor units on the three sandbox plans, `billing_tax_rates`, `billing_invoices`, `billing_invoice_lines`; row security enabled and forced, owner policies `TO CURRENT_USER`, four SECURITY DEFINER functions, an UPDATE trigger that keeps the tax law and `issued_by = the user of the session` for raw SQL too), "
    "`app/billing_invoicing.py` (six routes under `/api/tenants/<tenant_id>/billing`: GET and POST `/tax-rates`, GET `/invoices` (opens the draft of every period first), GET `/invoices/{invoice_id}`, POST `/invoices/{invoice_id}/issue`, POST `/invoices/{invoice_id}/void`), SQLite guards in `app/billing_models.py`, `tests/test_billing_invoicing.py` (8 functions). "
    "NOT made: the page of part one (`#/billing`, a «Hóa đơn» section), the mutations of the `except` branches of the three writing routes. "
    "Floor now 1253/769/484/43 on `b9b207c` (the default suite took 7 minutes 26 seconds on an idle machine); targeted tests SQLite 13 passed 11 skipped, PostgreSQL lab 24 passed. "
    "Runtime fingerprint no. 218 = `ca75c9b93a41` (APPROVED); the draft `3e8192b739de` no. 217 was recorded first: the lab arm found a PL/pgSQL variable named like a column in `invoice_open_draft`, the draft objects of version 2 were removed from the lab (`$W/tmp/r116_reinstall.py`), the fingerprint was recorded and the lab migrated a second time; the lab now runs the billing line at level 2. "
    "Counters [116, 114, 2, 27, 1, 17]; items 62: DONE 25, OPEN 33, IN_PROGRESS 1 (AD-59), BLOCKED-OWNER 3 (AD-35, AD-49, AD-50). Review 8 #15 at the head of run 123; ra 32 #4 at run 131. "
    "Run 116 also made three repairs asked by the full read of the ledger (clauses of the checkpoint that stood twice written once, orphan marker «(4)» removed; the stale «Sau M2: M3 … Ghi tiêu chí vào đây» sentence of section 9; an ERRATUM ROW above the journal of the archive: review 14 named run 109 alone as the longest hold, run 113 tied it at 78 minutes) and kept the promise of review 14: `run_close.py` counts the cells of every row inserted into an archive table and checks the schedule row in `write()` (`$W/tmp/r116_libcheck.py`: 11 checks). "
    "Agents of run 116 on scratch clones (copy each `metadata.json` the moment the agent finishes): ledger reader 501 wrapped lines (438131 tokens, 10 tool uses; six remarks, three real and repaired, three known or locked), code agent (34063607 tokens, 188 tool uses; my review asked six changes A-F, recorded in `tmp/r116-code-report.txt`), records agent (31778278 tokens, 185 tool uses; I patched its script seven times, each rehearsed). "
    "(1) OPEN RECORD DEFECTS THAT NEED THE OWNER (unchanged plus one): the journal row of run 113 in archive part F has five cells for six columns (run 114 put an erratum row above it; now the erratum of run 116 sits on top, then run 116, the erratum of 114, run 113) — never plan to edit a committed archive line, write an erratum row; the four-cell blocker row of section 11; the wording «ghi ở lượt» with a time; "
    "the closed sheet of AD-34 says «10 brief đóng băng của WF-03» where the sheet of AD-35 splits ten briefs into five frozen and five holdout (a locked result: reported, not edited). "
    "(3) NEXT (run 117): take the lock as `AD-59` and draw the PAGE OF PART ONE on `#/billing` (a «Hóa đơn» section for the tenant owner: viewer reads, editor has no action; prices carry the label «giá giả định») with a new step in `tests/browser_billing.py` (import the `client` fixture of `tests/browser_c3_content_gate.py`), then measure the mutations of the `except` branches of the three writing routes on the lab, then part two (`003_balance.sql`: proration preview, trial, credits) and part three (`004_payments.sql`) per the sheet in section 8; "
    "models `$W/tmp/r78.py` (page-only run of an opened item), `$W/tmp/r116.py` (code run of an opened part with a migration, one or two fingerprints), `$W/tmp/r81.py`; the guard of a run that changes no item status: `117 115 2 27 2 18 62 25`. "
    "(4) Tools of run 116 in `$W/tmp`, the label a parameter where it can be: `r116_lockcopy.py <lock> <copy> <item>`, `r116_model.py <W> <before|after> <label>` (the «after» measure must exist before the first dry run), `r116_a.sh` (lock, checks, sheet commit, item copy, SQLite tests; `REHEARSAL=1 R=<clone> WS=<temp W> SRC=<folder>`), `r116_lab.sh` (fingerprint check and append, migrate, lab arm, read-back by `r116_labversions.py`), `r116_second.sh` and `r116_third.sh` (the passes after a red lab arm: the logs of the earlier pass are kept under other names), `r116_commit.sh` (ruff, item commit), `r116_default.sh` (default suite; `EXTRA=-rfs`, `R=`/`L=`/`LB=` for a rehearsal on a copy), "
    "`r116_c.sh` (after-measure, write, shape, guard `116 114 2 27 1 17 62 25`, messages, records commit, backup, title by `r116_title.py`, release; `REHEARSAL=1`, `MODE=running`), `r116.py <repo> <W> [--dry] [--suite-running]` (calls `r116_fixes.py`: dedupe of the checkpoint, repair of the M3 sentence, erratum row), `r116_rehearse.sh <finished|running>` (`DRAFT=1`: the two-fingerprint shape), `r116_cmp.py <rehearsal preview> <real preview> <out>` (masks hashes, dates and numbers; 0 differing lines this run), `r116_spans2.py` and `r116_spans3.py` (rows to read), `r116_spotcheck.py <repo> <W> [--seed=1..6]`, `r116_tokenscan.py`, `r116_evidence.py`, `r116_stub_setup.py`. "
    "Evidence: `$W/evidence/AD-59/` (78 files; run 116: `closing-facts-116.json`, `summary-lines-116.txt`, `hashes-116.txt`, `labels-116.txt`, the red lab logs kept). "
    "LESSONS OF RUN 116: (a) the SQLite arm never runs PL/pgSQL: before the lock, check every DECLARE of a new function against the column names of the tables it reads (`id` and `number` in `invoice_open_draft` gave «column reference is ambiguous», 500 on six lab tests); prefix variables and qualify columns; "
    "(b) a raw-SQL negative expects the SQLSTATE of the FIRST check of a trigger (55000 when the version does not step), and a startup-gate test that rewrites a version must name its row (`WHERE version = 1`) once the table holds two rows; "
    "(c) a full-suite rehearsal on a copy of the code clone needs the fingerprint recorded in the copy first (six `test_adapter_fingerprint` tests are red while it is not: expected) and gave the exact expected floor before the lock; "
    "(d) measure the gap to the previous release between DATES (the lock fell on the day after) and label a write time with the day of the write; "
    "(e) a count in an agent's report is a claim (the code report said nine SQLite guards: the diff has seven); (f) under the lock my patch scripts failed several times on small faults (an over-strict check, a lost indentation, a missing variable, a broken string literal, a count typed by hand in a spot check): compile and run every patch on the clone before the lock, also the ones written for faults the lab found. "
)
REPL = [
    ("Counters now 115 with the lock, 113 with progress, 2 failed (runs 71 and 98), 27 without the lock, 0 since review 14, 16 since ra 32 #3.",
     "Counters now 116 with the lock, 114 with progress, 2 failed (runs 71 and 98), 27 without the lock, 1 since review 14, 17 since ra 32 #3."),
    ("Review findings to carry: review 14 (window 107 to 114, numbers by one script and checked by a second):",
     "Review findings to carry: review 14 (window 107 to 114, numbers by one script and checked by a second; run 116 added an erratum row above the journal because the review named run 109 alone as the longest hold — run 113 tied it at 78 minutes):"),
    ("`r81.py` (sheet amended before code),",
     "`r81.py` (sheet amended before code), `r116.py` (code run of an opened part with a migration: one or two fingerprints, `r116_fixes.py` for repairs a ledger read asks),"),
    ("Stale rows reported and NOT edited: AD-52 is OPEN while the whole item waits for the owner;",
     "Stale rows reported and NOT edited: AD-52 is OPEN while the whole item waits for the owner; the closed sheet of AD-34 says «10 brief đóng băng của WF-03» where the sheet of AD-35 has five frozen and five holdout briefs (run 116: a locked result);"),
    ("the limits, prices and refund policy of real plans, and the scope of the `/operator/*` console with an operator identity (asked again by AD-59 at run 115);",
     "the limits, prices and refund policy of real plans, and the scope of the `/operator/*` console with an operator identity (asked again by AD-59 at run 115; the assumed prices and the tax-as-data model of part one were written in run 116 without them);"),
]
for a, b in REPL:
    assert tail.count(a) == 1, (a[:60], tail.count(a))
    tail = tail.replace(a, b)
new = head + tail
assert "\n" not in new, "the bullet must stay one line"
lines[hits[0]] = new
note.write_bytes(eol.join(lines).encode("utf-8"))
first = next(line for line in new.split(". ") if line.startswith("- Current state after run"))
print(f"state bullet replaced: {len(old)} -> {len(new)} characters; {len(REPL)} tail replacements; eol {'CRLF' if eol == chr(13) + chr(10) else 'LF'}; one bullet: {sum(1 for line in lines if line.startswith('- Current state after run'))}")
