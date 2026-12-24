"""Run 121: the title line of the release text, built from the facts file of this run (closing-facts-121.json, written by
the real write of r121.py). No hash or number is typed by hand.
Usage: r121_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-121.json").read_text(encoding="utf-8"))
assert F["run"] == 121 and F["item"] == "AD-59" and F["counters_after"] == [121, 119, 2, 27, 6, 22], (F["run"], F["item"], F["counters_after"])
T, FP, I, MU, JR = F["tests"], F["fingerprint"], F["items"], F["mutations"], F["journey"]
assert FP["recorded"] is False and FP["count"] == 220, FP
assert MU["killed"] == MU["total"] and MU["controls_green"] == 3, MU
if F["mode"] == "finished":
    D = F["default"]
    if D["floor_moved"]:
        DP, DS = D.get("floor_dpass", 0), D.get("floor_dskip", 0)
        assert [D["collected"], D["passed"], D["skipped"], D["subtests"]] == [D["old_floor"][0] + DP + DS, D["old_floor"][1] + DP, D["old_floor"][2] + DS, D["old_floor"][3]], D
        suite = (f"default suite {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests) on the clean tree: "
                 f"floor MOVED to {D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']} (+{DP} passed, +{DS} skipped, the new tests of part two), the head of the floor row now names {F['tree']}")
    else:
        assert [D["collected"], D["passed"], D["skipped"], D["subtests"]] == D["old_floor"] == [1270, 776, 494, 43], D
        suite = (f"default suite {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests) on the clean tree: "
                 f"floor kept (1270/776/494/43, sàn không đổi số), the head of the floor row still names {D['old_head']}")
else:
    suite = f"default suite still running at release time; run {F['next_run']} records its result before any other code"
itemphrase = f"item commit {F['item_commit']} (one test file)" if F["item_commit"] != "none" else "no item commit (the item file list was empty)"
title = (f"Run 121: tests and mutations of part two of {F['item']} at {F['tree']} ({itemphrase}; {MU['killed']} of {MU['total']} except/refusal mutations of {', '.join(MU['functions'])} "
         f"killed on the lab in memory with {MU['controls_green']} of {MU['controls_total']} controls green; the fixed acceptance journey of part two fixed as one decision row dated {JR['day']} "
         f"in archive part B and one sentence in field 10; NO fingerprint — nothing under app/ or migrations/ changes, the record keeps {FP['count']} with {FP['fp']} the newest; no migrate; "
         f"targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, PostgreSQL lab {T['lab'][0]} passed); {suite}; "
         f"{I['done']} of {I['total']} items DONE, {I['tally'].get('IN_PROGRESS', 0)} in progress; no model call; next run {F['next_run']}: part three of AD-59 "
         f"(the sheet first, then the code with migration 004_payments.sql, one fingerprint, the lab branch, then the page)")
assert "\n" not in title and "token=" not in title
print(title)
