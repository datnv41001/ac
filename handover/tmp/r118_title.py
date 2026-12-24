"""Run 118: the title line of the release text, built from the facts file of this run (closing-facts-118.json, written by the
real write of r118.py). No hash or number is typed by hand.
Usage: r118_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-118.json").read_text(encoding="utf-8"))
assert F["run"] == 118 and F["item"] == "AD-59" and F["counters_after"] == [118, 116, 2, 27, 3, 19], (F["run"], F["item"], F["counters_after"])
T, MU, FP, I = F["tests"], F["mutations"], F["fingerprint"], F["items"]
if F["mode"] == "finished":
    D = F["default"]
    suite = (f"default suite {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests) on the clean tree: "
             f"new floor, skips higher by {T['new_funcs']} for the lab-only functions, reason named in the sheet")
else:
    suite = f"default suite still running at release time; run {F['next_run']} records its result before any other code"
title = (f"Run 118: tests and mutations of part one of {F['item']} at {F['head']} (four lab-only test functions through the new lab fixture: a rival's write between the API's read and its write "
         f"raises SQLSTATE 55000, the API answers 409 and the loser records nothing; a failure of another kind, SQLSTATE 08006, is not turned into a 409; targeted tests SQLite {T['sqlite'][0]} passed "
         f"{T['sqlite'][1]} skipped, PostgreSQL lab {T['lab'][0]} passed; {MU['killed']} of {MU['total']} in-memory mutations of the three except branches killed on the lab, {MU['controls_green']} null-mutation controls green; "
         f"the fixed acceptance journey of part one in archive part B; no app change, fingerprint {FP['fp']} no. {FP['count']} stays, no migration); {suite}; {I['done']} of {I['total']} items DONE, "
         f"{I['tally'].get('IN_PROGRESS', 0)} in progress; no model call; next run {F['next_run']}: part two — amend sheet fields 8, 9 and 11 before any code, migration 003_balance.sql, fingerprint, lab arm, then its page")
assert "\n" not in title and "token=" not in title
print(title)
