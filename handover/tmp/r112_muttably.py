"""Run 112: table of every mutation log of the influence line: the mutated functions, the result line. Read-only.
Usage: r112_muttably.py <W> <out>"""
import re
import sys
from pathlib import Path

W, OUT = Path(sys.argv[1]), Path(sys.argv[2])
names = ["logs/AD-60b-mutate.log", "evidence/AD-60/mutate-93.log", "logs/AD-60c-mutate.log", "evidence/AD-60/mutate-94.log", "logs/AD-60d-mutate.log", "evidence/AD-60/mutate-95.log",
         "logs/AD-60e-mutations.log", "logs/AD-60e-mutations-b.log", "evidence/AD-60/mutate-96.log", "evidence/AD-60/mutate-b-96.log", "logs/AD-60f-mutations.log",
         "evidence/AD-60/mutate-97.log", "logs/AD-60p-mutations.log", "evidence/AD-60/mutations-109.log"]
out = []
for name in names:
    path = W / name
    if not path.exists():
        out.append(f"{name}: MISSING")
        continue
    text = path.read_bytes().decode("utf-8", errors="replace")
    funcs = re.findall(r"def (\w+)\(", text)
    result = re.findall(r"RESULT: .*", text)
    killed = re.findall(r"\| (KILLED|SURVIVED OR NOT REVERTED)", text)
    out.append(f"{name} [{len(text)} chars, {len(text.splitlines())} lines] | result: {result[-1] if result else 'NONE'} | KILLED {killed.count('KILLED')} SURVIVED {killed.count('SURVIVED OR NOT REVERTED')} | functions: {sorted(set(funcs))}")
OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
print("written", OUT.name)
