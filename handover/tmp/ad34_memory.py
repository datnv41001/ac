"""Add the eleventh scheduled run to the AMC memory note and refresh the index line. Usage: ad34_memory.py <memory dir>"""

import sys
from pathlib import Path

folder = Path(sys.argv[1])
note = folder / "amc-project-location-and-env-caveats.md"
lines = note.read_text(encoding="utf-8").split("\n")
anchor = [i for i, line in enumerate(lines) if line.startswith("- Tenth scheduled run (lock item `AD-47`")]
order = [i for i, line in enumerate(lines) if line.startswith("- Next run order written in the ledger: AD-34 (inventory")]
assert len(anchor) == len(order) == 1, (anchor, order)
lines[order[0]] = ("- Next run order written in the ledger: AD-46 (decide the fact order in `app/business_knowledge.py` `resolved()`; `sorted(claims)` makes F1/F2 and the model input change between runs; "
                   "with a test and a 15-field brief; if the order changes the brief must carry a model budget to re-measure on the holdout), then AD-35 (benchmark; brief with a model budget before any call; "
                   "the proposal is section 4 of `docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md`: WF-03 on the 10 frozen briefs, 3 calls × 3 repeats = 90 calls, machine-measured criteria 5, 20, 21 and the "
                   "over-source sentences of 15 and 17; WF-13 not included), then AD-36.")
lines[anchor[0]:anchor[0]] = [
    "- Eleventh scheduled run (lock item `AD-34`, 19:58 to 20:23 on 2026-12-11, docs only, no model call): `docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md` maps the 21 criteria of Master Instructions part H to "
    "existing evaluation tooling, what can be measured today, what must be built and a proposed score (commits `12913ef`, `2ee33df`; ledger `f1bf699`). Result: «có» 4 (5, 19, 20, 21), «có một phần» 14, "
    "«chưa có» 3 (9, 11, 14). Key facts verified by script: holdout `tests/evaluation/c3/holdout-v1.json` has 50 briefs (5 personas × 10; WF-03 25, WF-13 25; 23 fields; none with empty facts, gaps or hypotheses); "
    "`qualification-v2.json` has 10 frozen briefs; every locked quality score was given by AI readers (`docs/evaluation/c3-product-v2/RESULTS.md`: \"Chưa có phiếu của người làm Marketing\"); the offline tools "
    "(stdlib imports only) are `summarize_qualification.py`, `compare_repeats.py`, `product_qualification_summary.py`, `structured_fact_audit.py`, `review_packet.py`, `score_review.py`, `verify_receipts.py`, "
    "`rs02_replay.py`, `research_instruction_budget.py`, `scripts/strategy_stability.py`, `scripts/strategy_study.py`. Ledger: 48 items, DONE 9. Counters: 11 productive, 5 without lock, 3 since review 8.",
    "- Lessons from that run: (1) two numbers in the subagent's inventory were wrong (register 19+24 rows against 43 rows in one table; a test-file count), so re-verify every path, count and quotation by script "
    "before citing and let the closing script compute counts from the files instead of typing them; (2) `doc_shape_check.py` and `doc_eol_check.py` compare with HEAD, so a new file can only be checked after its "
    "first commit; (3) a dry run of a closing script stops before `save()`, and `save()` writes the ledger before refusing the archive, so a missing closing pipe leaves the ledger changed and the archive "
    "untouched: assert row shapes inside the script, and restore the ledger with a targeted `git checkout -- <file>` of my own change before re-running; (4) an evidence file that a script parses must hold the bare "
    "value (`echo \"label: $(cmd)\" | tee file` once broke a `before == after` assertion); (5) narrow a claim to what was checked: \"roles call no tools\" is known only for the five C3 skill roles.",
]
note.write_text("\n".join(lines), encoding="utf-8")

index = folder / "MEMORY.md"
text = index.read_text(encoding="utf-8")
old = "NEXT: AD-34 (21-criteria table; brief with model budget before any call), then AD-46, AD-35;"
assert text.count(old) == 1
new = ("the eleventh run (19:58–20:23) closed AD-34 (design `docs/AMC-AI-CAPABILITY-BENCHMARK-DESIGN.md`: 21 criteria ↔ existing tooling, «có» 4 / partly 14 / none 3; HEAD `f1bf699`); "
       "NEXT: AD-46 (fact-order decision + test; brief first; model budget only if the order changes), then AD-35 (benchmark; brief with model budget first; proposal = 90 calls on 10 frozen briefs), AD-36;")
index.write_text(text.replace(old, new), encoding="utf-8")
print("memory note and index updated")
