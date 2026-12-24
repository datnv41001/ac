"""Facts for the eight-run review: durations of runs 17 to 24, commits and changed lines since the last review, tests added.
Usage: r25_facts2.py <repo> <out json> <out review block>"""
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

repo, out, block_out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8").stdout
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
rows = [line for line in archive.splitlines() if re.match(r"^\| 2026-12-1\d, \d\d:\d\d đến \d\d:\d\d \| ", line)]
eight = rows[:8][::-1]
durations, items = [], []
for row in eight:
    start, end, item = re.match(r"^\| 2026-12-1\d, (\d\d:\d\d) đến (\d\d:\d\d) \| ([^|]+) \|", row).groups()
    minutes = int(end[:2]) * 60 + int(end[3:]) - (int(start[:2]) * 60 + int(start[3:]))
    durations.append(minutes if minutes >= 0 else minutes + 1440)
    items.append(item.strip())
since = "2cd7959"
commits = git("log", "--format=%h", f"{since}..HEAD").split()
by = defaultdict(lambda: [0, 0])
for line in git("diff", "--numstat", f"{since}..HEAD").splitlines():
    add, delete, path = line.split("\t")
    top = path.split("/")[0]
    by[top][0] += int(add)
    by[top][1] += int(delete)
kinds = defaultdict(int)
for commit in commits:
    files = git("show", "--name-only", "--format=", commit).split()
    if any(f.startswith(("app/", "migrations/", "catalog/")) for f in files):
        kinds["touches app, migrations or catalog"] += 1
    elif any(f.startswith("tests/") for f in files):
        kinds["tests and documents"] += 1
    else:
        kinds["documents only"] += 1
names = ("test_error_response_hygiene.py", "test_body_identifier_scope.py", "test_body_identifier_grants.py", "test_body_identifier_misc.py")
tests = {name: len(re.findall(r"^def test_", (repo / "tests" / name).read_text(encoding="utf-8"), re.M)) for name in names}
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
facts = {"runs": len(eight), "minutes": durations, "total": sum(durations), "longest": max(durations), "over20": sum(1 for d in durations if d > 20), "items": items,
         "commits": len(commits), "kinds": dict(kinds), "by": dict(by), "test_functions": tests, "test_total": sum(tests.values()),
         "new_items": sorted({code for code in re.findall(r"^\| (AD-5\d) \|", ledger, re.M)}),
         "lessons": len(re.findall(r"^\d+\. ", (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8"), re.M))}
out.write_text(json.dumps(facts, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(facts, ensure_ascii=False))
lines = archive.splitlines()
i = next(n for n, line in enumerate(lines) if line.startswith("**Review quản trị"))
block = lines[i:i + 12]
block_out.write_text("\n".join(block), encoding="utf-8")
print("review block lines", len(block), "| first line:", block[0][:200])
