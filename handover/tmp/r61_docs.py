"""Run 61 helpers, read only.
    r61_docs.py headings <out file> <file>...            every heading line with its number
    r61_docs.py extract <out file> <file> <start prefix> <end prefix or ->   the lines from the first heading that starts with the
                                                            start prefix up to the heading that starts with the end prefix (to the end when '-')
    r61_docs.py find <out file> <file> <text>...          every line containing one of the texts, wrapped at 1600 characters
Lines are written as they are; long lines are wrapped with `r42_wrap_generic.py`."""
import sys
from pathlib import Path

mode, out = sys.argv[1], Path(sys.argv[2])


def lines_of(name):
    return Path(name).read_text(encoding="utf-8").split("\n")


if mode == "headings":
    rows = []
    for name in sys.argv[3:]:
        for number, line in enumerate(lines_of(name), 1):
            if line.startswith("#"):
                rows.append(f"{Path(name).name}:{number}: {line[:120]}")
elif mode == "extract":
    rows = lines_of(sys.argv[3])
    start = next(n for n, line in enumerate(rows) if line.startswith(sys.argv[4]))
    end = len(rows) if sys.argv[5] == "-" else next(n for n, line in enumerate(rows[start + 1:], start + 1) if line.startswith(sys.argv[5]))
    rows = rows[start:end]
elif mode == "find":
    rows = [line for line in lines_of(sys.argv[3]) if any(text in line for text in sys.argv[4:])]
else:
    raise SystemExit("unknown mode")
out.write_text("\n".join(rows) + "\n", encoding="utf-8")
print(mode, "| lines", len(rows), "| chars", sum(len(row) for row in rows), "|", out.name)
