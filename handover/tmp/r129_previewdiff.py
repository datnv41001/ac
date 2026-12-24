"""Run 129: the changed passages of a PREVIEW FILE against the rows of the previous records commit, as a TOKEN diff with
context (the character diff is noisy on long shifted rows); whole new rows; every output line wrapped. The main session
reads every line of the output. Copy of tmp/r128_previewdiff.py with this run's names.
Usage: r128_previewdiff.py <repo> <before rev> <preview file> <out> [context chars]"""
import difflib
import re
import subprocess
import sys
from pathlib import Path

repo, before, preview, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
CTX = int(sys.argv[5]) if len(sys.argv) > 5 else 160
WRAP = 900
tok = re.compile(r"\S+|\s+")


def show(rev, name):
    return subprocess.run(["git", "-C", str(repo), "show", f"{rev}:{name}"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")


text = preview.read_text(encoding="utf-8")
assert text.startswith("r129: ledger lines "), text[:40]
sections = {"LEDGER": "docs/AMC-AUTO-DEV-LEDGER.md", "ARCHIVE": "docs/AMC-AUTO-DEV-ARCHIVE.md", "LESSONS": "docs/AMC-AUTO-DEV-LESSONS.md"}
lines = [text.split("\n")[0]]
for name, doc in sections.items():
    start = text.index("\n" + name + "\n") + len(name) + 2
    end = min([text.find("\n" + other + "\n", start) for other in ("ARCHIVE", "LESSONS", "PROBLEMS") if text.find("\n" + other + "\n", start) >= 0] + [len(text)])
    new = [row for row in text[start:end].split("\n") if row.strip()]
    old = show(before, doc)
    oldset = set(old)
    lines.append(f"##### {name} ({doc}): rows before {len(old)}, new or changed in the preview {len(new)}")
    for row in new:
        if row in oldset:
            continue
        best = max(old, key=lambda o: difflib.SequenceMatcher(None, o[:400], row[:400], autojunk=False).quick_ratio() if o[:12] == row[:12] or row[:4] in ("| 10", "| 11", "| 14", "| 15") else 0)
        ratio = difflib.SequenceMatcher(None, best, row, autojunk=False).ratio() if best[:12] == row[:12] or (best[:2] == row[:2] and best[:4].isdigit()) else 0
        if ratio < (0.5 if name == "LEDGER" else 0.9):
            lines.append(f"=== NEW ROW ({len(row)} chars): {row}")
            continue
        lines.append(f"=== CHANGED ROW ({len(best)} -> {len(row)} chars, same {ratio:.3f}) | {row[:90]}…")
        bt, rt = tok.findall(best), tok.findall(row)
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, bt, rt, autojunk=False).get_opcodes():
            if tag == "equal":
                continue
            before_text = "".join(bt[max(0, i1 - 40):i1])[-CTX:]
            after_text = "".join(bt[i2:i2 + 40])[:CTX]
            lines.append(f"  [{tag}] …{before_text}⟦-{''.join(bt[i1:i2])}⟧⟦+{''.join(rt[j1:j2])}⟧{after_text}…")
wrapped = []
for line in lines:
    while len(line) > WRAP:
        wrapped.append(line[:WRAP] + " ⏎")
        line = "    " + line[WRAP:]
    wrapped.append(line)
out.write_text("\n".join(wrapped) + "\n", encoding="utf-8", newline="\n")
print(f"{len(lines)} lines ({len(wrapped)} wrapped), {sum(len(x) for x in lines)} chars -> {out.name}")
