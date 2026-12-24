"""Run 129: the title line of the release text, built from the facts file of this run (closing-facts-129.json, written by
the real write of r129.py). No hash or number is typed by hand.
Usage: r129_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-129.json").read_text(encoding="utf-8"))
assert F["run"] == 129 and F["item"] == "AD-59" and F["counters_after"][:3] == [129, 127, 2] and F["counters_after"][4:] == [6, 30], (F["run"], F["counters_after"])
M128, D, FP, I, F10 = F["measure"], F["docs"], F["fingerprint"], F["items"], F["field10"]
assert M128["run"] == 128 and M128["tree"] == "b17a914" and F10["met"] == 14, (M128, F10)
title = (f"Run 129: AD-59 closed at L3 in lab on the measurements of run 128 on tree {M128['tree']} (full PostgreSQL suite {M128['pg']['passed']} passed, "
         f"{M128['pg']['failed']} failed with 0 new, {M128['pg']['skipped']} skipped; journeys on the lab branch {M128['journeys']['passed']} passed, "
         f"{M128['journeys']['failed']} failed, both contrast audits of other modules) — the three documents of the item at {F['code']} ({D['edits']} edits, "
         f"{D['names_ok']} of {D['names_total']} names and {D['statements_ok']} statement checks by command, the same before and after the commit), no code change, "
         f"no test run, no model call, no fingerprint ({FP['fp']} no. {FP['count']} stays newest); field 10 checked by command ({F10['met']} of 14); "
         f"the sheet moved to archive part E with «Kết quả» and «Thách thức dành cho người phản biện»; three counted repairs; {I['done']} of {I['total']} items DONE, "
         f"none in progress; next run {F['next_run']}: open `AD-61` by a 15-field sheet before any code")
assert "\n" not in title and "token=" not in title
print(title)
