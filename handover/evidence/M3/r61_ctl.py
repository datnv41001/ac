"""Read-only: report control characters and other invisible characters in the four documents of the run, and print the tail
of one ledger row (the row is too long for the console).
Usage: r61_ctl.py <repo> <out> <row prefix> <tail chars>"""
import sys
import unicodedata
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
prefix, tail = sys.argv[3], int(sys.argv[4])
lines = []
for name in ("docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md", "docs/AMC-ROADMAP.md", "docs/AMC-AUTO-DEV-LESSONS.md"):
    text = (repo / name).read_bytes().decode("utf-8")
    bad = {}
    for n, line in enumerate(text.split("\n"), start=1):
        for ch in line:
            if (ord(ch) < 32 and ch not in "\t\r") or ch == "\x7f" or unicodedata.category(ch) in ("Cf", "Cc", "Co", "Cn") and ch != "\r":
                bad.setdefault((hex(ord(ch)), unicodedata.name(ch, "?")), []).append(n)
    lines.append(f"{name}: lines {len(text.split(chr(10)))}, CR {text.count(chr(13))}, control or format characters {sum(len(v) for v in bad.values())}")
    for key, where in sorted(bad.items()):
        lines.append(f"  {key[0]} {key[1]}: lines {where[:12]}{' …' if len(where) > 12 else ''}")
row = [line for line in (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n") if line.startswith(prefix)]
lines.append(f"rows starting with the prefix: {len(row)}")
if len(row) == 1:
    lines.append(f"chars {len(row[0])}")
    lines.append("TAIL: " + row[0][-tail:])
    marker = row[0].find("`10794b3`")
    lines.append("AROUND `10794b3`: " + row[0][max(0, marker - 420):marker + 60])
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines[:-3]))
