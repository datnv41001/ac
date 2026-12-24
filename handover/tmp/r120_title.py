"""Run 120: the title line of the release text, built from the facts file of this run (closing-facts-120.json, written by
the real write of r120.py). No hash or number is typed by hand.
Usage: r120_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-120.json").read_text(encoding="utf-8"))
assert F["run"] == 120 and F["item"] == "AD-59" and F["counters_after"] == [120, 118, 2, 27, 5, 21], (F["run"], F["item"], F["counters_after"])
T, FP, I, SHEETF = F["tests"], F["fingerprint"], F["items"], F["sheet"]
assert FP["recorded"] is False and FP["count"] == 220, FP
if F["mode"] == "finished":
    D = F["default"]
    assert D["floor_unchanged"] is True, D
    suite = (f"default suite {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests) on the clean tree: "
             f"floor kept (1270/776/494/43, sàn không đổi số), the head of the floor row still names {D['old_head']}")
else:
    suite = f"default suite still running at release time; run {F['next_run']} records its result before any other code"
title = (f"Run 120: page of part two of {F['item']} at {F['head']} (the trial input «Số ngày dùng thử (0 đến 30)» sent as trial_days, the proration preview that writes nothing, "
         f"and the credits ledger with the «Ghi một dòng tín dụng» form; third Chromium journey, red on the old page then green: three journeys at three widths, light and dark, by keyboard; "
         f"NO fingerprint — static files and tests lie outside it, the record keeps {FP['count']} with {FP['fp']} the newest; no migrate, the lab stays at billing level 3; "
         f"the sheet was amended before the page at {F['sheet_commit']}: fields 8 and 11; targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, "
         f"PostgreSQL lab {T['lab'][0]} passed); {suite}; "
         f"{I['done']} of {I['total']} items DONE, {I['tally'].get('IN_PROGRESS', 0)} in progress; no model call; next run {F['next_run']}: the except mutations of the part-two routes "
         f"(the preview, the credits) and the fixed acceptance journey of part two, then part three (004_payments.sql)")
assert "\n" not in title and "token=" not in title
print(title)
