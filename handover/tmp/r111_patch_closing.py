import sys
from pathlib import Path
path = Path(sys.argv[1])
data = path.read_text(encoding="utf-8")
edits = [
    ('SPANS = re.search(r"hunks (\d+) \| spans (\d+)", (W / "tmp" / "r111-doc-spans.status").read_text(encoding="utf-8"))\nassert PM and SPANS and int(PM.group(1)) == DOC_LINES, (PM and PM.group(0), SPANS and SPANS.group(0))\nPT = c.fact(patch_edits=int(PM.group(2)), diff_hunks=int(SPANS.group(1)), diff_spans=int(SPANS.group(2)))',
     'SPANS = (W / "tmp" / "r111-doc-spans.out").read_text(encoding="utf-8")\nHUNKS, SPANC = SPANS.count("\n=== hunk "), SPANS.count("\n  before: ")\nassert PM and HUNKS and SPANC and int(PM.group(1)) == DOC_LINES, (PM and PM.group(0), HUNKS, SPANC)\nPT = c.fact(patch_edits=int(PM.group(2)), diff_hunks=HUNKS, diff_spans=SPANC)'),
]
for old, new in edits:
    assert data.count(old) == 1, (old[:60], data.count(old))
    data = data.replace(old, new)
path.write_text(data, encoding="utf-8", newline="\n")
print("patched", len(edits))
