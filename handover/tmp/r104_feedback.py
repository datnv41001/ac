"""Run 104: append what this run taught to two feedback memory notes (append-only; each file must not hold its marker yet) and extend
the hooks of their two lines in the index. Dry by default (prints the lengths); --write applies.
Usage: r104_feedback.py <memory dir> [--write]"""
import sys
from pathlib import Path

MEM = Path(sys.argv[1])
WRITE = "--write" in sys.argv[2:]
NOTES = {
    "feedback/amc-read-the-preview-not-only-the-lint.md": ("Run 104:", (
        "Run 104: four sentences of the first preview were wrong although the lint said `problems 0`: «Lịch» and the checkpoint said «ở đầu lượt 102 và "
        "lượt 104» where the row's convention names the previous locked run and this one (103 and 104: read what the old text named before composing the new); "
        "`r104.py` (a closing) was listed among the models of a page part; the model sentence merged `r91.py` and `r104.py` under a parenthetical true of r91 "
        "only; lesson 152 claimed «20 variants on SQLite» while the day's log in front of me said 17 collected on both arms (a number typed from memory "
        "against the log). A comparison of two previews by line pairs matches a line that exists only in the new preview (a field of another sheet) against a "
        "wrong old line with the same 24-character label: check such a line against `git show HEAD~1:<doc>` by the counted replacement it was made with."
    )),
    "feedback/amc-closing-library-gotchas.md": ("(107)", (
        "(107) Closing an item by verification without a code change (run 104, `r104.py` from `r91.py`): the sheet moves to archive part E as a block of 29 "
        "lines [heading, '', closing paragraph, '', opening paragraph, '', priority paragraph, '', table header, separator, 15 fields, '', «Kết quả», '', "
        "«Thách thức dành cho người phản biện»] inserted before `## F.`; the preview lists a moved line only when it differs from every committed archive line, "
        "so the two table rows do not appear (25 archive lines, not 27); nine fields must equal the old sheet byte for byte and six grow by a suffix; a spot "
        "check that indexes the block must count the blanks (run 104: one check of mine failed on its own index). (108) The read-only agent takes longer as the "
        "ledger grows (526 wrapped lines: 836 s, 2.4 M tokens, 27 tool uses): launch it right after the lock, prepare every closing and post-release tool while "
        "it reads, and wait with a bounded foreground loop on a marker of its report file (a heading count), never by ending the turn; its metadata.json is final "
        "only at the completion notification. (109) When a checkpoint moves a plan by one run, the handoff sentence in field 15 of the OTHER item's sheet keeps "
        "the old run number (AD-60 field 15 said run 104 after run 103 had moved it to 105): the full read found it; a counted swap on the row found by its "
        "content (two sheets share every `| N. … |` label, so `c._line` cannot find it). (110) `c.fact(...)` returns its dict: keep the dict (`IA = c.fact(...)`), "
        "not one key taken from it and another looked up elsewhere. (111) A dry run before the agent has reported is allowed only with `--agent-pending` (and "
        "`--dry`): the agent numbers are placeholders there and the real write refuses to run without the report."
    )),
}
ADDS = {
    "- [Read the preview, not only the lint](feedback/amc-read-the-preview-not-only-the-lint.md)":
        "; run 104: four more sentences (a run pair against the row's convention, a model listed in the wrong list, a merged model sentence, a number typed against the log)",
    "- [AMC closing library gotchas](feedback/amc-closing-library-gotchas.md)":
        "; run 104: closing by verification = a 29-line block before `## F.`, the agent's wait is a bounded foreground loop, a moved plan leaves the other sheet's field 15 stale",
}
for name, (marker, text) in NOTES.items():
    path = MEM / name
    body = path.read_text(encoding="utf-8")
    assert marker not in body, (name, marker)
    if WRITE:
        path.write_text(body.rstrip("\n") + "\n\n" + text + "\n", encoding="utf-8", newline="\n")
        print("appended:", name, len(body), "->", len(path.read_text(encoding="utf-8")))
    else:
        print("dry:", name, len(body), "-> +", len(text))
INDEX = MEM / "MEMORY.md"
text = INDEX.read_text(encoding="utf-8")
lines = text.split("\n")
for start, add in ADDS.items():
    hits = [i for i, line in enumerate(lines) if line.startswith(start)]
    assert len(hits) == 1, (start[:50], len(hits))
    assert add not in lines[hits[0]]
    lines[hits[0]] = lines[hits[0]].rstrip() + add
new = "\n".join(lines)
if WRITE:
    INDEX.write_text(new, encoding="utf-8", newline="\n")
    print("index hooks extended; MEMORY.md", len(text), "->", len(new), "chars")
else:
    print("dry: index", len(text), "->", len(new))
