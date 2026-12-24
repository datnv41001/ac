"""Run 106: append what this run taught to three feedback memory notes (append-only; each file must not hold its marker yet) and extend
the hooks of their three lines in the index. Dry by default (prints the lengths); --write applies.
Usage: r106_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv[2:]
MARK = "Run 106:"
NOTES = {
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "Run 106: reading a compact delta of the preview found two wording errors before the write (a typo «nở» for «nới» in the decision row; a «còn» clause "
        "that left out the code still owed). The dry run of the MEMORY script showed the doubling class again, this time before the write: a cut made with "
        "`between(old, opening, next)` already starts with its opening words, so prefixing the opening doubles it; the composed text now asserts that every "
        "opening appears exactly once. A character-level diff of two long rows cannot be read: print word-level spans with the words on both sides and cut "
        "long rows to their changed end."),
    "feedback/amc-closing-library-gotchas.md": (
        "(118) A dry run while the suite runs needs its placeholder log AND the model-after file: a chain that fails before them leaves both missing and the "
        "dry run dies in `model_calls` (run 106). (119) A Python file patched through a quoted shell heredoc gets its escapes mangled again (run 106: a compile "
        "error; the file stayed intact only because the write follows the compile): patch tools with the Edit tool. (120) The metadata.json of a reader agent holds "
        "its whole prompt: when the prompt names «password» as a rule, a secret-word scan refuses the copy; keep the usage keys only. (121) In a row that repeats "
        "the same pattern in an older head (the floor row), `re.match` with a greedy `(.*)` reads the OLDER head: the spot check of run 106 failed on its own regex; "
        "use `.*?` or print the facts behind the failed check before blaming the record (two of its failures were its own). (122) `c.fact(...)`: a number typed "
        "inside a composed text (SHA-256, 1..240) must be registered as a fact or the lint stops the write."),
    "feedback/amc-ledger-full-read-in-heavy-context.md": (
        "Run 106: an Explore reader again (503 wrapped lines, 265056 tokens, 9 tool uses, 463 s); asking it for the handoff text verbatim (section F) replaced "
        "printing most anchors. Its findings about one run carrying three time labels (lock, suite end, write) and about opening times that differ between "
        "section 7 and the run table are a wording class to report, not to fix in a hurry."),
}
HOOKS = {
    "- [Read the preview, not only the lint](feedback/amc-read-the-preview-not-only-the-lint.md)": (
        "; run 106: a cut made with `between()` already opens with its opening words (prefixing it again doubles it: assert each opening once; caught in the dry "
        "run of the memory script), read word-level spans of long rows, never a character diff"),
    "- [AMC closing library gotchas](feedback/amc-closing-library-gotchas.md)": (
        "; run 106: a provisional dry run needs the placeholder AND the model-after file, patch tools with the Edit tool (a heredoc mangles escapes), keep the "
        "usage keys of a reader's metadata only, a greedy `(.*)` reads an older head of the floor row (use `.*?`), register a number typed into a text as a fact"),
    "- [AMC ledger full read in a heavy context](feedback/amc-ledger-full-read-in-heavy-context.md)": (
        "; run 106: ask the reader for the handoff text verbatim; one run carrying three time labels is a wording class to report"),
}
plan = []
for name, text in NOTES.items():
    path = MEM / name
    data = path.read_bytes()
    eol = b"\r\n" if b"\r\n" in data else b"\n"
    assert MARK.encode("utf-8") not in data, name
    body = data.rstrip(b"\r\n") + eol + eol + text.encode("utf-8") + eol
    plan.append((path, body, f"{name}: {len(data)} -> {len(body)} bytes"))
index = MEM / "MEMORY.md"
data = index.read_bytes()
eol = b"\r\n" if b"\r\n" in data else b"\n"
lines = data.split(eol)
for prefix, hook in HOOKS.items():
    hits = [i for i, line in enumerate(lines) if line.startswith(prefix.encode("utf-8"))]
    assert len(hits) == 1, (prefix[:50], len(hits))
    assert b"run 106:" not in lines[hits[0]], prefix[:50]
    lines[hits[0]] = lines[hits[0]] + hook.encode("utf-8")
body = eol.join(lines)
assert body.count(b"run 106:") == len(HOOKS)
plan.append((index, body, f"MEMORY.md: {len(data)} -> {len(body)} bytes"))
for path, body, report in plan:
    if WRITE:
        path.write_bytes(body)
    print(("written: " if WRITE else "dry: ") + report)
