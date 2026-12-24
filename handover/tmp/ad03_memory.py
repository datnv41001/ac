"""Replace the sixth-run bullet of the AMC memory file with the closed state and this run's lessons.

Usage: ad03_memory.py <memory file>
"""

import sys
from pathlib import Path

path = Path(sys.argv[1])
lines = path.read_text(encoding="utf-8").split("\n")
found = [i for i, line in enumerate(lines) if line.startswith("- Sixth scheduled run (AD-03")]
assert len(found) == 1, found
lines[found[0]:found[0] + 1] = [
    "- Sixth scheduled run (AD-03, 14:07 to 14:37 on 2026-12-11, closed at L3): code `44fd29a2` (read-only chain checker `scripts/provenance_chain.py`, "
    "`tests/test_provenance_chain.py`, `docs/AMC-STRATEGY-PROVENANCE-EVIDENCE.md`, dated \"L3, chưa PASS_DEV\" lines in `docs/AMC-ROADMAP.md` and `HANDOFF.md`), "
    "ledger `f9edeb2`. Default floor now 948 collected, 614 passed, 334 skipped, 43 subtests (re-read ledger section 0 before citing). On the real 13:44 run the tool "
    "reports 13 verified, 3 missing, 0 mismatch; the missing links are product gaps recorded as ledger risks: delivered text not traceable to the model (editor replaced "
    "six fields), run stays `awaiting_qa` after its document is shared, customer cannot open the plan — the last one concluded from reading `app/knowledge_store.py` "
    "(`Store` admits only owner/admin/editor/viewer), with no permission test yet. Counters: 6 productive runs, 4 BUSY. The item summary row in ledger section 12 is now "
    "computed from the section 7 table (39 items AD-00 to AD-38, DONE 5, OPEN 34); it had said 38 since the first run. Next: close milestone M1 (eight-question report in "
    "archive part A, charter re-check against Master Instructions parts F/G/H, new items), then open AD-25 with a brief that states the model budget; the management review "
    "falls due when the productive counter reaches 8.",
    "- Lessons from that run: (1) scheduled fires queue while my turn is open and are processed only when it ends — three arrived within two minutes after I ended a turn "
    "to wait, each becoming a BUSY line; wait inside one tool call instead; (2) mark conclusions taken from reading code as «theo mã» in docs and ledger risks, apart "
    "from measured facts ([[amc-report-precision-feedback]]); (3) `..\\tmp\\ad03_docs.py` is the latest closing script — it asserts the code commit's file list, the backup "
    "pointer, the ruff and prompt-check logs, and computes counters and the item summary from files; copy it as the template, and restore `run-tally.folded` before "
    "re-running it; (4) `..\\tmp\\doc_shape_check.py` and `doc_eol_check.py` take the repo path as first argument; `automation_check.py` takes "
    "`C:/Users/PC/.zcode/v2/tasks-index.sqlite`, the Instructions copy and the automation id; (5) the item's evidence folder gets a `close-receipt.txt` without the token value.",
]
path.write_text("\n".join(lines), encoding="utf-8")
print("memory updated; bullet replaced at line", found[0] + 1)
