"""Add the seventh scheduled run to the AMC memory note and refresh the index line.

Usage: m1_memory.py <memory dir>
"""

import sys
from pathlib import Path

folder = Path(sys.argv[1])
note = folder / "amc-project-location-and-env-caveats.md"
lines = note.read_text(encoding="utf-8").split("\n")
old_tail = ("Next: close milestone M1 (eight-question report in archive part A, charter re-check against Master Instructions parts F/G/H, new items), then open AD-25 "
            "with a brief that states the model budget; the management review falls due when the productive counter reaches 8.")
sixth = [i for i, line in enumerate(lines) if line.startswith("- Sixth scheduled run (AD-03")]
anchor = [i for i, line in enumerate(lines) if line.startswith("- Pushing `main` to GitHub")]
assert len(sixth) == 1 and len(anchor) == 1 and old_tail in lines[sixth[0]], (sixth, anchor)
lines[sixth[0]] = lines[sixth[0]].replace(old_tail, "(Its plan to close M1 next was overtaken by the seventh run below.)")
lines[anchor[0]:anchor[0]] = [
    "- Seventh scheduled run (lock item `M1`, 14:39 to 15:50 on 2026-12-11): the first full default suite with the PostgreSQL arm after schema 27 gave `21 failed, 925 passed, "
    "2 skipped, 43 subtests passed in 2729.30s (0:45:29)`. 18 failures were a regression from my own migration 027 (commit `5956cab`, 14:04): SQLAlchemy binds `None` of a "
    "JSON column as JSON null (`none_as_null=False`, 2.0.58), JSON null is a scalar, so `client_reviews.plan IS NULL` was false and `plan - ARRAY[...]` raised "
    "`cannot delete from scalar`; every share of a document without a plan block returned 500 on PostgreSQL while the SQLite default suite stayed green. Fixed in the "
    "policy only (`jsonb_typeof(client_reviews.plan) = 'null' OR …`), code commit `00813faf`, ledger `f81be09`; fingerprint `d3f4bb7c…` recorded; regression test "
    "`tests/test_review_lifecycle.py::test_shared_record_without_plan_block_passes_the_plan_policy` (red under the old policy, green under the new); targeted re-run "
    "`3 failed, 20 passed`; default suite `614 passed, 335 skipped`. The 3 remaining failures run code of historical git revisions whose schema guard accepts only 25 or 26 "
    "(ledger item AD-44, open). M1 is NOT closed: the next run starts the full PostgreSQL suite in the background, handles AD-44, then writes the eight-question report in "
    "archive part A and closes M1, then AD-25. New ledger items AD-39 to AD-42 record the remaining gaps of the flow; 45 items, DONE 6. Counters: 7 productive, 4 BUSY; the "
    "management review falls due after the 8th productive run.",
    "- Lessons from that run, each paid for in time: (1) the default suite is SQLite and cannot see PostgreSQL policies — after any migration or policy change run the "
    "PostgreSQL arm of the affected files (here `tests/test_review_lifecycle.py`, `tests/test_revision_evidence.py`, `tests/test_customer_assets_postgres.py`) before "
    "closing the item; (2) the full PostgreSQL arm runs with `set -a; . ../lab/auto.env; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; python -m pytest -q -p "
    "no:cacheprovider --junitxml=<path>` against the lab database `amc_test_auto`, takes about 45 minutes there (journey data left in the database is harmless to the "
    "tests that failed here), and must not overlap other lab tests; read failures early by mapping progress characters to `pytest --collect-only -q` positions; "
    "(3) model calls are visible as `docker logs amc-auto-model | grep -c \"prompt eval time\"` blocks (33 before and after this run, equal to the call count in the "
    "ledger); (4) a policy or query on a JSON column must tell SQL NULL and JSON null apart before using a JSON operator; (5) tests that boot historical revisions "
    "(`tests/test_business_authority_paths.py`, `tests/test_production_studios.py`) break on every new schema version — plan for them when adding a migration; "
    "(6) closing scripts: `..\\tmp\\m1_docs.py` (parses several pytest logs, junit XML, the lock file's `fingerprints` map), `m1_brief.py`, `m1_brief_update.py`, "
    "`m1_patch.py`; write such a script cleanly the first time — three draft hacks (string patches, a misnumbered cell index, a misread lock structure) each cost a dry run.",
]
note.write_text("\n".join(lines), encoding="utf-8")

index = folder / "MEMORY.md"
text = index.read_text(encoding="utf-8")
old = ("— next is closing milestone M1 (eight-question report, charter re-check), then open AD-25;")
new = ("— M1 NOT closed: the seventh run (14:39–15:50) ran the full PostgreSQL suite, found and fixed a share regression of migration 027 (JSON null vs SQL NULL; code "
       "`00813faf`, ledger `f81be09`), 3 historical-code tests still red (AD-44); next run re-runs the full PostgreSQL suite first, then the eight-question report and "
       "AD-25; after any migration/policy change run the PostgreSQL arm of the affected tests;")
assert text.count(old) == 1, text.count(old)
index.write_text(text.replace(old, new), encoding="utf-8")
print("memory note and index updated")
