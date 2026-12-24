import sys
from pathlib import Path
path = Path(sys.argv[1])
lines = path.read_text(encoding="utf-8").split("\n")
pairs = {
    'assert lines[at[0] - 4].startswith("- Next run order written in the ledger after run 43: run 44")': 'assert lines[at[0] - 3].startswith("- Next run order written in the ledger after run 43: run 44")',
    'assert lines[at[0] - 3].startswith("- SUPERSEDED after run 44") and lines[at[0] - 2].startswith("- Forty-fourth scheduled run")': 'assert lines[at[0] - 2].startswith("- SUPERSEDED after run 44") and lines[at[0] - 1].startswith("- Forty-fourth scheduled run")',
    'assert lines[first_changed + 1:at[0] - 3] == old_lines[first_changed + 1:at[0] - 3], "a line between the state bullet and the new record changed"': 'assert lines[first_changed + 1:at[0] - 2] == old_lines[first_changed + 1:at[0] - 2], "a line between the state bullet and the new record changed"',
}
text = "\n".join(lines)
for old, new in pairs.items():
    assert text.count(old) == 1, old[:50]
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="")
print("verify script fixed")
