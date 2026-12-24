"""Run 108: append what this run taught to four memory notes (append-only; each file must not hold its marker yet).
The index MEMORY.md is over its size limit, so this run adds no hook to it: the lessons are in the topic files and in the state
bullet of the project note, which is read first in every run.
Dry by default (prints the lengths); --write applies.
Usage: r108_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv[2:]
MARK = "Run 108:"
NOTES = {
    "feedback/amc-closing-library-gotchas.md": (
        "(124) Run 108 (module document of an open item plus the repair of one ledger row): a fact used in the journal row (`c.journal`, built BEFORE the ledger "
        "swaps) must be defined before the journal row — dry run 12 stopped on a NameError because the fact was computed after it. The repair of a wrong run number "
        "inside a list («ở đầu lượt 105 và lượt 107» for 106 and 107): derive both numbers from the committed text by assert (wrong = previous run − 1, right = previous "
        "run), swap the WHOLE clause and compare the whole clause after the swap; the positive control (the wrong clause is in the commit before) goes into the spot check. "
        "A reader's finding about a time label written «ghi ở lượt HH:MM»: that phrase is the ledger's wording for the time of writing inside a run (24 places in 8 rows; "
        "one place names a run number), so check the file time and the journal row of that run before «repairing» it, and do not reword one place of a ledger-wide "
        "convention — count the phrase in the whole ledger first (a one-place rewrite was already in a dry run and was reverted); list it for the owner or the next ra 32."),
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "Run 108: reading the whole «Fingerprint runtime» row (5.8k characters) before rewording its head showed that the head's wording was the convention of that row "
        "(18 uses) and of the ledger (8 rows): the planned rewrite of one place, already green in a dry run, was reverted. Before rewording a phrase, count it in the whole "
        "ledger, not only in the changed spans. Reading the spans of the dry run also caught mixed backticks in my own new sentences (`AD-60` beside AD-09). The real "
        "write was compared with the last dry run through the reading file: identical."),
    "feedback/amc-ledger-full-read-in-heavy-context.md": (
        "Run 108: an Explore reader again (509 wrapped lines, 192341 tokens, 9 tool uses, 304 s; the lock was 5 minutes old when it answered). Of its three findings, one "
        "held («Lịch»: 105 for 106, repaired), one did not hold as stated (the «wrong minute» of the last fingerprint: the registry file's time 03:10:25 and the journal row "
        "of run 103, 03:04 to 03:32, refute it), one held and was left (a blocker row with 4 cells for 5 columns). Its quote of an anchor dropped the word «của» (the anchor "
        "assert caught it). A scheduled arrival fired at 07:32:23 (CronList lastRunAt), 90 seconds after the release, while the post-release work was still running: release "
        "before the next arrival, and write the memory state bullet FIRST in the post-release."),
    "derive-counters-and-silent-checks.md": (
        "Run 108: the first draft of a module document took step times from another run's numbers (32 to 281 ms for 94 to 218 ms) and wrote execution routes as if they "
        "were absolute paths (they are declared relative to the router prefix and open with `/{brief_id}`). A check by script of every name and every number of the document "
        "against the code (`$W/tmp/r108_doccheck.py <repo> <W> <out>`) caught both before the commit: 196/226 names, then 220/228, then 228/228 with 17 statement checks."),
}
plan = []
for name, text in NOTES.items():
    path = MEM / name
    data = path.read_bytes()
    eol = b"\r\n" if b"\r\n" in data else b"\n"
    assert MARK.encode("utf-8") not in data, name
    body = data.rstrip(b"\r\n") + eol + eol + text.encode("utf-8") + eol
    plan.append((path, body, f"{name}: {len(data)} -> {len(body)} bytes"))
index = (MEM / "MEMORY.md").read_bytes()
assert b"run 108" not in index
for path, body, report in plan:
    if WRITE:
        path.write_bytes(body)
    print(("written: " if WRITE else "dry: ") + report)
print(f"MEMORY.md left unchanged at {len(index)} bytes (limit 24.4 KB): over the limit before this run")
