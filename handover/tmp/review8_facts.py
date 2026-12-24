"""Facts for the management review after eight productive runs: time per run and per item from archive part A.

Usage: review8_facts.py <repo>
"""

import re
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

repo = Path(sys.argv[1])
text = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
rows = re.findall(r"^\| (\d{4}-\d\d-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d)([^\n]*?)\| (AD-[0-9A-Z]+|M1) \|", text, flags=re.M)
print("rows:", len(rows))
total = 0
per_item = OrderedDict()
for day, h1, m1, h2, m2, rest, item in rows:
    minutes = (int(h2) - int(h1)) * 60 + int(m2) - int(m1)
    idle = re.search(r"trong đó (\d\d):(\d\d) đến (\d\d):(\d\d) phiên đứng yên", rest)
    idle_minutes = (int(idle.group(3)) - int(idle.group(1))) * 60 + int(idle.group(4)) - int(idle.group(2)) if idle else 0
    total += minutes - idle_minutes
    per_item.setdefault(item, [0, 0, 0])
    per_item[item][0] += 1
    per_item[item][1] += minutes
    per_item[item][2] += idle_minutes
    print(f"{day} {h1}:{m1}-{h2}:{m2} {item:6} {minutes:4} min, idle {idle_minutes:3}")
print("total minutes without idle:", total)
for item, (runs, minutes, idle) in per_item.items():
    print(f"  {item:6} runs {runs} minutes {minutes} idle {idle}")
commits = subprocess.run(["git", "-C", str(repo), "log", "--oneline", "86e2d924..HEAD"], capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
code = subprocess.run(["git", "-C", str(repo), "diff", "--stat", "86e2d924", "HEAD", "--", "app", "migrations", "catalog"], capture_output=True, text=True, encoding="utf-8").stdout.strip().splitlines()
tests = subprocess.run(["git", "-C", str(repo), "diff", "--stat", "86e2d924", "HEAD", "--", "tests", "scripts"], capture_output=True, text=True, encoding="utf-8").stdout.strip().splitlines()
docs = subprocess.run(["git", "-C", str(repo), "diff", "--stat", "86e2d924", "HEAD", "--", "docs", "HANDOFF.md"], capture_output=True, text=True, encoding="utf-8").stdout.strip().splitlines()
print("commits since 86e2d924:", len(commits))
for name, lines in (("app/migrations/catalog", code), ("tests/scripts", tests), ("docs/HANDOFF", docs)):
    print(name, ":", lines[-1].strip() if lines else "no change")
