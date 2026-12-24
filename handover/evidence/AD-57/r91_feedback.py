"""Run 91: write the memory note (dry first without --write), then add the run-91 paragraph to the closing-gotchas feedback note
and its pointer in MEMORY.md. Usage: r91_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv[2:]
FEEDBACK, INDEX = MEM / "feedback" / "amc-closing-library-gotchas.md", MEM / "MEMORY.md"
feedback = FEEDBACK.read_bytes()
assert b"\r" not in feedback
lines = feedback.decode("utf-8").split("\n")
related = [n for n, line in enumerate(lines) if line.startswith("Related: [[amc-read-the-preview-not-only-the-lint]]")]
assert len(related) == 1 and "Added after the release of run 91" not in feedback.decode("utf-8"), related
PARAGRAPH = (
    "Added after the release of run 91 (2026-12-14; a documents-only closing: `$W/tmp/r91.py` is the model of a run that closes an item with documents only — six sheet fields grow, "
    "the sheet moves to archive part E, one decision and one measurement, and the default suite is not re-run when `git diff --quiet <commit of the floor> HEAD -- app tests migrations catalog scripts` is empty): "
    "(19) **the guard takes the real lock file**: `r72_guard.py <repo> $W/lab/RUN.lock <eight counters>` reads the token from it to scan the diff; the masked copy stops with \"no token in the lock file\" "
    "(the log is still piped through the sed mask). "
    "(20) **the release log is the stdout of `run_release.py` alone**: the tool prints the receipt and appends it to `$W/evidence/<item>/close-receipt.txt`; prepending a slice of that file doubles the receipt "
    "(slice it only into `close-receipt-<run>.txt`). "
    "(21) **`doc_shape_check.py` compares each file with `HEAD:<file>`**, so a new file fails until its item commit: run it after that commit, then again on the three record files. "
    "(22) **number words of the «Lịch» row**: the sentence with the two counts follows a full stop (\"…báo hoạt động trở lại. \"), not a semicolon, and starts with a capital; "
    "match the words with a letters-only group and compare lowercased, or the lazy group swallows the whole row. "
    "(23) **a verdict line in `-q` mode has no `===` decoration**; a regex that requires it reports \"no verdict\" for a green run. "
    "(24) **expectations of a phrase check come from `--count` on the dry preview**: of my typed ones six were wrong (three counts too low, one phrase that sits in two rows, "
    "and two counter rows that are not in the preview at all because they did not change — check unchanged rows such as «thất bại» and «không có khóa» in the spot check on the real ledger instead). "
    "(25) **two line counts of the ledger**: the read-only subagent reports wrapped lines (474), the journal phrase used to count non-empty lines (397); print both by script and write both. "
    "(26) **verify a module document written at closing by script against the repo**: `r91_names.py` extracts the names from the code before writing, `r91_docnames.py` matches every backticked name of the "
    "finished document afterwards (compound forms `table.column` and `file::test` need their own rules, keys of the source dict are repo-relative paths); it found two hand-written version-list forms "
    "(`[1]` and `[1, 2]` for `[(1,)]` and `[(1,), (2,)]`), corrected in a second small documents commit before the guard. "
    "Related memory for the lab branch of selected files: the command is a line of the project note ([[amc-project-location-and-env-caveats]])."
)
new_lines = lines[:related[0]] + [PARAGRAPH, ""] + lines[related[0]:]
text = "\n".join(new_lines)

itext = INDEX.read_bytes()
assert b"\r" not in itext
idx = itext.decode("utf-8")
ilines = idx.split("\n")
hits = [n for n, line in enumerate(ilines) if line.startswith("- [AMC closing library gotchas](")]
assert len(hits) == 1 and "run 91:" not in ilines[hits[0]], hits
ADD = ("; run 91: `r91.py` is the model of a documents-only closing (no default-suite run when the code equals the commit of the floor, field-10 cross-check by command, "
       "module-document names matched by script), the guard takes the real lock file, the release log is the stdout of `run_release.py` alone, `doc_shape_check.py` after the item commit for a new file, "
       "`-q` verdicts have no `===`, phrase expectations from `--count`")
old = ilines[hits[0]]
ilines[hits[0]] = old.rstrip() + ADD
idx = "\n".join(ilines)
if WRITE:
    FEEDBACK.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(idx.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | feedback {len(feedback)} -> {len(text.encode('utf-8'))} bytes | index {len(itext)} -> {len(idx.encode('utf-8'))} bytes")
print("INDEX tail:", ilines[hits[0]][-520:])
