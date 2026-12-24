"""Add the twelfth scheduled run to the AMC memory note and refresh the index line. Usage: ad46_memory.py <memory dir>"""

import sys
from pathlib import Path

folder = Path(sys.argv[1])
note = folder / "amc-project-location-and-env-caveats.md"
lines = note.read_text(encoding="utf-8").split("\n")
anchor = [i for i, line in enumerate(lines) if line.startswith("- Eleventh scheduled run (lock item `AD-34`")]
order = [i for i, line in enumerate(lines) if line.startswith("- Next run order written in the ledger: AD-46 (decide the fact order")]
assert len(anchor) == len(order) == 1, (anchor, order)
lines[order[0]] = ("- Next run order written in the ledger: AD-35 (benchmark; a 15-field brief with a model budget before any call). Its first step is the gate AD-46 still owes: run at least three "
                   "WF-03 briefs of `tests/evaluation/c3/holdout-v1.json` through the model path, three runs each (at most 27 calls), and check one input version per role and F labels in brief order; "
                   "only then close AD-46 and record benchmark numbers. The existing stability journey uses the Hà Nội fixture and takes no holdout brief; `c3_fixtures.prepared(case=...)` accepts a "
                   "case dict and `tests/evaluation/c3/candidate_fixture.py` is the repo's own holdout path (it needs a disposable `amc_test` database). Then the benchmark itself (design section 4: "
                   "90 calls on 10 frozen briefs), then AD-36.")
lines[anchor[0]:anchor[0]] = [
    "- Twelfth scheduled run (lock item `AD-46`, 20:26 to 20:51 on 2026-12-11): facts of a manifest are now numbered in the order the requester lists the claims, not by revision id "
    "(code `256a424`, ledger `b2c3d6e`). `resolved()` in `app/business_knowledge.py` keeps the given order; `build()` stores `claim_order: listed` in new manifests; `numbered_claims()` and "
    "`recheck_options()` in `app/c3_projection.py` read manifests without that key (older ones) in revision-id order; `chain()` in `app/c3_evidence_review.py` pairs fact handles through the same "
    "helper; knowledge previews still sort, so their digest is unchanged. Test `tests/test_c3_fact_order.py`. Measured: before, research and strategy had 2 input versions over 5 runs; after, "
    "3 runs give 1 input version per role and identical model returns on all 14 fields (9 calls, 6 903 tokens in, 819 out). 512 manifests in the lab database read correctly (508 old, 4 new). "
    "Default floor now 962 collected, 625 passed, 337 skipped, 43 subtests. AD-46 stays IN_PROGRESS until the holdout re-measurement; ledger: 48 items, DONE 9. Counters: 12 productive, "
    "5 without lock, 4 since review 8.",
    "- Lessons from that run: (1) a test about ordering must not assume anything about random UUIDs: list the claims in reverse-sorted order and derive the expected values from the actual listing "
    "(my first version passed with the old code by chance); (2) when a closing script appends a sentence to a ledger row, the sentence already there may have no full stop: read the rebuilt rows in "
    "full before committing (it slipped twice); (3) the pinned interpreter has no `psycopg2`; outside the app use `psycopg` as `scripts/provenance_chain.py` does, and its `sys.path` also holds the "
    "site-packages of two other venvs under `o\\work`; (4) `ad25_default.sh <name>` writes `logs/<name>` verbatim, so pass the name with `.log`; (5) the code commit goes first, then the default suite "
    "and the journey run on a tree equal to that commit.",
]
note.write_text("\n".join(lines), encoding="utf-8")

index = folder / "MEMORY.md"
text = index.read_text(encoding="utf-8")
old = ("NEXT: AD-46 (fact-order decision + test; brief first; model budget only if the order changes), then AD-35 (benchmark; brief with model budget first; "
       "proposal = 90 calls on 10 frozen briefs), AD-36;")
assert text.count(old) == 1
new = ("the twelfth run (20:26–20:51) decided and fixed AD-46 (manifest facts numbered in listed order; all three roles now get one input version and identical returns; code `256a424`, HEAD `b2c3d6e`; "
       "default floor 625 passed, 337 skipped) but AD-46 stays IN_PROGRESS until re-measured on the holdout; NEXT: AD-35 (brief with model budget; first step = the holdout gate of AD-46, ≤ 27 calls), "
       "then the benchmark (90 calls on 10 frozen briefs), then AD-36;")
index.write_text(text.replace(old, new), encoding="utf-8")
print("memory note and index updated")
