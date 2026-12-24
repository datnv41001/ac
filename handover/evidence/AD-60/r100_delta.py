"""Run 100, read-only: print only what the dry-run preview changes in each ledger line (the inserted or replaced passages with a little
context against the committed line), and the new archive and lesson lines whole. Usage: r100_delta.py <repo> <preview> <out>"""
import difflib
import re
import subprocess
import sys
from pathlib import Path

repo, preview, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
text = preview.read_text(encoding="utf-8").split("\n")
blocks, name = {}, None
for line in text:
    if line in ("LEDGER", "ARCHIVE", "LESSONS", "PROBLEMS"):
        name = line
        blocks[name] = []
    elif name:
        blocks[name].append(line)
old = subprocess.run(["git", "-C", str(repo), "show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md"], capture_output=True, text=True, encoding="utf-8", check=True).stdout.replace("\r\n", "\n").split("\n")
res = []
for new in [line for line in blocks["LEDGER"] if line.strip()]:
    same = [line for line in old if line[:24] == new[:24]]
    if not same:
        res.append("NEW LINE: " + new)
        continue
    ops = [(tag, same[0][a:b], new[c:d]) for tag, a, b, c, d in difflib.SequenceMatcher(None, same[0], new, autojunk=False).get_opcodes() if tag != "equal"]
    res.append(f"CHANGED {new[:40]!r} ({len(same[0])} -> {len(new)} chars, {len(ops)} passages)")
    for tag, before, after in ops:
        pos = new.find(after) if after else -1
        lead = new[max(0, pos - 60):pos] if pos >= 0 else ""
        res.append(f"   [{tag}] …{lead}>>>{after}<<<" + (f"  (was: {before[:80]!r})" if before else ""))
res.append("===== ARCHIVE (new lines, whole)")
res += [line for line in blocks["ARCHIVE"] if line.strip()]
res.append("===== LESSONS")
res += [line for line in blocks["LESSONS"] if line.strip()]
res.append("===== PROBLEMS: " + str([line for line in blocks["PROBLEMS"] if line.strip()]))
out.write_text("\n".join(res) + "\n", encoding="utf-8")
print(len(res), "lines;", out.stat().st_size, "bytes")
