"""Run 95: append what run 95 taught to three feedback notes (append-only; each file must not hold the marker yet).
Usage: r95_feedback.py <memory dir>"""
import sys
from pathlib import Path

M = Path(sys.argv[1]) / "feedback"
NOTES = {
    "amc-new-table-sqlite-vs-postgres.md": (
        "**Added in run 95 (2026-12-14, AD-60 part three):** a raw `UPDATE` by an actor below the role is SILENT under RLS on the lab: "
        "the update policy filters the row out, the statement matches 0 rows and raises nothing, so no trigger ever runs (the first lab run of run 95 was red on that expectation). "
        "For a role refusal on an UPDATE read the row count (`raw_update` of `tests/test_influence_execution.py`: 0 rows for the wrong actor, 1 row for the right one as the positive control); "
        "a SQLSTATE is expected for an INSERT only (WITH CHECK raises 42501). Two `except` clauses of one `try` that answer the same status cannot be told apart by a rival test that reads the status only: "
        "write ONE `except DBAPIError` per route and choose the message with `isinstance(error, IntegrityError)`, and every branch is killable by a mutation (run 95: 6 of 6, including the two branches of part two that run 94 could not kill). "
        "A fee amount written in digits without thousands separators (`12000000`, an optional decimal part) reads the same on every market and passes one pydantic pattern on both arms. "
        "A tuple of requests is built eagerly: a helper that returns four requests has already SENT the fourth before the caller slices off three — build closures and send only what the case allows. "
        "Run the mutations BEFORE the default suite, never together with it: the mutation tool edits a file of the working tree and reverts it with `git checkout --`."
    ),
    "amc-closing-library-gotchas.md": (
        "**Added after the release of run 95 (2026-12-14):** (47) a `verdict()` helper must keep calling `c.fact(...)`: a version that only returns the tuple leaves its seconds unregistered "
        "(`NUMBER NOT A FACT: 44.26`); (48) one red log can hold several `-k` selections, so sum them by script (`verdicts()` + `summed()`: 3 + 1 failed, 3 + 1 skipped in run 95) and never type the total; "
        "(49) counts typed from memory were wrong three times in one script (trigger functions 3 for a measured 4, guards 15 for a measured 14, collected 29 for a measured 27 = 13 `api` tests × 2 + 1 gate): "
        "print the measured dict before touching the expectation; (50) `hold_minutes` of the facts file is measured at the records WRITE (50 in run 95), not at the release (51): the release log holds `age=51 minutes`, "
        "so a spot check names both; (51) a number inside a proposed file name (`005_event_tasks.sql`) is not a fact: name the next migration without its number, or register it; "
        "(52) the evidence filter refuses a red lab log (it can hold fixture credential lines): keep failing lab logs out of the evidence copies and say so in the summary; "
        "(53) a mutation driver may run in the background while closing scripts are written, but no dry run may read the working tree until its log says `tree after the mutations: []`."
    ),
    "amc-schedule-arrivals-stall-a-running-turn.md": (
        "**Run 95 (2026-12-14) applied the rule again:** lock 15:23:58, released 16:15:18 (51 minutes), 7 minutes after run 94; the default suite (731 s) ran in the background and was waited for with the foreground poll; "
        "no queued activation. The mutations ran in the background first (they need a clean committed tree), the default suite started on the clean tree right after them."
    ),
}
for name, text in NOTES.items():
    path = M / name
    raw = path.read_bytes()
    assert b"\r" not in raw, name
    body = raw.decode("utf-8")
    marker = text.split("**")[1]
    assert body.count(marker) == 0, (name, body.count(marker))
    assert body.endswith("\n"), name
    path.write_bytes((body.rstrip("\n") + "\n\n" + text + "\n").encode("utf-8"))
    print(name, "->", len((body.rstrip("\n") + "\n\n" + text + "\n").encode("utf-8")), "bytes")
