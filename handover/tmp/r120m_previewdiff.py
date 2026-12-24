"""Run 120 (main session): a reading aid for the records preview. The preview of the closing tool lists every changed row whole
(the three longest rows have ten thousand characters each); this tool prints, for every row that is new or changed between the
ledger (archive, lessons) of 24b7299 and the ledger of the records commit on the rehearsal clone, ONLY the inserted or replaced
passages, each with 90 characters of context on both sides, and a whole row when it has no counterpart before. Nothing is
interpreted: the text comes from Git, the diff from difflib. The main session reads every line of the output.
Usage: r120m_previewdiff.py <records clone> <before rev> <out>"""
import difflib
import subprocess
import sys
from pathlib import Path

clone, before, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
CTX = 90


def show(rev, name):
    return subprocess.run(["git", "-C", str(clone), "show", f"{rev}:{name}"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")


lines = []
for name in ("docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"):
    old, new = show(before, name), show("HEAD", name)
    oldset = set(old)
    lines.append(f"##### {name}: rows before {len(old)}, after {len(new)}")
    for n, row in enumerate(new):
        if row in oldset or not row.strip():
            continue
        key = row[:48]
        best = max(old, key=lambda o: difflib.SequenceMatcher(None, o[:400], row[:400], autojunk=False).quick_ratio() if o[:12] == row[:12] or row[:4] in ("| 5.", "| 10", "| 11", "| 14", "| 15") else 0)
        ratio = difflib.SequenceMatcher(None, best, row, autojunk=False).ratio() if best[:12] == row[:12] or (best[:2] == row[:2] and best[:4].isdigit()) else 0
        if ratio < (0.5 if name.endswith("LEDGER.md") else 0.9):  # the archive gains whole rows (journal, measurements): a near row is no counterpart
            lines.append(f"=== NEW ROW after line {n + 1} ({len(row)} chars): {row}")
            continue
        lines.append(f"=== CHANGED ROW after line {n + 1} | {row[:70]}… | {len(best)} -> {len(row)} chars, same {ratio:.3f}")
        sm = difflib.SequenceMatcher(None, best, row, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                continue
            pre = row[max(0, j1 - CTX):j1]
            post = row[j2:j2 + CTX]
            lines.append(f"  [{tag}] …{pre}⟦-{best[i1:i2]}⟧⟦+{row[j1:j2]}⟧{post}…")
out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(f"{len(lines)} lines, {sum(len(x) for x in lines)} chars -> {out.name}")
