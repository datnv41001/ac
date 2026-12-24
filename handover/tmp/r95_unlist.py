"""Run 95: drop one line from the evidence hash list (a verify file that was listed before its final content existed).
Usage: r95_unlist.py <evidence dir> <name>"""
import sys
from pathlib import Path

E, name = Path(sys.argv[1]), sys.argv[2]
listing = E / "tools-sha256.txt"
raw = listing.read_bytes()
eol = "\r\n" if b"\r\n" in raw else b"\n"
lines = [line for line in raw.decode("utf-8").split(eol) if line]
keep = [line for line in lines if not line.endswith(" *" + name)]
assert len(lines) - len(keep) == 1, (len(lines), len(keep))
listing.write_bytes((eol.join(keep) + eol).encode("utf-8"))
print("unlisted", name, "| lines", len(lines), "->", len(keep))
