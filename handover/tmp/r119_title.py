"""Run 119: the title line of the release text, built from the facts file of this run (closing-facts-119.json, written by
the real write of r119.py). No hash or number is typed by hand.
Usage: r119_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-119.json").read_text(encoding="utf-8"))
assert F["run"] == 119 and F["item"] == "AD-59" and F["counters_after"] == [119, 117, 2, 27, 4, 20], (F["run"], F["item"], F["counters_after"])
T, FP, I, SHEETF = F["tests"], F["fingerprint"], F["items"], F["sheet"]
if F["mode"] == "finished":
    D = F["default"]
    suite = (f"default suite {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests) on the clean tree: "
             f"new floor, moved by the new test file of part two (a delta of {D['delta_collected']} collected read from the logs), reason named in the sheet")
else:
    suite = f"default suite still running at release time; run {F['next_run']} records its result before any other code"
title = (f"Run 119: code of part two of {F['item']} at {F['head']} (the proration preview that writes nothing, the trial of 0 to 30 days that opens no invoice, "
         f"and the append-only credits ledger of one tenant with the order rule; migration 003_balance.sql raises the billing line to [1, 2, 3]; "
         f"the sheet was amended before the code at {F['sheet_commit']}: fields 8, 9 and 11; targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, "
         f"PostgreSQL lab {T['lab'][0]} passed; fingerprint {FP['fp']} no. {FP['count']}, the migrate after the append found the lab already at level 3, "
         f"first applied in the pre-lock rehearsal); {suite}; "
         f"{I['done']} of {I['total']} items DONE, {I['tally'].get('IN_PROGRESS', 0)} in progress; no model call; next run {F['next_run']}: the page of part two — "
         f"amend field 8 for the page before the page, then the Chromium journey; the mutations of the except branches and the fixed journey of part two in a later run, then part three")
assert "\n" not in title and "token=" not in title
print(title)
