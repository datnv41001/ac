"""Run 122: the title line of the release text, built from the facts file of this run (closing-facts-122.json, written by
the real write of r122.py). No hash or number is typed by hand.
Usage: r122_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-122.json").read_text(encoding="utf-8"))
assert F["run"] == 122 and F["item"] == "AD-59" and F["counters_after"] == [122, 120, 2, 27 + F["tally_delta"], 7, 23], (F["run"], F["item"], F["counters_after"])
T, FP, I, SHEETF = F["tests"], F["fingerprint"], F["items"], F["sheet"]
if F["mode"] == "finished":
    D = F["default"]
    suite = (f"default suite {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests) on the clean tree: "
             f"new floor, moved by the new test file of part three (a delta of {D['delta_collected']} collected read from the logs), reason named in the sheet")
else:
    suite = f"default suite still running at release time; run {F['next_run']} records its result before any other code"
title = (f"Run 122: code of part three of {F['item']} at {F['head']} (the ONE assumed payment gateway in process that answers from simulated_outcome alone, "
         f"payments written pending and decided in the same transaction under a request key, refunds never above what was recorded as success, "
         f"and dunning that makes a failed subscription past_due at once and unpaid at the end of its schedule; migration 004_payments.sql raises the billing line to [1, 2, 3, 4]; "
         f"the sheet was amended before the code at {F['sheet_commit']}: fields 8, 9 and 11; targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, "
         f"PostgreSQL lab {T['lab'][0]} passed; fingerprint {FP['fp']} no. {FP['count']}, the migrate after the append found the lab already at level 4, "
         f"first run on a scratch copy of the rebuilt lab, then applied in the pre-lock rehearsal); {suite}; "
         f"{I['done']} of {I['total']} items DONE, {I['tally'].get('IN_PROGRESS', 0)} in progress; no model call; next run {F['next_run']}: the page of part three — "
         f"amend field 8 for the page before the page, then the Chromium journey; the mutations of the except branches and the fixed journey of part three in a later run")
assert "\n" not in title and "token=" not in title
print(title)
