"""Read-only: every occurrence of the given texts in the given documents, with context, written to one UTF-8 file for reading.
Usage: r62_find.py <out> <context before> <context after> <text>... -- <file>..."""
import sys
from pathlib import Path

out, before, after = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
rest = sys.argv[4:]
split = rest.index("--")
texts, files = rest[:split], rest[split + 1:]
L = []
for name in files:
    for n, line in enumerate(Path(name).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n"), start=1):
        seen = []
        for text in texts:
            start = 0
            while True:
                at = line.find(text, start)
                if at < 0 or any(abs(at - old) < after for old in seen):
                    break
                seen.append(at)
                start = at + len(text)
        for at in sorted(seen):
            L.append(f"{Path(name).name[:22]} L{n} c{at} ({len(line)}): …{line[max(0, at - before):at + after]}…")
out.write_text(f"{len(L)} occurrences\n" + "\n".join(L) + "\n", encoding="utf-8")
print(f"{len(L)} occurrences written")
