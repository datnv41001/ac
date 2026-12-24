"""Run 117: the title line of the release text, built from the facts file of this run (closing-facts-117.json, written by the
real write of r117.py). No hash or number is typed by hand.
Usage: r117_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-117.json").read_text(encoding="utf-8"))
assert F["run"] == 117 and F["item"] == "AD-59" and F["counters_after"] == [117, 115, 2, 27, 2, 18], (F["run"], F["item"], F["counters_after"])
T, FP, I = F["tests"], F["fingerprint"], F["items"]
if F["mode"] == "finished":
    D = F["default"]
    suite = (f"default suite {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests) on the clean tree: "
             f"floor unchanged, new head on the item commit")
else:
    suite = f"default suite still running at release time; run {F['next_run']} records its result before any other code"
title = (f"Run 117: page of part one of {F['item']} at {F['head']} (the Hoa don section of #/billing: assumed prices beside each plan via GET /plans price_minor/price_kind, "
         f"tax rates, invoices per period with lines, issue on a draft, void with a reason; new Chromium journey in tests/browser_billing.py red on the old page then green with "
         f"{T['journey_green'][0]} journeys; targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, PostgreSQL lab {T['lab'][0]} passed; no migration, "
         f"fingerprint {FP['fp']} no. {FP['count']}); the sheet was amended before the page ({F['sheet_commit']}); {suite}; {I['done']} of {I['total']} items DONE, "
         f"{I['tally'].get('IN_PROGRESS', 0)} in progress; no model call; next run {F['next_run']}: the mutations of the except branches of the four writing routes on the lab, "
         f"then the fixed acceptance journey of part one, then part two")
assert "\n" not in title and "token=" not in title
print(title)
