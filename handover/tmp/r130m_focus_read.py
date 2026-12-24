"""Run 130 (main session): the READING aid for a preview of the records (model of the reading: tmp/r130m_readpreview.py, whose output
this tool takes as input). Run 129 used it for the moved sheet of a closing; run 130 has a NEW sheet in section 8, which the
readpreview prints as whole NEW rows and which the main session reads in full, so this tool is needed only when a numbered sheet
row of the preview has a counterpart with the same number in the committed sheet (ledger <base rev>, section 8): then it prints
only the regions that differ, with CONTEXT characters on both sides, and states the length of the equal rest; every other line of
the readpreview output is printed as it is. Every output line is wrapped at WRAP characters. Nothing is judged here.
Usage: r130m_focus_read.py <repo> <readpreview output file> <out file> [base rev, default 7dbd3be]"""
import difflib
import re
import subprocess
import sys
from pathlib import Path

repo, source, target = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
BASE = sys.argv[4] if len(sys.argv) > 4 else "7dbd3be"
CTX, WRAP = 220, 1000
tok = re.compile(r"\S+|\s+")
old_text = subprocess.run(["git", "-C", str(repo), "show", f"{BASE}:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n")
old_rows = old_text.split("\n")
STARTS = [i for i, line in enumerate(old_rows) if line.startswith("### AD-61 · ")]
if not STARTS:  # the sheet is NEW in this preview (run 130): there is no committed counterpart to focus on
    target.write_text("\n".join(line[:WRAP] for line in source.read_text(encoding="utf-8").split("\n")) + "\n", encoding="utf-8", newline="\n")
    print(f"no sheet of AD-61 in the ledger at {BASE}: nothing to focus on (the sheet is new); the input was copied to {target.name}")
    sys.exit(0)
start = STARTS[0]
end = next(i for i in range(start + 1, len(old_rows)) if old_rows[i].startswith(("### ", "## ")))
sheet_old = {re.match(r"^\| (\d+)\. ", old_rows[i]).group(1): old_rows[i] for i in range(start, end) if re.match(r"^\| (\d+)\. ", old_rows[i])}
assert sorted(sheet_old, key=int) == [str(n) for n in range(1, 16)], sorted(sheet_old)
out, equal_rows = [], []
for line in source.read_text(encoding="utf-8").split("\n"):
    m = re.match(r"^\| (\d+)\. ", line)
    if m and m.group(1) in sheet_old:
        before = sheet_old[m.group(1)]
        if before == line:
            equal_rows.append(m.group(1))
            out.append(f"[sheet field {m.group(1)}: {len(line)} chars, IDENTICAL to the committed field]")
            continue
        bt, rt = tok.findall(before), tok.findall(line)
        offs, at = [], 0
        for t in rt:
            offs.append(at)
            at += len(t)
        regions = []
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, bt, rt, autojunk=False).get_opcodes():
            if tag == "equal":
                continue
            a = max(0, offs[j1] - CTX) if j1 < len(offs) else max(0, len(line) - CTX)
            b = min(len(line), (offs[j2 - 1] + len(rt[j2 - 1]) if j2 > j1 else offs[j1]) + CTX) if j2 <= len(offs) else len(line)
            if regions and a <= regions[-1][1] + 100:
                regions[-1] = (regions[-1][0], max(regions[-1][1], b))
            else:
                regions.append((a, b))
        out.append(f"[sheet field {m.group(1)}: {len(before)} -> {len(line)} chars; {len(regions)} changed region(s); {len(bt)} tokens before, {len(rt)} after]")
        for a, b in regions:
            out.append(f"--- [{a}:{b}] …{line[a:b]}…")
        continue
    out.append(line)
wrapped = []
for line in out:
    while len(line) > WRAP:
        cut = line.rfind(" ", WRAP - 400, WRAP)
        cut = cut if cut > 0 else WRAP
        wrapped.append(line[:cut] + " [wrap]")
        line = "      " + line[cut:].lstrip(" ")
    wrapped.append(line)
target.write_text("\n".join(wrapped) + "\n", encoding="utf-8", newline="\n")
print(f"{len(wrapped)} wrapped lines, {sum(len(x) for x in wrapped)} chars -> {target.name}; sheet fields identical to the committed ones: {', '.join(equal_rows) or 'none'}")
