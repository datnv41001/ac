"""Run 103: extend the hooks of two feedback lines in the memory index (each line is found by its link, extended at its end).
Usage: r103_index.py <memory dir>"""
import sys
from pathlib import Path

INDEX = Path(sys.argv[1]) / "MEMORY.md"
text = INDEX.read_text(encoding="utf-8")
lines = text.split("\n")
ADDS = {
    "- [Read the preview, not only the lint](feedback/amc-read-the-preview-not-only-the-lint.md)": (
        "; run 103: three wrong sentences passed the lint (a carried claim, a history swallowed by a regex, a model described as it was meant to be, "
        "not as it ran), `r102_changes.py` prints a middle whole only above 300 chars (`r103_mids2.py` for the rest), the real preview is compared "
        "with the provisional one"),
    "- [AMC closing library gotchas](feedback/amc-closing-library-gotchas.md)": (
        "; run 103: the provisional placeholder starts with the asserted first line, a pytest column default takes the execution context, a mutant "
        "reads names through the module under test, a new evidence folder needs an empty `tools-sha256.txt`, a missing sheet is written BEFORE the code"),
}
for start, add in ADDS.items():
    hits = [i for i, line in enumerate(lines) if line.startswith(start)]
    assert len(hits) == 1, (start[:50], len(hits))
    assert add not in lines[hits[0]]
    lines[hits[0]] = lines[hits[0]].rstrip() + add
new = "\n".join(lines)
assert len(new) > len(text)
INDEX.write_text(new, encoding="utf-8", newline="\n")
print("index hooks extended; MEMORY.md", len(text), "->", len(new), "chars")
