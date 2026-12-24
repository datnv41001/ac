"""Run 126: the title line of the release text, built from the facts file of this run (closing-facts-126.json, written by
the real write of r126.py). No hash or number is typed by hand.
Usage: r126_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-126.json").read_text(encoding="utf-8"))
assert F["run"] == 126 and F["item"] == "AD-59" and F["counters_after"] == [126, 124, 2, 45 + F["tally_delta"], 3, 27], (F["run"], F["item"], F["counters_after"])
D, FP, I, FL = F["doccheck"], F["fingerprint"], F["items"], F["floor"]
title = (f"Run 126: the operations handbook docs/BILLING-OPERATIONS.md (five sections of docs/PR16-ONBOARDING.md) and the SAA-05 lines of the two status documents "
         f"written at {F['head']} — a documentation run: no code change, no fingerprint (docs/ is outside its scope, {FP['fp']} no. {FP['count']} stays newest), "
         f"no migrate, no suite, no model call; the document check names {D['names_ok']} of {D['names_total']} names and {D['statements_ok']} statement checks ok, "
         f"the same on the working and the committed tree; the floor stays {FL[0]}/{FL[1]}/{FL[2]}/{FL[3]} on {F['floor_tree']}; "
         f"the counted repair of the «Sàn test» head names the third file of {F['floor_tree']} (migrations/registry-runtime.lock.json); "
         f"{I['done']} of {I['total']} items DONE, {I['tally'].get('IN_PROGRESS', 0)} in progress; next run {F['next_run']}: a page run that shows the note of the refund decision "
         f"and repairs the handbook sentence that says the page does not show it yet, then the closing run of the item")
assert "\n" not in title and "token=" not in title
print(title)
