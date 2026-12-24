"""Run 128: the title line of the release text, built from the facts file of this run (closing-facts-128.json, written by
the real write of r128.py). No hash or number is typed by hand.
Usage: r128_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-128.json").read_text(encoding="utf-8"))
assert F["run"] == 128 and F["item"] == "AD-59" and F["counters_after"] == [128, 126, 2, 45 + F["tally_delta"], 5, 29], (F["run"], F["item"], F["counters_after"])
FP, I, PG, J = F["fingerprint"], F["items"], F["pg"], F["journeys"]
assert F["default_suite_run"] is False and F["floor"] == [1319, 798, 521, 43], (F["default_suite_run"], F["floor"])
title = (f"Run 128: the measurement run of the closing of AD-59 on the clean tree {F['head']} — the full PostgreSQL suite on the lab ({PG['collected']} collected, "
         f"{PG['passed']} passed, {PG['failed']} failed ({len(PG['known_failed'])} known of AD-44, {len(PG['new_failed'])} new), {PG['skipped']} skipped, {PG['wall']} s by the clock) and "
         f"{J['files']} browser journey files on the lab branch ({J['passed']} passed, {J['failed']} failed, {J['skipped']} skipped); no code change, no item commit, "
         f"the default suite not re-run (the floor keeps {F['floor'][0]}/{F['floor'][1]}/{F['floor'][2]}/{F['floor'][3]} on {F['floor_tree']}); no fingerprint appended, "
         f"the record keeps {FP['count']} with {FP['fp']}; {I['done']} of {I['total']} items DONE, {I['tally'].get('IN_PROGRESS', 0)} in progress; "
         f"next run {F['next_run']}: the WRITING run of the closing (lock with `AD-59`, close at L3 in the lab on the two measurements, the sheet to archive part E)")
assert "\n" not in title and "token=" not in title
print(title)
