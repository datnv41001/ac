"""Run 118: add the lessons of the run to five feedback notes (one clause each, appended) and update their hooks and the hook of
the project note in MEMORY.md. Every anchor must be found once; the records commit is read from Git. Backups of the five notes
and the index: $W/logs/memory-before-r118/.
Usage: r118_feedback.py <memory dir> <repo>"""
import shutil
import subprocess
import sys
from pathlib import Path

MEM, REPO = Path(sys.argv[1]), Path(sys.argv[2])
RECORDS = subprocess.run(["git", "-C", str(REPO), "log", "-1", "--format=%h"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
BACK = REPO.parent / "logs" / "memory-before-r118"
BACK.mkdir(parents=True, exist_ok=True)


def eol_of(raw):
    return "\r\n" if b"\r\n" in raw else "\n"


CLAUSES = {
    "mutation-specs-compile-and-keep-logs.md": (
        "\n\n**Run 118 (AMC, AD-59 part one).** `probe_mutate.py` writes ONE trace file and it holds the outcome of the LAST variant that ran (the probe's own comment says so): a mutant that is red on the SQLite variant and green on the PostgreSQL variant read «SURVIVED» until the driver (`$W/tmp/r118_mutate.py`, patched by `r118_patch_driver4.py`) read each variant from the pytest log (red = the test itself failed, green = only the probe's assertion failed). "
        "Two rehearsal attempts shared one log label and the second overwrote the per-mutant logs of the first (the aggregate of attempt 1 is lost). **How to apply:** read the verdict per variant and name the variants in the record; give every attempt its own label (`--label=<text>`) before the first run; copy a finished attempt's logs into their own folder before starting the next.\n"),
    "feedback/amc-rls-writes-and-db-policy-tests.md": (
        "\n\n**Run 118 (lab-only tests of the writing routes of AD-59 part one).** A test that takes only the lab fixture proves nothing on SQLite (it is skipped there): the SQLite run was green three times while on PostgreSQL 2 of 4 new tests failed. "
        "(a) `Session.scalar()` does not pass through a patched `Session.execute()` in SQLAlchemy 2.0.58 (it calls `_execute_internal`): to act «where the API sends its write», hook `psycopg.Cursor.execute` (the statement arrives there as a `str`). "
        "(b) After an unhandled route exception uvicorn closes the keep-alive connection right after the 500; the NEXT request of the test then dies with `httpx.ReadError: [WinError 10053]`: send the failing request with `Connection: close` (the client then drops the connection itself). "
        "(c) A lost race is reproduced for real by letting a second session call the SAME database function and commit before the API's statement is sent: the function raises 55000 and the route answers 409; the loser's audit list stays empty. **How to apply:** rehearse the lab arm on a scratch clone before the lock (`$W/tmp/r118_lab_rehearse.sh <clone> <workspace> <label> [ARM-ONLY]`), at least twice for timing-sensitive requests.\n"),
    "feedback/amc-rehearse-before-lock.md": (
        "\n\n**Run 118 (a tests-and-mutations run).** The lab arm and the mutation driver were rehearsed on the clone before the lock (about one minute per attempt) and that is where three faults showed: the hook that `Session.scalar` bypasses, the dead keep-alive connection after the 500, and the driver's verdict taken from the last variant. "
        "Two faults of mine in the same minutes: I edited a bash script WHILE it was running (bash reads by offset: a later line became «p: command not found»), and I wrote a patch script through a heredoc (it collapsed `\\\\[` and failed on its own anchor; the Write tool is the only way). "
        "**How to apply:** rehearse on the lab before the lock whenever new tests are lab-only; never edit a running script; write patch scripts with the Write tool and normalise line endings of both the script and its target.\n"),
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "\n\n**Run 118.** Before its rehearsal I read the records agent's SHELL scripts against the real order of the lock phase and found what a preview cannot show: the lab script stopped on a dirty tree where the new test file is uncommitted by design (the commit follows the lab part), the item commit message still described the first hook (wrong since the lab rehearsal), and the repairs the ledger read asked for were not written at all (FIXES empty, a hand-typed «9 quyết định»). "
        "**How to apply:** read every lock-phase script of an agent line by line against the planned sequence (which file is committed when, which tree each step sees) before the first rehearsal, and check that the commit messages and the FIXES list reflect what the rehearsals changed.\n"),
    "feedback/amc-ledger-full-read-in-heavy-context.md": (
        "\n\n**Run 118.** The reader caught two defects of run 117's records that no spot check had seen: «bốn đường ghi của phần một» in three rows while `app/billing_invoicing.py` has three `POST` routes, and a handoff sentence in «Việc kế» that had dropped the journey step its two siblings name. It also widened a flagged defect (ten 4-cell risk rows after the blocker row, the ledger admitted one). "
        "**How to apply:** verify each reported count by command, repair it in the same run where the row is rewritten anyway (count the routes in the script: `c.fact(writing_routes=…)`), and name the repair in «Lượt trước»; never increment a count by hand in a new sentence (revert to the unchanged sentence when the number cannot be derived).\n"),
}
for name, clause in CLAUSES.items():
    path = MEM / name
    raw = path.read_bytes()
    eol = eol_of(raw)
    text = raw.decode("utf-8")
    assert "Run 118" not in text, f"{name} already has a run 118 clause"
    shutil.copy2(path, BACK / name.replace("/", "__"))
    path.write_bytes((text.rstrip("\r\n") + eol + clause.replace("\r\n", "\n").replace("\n", eol)).encode("utf-8"))
    print(f"{name}: clause of {len(clause)} characters appended")

index = MEM / "MEMORY.md"
raw = index.read_bytes()
eol = eol_of(raw)
text = raw.decode("utf-8")
shutil.copy2(index, BACK / "MEMORY.md")
HOOKS = [
    ("journeys whose fixture needs the runtime fingerprint are mutated in memory, never by file",
     "journeys whose fixture needs the runtime fingerprint are mutated in memory, never by file; run 118: the probe's trace file holds the LAST variant's outcome — read each variant from the pytest log and give every attempt its own label"),
    ("run 96: the support desk's `assign_ticket` has the same lookup (risk row in section 11, not reproduced on the lab)",
     "run 96: the support desk's `assign_ticket` has the same lookup (risk row in section 11, not reproduced on the lab); run 118: a lab-only test proves nothing on SQLite — rehearse the lab arm on a clone before the lock; `Session.scalar()` bypasses a patched `Session.execute()` (hook `psycopg.Cursor.execute`); after an unhandled exception the server closes the keep-alive connection (`Connection: close` on the failing request)"),
    ("run 117: `bash -n` and a real output file for every lock-phase script, 12 minutes held",
     f"run 117: `bash -n` and a real output file for every lock-phase script, 12 minutes held; run 118: the lab rehearsal on the clone found three faults in one minute, never edit a bash script while it runs"),
    ("run 117: an agent's own clean preview hid a doubled passage and a wrong-author sentence — read it yourself and count phrases parent -> commit.",
     "run 117: an agent's own clean preview hid a doubled passage and a wrong-author sentence — read it yourself and count phrases parent -> commit; run 118: read the agent's shell scripts against the real lock-phase order (which tree each step sees) before the first rehearsal."),
    ("run 106: ask the reader for the handoff text verbatim; one run carrying three time labels is a wording class to report",
     "run 106: ask the reader for the handoff text verbatim; one run carrying three time labels is a wording class to report; run 118: the reader caught a wrong count the previous records wrote — verify by command and repair in the same run"),
    ("state after run 117: HEAD `3e48298`, AD-59 part one has its code and its page (floor 1253/769/484/43), the except-branch mutations and the fixed acceptance journey are next;",
     f"state after run 118: HEAD `{RECORDS}`, AD-59 part one is complete (code, page, lab-only tests, 10 of 10 except-branch mutations, fixed acceptance journey; new floor 1257/769/488/43), part two opens next;"),
]
for a, b in HOOKS:
    assert text.count(a) == 1, (a[:60], text.count(a))
    text = text.replace(a, b)
index.write_bytes(text.encode("utf-8"))
print(f"MEMORY.md: {len(HOOKS)} hooks updated, {len(raw)} -> {len(text.encode('utf-8'))} bytes; records commit {RECORDS}")
