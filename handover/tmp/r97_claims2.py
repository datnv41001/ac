"""Run 97: second read-only probe: the section that holds a ledger row, and the raw-SQL helper names and assert lines of the
part-five tests.
Usage: r97_claims2.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
res = []
rows = (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


def section_of(n):
    for i in range(n, -1, -1):
        if rows[i].startswith("## "):
            return f"@{i} {rows[i][:90]}"
    return "?"


for n in (13, 19, 184, 263, 368, 369, 370, 409):
    res.append(f"row @{n} ({rows[n][:50]!r}) is in section {section_of(n)}")
src = (repo / "tests/test_influence_execution.py").read_text(encoding="utf-8")
res.append("raw helper definitions: " + ", ".join(f"{m.group(0)}@{src[:m.start()].count(chr(10)) + 1}" for m in re.finditer(r"(?m)^def (raw\w+|sequence\w*|\w*raw\w*)\(", src)))
res.append("names used in the part-five tests: " + ", ".join(sorted(set(re.findall(r"\b(raw_\w+|\w+_raw\w*|positive\w*|control\w*)\b", src[src.index('RECEIPT = '):src.index('class SameConnection')])))))
start = src.index("RECEIPT = ")
end = src.index("class SameConnection")
for name, body in re.findall(r"(?m)^def (test_\w+)\(.*?\n(.*?)(?=^def |^class |\Z)", src[start:end], re.S | re.M):
    res.append(f"== {name} ({len(body)} chars)")
    for line in body.split("\n"):
        s = line.strip()
        if s.startswith(("assert ", "assert(", "for ", "with ", "}, {")) or "raw_" in s or "raw(" in s or "def " in s:
            res.append("   " + s[:190])
Path(out).write_text("\n".join(res) + "\n", encoding="utf-8")
print("lines", len(res))
