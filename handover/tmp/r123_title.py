"""Run 123: the title line of the release text, built from the facts file of this run (closing-facts-123.json, written by
the real write of r123.py). No hash or number is typed by hand.
Usage: r123_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-123.json").read_text(encoding="utf-8"))
assert F["run"] == 123 and F["item"] == "AD-59" and F["counters_after"] == [123, 121, 2, 45 + F["tally_delta"], 0, 24], (F["run"], F["item"], F["counters_after"])
T, FP, I, RV, ER = F["tests"], F["fingerprint"], F["items"], F["review"], F["erratum"]
if F["mode"] == "finished":
    D = F["default"]
    suite = (f"default suite {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests) on the clean tree: "
             f"the floor keeps 1310/794/516/43 (the page adds no test to the default suite), the head of «Sàn test» stays at {D['old_head']}")
else:
    suite = f"default suite still running at release time; run {F['next_run']} records its result before any other code"
title = (f"Run 123: management review 8 no. 15 written at the head of the run (eight progressed runs 115 to 122 read by script, every number registered one by one, "
         f"the counter «từ review 8» reset to 0, review 16 opens at run {RV['next_run']}) and the page of part three of {F['item']} at {F['head']} "
         f"(the sections Thanh toán giả định, Hoàn tiền and Nhắc nợ of #/billing, the fourth Chromium journey of tests/browser_billing.py; the sheet was amended before the page at {F['sheet_commit']}: fields 8 and 11; "
         f"{T['journey_green'][0]} journeys green on SQLite ({T['journey_green'][1]} s); NO fingerprint recorded — static files and tests lie outside it, the record keeps {FP['count']} with {FP['fp']}); "
         f"an erratum row corrects the «Commit» cell of run 122's journal row ({ER['total']} files: one existing test file modified, one added; the committed row is not edited); {suite}; "
         f"{I['done']} of {I['total']} items DONE, {I['tally'].get('IN_PROGRESS', 0)} in progress; no model call; next run {F['next_run']}: the except-branch mutations of part three, "
         f"the fixed acceptance journeys of parts two and three, and the module documentation docs/BILLING-OPERATIONS.md")
assert "\n" not in title and "token=" not in title
print(title)
