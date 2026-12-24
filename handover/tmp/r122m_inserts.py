# r122m_inserts.py — run 122 (main session): the INSERTED passages of a changed-passages view (r122m_previewdiff.py output):
# for every changed row, the spans marked ⟦+…⟧ of at least 40 characters, in order, joined when they follow each other in
# the same diff line — the new text of the records, to proofread it without the character noise of the diff.
# Usage: r122m_inserts.py <view file> <out file>
import re
import sys

rows, current = [], None
for line in open(sys.argv[1], encoding="utf-8").read().split("\n"):
    if line.startswith("=== "):
        current = [line[4:140], []]
        rows.append(current)
        continue
    if current is None:
        continue
    spans = [m.group(1) for m in re.finditer(r"⟦\+(.*?)⟧", line)]
    joined = "".join(spans)
    if len(joined) >= 40:
        current[1].append(joined)
out = []
for head, passages in rows:
    out.append("")
    out.append("### " + head)
    for passage in passages:
        out.append("  + " + passage)
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("rows", len(rows), "| passages", sum(len(p) for _, p in rows), "| chars", sum(len(x) for _, p in rows for x in p))
