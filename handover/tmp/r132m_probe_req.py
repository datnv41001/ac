"""Run 132 (main session): READ-ONLY — the requirement rows of the negative-test matrix (the part before the section of AD-19) and the
upkeep rule line, to choose the requirement line of the matrix rows of part two of AD-61. Output: tmp/r132m-probe-req.out
Usage: r132m_probe_req.py"""
import re
from pathlib import Path

W = Path(__file__).resolve().parent.parent
raw = (W / "main" / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_bytes().decode("utf-8")
L = raw.replace("\r\n", "\n").split("\n")
out = []
for i, r in enumerate(L):
    if re.match(r"^\| (?:[1-8])(?: và [2-8])?(?: \(| \|)", r) or r.startswith("## ") or (i > 0 and L[i - 1].startswith("## ")):
        out.append(f"L{i + 1} [{len(r)}]: {r[:420]}")
out.append("--- lines naming audit:")
out += [f"L{i + 1} [{len(r)}]: {r[:500]}" for i, r in enumerate(L) if "audit" in r.lower() and not r.startswith("| 13")][:14]
up = L[253] if len(L) > 253 else ""
out.append(f"--- line 254 [{len(up)}]: {up[:600]}")
for i, r in enumerate(L):
    if "upkeep" in r.lower():
        out.append(f"L{i + 1} (upkeep) [{len(r)}]: {r[:600]}")
(W / "tmp" / "r132m-probe-req.out").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(f"written {len(out)} lines")
