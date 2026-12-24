"""Run 105: append what this run taught to three feedback memory notes (append-only; each file must not hold its marker yet) and extend
the hooks of their three lines in the index. Dry by default (prints the lengths); --write applies.
Usage: r105_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv[2:]
MARK = "Run 105:"
NOTES = {
    "feedback/amc-read-the-preview-not-only-the-lint.md": (
        "Run 105: one sentence of the provisional preview was wrong and reading found it: the repair of a doubled phrase was dated «từ lượt 103» because the script "
        "computed «the run before minus one» for a defect that the run before (104) had left. Derive the origin of a defect by command (count the phrase in "
        "`git show <records commit>:<ledger>` and in its parent) and assert that it equals the run the text names. The prefix/suffix cut of `r102_changes.py` hides a "
        "duplication when the new text ends with the words that begin the kept suffix: my run-104 write left «dựng giao diện phần bốn dựng giao diện phần bốn» in two "
        "rows, the tool printed a clean middle and the spot check of that run passed. Read the characters AFTER each middle too, and count in the whole ledger every "
        "phrase a rewrite touches (0 left, 2 before, both asserted)."),
    "feedback/amc-closing-library-gotchas.md": (
        "(112) `c.pytest_log` reads a green log only: a red `-q` journey log has no «passed» in its verdict line and the parser dies on `.group`; parse journey logs with "
        "`summary_of` of `run_docs_lib` and count the words yourself. (113) The «Lượt trước» row writes HH:MM while the release log writes HH:MM:SS: a labels regex typed "
        "with seconds fails on the row. (114) `browser-observations-*.json` lists the viewports in the order of the file (1440, 820, 390): take that order, never sort. "
        "(115) Anchors typed from a summary: the models of the recent runs sit in the «mẫu:» list of «Việc ưu tiên» in the checkpoint, not in the long model list of "
        "«Khâu chốt»; print the list from the file before adding to it. (116) The hash listing goes stale when a later tool rewrites a listed file: the final token scan "
        "of run 102 rewrote `token-scan-102.txt` after its listing (found at run 105 as «listed but changed»); run the hash flow LAST, or rerun it after a late write "
        "(a second pass only updates). (117) Prove a new spot check live with a seeded error in a temporary `git clone --shared` of the repo (detach and commit in the "
        "clone only, delete it afterwards): with the doubled phrase seeded back the check failed where it had to, and the main repo stayed clean."),
    "feedback/amc-ledger-full-read-in-heavy-context.md": (
        "Run 105: the reader was an Explore agent. It has no Write tool, so its report came inline in its final answer; the main session saved it verbatim "
        "(`$W/tmp/r105-ledger-read.txt`: 502 wrapped lines, 420369 tokens, 13 tool uses, 426 s). It found a defect of the run before that the closing checks and the spot "
        "check of that run had passed: a doubled phrase in two rows. Ask the reader for repeated words inside one sentence, not only for stale rows."),
}
HOOKS = {
    "- [Read the preview, not only the lint](feedback/amc-read-the-preview-not-only-the-lint.md)": (
        "; run 105: a run number computed by arithmetic named the wrong origin of a defect (derive it by command and assert), and the cut of the change tool hid a "
        "duplication (read the characters after the middle, count the phrase in the whole ledger)"),
    "- [AMC closing library gotchas](feedback/amc-closing-library-gotchas.md)": (
        "; run 105: `c.pytest_log` cannot read a red `-q` journey log (use `summary_of`), the «Lượt trước» row writes HH:MM, the viewports of the observations JSON keep "
        "the file's order, the recent models sit in the «mẫu:» list of «Việc ưu tiên», hash LAST (a late token scan had staled the listing of run 102), a seeded error in "
        "a temporary `--shared` clone proves a spot check"),
    "- [AMC ledger full read in a heavy context](feedback/amc-ledger-full-read-in-heavy-context.md)": (
        "; run 105: an Explore reader has no Write tool (its report is inline: save it verbatim) and caught a doubled phrase the spot check had passed (ask for repeated words)"),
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
    assert b"run 105:" not in lines[hits[0]], prefix[:50]
    lines[hits[0]] = lines[hits[0]] + hook.encode("utf-8")
body = eol.join(lines)
assert body.count(b"run 105:") == len(HOOKS)
plan.append((index, body, f"MEMORY.md: {len(data)} -> {len(body)} bytes"))
for path, body, report in plan:
    if WRITE:
        path.write_bytes(body)
    print(("written: " if WRITE else "dry: ") + report)
