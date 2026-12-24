"""Run 98: append what the stalled run taught to the note on schedule arrivals and lock ageing (append-only; the file
must not hold the marker yet).
Usage: r98_feedback.py <memory dir>"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "feedback" / "amc-schedule-arrivals-stall-a-running-turn.md"
raw = path.read_bytes()
assert b"\r" not in raw
body = raw.decode("utf-8")
text = (
    "**Added in run 98 (2026-12-14):** this stall came from WAITING ON A BACKGROUND SUBAGENT while holding the lock. A read-only general-purpose agent was asked to read the whole ledger "
    "(490 wrapped lines, 281 KB; its own duration 8.5 minutes); the main context stopped acting, and the turn resumed 145 minutes later (clock 18:55:39 before, 21:21:21 after) with seven queued scheduled activations. "
    "The lock was 149 minutes old at the resumption and 156 at the release. Result: one failed run, both reviews due at the start of the run (review 8 #12, the third 32-run review) lost to the next run, 7 BUSY activations. "
    "Rules: (1) never launch a background agent and then go idle while holding the lock — keep doing the foreground work and read `date` the moment the agent returns; "
    "(2) at a resumption with the lock over 60 minutes close at once with the short closing `$W/tmp/r98.py` (counters, «Lịch», «Lượt trước», the next-work rows, the checkpoint, one sentence in the two-hour rule row, one journal row, one lesson; "
    "one dry run, read the preview, write, guard, commit, backup, release: about 7 minutes); "
    "(3) the number of activations that arrived was read from the prompts of the turn, not measured by a tool — say so in the record; "
    "(4) when a review is due, read the ledger in the main context in parts (at most 60 wrapped lines per read), or let a subagent read while the main context keeps collecting facts by script and never ends a step without a next action; "
    "(5) typed numbers copied from a dry-run preview are wrong after the real write (the hold was 153 in the preview and 156 at the write): read them from the facts file or the release log in the spot check."
)
marker = text.split("**")[1]
assert body.count(marker) == 0 and body.endswith("\n")
path.write_bytes((body.rstrip("\n") + "\n\n" + text + "\n").encode("utf-8"))
print(path.name, "->", len((body.rstrip("\n") + "\n\n" + text + "\n").encode("utf-8")), "bytes")
