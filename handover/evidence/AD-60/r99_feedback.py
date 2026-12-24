"""Run 99: append what this run taught to four memory notes (append-only; each file must not hold its marker yet).
Usage: r99_feedback.py <memory dir>"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
NOTES = {
    "feedback/amc-closing-library-gotchas.md": (
        "**Added in run 99 (2026-12-14):** (70) `r70_model_after.py` writes to its FIRST argument: the end-of-run measurement must get the `-model-after.txt` path. Run 99 gave it the before path a second time and overwrote the first measurement "
        "(run 97's before file holds an «after:» line for the same reason); the file was rewritten with a note and the slip is in the evidence. "
        "(71) The floor row «Sàn test» names the tree first («trên cây [sạch] `hash`») and gives the counts at the END of its bracket: read the two apart; a floor list is [tree, collected, passed, skipped, subtests] "
        "(run 99 took passed for skipped in a share and was stopped by its own assert). (72) `c.review(lines)`: the note is a FLAT list (header, «Phạm vi», ten points; no blank lines between), the blank line is added by the method; "
        "in the archive the notes sit ABOVE the run table (index order: review note < run table < decision table), and each `c.decision` row lands above the earlier one, so the second row written is at `d + 2`. "
        "(73) A run that holds review 8 and ra 32 together: next review 8 = RUN + 8, next ra 32 = RUN + 32 (run 99 -> 107 and 131); both counters go to 0; the guard takes `run progressed failed nolock 0 0 items done`. "
        "(74) In the review-facts file of run 98 the model-call list ends without a trailing pipe, and its «items:» line counts journal rows including the failed one. "
        "(75) A spot check must build ledger dates as dd/mm/yyyy: `labels-NN.txt` carries the ISO date. "
        "(76) Print the facts behind each failed check before touching the record: the first spot check of run 99 had 13 failed lines, all faults of the check itself (date format, order of the two decision rows, the bullet AD-04 after the ra-32 block, the place of the run table, "
        "«10. » whose first three characters carry no space, a typed lessons count 137 for 139, a CRLF file compared after newline conversion)."
    ),
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "**Run 99 (2026-12-14):** reading the whole dry-run preview against the journal rows of runs 94 to 97, printed by script, caught: a sentence saying run 97 «logged a product defect when measuring mutations» "
        "(its row says a missing ROUTE caught by the journey test; the lab defect was run 96's role lookup under RLS); «6 design decisions at run 92» (the sixth may have come later, so «six as of this run»); "
        "a total of 26 mutations that could count one set twice (dropped for the per-part figures); and a claim that all eight stale rows came from the run-97 read (three came from this run's agent). "
        "Phrase counts of a facts file («product defect» in runs 96 and 97) are a lead, not the fact: print the row before writing what happened."
    ),
    "feedback/amc-schedule-arrivals-stall-a-running-turn.md": (
        "**Run 99 (2026-12-14), the rule applied:** the read-only agent was launched right after the lock was taken and the session went on in the foreground (printing anchors by script, writing the closing script, reading `date` at every step). "
        "The agent returned when the lock was 5 minutes old; its findings were folded in, and the lock was released after 28 minutes. Working beside a background agent is safe; only waiting for it idle is not."
    ),
    "verify-pre-compaction-anchors-before-closing.md": (
        "**Run 99 (2026-12-14):** six dry runs stopped on readers of the script itself before the first complete one: the floor-row pattern (tree named first, counts at the end), an items line that counts the failed run's journal row, "
        "a model-call list whose last entry has no trailing pipe, two floor indices, one unneeded assertion. Each was fixed by a patch script written with the Write tool (a heredoc holding a backslash was mangled once more); compile before every run."
    ),
}
for name, text in NOTES.items():
    path = MEM / name
    raw = path.read_bytes()
    assert b"\r" not in raw, name
    body = raw.decode("utf-8")
    marker = text.split("**")[1]
    assert body.count(marker) == 0 and body.endswith("\n"), (name, body.count(marker))
    new = body.rstrip("\n") + "\n\n" + text + "\n"
    path.write_bytes(new.encode("utf-8"))
    print(path.name, "->", len(new.encode("utf-8")), "bytes")
