"""Run 129 (main session): prints the CHANGED passages of the REAL preview (tmp/r129_preview.txt of the dry run) as plain text: every new
or changed row of the ledger and the archive against the row it replaces in Git HEAD (the item commit of run 129, whose parent is
the records commit of run 128): the changed regions by a token diff, merged when closer than MERGE characters, each printed as the
NEW text with CTX characters of context on both sides; whole new rows in full. The token diff of the records agent (r129_previewdiff.py)
shows what was removed and added; this one shows what the committed text will read like where it changed.
Model: tmp/r128m_readpreview.py.
Usage: r129m_readpreview.py <repo> <W> [git rev to compare against, default HEAD]"""
import difflib
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
BASE = sys.argv[3] if len(sys.argv) > 3 else "HEAD"
text = (W / "tmp" / "r129_preview.txt").read_text(encoding="utf-8")
assert text.startswith("r129: ledger lines "), text[:60]
print(text.split("\n")[0], "| compared with", BASE)
DOCS = {"LEDGER": "docs/AMC-AUTO-DEV-LEDGER.md", "ARCHIVE": "docs/AMC-AUTO-DEV-ARCHIVE.md", "LESSONS": "docs/AMC-AUTO-DEV-LESSONS.md"}
ORDER = ["LEDGER", "ARCHIVE", "LESSONS"]
tok = re.compile(r"\S+|\s+")
CTX, MERGE = 260, 170


def old_rows(name):
    out = subprocess.run(["git", "-C", str(repo), "show", f"{BASE}:{DOCS[name]}"], capture_output=True, encoding="utf-8", check=True).stdout
    return out.replace("\r\n", "\n").split("\n")


positions = [text.find("\n" + n + "\n") for n in ORDER] + [text.find("\nPROBLEMS")]
assert all(p >= 0 for p in positions[:3]), positions
total = 0
for i, name in enumerate(ORDER):
    start = positions[i] + len(name) + 2
    end = positions[i + 1] if i + 1 < len(positions) and positions[i + 1] >= 0 else len(text)
    rows = [r for r in text[start:end].split("\n") if r.strip()]
    old = old_rows(name)
    oldset = set(old)
    print(f"\n##### {name}: {len(rows)} new or changed rows (HEAD rows {len(old)})")
    for r in rows:
        if r in oldset:
            continue
        same = [o for o in old if o[:12] == r[:12]]
        best = max(same, key=lambda o: difflib.SequenceMatcher(None, o, r, autojunk=False).quick_ratio()) if same else ""
        ratio = difflib.SequenceMatcher(None, best, r, autojunk=False).ratio() if best else 0.0
        if not best or ratio < (0.5 if name == "LEDGER" else 0.9):
            print(f"\n=== NEW ROW ({len(r)} chars):\n{r}")
            total += len(r)
            continue
        bt, rt = tok.findall(best), tok.findall(r)
        offs, at = [], 0
        for t in rt:
            offs.append(at)
            at += len(t)
        regions = []
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, bt, rt, autojunk=False).get_opcodes():
            if tag == "equal":
                continue
            a = max(0, offs[j1] - CTX) if j1 < len(offs) else max(0, len(r) - CTX)
            b = min(len(r), (offs[j2 - 1] + len(rt[j2 - 1]) if j2 > j1 else offs[j1]) + CTX) if j2 <= len(offs) else len(r)
            if regions and a <= regions[-1][1] + MERGE:
                regions[-1] = (regions[-1][0], max(regions[-1][1], b))
            else:
                regions.append((a, b))
        shown = sum(b - a for a, b in regions)
        total += shown
        print(f"\n=== CHANGED ROW ({len(best)} -> {len(r)} chars, same {ratio:.3f}; {len(regions)} region(s), {shown} chars shown): {r[:80]}…")
        for a, b in regions:
            print(f"--- [{a}:{b}] …{r[a:b]}…")
print(f"\n##### characters printed: {total}")
if "\nPROBLEMS" in text:
    print("##### PROBLEMS part:", text[text.index("\nPROBLEMS"):][:400])
