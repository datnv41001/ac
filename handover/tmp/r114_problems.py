"""Run 114: print each problem of the preview with the text around it (UTF-8 safe; nothing is cut in the middle of a character).
usage: r114_problems.py <preview>"""
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
head, _, rest = text.partition("\n\nLEDGER\n\n")
print(head)
parts = re.split(r"\n\n(ARCHIVE|LESSONS|PROBLEMS)\n\n", "\n" + rest)
sections = {"LEDGER": parts[0].strip("\n").split("\n") if parts[0].strip() else []}
for n in range(1, len(parts), 2):
    sections[parts[n]] = parts[n + 1].strip("\n").split("\n") if parts[n + 1].strip() else []
print({k: len(v) for k, v in sections.items()})
for line in sections.get("PROBLEMS", []):
    m = re.match(r"(\d+): (.*)", line)
    if not m:
        print("PROBLEM LINE (other):", line[:300])
        continue
    where = re.search(r"in …(.*)…$", m.group(2))
    kind = m.group(2).split(":")[0]
    if kind.startswith("NUMBER NOT A FACT"):
        print(f"{kind}: …{where.group(1) if where else ''}…")
        continue
    for name, lines in sections.items():
        if name == "PROBLEMS" or int(m.group(1)) >= len(lines):
            continue
        row = lines[int(m.group(1))]
        for hit in re.finditer(r"[^\s]  +[^\s]", row):
            print(f"{name} line {m.group(1)} [{row[:50]}] DOUBLE SPACE at {hit.start()}: …{row[max(0, hit.start() - 60):hit.end() + 60]}…")
        for hit in re.finditer(r"[a-zà-ự]\.[A-ZĐỞÀ-Ự0-9]", row):
            print(f"{name} line {m.group(1)} [{row[:50]}] GLUED at {hit.start()}: …{row[max(0, hit.start() - 60):hit.end() + 60]}…")
        if kind.startswith("BRACES") or kind.startswith("ROW WITHOUT") or kind.startswith("EMPTY"):
            print(f"{name} line {m.group(1)} [{row[:50]}] {kind}: …{row[-120:]}…")
