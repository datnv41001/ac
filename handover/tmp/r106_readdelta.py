"""Run 106: a compact reading file: every changed row of the preview as its whole new middle (or whole row), and for the checkpoint
row only the changed spans with context on both sides; then the new archive and lesson lines. Also reports an adjacent doubled word
in any new row. Usage: r106_readdelta.py <repo> <preview> <out>"""
import difflib
import re
import subprocess
import sys
from pathlib import Path

repo, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
led_new = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
text = Path(preview).read_text(encoding="utf-8").split("\n")
a, b = text.index("LEDGER"), text.index("ARCHIVE")
new_rows = text[a + 2:b]
lines, doubled = [], []
for row in new_rows:
    if not row.strip():
        continue
    old = [r for r in led_new if r[:24] == row[:24]]
    tag = row[:46]
    if len(old) != 1:
        lines.append(f"##### NEW ROW (no committed row with the same first 24 characters): {tag}")
        lines.append(row)
    elif old[0] == row:
        continue
    elif row.startswith("**Checkpoint"):
        sm = difflib.SequenceMatcher(None, old[0], row, autojunk=False)
        lines.append(f"##### CHANGED SPANS of the checkpoint row ({len(old[0])} -> {len(row)} chars; 45 characters of context on each side)")
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op != "equal":
                lines.append(f"[{op}] …{row[max(0, j1 - 45):j1]}»{row[j1:j2]}«{row[j2:j2 + 45]}…")
    else:
        sm = difflib.SequenceMatcher(None, old[0], row, autojunk=False)
        spans = [x for x in sm.get_opcodes() if x[0] != "equal"]
        if len(spans) == 1:
            op, i1, i2, j1, j2 = spans[0]
            lines.append(f"##### CHANGED ROW {tag} ({len(old[0])} -> {len(row)} chars; one span; 50 characters before and after)")
            lines.append("BEFORE: …" + row[max(0, j1 - 50):j1])
            lines.append("NEW SPAN: " + row[j1:j2])
            lines.append("AFTER: " + row[j2:j2 + 50] + "…")
        else:
            # word by word: a span that is read whole with the words around it on both sides
            ot, nt = old[0].split(" "), row.split(" ")
            wt = [x for x in difflib.SequenceMatcher(None, ot, nt, autojunk=False).get_opcodes() if x[0] != "equal"]
            lines.append(f"##### CHANGED ROW {tag} ({len(old[0])} -> {len(row)} chars; {len(wt)} word spans; OLD first)")
            for op, a1, a2, b1, b2 in wt:
                lines.append(f"[{op}] before: «{' '.join(nt[max(0, b1 - 9):b1])}» | OLD: «{' '.join(ot[a1:a2])}» | NEW: «{' '.join(nt[b1:b2])}» | after: «{' '.join(nt[b2:b2 + 9])}»")
    for m in re.finditer(r"\b(\S+(?: \S+)?)\s+\1\b", row, re.I):
        doubled.append(f"{tag}: …{row[max(0, m.start() - 30):m.end() + 30]}…")
lines += ["", "===== ARCHIVE AND LESSONS (new lines, whole)"] + [r for r in text[b + 2:] if r.strip() and not r.startswith("PROBLEMS")]
Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
print("reading lines:", len(lines), "| doubled words in new rows:", doubled)
