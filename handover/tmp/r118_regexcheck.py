"""Run 118: both mutation-line regexes of r118.py against the real aggregate log of lab rehearsal attempt 3 (read-only)."""
import re
import sys
from pathlib import Path

t = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
rx = re.compile(r"mutation (\d+) \((\w+), (.*?)\): (KILLED|SURVIVED|SKIPPED|BROKEN) \| pytest exit (\d+)")
ra = re.compile(r"^mutation (\d+) \(\w+, .*?\): KILLED \| pytest exit \d+ \| (.*)$", re.M)
rc = re.compile(r"control (\S+) \((\S+), no change at all\): (SURVIVED|KILLED|SKIPPED|BROKEN) \| pytest exit (\d+)")
print("agent regex mutants:", [m.group(1) for m in rx.finditer(t)])
print("per-variant regex:", len(ra.findall(t)))
print("controls:", [m.group(1) for m in rc.finditer(t)])
for line in t.split("\n"):
    if line.startswith("mutation ") and not rx.search(line):
        print("NO MATCH:", line[:160])
