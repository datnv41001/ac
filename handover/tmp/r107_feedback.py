"""Run 107: append what this run taught to three feedback memory notes (append-only; each file must not hold its marker yet).
The index MEMORY.md is over its size limit (25334 bytes against 24.4 KB), so this run adds no hook to it: the lessons are in the
topic files and in the state bullet of the project note, which is read first in every run.
Dry by default (prints the lengths); --write applies.
Usage: r107_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv[2:]
MARK = "Run 107:"
NOTES = {
    "feedback/amc-closing-library-gotchas.md": (
        "(123) A review-only run (run 107): the window of a review opens at the archive journal row that wrote the previous review (its LOCK start), not at the "
        "time label of «Lịch» (the WRITE time); the records commit of run N is found by the subject prefix «Record run N:», never by the string «run N» (the subject "
        "of run 98 names run 99). `c._line(prefix)` needs a unique prefix: sheet field labels repeat across sheets. A segment of «Kế tiếp» can hold «; » inside "
        "parentheses: cut at the last «; Lượt N («. After a swap that replaces one number inside a list of runs, read the whole clause of the preview, not only "
        "the replaced token (run 107 wrote «ở đầu lượt 105 và lượt 107» for 106 and 107; the spot check caught it after the release: open until the records of run 108). "
        "A typed expectation of a spot check fails on itself first (two of three failures of run 107): build it from the previous commit or the fact file."),
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "Run 107: reading the whole preview (word-level spans) corrected one sentence that named the wrong run of a defect, but missed a wrong number beside a "
        "replaced token: the span printout shows OLD and NEW of one token with 45 characters of context on each side, and the context held the error. Read the context "
        "as text, or print the whole clause after every swap that touches a list of runs."),
    "feedback/amc-ledger-full-read-in-heavy-context.md": (
        "Run 107: an Explore reader again (507 wrapped lines, 360029 tokens, 9 tool uses, 451 s; the lock was 7 minutes old when it answered). Working in the "
        "foreground beside the reader was safe: the review facts, the facts script, the anchors and the first dry runs were done before the answer arrived. "
        "Three of its findings were checked by command before use; one did not hold as stated (4/6 and 6/6 mutations are both right, dated runs 94 and 95)."),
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
assert b"run 107" not in index
for path, body, report in plan:
    if WRITE:
        path.write_bytes(body)
    print(("written: " if WRITE else "dry: ") + report)
print(f"MEMORY.md left unchanged at {len(index)} bytes (limit 24.4 KB): over the limit before this run")
