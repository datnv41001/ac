"""Scan the governance documents for characters and slips that should not be there."""
import re, sys
from pathlib import Path

cjk = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef\u3000-\u303f]")
slips = ["chartter", "tisinh", "hội chả", "reached", "charter", "Activity", "tám góc", "  ", " ,", " .", "sag ", "đc ", "ko ", "bn ", "sự sag", "nghien"]
for name in sys.argv[1:]:
    path = Path(name)
    lines = path.read_text(encoding="utf-8").splitlines()
    whole = path.name != "HANDOFF.md"
    hits = []
    for number, line in enumerate(lines, 1):
        if not whole and not 3 <= number <= 6:
            continue
        if cjk.search(line):
            hits.append((number, "CJK/fullwidth", cjk.search(line).group()))
        for slip in slips:
            index = line.find(slip)
            if index >= 0:
                hits.append((number, repr(slip), line[max(0, index - 25):index + 30]))
    print(f"{path.name}: {len(lines)} lines, {len(hits)} hits")
    for hit in hits:
        print("   ", hit)
