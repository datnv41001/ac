"""Run 92: add the lessons of the run to the closing-library feedback note and extend its pointer in MEMORY.md.
Idempotent by anchor; writes LF-only bytes. Usage: r92_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv
FEED = MEM / "feedback" / "amc-closing-library-gotchas.md"
INDEX = MEM / "MEMORY.md"
feed, index = FEED.read_bytes(), INDEX.read_bytes()
assert b"\r" not in feed and b"\r" not in index
text, itext = feed.decode("utf-8"), index.decode("utf-8")
assert "Added after the release of run 92" not in text and "run 92:" not in itext
lines = text.split("\n")
related = [n for n, line in enumerate(lines) if line.startswith("Related: [[")]
assert len(related) == 1 and lines[related[0] - 1] == "", related
PARAGRAPH = ("Added after the release of run 92 (an opening run): (27) **the review caps of sheet fields 10 and 11 are not enforced by the `Closing` lint** (`problems 0` said nothing): "
             "a new sheet counts as wholly added, and the first draft of the AD-60 sheet was 1981 and 789 characters against 700 and 500; measure with a field script on the dry preview "
             "(`r92_fields.py`: field order, cell count, body width) and assert the widths in the run script (`field_body()`, `FIELD_WIDTHS <= caps`) before the real write; the per-part closing "
             "journeys that do not fit went into a sixth decision row of archive part B, to be copied into field 10 in the run that builds each part. "
             "(28) **the masked lock copy is not a line copy of the lock file**: it is one line `run lock: item=… started=… token=…` (plus a second line), so a whole-file diff reports a mismatch; "
             "compare item and start, and check that the token line of the lock is in the run-begin record (`r92_prewrite.py`, prints flags only). "
             "(29) **three typed expectations of the spot check were wrong again** (the «Lịch» row names only the current run, the pair of runs sits in the checkpoint's schedule sentence; two decision "
             "rows end with a qualified «Vòng tự động» cell; the check log's summary line `BAD checks: 0` starts with `BAD`): print the facts behind a failed line before touching the record.")
new_text = "\n".join(lines[:related[0]] + [PARAGRAPH, ""] + lines[related[0]:])
ilines = itext.split("\n")
ptr = [n for n, line in enumerate(ilines) if line.startswith("- [AMC closing library gotchas](")]
assert len(ptr) == 1, ptr
line = ilines[ptr[0]]
OLD_TAIL = "phrase expectations from `--count`"
assert line.count(OLD_TAIL) == 1 and line.rstrip().endswith(OLD_TAIL), line[-120:]
NEW_TAIL = OLD_TAIL + ("; run 92: `r92.py` is the model of an opening run whose sheet fields 10/11 fit the caps (the lint does not enforce them: measure with `r92_fields.py`, keep long journeys in a decision row of archive part B), "
                       "the masked lock copy is one line (compare item, start and the token line against the run-begin record), spot-check expectations measured again (three typed ones wrong)")
ilines[ptr[0]] = line.rstrip()[:len(line.rstrip()) - len(OLD_TAIL)] + NEW_TAIL
new_itext = "\n".join(ilines)
if WRITE:
    FEED.write_bytes(new_text.encode("utf-8"))
    INDEX.write_bytes(new_itext.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | feedback {len(feed)} -> {len(new_text.encode('utf-8'))} bytes | index {len(index)} -> {len(new_itext.encode('utf-8'))} bytes | pointer tail: {ilines[ptr[0]][-110:]}")
