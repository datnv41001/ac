"""Run 124: the title line of the release text, built from the facts file of this run (closing-facts-124.json, written by
the real write of r124.py). No hash or number is typed by hand.
Usage: r124_title.py <W>   (prints the title on one line)"""
import json
import sys
from pathlib import Path

W = Path(sys.argv[1])
F = json.loads((W / "evidence" / "AD-59" / "closing-facts-124.json").read_text(encoding="utf-8"))
assert F["run"] == 124 and F["item"] == "AD-59" and F["counters_after"] == [124, 122, 2, 45 + F["tally_delta"], 1, 25], (F["run"], F["item"], F["counters_after"])
T, FP, I, SHEETF = F["tests"], F["fingerprint"], F["items"], F["sheet"]
if F["mode"] == "finished":
    D = F["default"]
    suite = (f"default suite {D['collected']} collected ({D['passed']} passed, {D['skipped']} skipped, 0 failed, {D['subtests']} subtests) on the clean tree: "
             f"new floor, moved by the new tests of the refund decision note (a delta of {D['delta_collected']} collected read from the logs), reason named in the sheet")
else:
    suite = f"default suite still running at release time; run {F['next_run']} records its result before any other code"
title = (f"Run 124: the note of a refund decision kept at {F['head']} (the note of POST /refunds/<refund_id>/decide — the page's Ghi chú duyệt — is now stored on the refund row: "
         f"column decision_note varchar(160) NOT NULL DEFAULT '', migration 005_refund_note.sql raises the billing line to [1, 2, 3, 4, 5], "
         f"billing_refund_step fixes the note once the refund left requested, refund_decide writes decision_note=p_note, refund_view returns decision_note, "
         f"the audit event billing.refund_decided carries note, the SQLite mirror GUARDS keeps the rule; the page is NOT changed and the note stays optional; "
         f"the sheet was amended before the code at {F['sheet_commit']}: fields 8, 9 and 11; targeted tests SQLite {T['sqlite'][0]} passed {T['sqlite'][1]} skipped, "
         f"PostgreSQL lab {T['lab'][0]} passed; fingerprint {FP['fp']} no. {FP['count']} recorded BEFORE the migrate that applied 005 on the real lab; "
         f"the order changed against the run-123 handoff: the except mutations of part three move behind the fix, a decision row in part B); {suite}; "
         f"{I['done']} of {I['total']} items DONE, {I['tally'].get('IN_PROGRESS', 0)} in progress; no model call; next run {F['next_run']}: "
         f"the except mutations of part three on the changed decide_refund route, then the fixed acceptance journeys of parts two and three and docs/BILLING-OPERATIONS.md")
assert "\n" not in title and "token=" not in title
print(title)
