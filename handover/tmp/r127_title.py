"""Run 127: the title line of the release text, built from the facts file of this run (closing-facts-127.json, written by
the real write of r127.py). No hash or number is typed by hand.
Usage: r127_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-127.json").read_text(encoding="utf-8"))
assert F["run"] == 127 and F["item"] == "AD-59" and F["counters_after"] == [127, 125, 2, 45 + F["tally_delta"], 4, 28], (F["run"], F["item"], F["counters_after"])
D, FP, I, J, SU = F["doccheck"], F["fingerprint"], F["items"], F["journeys"], F["default"]
assert SU["floor_unchanged"] is True and [SU["collected"], SU["passed"], SU["skipped"], SU["subtests"]] == SU["old_floor"], SU
title = (f"Run 127: the page shows the note of a refund decision at {F['head']} — app/static/billing-desk.js (one helper decisionNote, two uses, textContent; the request row and the "
         f"payment row of #/billing; nothing when the decider wrote none), the fifth Chromium journey of tests/browser_billing.py red on the old page ({J['red'][0]} failed) then "
         f"{J['green'][0]} journeys green ({J['green'][1]} s), {J['screens']} note screenshots; the sheet was amended before the page at {F['sheet_commit']} (fields 8 and 11); "
         f"docs/BILLING-OPERATIONS.md, docs/IMPLEMENTATION_STATUS.md and docs/PR9-TRACEABILITY.md repaired in the same item commit; the document check names {D['names_ok']} of "
         f"{D['names_total']} names and {D['statements_ok']} statement checks ok, the same on the working and the committed tree; NO fingerprint — app/static and tests/ are "
         f"outside its scope, the record keeps {FP['count']} with {FP['fp']}; no migrate, no model call; the default suite keeps the floor "
         f"{SU['collected']}/{SU['passed']}/{SU['skipped']}/{SU['subtests']} on the clean tree; "
         f"{I['done']} of {I['total']} items DONE, {I['tally'].get('IN_PROGRESS', 0)} in progress; next run {F['next_run']}: the closing run of the item "
         f"(full journeys and the full PostgreSQL suite on the lab branch, the sheet to archive part E)")
assert "\n" not in title and "token=" not in title
print(title)
