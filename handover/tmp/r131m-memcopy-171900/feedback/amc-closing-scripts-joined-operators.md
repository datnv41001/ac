---
name: amc-closing-scripts-joined-operators
description: AMC closing scripts — inserting `+ X +` into a chain of adjacent
  f-strings followed by `+ (cond)` yields a unary plus on a str; a row prefix
  may match two ledger rows so scope sheet edits to the item's heading; inline
  `python -c` regex checks are mangled by the shell
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Run 118 (AMC), faults met while patching a closing script `r118.py` written by an agent, each costing one rehearsal pass (about 90 seconds):

- **Operator chain.** A row built as `f"a" f"b" + (x if c else y) + Z` — inserting `+ NOTE +` before the `+ (x …)` line gives `NOTE + + (…)`: "bad operand type for unary +: 'str'". End an inserted chain link without its trailing `+`.
- **Row prefix not unique.** `c.swap("| 15. Stop, rollback, handoff |", …)` found two rows in the ledger (`AssertionError: (prefix, 2)`): closed sheets share field labels. Find the row by index inside the item's sheet (`start`..`end` of the heading) and replace in `c.rows[i]` after updating `c.trusted`.
- **Caps count the whole growth.** Field 10 with the acceptance journey came to 736 characters against the 700 cap of review 12; measure the rendered string in the script (`len(FIELD10) <= 700`) before the write, with realistic time and hash widths.
- **Regexes over mutant lines.** A meaning may contain parentheses («…database function (55000) is no longer…»): `\([^)]*\)` stops early; use `\(\w+, .*?\): KILLED`.
- **A check that quotes a repaired phrase.** "The phrase must be gone from the ledger" goes red on the «Lượt trước» row that QUOTES the repair; exclude that row (same lesson as run 117's spot check).
- **Inline `python -c` lies about regexes.** A one-liner in double quotes reported 1 match where a script file found 10 (backslashes eaten); test regexes from a file.
- **Seeds of a spot check need their own rehearsal.** Seed 4 planted its fault with the NEW floor's time where the «Trước đó» link names the OLD head; seed 5 doubled a clause no check counted. Run all six seeds on the rehearsal clone before the lock.

Run 120 (after the dry run under the lock): the spot check demanded a «collected 1270 items» line in the default-suite log — a real `pytest -q` log of runs 119 and 120 has none; the rehearsal was green only because its PLACEHOLDER log carried the line. **How to apply:** a check that reads a log is proven against a REAL log of an earlier run (`logs/<previous label>-default-1.log`), not against the rehearsal's placeholder; check the collected count as passed + skipped. My fix went through a Bash heredoc: the shell tool ate one escape level, `"\n"` became a real newline inside a string literal, and the first replacement was written past the closing parenthesis of the check (IndentationError) — write such patches with the Write tool as a script file.

**Why:** each fault passes `bash -n` and compile, and shows only when the dry run reaches that line.

**How to apply:** after any patch of a closing script run a whole rehearsal pass (dry + real write on the clone + spot check + six seeds + phrase count) before taking the lock; read the patched passages rendered in the preview, not only in source. Related: [[amc-closing-library-gotchas]], [[amc-read-the-preview-not-only-the-lint]], [[amc-rehearse-before-lock]].

Run 131 (2026-12-18), two more faults of adjacent literals:
- **A method on the closing brace of a run of adjacent f-strings hits the whole run.** `f"…" f"…" f"…{x:,} tokens".replace(",", " ")` replaced EVERY comma of all three literals («66 ok 0 red», «labels summary-lines tools»). Compute the value apart (`SUBT = f"{…:,}".replace(…)`), as the `sp()` helpers do. A driver rehearsal read the written line and showed it.
- **Same-name helpers and variables.** A new `sec(value)` (seconds as text) shadowed the existing `sec(t)` (HH:MM:SS → seconds); a file-name variable `NEW` shadowed a floor variable `NEW`. After adding a name, grep the tool for it before the first run.
- **A file edited through a patch script is «modified since read» for the Edit tool** — keep to file-based patch scripts (short anchors: a sentence split over two f-string lines makes a long anchor miss).
- **Do not pass the tmp dir where W is expected**: the tool stopped on a missing facts file before writing anything — an early stop is the designed behaviour of reading everything first.

Clauses moved from the index line on 2026-12-17:
- a sheet field prefix matches two ledger rows (scope to the heading)
- measure field 10's growth (cap 700)
- regexes over mutant lines cross inner parentheses
- a check that quotes a repaired phrase goes red on the repair note
- inline `python -c` mangles regexes
- rehearse all six spot-check seeds
- run 120: a log-reading check is proven against a REAL earlier log (the real `pytest -q` log has no «collected» line
- only the placeholder had), and a patch through a Bash heredoc loses one escape level (`"\n"` became a newline) — write patch scripts with the Write tool
