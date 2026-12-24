"""Read-only facts for the second 32-run review (runs after run 33 up to run 64): the run rows of archive part A since the first
32-run review, their hours and items, the commits since the records commit of run 33 by the kind of path they touch, the default
suite floor and the model-call row of the ledger at that commit and now. Nothing is typed: every number is read here.
Usage: r65_review_facts.py <repo> <out json>"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
rows = [(n, line) for n, line in enumerate(archive) if re.match(r"^\| 2026-12-\d\d, \d\d:\d\d đến \d\d:\d\d \| (AD-\d\d[a-z]?|M\d) \| ", line)]
assert rows, "no run rows"
review_at = [k for k, (n, line) in enumerate(rows) if "32" in line and ("lần thứ nhất" in line)]
assert len(review_at) == 1, review_at
newest_first = rows[0][0] < rows[-1][0]
window = rows[:review_at[0]] if newest_first else rows[review_at[0] + 1:]
ROW = re.compile(r"^\| (2026-12-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ((?:AD-\d\d[a-z]?)|M\d) \| ")


def minutes(line):
    day, h1, m1, h2, m2, _item = ROW.match(line).groups()
    start = datetime.strptime(f"{day} {h1}:{m1}", "%Y-%m-%d %H:%M")
    end = start.replace(hour=int(h2), minute=int(m2))
    if end < start:
        end += __import__("datetime").timedelta(days=1)
    return int((end - start).total_seconds() // 60)


parsed = [ROW.match(line) for _, line in window]
assert all(parsed), [line[:60] for _, line in window if not ROW.match(line)]
durations = [minutes(line) for _, line in window]
items = Counter(m.group(6) for m in parsed)
# Every dated row of part A that is not a run row is reported, so that a run written in another shape is seen, not lost.
part_a = archive[:next(k for k, line in enumerate(archive) if line.startswith("## B."))]
odd_rows = [line[:140] for line in part_a if line.startswith("| 2026-12-") and not ROW.match(line)]
records = git("log", "--format=%H", "-n", "400").splitlines()
# The records commit of the first 32-run review is the oldest commit that put its short conclusion into section 9 of the ledger.
run33 = git("log", "--format=%H", "-S", "Rà 32 (ghi ở lượt", "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()
assert run33, "no commit introduced the Rà 32 conclusion"
run33 = [run33[-1]]
# Usage: r65_review_facts.py <repo> <out json> [<end commit, default HEAD>]: the window ends at the last records commit before this run.
since = git("log", "--format=%H", "--reverse", f"{run33[0].split()[0]}..{sys.argv[3] if len(sys.argv) > 3 else 'HEAD'}").splitlines()
kinds = Counter()
code_commits = []
for commit in since:
    files = git("show", "--name-only", "--format=", commit).split()
    product = [f for f in files if f.startswith(("app/", "migrations/", "catalog/", "scripts/"))]
    key = "product code" if product else "tests only" if all(f.startswith("tests/") for f in files) else "records and docs" if all(f.startswith("docs/") for f in files) else "other"
    kinds[key] += 1
    if product:
        code_commits.append(commit[:7])


def ledger_rows_at(commit):
    text = git("show", f"{commit}:docs/AMC-AUTO-DEV-LEDGER.md")
    floor = next(line for line in text.split("\n") if line.startswith("| Sàn test |"))
    numbers = re.search(r"\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", floor)
    cost = next(line for line in text.split("\n") if line.startswith("| Chi phí AI |"))
    return {"collected": int(numbers.group(1)), "passed": int(numbers.group(2)), "skipped": int(numbers.group(3)), "subtests": int(numbers.group(4)),
            "cost_calls": re.findall(r"(\d+) lượt gọi", cost), "cost_row_chars": len(cost)}


now = ledger_rows_at("HEAD")
then = ledger_rows_at(run33[0].split()[0])
facts = {
    "newest_first": newest_first, "run_rows_total": len(rows), "run_rows_window": len(window), "first": parsed[0].group(1) + " " + parsed[0].group(2) + ":" + parsed[0].group(3),
    "last": parsed[-1].group(1) + " " + parsed[-1].group(4) + ":" + parsed[-1].group(5), "hours": round(sum(durations) / 60, 1), "minutes_longest": max(durations), "minutes_shortest": min(durations),
    "minutes_mean": round(sum(durations) / len(durations)), "over_60": sum(1 for m in durations if m > 60), "items": dict(items.most_common()),
    "commits_since": len(since), "commit_kinds": dict(kinds), "code_commits": code_commits, "floor_then": then, "floor_now": now, "odd_rows": odd_rows,
}
out.write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(facts, ensure_ascii=False))
