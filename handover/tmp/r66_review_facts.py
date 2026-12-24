"""Read-only facts for the eighth eight-run review: the run rows of archive part A since the seventh review (the review run
itself plus the productive runs after it, their number read from the ledger counter), their hours and items; the commits
between the records commit of that review run and HEAD by the kind of path they touch; the default-suite floor and the
model-call row of the ledger at that commit and now. Nothing is typed: every number is read here.
Usage: r66_review_facts.py <repo> <out json>"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
since = int(re.search(r"^\| Lượt có tiến triển từ review 8 gần nhất \| (\d+) \|", ledger, re.M).group(1))
assert since == 7, since
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8").split("\n")
ROW = re.compile(r"^\| (2026-12-\d\d), (\d\d):(\d\d) đến (\d\d):(\d\d) \| ((?:AD-\d\d[a-z]?)|M\d) \| ")
rows = [(n, line) for n, line in enumerate(archive) if ROW.match(line)]
assert rows[0][0] < rows[-1][0], "the run table is expected newest first"
window = rows[:since + 1]
parsed = [ROW.match(line) for _, line in window]
durations = []
for m in parsed:
    start = datetime.strptime(f"{m.group(1)} {m.group(2)}:{m.group(3)}", "%Y-%m-%d %H:%M")
    end = start.replace(hour=int(m.group(4)), minute=int(m.group(5)))
    if end < start:
        end += timedelta(days=1)
    durations.append(int((end - start).total_seconds() // 60))
items = Counter(m.group(6) for m in parsed)
# The review run is the oldest row of the window: its row must speak of the seventh review.
oldest = window[-1][1]
assert re.search(r"review", oldest, re.I) and ("lần thứ 7" in oldest or "thứ bảy" in oldest), oldest[:200]
# Every dated row of part A that is not a run row is reported, so that a run written in another shape is seen, not lost.
part_a = archive[:next(k for k, line in enumerate(archive) if line.startswith("## B."))]
odd_rows = [line[:140] for line in part_a if line.startswith("| 2026-12-") and not ROW.match(line)]
# The records commits are the commits that added a run-table row; the eighth of them, counted from the newest, closed the review run.
records = []
for commit in git("log", "--format=%H", "--", "docs/AMC-AUTO-DEV-ARCHIVE.md").splitlines():
    added = [line[1:] for line in git("show", "--format=", "--unified=0", commit, "--", "docs/AMC-AUTO-DEV-ARCHIVE.md").split("\n")
             if line.startswith("+| 2026-12-") and ROW.match(line[1:])]
    if added:
        assert len(added) == 1, (commit[:7], len(added))
        records.append((commit, added[0]))
    if len(records) == since + 1:
        break
assert len(records) == since + 1 and all(ROW.match(added).group(1) + " " + ROW.match(added).group(2) == m.group(1) + " " + m.group(2) for (commit, added), m in zip(records, parsed)), "the records commits and the run rows do not line up"
base = records[-1][0]
kinds, code_commits = Counter(), []
for commit in git("log", "--format=%H", "--reverse", f"{base}..HEAD").splitlines():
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


now, then = ledger_rows_at("HEAD"), ledger_rows_at(base)
facts = {
    "since_review_counter": since, "run_rows_window": len(window), "first": parsed[0].group(1) + " " + parsed[0].group(2) + ":" + parsed[0].group(3),
    "last": parsed[-1].group(1) + " " + parsed[-1].group(4) + ":" + parsed[-1].group(5), "review_run_opened": parsed[-1].group(2) + ":" + parsed[-1].group(3),
    "hours": round(sum(durations) / 60, 1), "minutes_total": sum(durations), "minutes_longest": max(durations), "minutes_shortest": min(durations),
    "minutes_mean": round(sum(durations) / len(durations)), "over_20": sum(1 for m in durations if m > 20), "over_30": sum(1 for m in durations if m > 30), "over_60": sum(1 for m in durations if m > 60),
    "items": dict(items.most_common()), "base": base[:7], "commits_since": sum(kinds.values()), "commit_kinds": dict(kinds), "code_commits": code_commits,
    "floor_then": then, "floor_now": now, "odd_rows": odd_rows,
}
out.write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(facts, ensure_ascii=False))
