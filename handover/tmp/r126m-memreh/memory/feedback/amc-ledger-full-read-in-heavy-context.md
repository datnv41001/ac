---
name: amc-ledger-full-read-in-heavy-context
description: AMC loop — the ledger must be read in full every run; when the
  context is too heavy for a direct read, delegate the full read to a read-only
  subagent, verify by delta, and never copy hashes from its digest
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

The automation prompt requires `docs/AMC-AUTO-DEV-LEDGER.md` to be read in full before anything else in each run (about 448 wrapped lines, 256 KB — roughly half a context). When my own context cannot hold that (runs 54–56, 2026-12-12), do this instead of silently skipping:

1. Prove identity with `r43_ledger_delta.py <repo> <HEAD>` (expected `removed 0 | added 0`) and read verbatim the rows that will be edited (their joins in the preview).
2. Wrap the ledger (`$W/tmp/r42_wrap.py <ledger> <out>`) and launch a read-only subagent (`general-purpose`, told to use only Read, no writes, no git, never print `.env`/`run-begin.out`) to read all lines in offset/limit chunks and report: read proof, rules for a run, section 0 counters, item statuses, the AD-05 sheet's standing requirements, the M3 criteria, owner decisions, blockers, and any contradiction with the plan. It took about 5 minutes and ran in parallel with the pre-lock checks; the lock was taken before it finished and repo edits began only after cheap read-only prep.
3. Say in the report exactly how the ledger was read (by a subagent, delta-verified), as a limit.

**Why:** run 54 skipped the full read with only a delta (reported as a limit); runs 55–56 showed the subagent read is affordable and caught extra conditions (ruff over `app tests migrations scripts`, the «Khi đóng một milestone» paragraph required when closing M3).

**How to apply:**
- The subagent's digest is second-hand: in run 56 it mistyped one commit hash (`0b1dd1f` for `0b6dd1f`). Take hashes, anchors and numbers only from the file or tool output ([[never-hand-transcribe-hashes]]).
- In a fresh context read directly instead; the project note's NEXT block says which.
- Do not read the agent's output file or poll it; wait for its notification while doing read-only work (a background `sleep 50` keeps the turn alive without ending it with the lock held).

**Run 98 (2026-12-14) — the cost of going idle while the subagent reads:** the ledger had grown to 490 wrapped lines / 281 KB. The subagent was launched after the lock was taken, the main context then only wrote small scripts and ended its tool work waiting for it; the turn resumed 145 minutes later (clock 18:55:39 → 21:21:21) with seven queued scheduled activations, the lock was 149 minutes old and 156 at the release — past the two-hour limit. Result: a failed run (counters 98 / 96 / 2 / 27) and both due reviews (review 8 #12, rà 32 #3) lost to the next run. Subagent facts: its own duration was 8.5 minutes, its full-read report used ~600k tokens and was reliable (verbatim rows, a list of 12 stale places), but three stale-row claims of an earlier summary did not hold.

**How to apply (from run 98):**
- Launch the reader BEFORE taking the lock, or keep doing foreground work (facts by script, drafts) until its notification arrives; read `date` the moment it returns; lock over 60 minutes → close at once with `$W/tmp/r98.py` (the short failed-run closing: counters, «Lịch», «Lượt trước», next-work rows, checkpoint, one journal row, one lesson; about 7 minutes from resumption to release).
- Ask the reader for verbatim rows and a stale-row list with snippets; when a review is due, collect its facts first (`r98_review_facts.py`: minutes per run from the archive journal rows, Git lines by area, model calls) so a lost run does not lose them.
- The number of activations that arrived while stalled is read from the prompts of the turn, not measured by a tool — say so in the record.

**Run 99 (2026-12-14) — the shape that works:** the reader (general-purpose, 490 wrapped lines in 60-line chunks) was launched right after the lock; the main context kept working in the foreground (printed every row it would change by script, wrote the closing script, read `date` at every step) and never ended a step without a next action. The agent returned when the lock was 5 minutes old (269 s, 9 tool uses, ~130k tokens); its findings were folded in and the lock was released after 28 minutes. Its report asked for safety, counters, item statuses and stale text with verbatim rows; three of the eight stale rows fixed in that run came from it, and each was printed again by script in the main context before the swap. Say in the record that the main context did not read the whole ledger itself.

Related: [[amc-project-location-and-env-caveats]], [[amc-read-a-valid-caller-first]], [[amc-schedule-arrivals-stall-a-running-turn]].

Run 105: the reader was an Explore agent. It has no Write tool, so its report came inline in its final answer; the main session saved it verbatim (`$W/tmp/r105-ledger-read.txt`: 502 wrapped lines, 420369 tokens, 13 tool uses, 426 s). It found a defect of the run before that the closing checks and the spot check of that run had passed: a doubled phrase in two rows. Ask the reader for repeated words inside one sentence, not only for stale rows.

Run 106: an Explore reader again (503 wrapped lines, 265056 tokens, 9 tool uses, 463 s); asking it for the handoff text verbatim (section F) replaced printing most anchors. Its findings about one run carrying three time labels (lock, suite end, write) and about opening times that differ between section 7 and the run table are a wording class to report, not to fix in a hurry.

Run 107: an Explore reader again (507 wrapped lines, 360029 tokens, 9 tool uses, 451 s; the lock was 7 minutes old when it answered). Working in the foreground beside the reader was safe: the review facts, the facts script, the anchors and the first dry runs were done before the answer arrived. Three of its findings were checked by command before use; one did not hold as stated (4/6 and 6/6 mutations are both right, dated runs 94 and 95).

Run 108: an Explore reader again (509 wrapped lines, 192341 tokens, 9 tool uses, 304 s; the lock was 5 minutes old when it answered). Of its three findings, one held («Lịch»: 105 for 106, repaired), one did not hold as stated (the «wrong minute» of the last fingerprint: the registry file's time 03:10:25 and the journal row of run 103, 03:04 to 03:32, refute it), one held and was left (a blocker row with 4 cells for 5 columns). Its quote of an anchor dropped the word «của» (the anchor assert caught it). A scheduled arrival fired at 07:32:23 (CronList lastRunAt), 90 seconds after the release, while the post-release work was still running: release before the next arrival, and write the memory state bullet FIRST in the post-release.

Run 109: an Explore reader again (510 wrapped lines; the lock was 11 minutes old when it answered). Six findings, checked by command before use: one held and was repaired («Lịch» names run 98 by its lock time 18:51 among write times: the journal row says 18:51 to 21:27); three were not errors (hours in the «Trước đó» segments of «Sàn test» are suite run hours; two section-10 lines have their superseding lines; «509 dòng bọc» is the previous run's own measurement — count the lines like the reader does, interior empty lines kept, or the count comes out 431); two were known and left. The reader's explanation of «509» (a row edited after the read) was a claim: the fact is the previous run's reader report, which starts with «LINES READ: 509».


**Run 118.** The reader caught two defects of run 117's records that no spot check had seen: «bốn đường ghi của phần một» in three rows while `app/billing_invoicing.py` has three `POST` routes, and a handoff sentence in «Việc kế» that had dropped the journey step its two siblings name. It also widened a flagged defect (ten 4-cell risk rows after the blocker row, the ledger admitted one). **How to apply:** verify each reported count by command, repair it in the same run where the row is rewritten anyway (count the routes in the script: `c.fact(writing_routes=…)`), and name the repair in «Lượt trước»; never increment a count by hand in a new sentence (revert to the unchanged sentence when the number cannot be derived).

Clauses moved from the index line on 2026-12-17:
- when the context cannot hold it, a read-only subagent reads all 448 wrapped lines while I prove identity by delta and read the rows to edit
- report it as a limit
- never copy hashes from the digest (it mistyped one)
- working in the foreground beside the reader is safe (run 99: agent back at lock age 5 minutes, lock released after 28 minutes), only waiting for it idle is not
- run 105: an Explore reader has no Write tool (its report is inline: save it verbatim) and caught a doubled phrase the spot check had passed (ask for repeated words)
- run 106: ask the reader for the handoff text verbatim
- one run carrying three time labels is a wording class to report
- run 118: the reader caught a wrong count the previous records wrote — verify by command and repair in the same run
