"""Run 97: append what run 97 taught to four feedback notes (append-only; each file must not hold the marker yet).
Usage: r97_feedback.py <memory dir>"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
NOTES = {
    "feedback/amc-new-table-sqlite-vs-postgres.md": (
        "**Added in run 97 (2026-12-14, AD-60 part five):** on PostgreSQL an INSERT is checked by the row policies (WITH CHECK) BEFORE the CHECK constraints of the table: "
        "a rule kept by both layers answers 42501, and 23514 only comes when the policy lets the row through (run 97: one red lab run from expecting 23514 for an outcome with neither subject; "
        "the blank `source` and a negative count still answer 23514, a NULL date 23502). Read the definition and the migration file and expect the code of the layer that is checked first. "
        "A model alias can clash with a pydantic class of the same module: `from .influence_execution_models import InfluenceOutcome as Outcome` broke SQLAlchemy's column expressions because part one has `class Outcome(BaseModel)` in that module "
        "(«Column expression … expected, got <class …Outcome>»): choose an alias no pydantic class uses. "
        "A test-first run can simply miss a route: the journey test called `GET …/outcomes/{id}` that the code did not have yet (KeyError 'status'); read that red as a missing route and add it. "
        "The raw-SQL helpers of `tests/test_influence_execution.py`: `raw_sqlstate` (one statement, returns the SQLSTATE or None), `raw_update` (returns SQLSTATE and rowcount: an UPDATE refused by role is silent under RLS), "
        "`raw_sequence` (several statements in ONE transaction) — part five needed only the first two, so name the helper a part really uses. "
        "List order: two rows with the same `posted_on` and random ids make `order_by(posted_on, id)` indeterminate between the SQLite and the PostgreSQL arm; give the second row another date in the test. "
        "Dates read by the database clock are a boundary trap: `source_date >= posted_on` is kept (by the route as 422 and by the table), a «not in the future» rule was deliberately not added."
    ),
    "feedback/amc-closing-library-gotchas.md": (
        "**Added after the release of run 97 (2026-12-14):** (61) compare file times at second precision with `os.path.getmtime`, never as `HH:MM` strings (run 97: the fingerprint append at 17:51:19 and the migrate at 17:51:36 share one minute — the first dry run stopped on a false «not before»); "
        "(62) `doc_shape_check.py` takes repository-relative names (`docs/…`): an absolute path makes its `git show HEAD:<path>` fail; "
        "(63) after the real `--dry`, read the preview and diff its view against the provisional view (`r95_diffview.py`): in run 97 the differing lines were the real numbers and the sentences a patch had changed, nothing else; "
        "(64) a check that quotes a ledger row keeps its backticks (`AD-36` vs AD-36 made a count 0) and does not fix a count the row never had (the «Sàn test» row cites AD-57 and AD-58 more than once: assert `>= 1` or read the count); "
        "(65) the caps rule of the checkpoint names the NEXT review (`next_review_no`), and the run of an older decision is read from the ledger row («Lượt 94 (15:16): mã phần hai»), not from arithmetic; "
        "(66) the ordinal map of the «Lịch» row needs its next entry every run (`\"tám\": \"chín\"` in run 97): extend it before the dry run; "
        "(67) numbers registered by `c.fact(**{f\"n{number}\": number})` live in the facts store, not in a dict named later (`N['n12']` raised KeyError): keep a name (`FIELD12 = c.fact(field=12)[\"field\"]`); "
        "(68) the final lab run after the default suite: write model-after once it ended and before the dry runs (`r70_model_after.py <out>` writes its first argument); "
        "(69) `r97_hash_flow.py` is the hash flow that tolerates a second pass (the verify file is already listed: the count does not grow)."
    ),
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "**Added in run 97 (2026-12-14):** reading the provisional preview caught four statements that `problems 0` had passed: a run number computed by arithmetic (the decision of part two «lượt 93»; the ledger says 94), "
        "«Giữ quy định review lần thứ 11» where the next review is 12, a helper name the tests do not use (`raw_sequence`; part five uses `raw_sqlstate`), and «3 lần SQLite đỏ vì phép thử» where one red run came from a route missing in the product. "
        "Pattern that worked: `--dry --provisional`, render the view (`r90_view.py`), wrap it (`r42_wrap_generic.py … 1200`), read ALL of it, list every sentence to change, apply them by ONE patch script with count asserts, "
        "then extract the changed sentences from the real preview and read them again (`r97_show.py`)."
    ),
    "verify-pre-compaction-anchors-before-closing.md": (
        "**Added in run 97 (2026-12-14):** after a context compaction the stale-row findings listed in the summary are claims, not facts. "
        "Of the findings carried into run 97, three did not hold under a command (a «Kế tiếp» row «still saying AD-58 is open and XD-02 a draft», an «M2 đang làm» row, AD-46 wording in the AD-35 sheet) and were not written into the ledger; "
        "the ones that held were written only after their snippet was printed (the Milestone row 00:11 vs the M2 line of section 9 00:10 for AD-36; the AGY-03 and SAA-05 rows of section 11; old «Sàn test» sentences citing AD-57 and AD-58 «ở mục 8»; the matrix cell of section 11). "
        "Before a closing script quotes such a finding: search the row, print the snippet, keep only what the snippet shows, and assert the snippet in the script. "
        "The same holds for a summary's instruction: «raw-SQL controls in ONE transaction» named `raw_sequence`, which this part never needed. See [[amc-read-the-preview-not-only-the-lint]]."
    ),
}
for name, text in NOTES.items():
    path = MEM / name
    raw = path.read_bytes()
    assert b"\r" not in raw, name
    body = raw.decode("utf-8")
    marker = text.split("**")[1]
    assert body.count(marker) == 0, (name, body.count(marker))
    assert body.endswith("\n"), name
    path.write_bytes((body.rstrip("\n") + "\n\n" + text + "\n").encode("utf-8"))
    print(name, "->", len((body.rstrip("\n") + "\n\n" + text + "\n").encode("utf-8")), "bytes")
