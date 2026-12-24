"""Run 130 (main session): fourth read-only probe — (1) a BROADER, case-insensitive clock scan of every migration of the four modules
(the tool r130.py counts with a narrow case-sensitive regex; if the two scans give the same files and counts, its claim «only
the support incident trigger sets a time from the clock among the four 001 migrations» stands on the broader scan too);
(2) the body models of the support desk routes: each must forbid extra fields and hold no time field. Git at 7dbd3be, nothing written.
Usage: r130m_anchorprobe4.py <repo>"""
import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
names = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", "7dbd3be", "migrations"], capture_output=True, check=True).stdout.decode("utf-8").split()
NARROW = re.compile(r"clock_timestamp|now\(\)|CURRENT_TIMESTAMP")
BROAD = re.compile(r"clock_timestamp|now\s*\(|current_timestamp|statement_timestamp|transaction_timestamp|localtimestamp|timeofday|'now'|date_trunc\s*\(\s*'now", re.I)
print("--- migration files of the four modules: narrow count vs broad count (only files where either is non-zero)")
for name in sorted(n for n in names if n.endswith(".sql") and n.split("/")[1] in ("support_desk", "commercial", "billing", "influence")):
    text = subprocess.run(["git", "-C", str(repo), "show", f"7dbd3be:{name}"], capture_output=True, check=True).stdout.decode("utf-8")
    narrow, broad = len(NARROW.findall(text)), len(BROAD.findall(text))
    if narrow or broad:
        print(f"    {name}: narrow {narrow}, broad {broad}", "" if narrow == broad else "   <-- DIFFERENT")
        if narrow != broad:
            for n, line in enumerate(text.replace("\r\n", "\n").split("\n")):
                hits = [m.group(0) for m in BROAD.finditer(line)]
                if hits and not NARROW.search(line):
                    print(f"        {n + 1}: {hits} {line.strip()[:150]}")
app = subprocess.run(["git", "-C", str(repo), "show", "7dbd3be:app/support_desk.py"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n").split("\n")
print("--- app/support_desk.py: model classes and route signatures with a body")
for n, line in enumerate(app):
    if re.match(r"class \w+\(BaseModel\)", line) or re.search(r"@\w+\.(post|put|patch|get|delete)\(", line) or re.search(r"^\s*async def \w+\(.*\bbody\b", line) or re.search(r"^\s*def \w+\(.*\bbody\b", line):
        print(f"    {n + 1}: {line.strip()[:170]}")
