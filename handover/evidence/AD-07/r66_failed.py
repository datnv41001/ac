"""Print the failure section of a pytest log with --tb=short: the header of each failed test and its traceback, without
the progress dots. Read-only.
Usage: r66_failed.py <pytest log>"""
import re
import sys

text = open(sys.argv[1], encoding="utf-8", errors="replace").read().replace("\r", "")
lines = [line[:1800] for line in text.split("\n") if line.strip() and not re.fullmatch(r"[.sFExX]+( +\[\s*\d+%\])?", line.strip())]
out = [f"{n + 1}: {line}" for n, line in enumerate(lines)]
sys.stdout.buffer.write(("\n".join(out) + "\n").encode("utf-8"))
