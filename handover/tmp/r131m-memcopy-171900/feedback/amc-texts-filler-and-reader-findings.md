---
name: amc-texts-filler-and-reader-findings
description: AMC review/rà-32 texts go through a placeholder filler — use
  positive indexes only (a filler read `[-1]` as `[1]`), keep every digit inside
  a placeholder/backticks/lint shape, and verify a reader agent's
  "inconsistency" against the logs before asking for an erratum (run 131)
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Lessons of preparing AMC run 131 (18/12/2026, review 8 no. 16 + ra 32 no. 4 + tests-and-mutations of AD-61 part one), all before the lock.

- **The filler's negative index was read as positive.** `r131_review_text.py::resolve` used the regex `(?:\[-?(\d+)\])?`: the minus stands outside the capture group, so `{r.window[-1]}` silently resolved to the SECOND element (proved by command: 124 instead of 130) while the docstring said «negative indexes allowed».
- **The filler accepts digits outside a placeholder only inside backticks or a lint shape** (dates, times, hashes, «review 8», «rà 32», «mục 9», identifier codes such as `SAA-05` / `G-9`); paths are at most TWO segments each optionally indexed, so nested facts (`process_per_run.130.token_scan_files`, `diff_by_area.code.files`) cannot be addressed — ask the facts agent for flat keys. Decimal values printed in a Vietnamese text must be string keys with a comma («16,4»).
- **A reader agent's finding is a suspicion until checked against the logs.** The reader of run 131 reported the part D label «04:56 đến 05:59» of the run-128 measurement as contradicting the ledger's «05:47»; I forwarded it as an erratum before checking. The logs showed the part D label spans BOTH arms (the journeys arm ended 05:59:29) and the ledger names the PostgreSQL arm alone: both right. Retracted at 13:09 before it reached the ledger.
- **Typing a time into a message header or note went wrong three times** (13:05, 13:08, 13:10 written ahead of the clock): build every time stamp from `date` in the same command that writes it.

- **Typed parenthetical claims fail the command check too:** «cả tám dòng nhật ký ghi Không gọi mô hình» was false for the rows of runs 129 and 130 (six of eight carry the phrase), and «các phần của AD-61 phụ thuộc G-10» contradicted the sheet (G-10 is only about item order). Proofread the FILLED text with real numbers (a proofreading copy with the closing keys shown as `⟨name⟩`), and check every typed «all N rows say …» and every «depends on X» against the rows / the sheet by command.
- The filler refuses a preview that contains a typed run number in the heading (a digit no shape covers) and cannot fill `{c.*}` before the closing namespace exists: proofread with an own filler, not with the agent's.

- **The declared read minute of a hash snapshot is a time too:** I typed «13:21» for a reading done at 13:20; take the minute from `date` into the tool argument, never from the hand (a typed-ahead minute is harmless for the mtime rule but is still a false record).

**Why:** a wrong filled number passes every rehearsal (the script runs fine on a wrong value), and an erratum row that is itself wrong cannot be removed from the archive, which only gains lines.

**How to apply:**
- In the texts file use explicit POSITIVE indexes (`{r.window[7]}` for the last of eight), run a mapper that resolves every placeholder against the real facts JSON with the filler's own path rule before handing the file over, and test any filler's negative index on a list of three or more elements.
- Write the texts as drafts under an `r1xxm-` name and copy to the contract name (`r1xx-texts.json`) only when every placeholder resolves: the records agent may read the contract name the moment it exists.
- Before sending a correction of a committed record, read the named lines AND the underlying logs (`head -n 1`, `tail -n 3` of the measurement log) by command; if both labels hold in their own scope, say so in the review text instead of adding an erratum.
- The Edit tool refuses a file that a script changed after the last Read; apply such text corrections with an exact-match patch script (count == 1 assertions) instead of re-reading a long draft.

Related: [[amc-review-records-tools-in-parallel]], [[derive-counters-and-silent-checks]], [[amc-ledger-full-read-in-heavy-context]], [[amc-run-preparation-pitfalls]].
