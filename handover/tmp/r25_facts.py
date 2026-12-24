"""Facts for the eight-run review: durations of runs 17 to 24, commits and changed lines since the last review, tests added."""
import json, re, subprocess, sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8").stdout
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
rows = [line for line in archive.splitlines() if re.match(r"^\| 2026-12-1\d, \d\d:\d\d đến \d\d:\d\d \| ", line)]
eight = rows[:8][::-1]
durations, items = [], []
for row in eight:
    day, start, end = re.match(r"^\| 2026-12-(1\d), (\d\d:\d\d) đến (\d\d:\d\d) \| ([^|]+) \|", row).groups()
    minutes = int(end[:2]) * 60 + int(end[3:]) - (int(start[:2]) * 60 + int(start[3:]))
    durations.append(minutes if minutes >= 0 else minutes + 1440)
    items.append(row.split("|")[2].strip())
since = "2cd7959"
commits = git("log", "--format=%h", f"{since}..HEAD").split()
num = [line.split("\t") for line in git("diff", "--numstat", f"{since}..HEAD").splitlines()]
by = {}
for add, delete, path in num:
    top = path.split("/")[0]
    a, d = by.setdefault(top, [0, 0])
    a, d2 = a + int(add), 0
    by[top] = [a, int(delete) + (by[top][1])]
kinds = {"docs only": 0, "tests and docs": 0, "app": 0}
for c in commits:
    files = git("show", "--name-only", "--format=", c).split()
    kind = "app" if any(f.startswith(("app/", "migrations/", "catalog/")) for f in files) else ("tests and docs" if any(f.startswith("tests/") for f in files) else "docs only")
    kinds[kind] += 1
tests = {name: len(re.findall(r"^def test_", (repo / "tests" / name).read_text(encoding="utf-8"), re.M)) for name in ("test_error_response_hygiene.py", "test_body_identifier_scope.py", "test_body_identifier_grants.py", "test_body_identifier_misc.py")}
new_items = sorted(set(re.findall(r"^\| (AD-5\d) \|", (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8"), re.M)))
lessons = len(re.findall(r"^\d+\. ", (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8"), re.M))
facts = {"runs": len(eight), "minutes": durations, "total": sum(durations), "longest": max(durations), "over20": sum(1 for d in durations if d > 20), "items": items,
         "commits": len(commits), "kinds": kinds, "by": by, "test_functions": tests, "test_total": sum(tests.values()), "new_items": new_items, "lessons": lessons}
out.write_text(json.dumps(facts, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(facts, ensure_ascii=False))
i = next(n for n, line in enumerate(archive.splitlines()) if line.startswith("**Review quản trị"))
block = archive.splitlines()[i:i + 14]
Path(sys.argv[3]).write_text("\n".join(block), encoding="utf-8")
print("review block lines", len(block), "| first line:", block[0][:160])
