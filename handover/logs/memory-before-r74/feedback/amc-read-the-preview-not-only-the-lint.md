---
name: amc-read-the-preview-not-only-the-lint
description: AMC closing scripts — a lint-clean dry run is not proof; read the
  changed lines of the preview first (a dict repr, a pasted scratch-run time and
  a missing separator all passed the lint in run 62)
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

Before writing AMC records for real, print the new ledger and archive lines of the dry-run preview (head and tail for rows over about 1500 characters; whole new archive lines) and read them. Do not rely on `Closing.write()` reporting `problems 0`.

**Why:** In run 62 (2026-12-13) the lint passed while the preview held `{'day': …}` where a date belonged (a dict used instead of `DAY['day']`), the time `00:58` of a scratch run pasted into a ledger row (the `new` text of a swap was not updated when its `old` text was), and a row that read `… của AD-05 Đóng ở mức …` because the replaced end left no separator. None of these is a number the lint does not know. The closing of run 61 needed thirteen dry runs for the same family of mistakes (table shapes and anchors assumed instead of read). This is my own reading of two runs, not a correction from the user.

**How to apply:** try the anchors on the previous run's facts in a scratch mode first (`$W/tmp/r62.py --dry --test` reads `$W/tmp/r62-test-evidence/full-run.json`), then build the view with a script (`$W/tmp/r62_view.py <repo> <preview> <out>`), read it, and only then write. `c.tail(prefix, old, new)` takes the end of the row without the final pipe and keeps the space before it; prefer `c.swap` with the whole `| STATUS |` text when the join matters. When a swap's `old` text starts taking its values from the file (a captured time), check that its `new` text does too. Put every helper in a script file and compile it before running: `grep` or `python -c` with Vietnamese letters or `\u` escapes on the Git Bash command line silently matches nothing, and inline scripts with nested quotes fail to parse. Related: [[derive-counters-and-silent-checks]], [[amc-project-location-and-env-caveats]].

**Added in run 70 (2026-12-13):** the lint passed a dry run whose checkpoint had lost its whole list of model tools (a `{NEW_MODELS}` placeholder dropped while rewriting), a measure row that said two variants "stayed green" where the probe log's "2 failed" meant one real red plus one stayed-green, and a sheet field pushed to 1800 characters. All three were found by reading the wrapped preview (`r42_wrap_generic.py <preview> <out> 900`, then the Read tool), none by `problems 0`. Read every new line again after each fix, not only the first clean dry run.

**Added in run 65 (2026-12-13):** the lint does not count table cells. `c.decision(...)` and `c.measure(...)` accept any number of cells, so count them in the script (`line.count(" | ") == 5` for a six-cell decision row) — run 65 wrote a seven-cell decision row that the lint and the dry runs passed; only a read-back spot check of the written files (`$W/tmp/r65_spotcheck.py <repo> <W> <run>`) caught it. Make that read-back part of every closing. Two more tool facts: `run_guard.py` only accepts the ledger, archive, lessons and a few docs as uncommitted changes, so commit module docs (`docs/IMPLEMENTATION_STATUS.md`, `docs/PR9-TRACEABILITY.md`) in their own commit before the guard; and never write a fix script through a Git Bash heredoc (backslashes were mangled) — use the Write tool.
