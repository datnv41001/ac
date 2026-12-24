"""Run 120 (main session): the changed-passages view of a PREVIEW FILE (the dry run under the lock writes the preview, not the
records): every row of the LEDGER, ARCHIVE and LESSONS sections of the preview is compared with the rows of the same document
at the given revision; only inserted or replaced passages are printed with 90 characters of context on both sides, a whole row
when it has no counterpart (in the archive a near row is no counterpart). The main session reads every line of the output.
Usage: r120m_previewdiff2.py <repo> <before rev> <preview file> <out>"""
import difflib
import subprocess
import sys
from pathlib import Path

repo, before, preview, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
CTX = 90


def show(rev, name):
    return subprocess.run(["git", "-C", str(repo), "show", f"{rev}:{name}"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")


text = preview.read_text(encoding="utf-8")
assert text.startswith(("r120: ledger lines ", "r120s: ledger lines ")), text[:40]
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
        best = max(old, key=lambda o: difflib.SequenceMatcher(None, o[:400], row[:400], autojunk=False).quick_ratio() if o[:12] == row[:12] or row[:4] in ("| 5.", "| 10", "| 11", "| 14", "| 15") else 0)
        ratio = difflib.SequenceMatcher(None, best, row, autojunk=False).ratio() if best[:12] == row[:12] or (best[:2] == row[:2] and best[:4].isdigit()) else 0
        if ratio < (0.5 if name == "LEDGER" else 0.9):
            lines.append(f"=== NEW ROW ({len(row)} chars): {row}")
            continue
        lines.append(f"=== CHANGED ROW | {row[:70]}… | {len(best)} -> {len(row)} chars, same {ratio:.3f}")
        sm = difflib.SequenceMatcher(None, best, row, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal":
                lines.append(f"  [{tag}] …{row[max(0, j1 - CTX):j1]}⟦-{best[i1:i2]}⟧⟦+{row[j1:j2]}⟧{row[j2:j2 + CTX]}…")
out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print(f"{len(lines)} lines, {sum(len(x) for x in lines)} chars -> {out.name}")
