"""Run 121: append the «Run 121» clauses to four feedback memory files and their hook lines in MEMORY.md (appending only;
every anchor must stand exactly once and is checked BEFORE anything is written; backups in $W/logs/memory-before-r121/feedback/).
Run after r121_memory.py.
Usage: r121_feedback.py <memory dir> <W>"""
import shutil
import sys
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
BK = W / "logs" / "memory-before-r121" / "feedback"
BK.mkdir(parents=True, exist_ok=True)
assert not (BK / "done.txt").exists(), "the feedback of run 121 was written once already"
index = MEM / "MEMORY.md"
iraw = index.read_text(encoding="utf-8")

HOOKS = [
    ("and repeat red and green after every edit of the test file — a red proof stands only for the file that ran",
     "and repeat red and green after every edit of the test file — a red proof stands only for the file that ran; run 121: a seed "
     "plants on whole lines and is seen red before its mode is called rehearsed; stop an iterating records agent at a fixed cutoff early; "
     "the schedule state can change between runs — rehearse with the REAL automation log and let gates read the LATEST dry-run log"),
    ("90 characters of context: `r120m_previewdiff.py`).",
     "90 characters of context: `r120m_previewdiff.py`). Run 121: behind `problems 0` a never-evaluated expression sat in a table "
     "cell, the files of the next part stood behind the current tree, and the never-run evidence tool said «skipped +5» for +3 — "
     "read every never-run tool's output against the facts."),
    ("(`AD-59f-labver-…` tripped the closing assert)",
     "(`AD-59f-labver-…` tripped the closing assert); run 121: caps count the whole run with the REAL inputs (field 11: 501 > 500), "
     "derive floor deltas by running the new test ids per arm, grep the previous run's number in generated tools"),
    ("after an unhandled exception the server closes the keep-alive connection (`Connection: close` on the failing request)",
     "after an unhandled exception the server closes the keep-alive connection (`Connection: close` on the failing request); run 121: "
     "raw psycopg takes `%s` placeholders and a `Response` has no `__getitem__`; rehearse the lab arm of an agent without a lab on its "
     "clone before the lock"),
]
for a, _b in HOOKS:
    assert iraw.count(a) == 1, (a[:50], iraw.count(a))

ADDS = {
    "feedback/amc-rehearse-before-lock.md": (
        "\n\n**Run 121.** A spot-check seed that glued a newline to a PREFIX of a row never planted its fault (`prefix + \"\\n\"` "
        "does not occur in the text): the plantability test said yes and 0 of 44 checks went red — the fifth rehearsal of the main "
        "session was the first to reach that seed. **How to apply:** a seed removes or changes WHOLE lines (filter the lines by "
        "`startswith`) and its plantability test counts the same lines; no mode is called rehearsed until its last seed was seen red. "
        "A patch that adds a fact names the path the check reads (`facts[\"agents\"][…]`, not the top level of the facts file). An "
        "iterating records agent is stopped at a fixed cutoff EARLY: this one made seventeen rehearsals in about a hundred minutes "
        "(65 million tokens) without reaching seeds 6–9, the second mode, the labels or the evidence tool; after the stop the main "
        "session took over, patched in eleven rounds (each behind its own marker file) and found further faults by reading. "
        "The schedule changed its state between two runs (active -> paused at run 121): the closing script assumed an unchanged state and the first "
        "real dry run stopped under the lock — a closing script accepts both shapes, the rehearsal copies the REAL automation log of the run into its "
        "workspace, and a gate that reads the FIRST dry-run log only must read the latest (it stopped part C a second time). Read the subject line a "
        "tool writes for a commit before anything consumes the commit: it said «4 new lab-only test functions» where two of the four were lab-only "
        "(amended at once, same tree).\n"),
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "\n\n**Run 121.** Behind `problems 0` of a clean rehearsal the changed-passages view showed: a Python expression that was "
        "never evaluated leaked into a table cell (a conditional written outside the braces of an f-string: «cây e10d011'+tests' if "
        "ITEMCOMMIT else ''»); a sentence of the checkpoint glued the files of the NEXT part (not written yet) behind the tree of the "
        "current commit as if they existed there; a parenthetical stayed behind after a swap («trang phần ba (`004_payments.sql`)»); "
        "parentheses nested inside a parenthetical; hashes without backticks where the earlier rows carry them. In the evidence tool, "
        "which had never run, the reason of the new floor read «skipped +5» where skipped grew by 3 and passed by 2, and a parked agent "
        "with totals was printed «no token totals». **How to apply:** read the output sentences of every tool that has never run (title, "
        "labels, evidence) against the facts — run them by hand on the rehearsal workspace; for every sentence that lists files or "
        "commits ask whether each named thing exists at the named tree.\n"),
    "feedback/amc-rls-writes-and-db-policy-tests.md": (
        "\n\nRun 121: a raw psycopg connection takes `%s` placeholders (an agent without a lab wrote `:name` — the SQLAlchemy form — "
        "into a rival INSERT; «syntax error at or near \":\"»), and a FastAPI `Response` has no `__getitem__` (`.json()[\"id\"]`). An "
        "agent without a lab cannot run its lab-only tests: rehearse the lab arm on its clone BEFORE the lock — the first lab run "
        "found two of 46 red, the run after two repairs passed and killed every mutant. A mutation arm on SQLite reports the mutants "
        "of PostgreSQL-only branches as SURVIVED or SKIPPED (13 of 17 here): say so in the ledger instead of a bare count.\n"),
    "derive-counters-and-silent-checks.md": (
        "\n\nRun 121: a cap counts the WHOLE run with the REAL inputs — field 11 measured 501 characters against the cap of 500 once "
        "the item list held four files (the agent's 401 came with a one-file list). My own note put the new floor at 1275/776/497/43; "
        "passed moves too when a new dual-arm test is added (1275/778/497/43): derive the pass and skip deltas by running the new test "
        "ids on SQLite, never from a mental model. A post driver generated from the previous run's kept a file name with the old run "
        "NUMBER (`spotcheck-120-seeded.txt`): grep the previous run's number in every generated tool. The usage of a parked agent is "
        "the <usage> block of its LAST notification (65,031,991 tokens; an earlier one said 64,611,254).\n"),
}
for name in ADDS:
    assert (MEM / name).exists() and "Run 121" not in (MEM / name).read_text(encoding="utf-8"), name
for name, text in ADDS.items():
    path = MEM / name
    raw = path.read_text(encoding="utf-8")
    shutil.copy2(path, BK / path.name)
    eol = "\r\n" if "\r\n" in raw else "\n"
    path.write_bytes((raw.rstrip("\r\n") + text.replace("\n", eol)).encode("utf-8"))
    print("appended", name, len(raw), "->", path.stat().st_size, "bytes")

shutil.copy2(index, BK / "MEMORY.md.after-state")
for a, b in HOOKS:
    assert iraw.count(a) == 1, (a[:50], iraw.count(a))
    iraw = iraw.replace(a, b)
index.write_text(iraw, encoding="utf-8", newline="")
(BK / "done.txt").write_text("feedback of run 121 written\n", encoding="utf-8")
print("MEMORY.md hooks updated:", len(HOOKS))
