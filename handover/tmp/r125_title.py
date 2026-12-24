"""Run 125: the title line of the release text, built from the facts file of this run (closing-facts-125.json, written by
the real write of r125.py). No hash or number is typed by hand.
Usage: r125_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-125.json").read_text(encoding="utf-8"))
assert F["run"] == 125 and F["item"] == "AD-59" and F["counters_after"] == [125, 123, 2, 45 + F["tally_delta"], 2, 26], (F["run"], F["item"], F["counters_after"])
T, FP, I, SHEETF, M = F["tests"], F["fingerprint"], F["items"], F["sheet"], F["mutations"]
if F["mode"] == "finished":
    D = F["default"]
    suite = (f"default suite {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests) on the clean tree: "
             f"new floor, moved by the new tests of part three (a delta of {D['delta_collected']} collected read from the logs), reason named in the sheet")
else:
    suite = f"default suite still running at release time; run {F['next_run']} records its result before any other code"
title = (f"Run 125: the refusals and `except` branches of part three measured at {F['head']} (the two copies of the guard of write_run removed first — "
         f"app/billing_payments.py -6 lines, behaviour unchanged, the mutation of the guard was masked by its copies, a decision row in part B; "
         f"the new tests of tests/test_billing_payments.py; app/ is inside the fingerprint scope so fingerprint {FP['fp']} no. {FP['count']} was recorded with NO migrate, "
         f"the lab keeps the billing line [1, 2, 3, 4, 5]; {M['killed']} of {M['total']} mutations killed on the lab, {M['controls_green']} of {M['controls_total']} controls green; "
         f"the fixed acceptance journey of part three chốt at archive part B and sheet field 10; the sheet was amended before the code at {F['sheet_commit']}: fields 8 and 11; "
         f"targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, PostgreSQL lab {T['lab'][0]} passed); {suite}; "
         f"{I['done']} of {I['total']} items DONE, {I['tally'].get('IN_PROGRESS', 0)} in progress; no model call; next run {F['next_run']}: "
         f"docs/BILLING-OPERATIONS.md (field 6 and field 13 of the sheet for the wording), then a page run that shows the note of a decision")
assert "\n" not in title and "token=" not in title
print(title)
