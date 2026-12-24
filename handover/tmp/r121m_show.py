# r121m_show.py — print passages of a UTF-8 text around needles (run 121, main session; reading aid, writes nothing else).
# Usage: r121m_show.py <text file> <out file> <before> <after> <needle> [<needle> ...]
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
out, before, after = Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
with open(out, "w", encoding="utf-8", newline="\n") as handle:
    for needle in sys.argv[5:]:
        hits = []
        start = 0
        while True:
            i = text.find(needle, start)
            if i < 0:
                break
            hits.append(i)
            start = i + 1
        handle.write(f"##### {needle!r}: {len(hits)} hit(s)\n")
        for i in hits[:3]:
            handle.write(f"@{i}: …{text[max(0, i - before):i + len(needle) + after]}…\n\n")
print("written", out, "chars", out.stat().st_size)
