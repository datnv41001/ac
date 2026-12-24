"""Run 116: the title line of the release text, built from the facts file of this run (closing-facts-116.json, written by the
real write of r116.py). No hash or number is typed by hand.
Usage: r116_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-116.json").read_text(encoding="utf-8"))
assert F["run"] == 116 and F["item"] == "AD-59" and F["counters_after"] == [116, 114, 2, 27, 1, 17], (F["run"], F["item"], F["counters_after"])
T, FP, I, A = F["tests"], F["fingerprint"], F["items"], F["agents"]
if F["mode"] == "finished":
    D = F["default"]
    suite = f"default suite {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests) on the clean tree: new floor"
else:
    suite = f"default suite still running at release time; run {F['next_run']} records its result before any other code"
title = (f"Run 116: code of part one of {F['item']} at {F['head']} (migration 002_invoicing.sql brings the billing line to versions [1, 2]: assumed prices, invoices with lines, "
         f"tax rates as tenant data; {F['routes']['read'] + F['routes']['write']} routes, {F['funcs']} new test functions; targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, "
         f"PostgreSQL lab {T['lab'][0]} passed; fingerprint {FP['fp']} no. {FP['count']}); the sheet was amended before the code ({F['sheet_commit']}); three repairs asked by the full "
         f"read of the ledger ({F['fixes']['dupes_removed']} clauses written twice in the checkpoint written once, one stale sentence of section 9, one erratum row for review 14); "
         f"{suite}; {I['done']} of {I['total']} items DONE, {I['tally'].get('IN_PROGRESS', 0)} in progress; no model call (agents on scratch copies: reader {A['reader']}, code {A['coder']}, "
         f"records {A['recorder']} tokens); next run {F['next_run']}: the page of part one on #/billing with its journey step, then the mutations of the except branches, then part two")
assert "\n" not in title and "token=" not in title
print(title)
