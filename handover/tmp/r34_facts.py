"""Facts for the fourth eight-run review: the eight newest journal rows, commits and lines since the third review, tests added, suite time.
Usage: r34_facts.py <repo> <base> <end> <out json>"""
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

EOL = chr(10)
repo, base, end, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8").stdout
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
header = "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"
pattern = re.compile(r"^\| (2026-12-1\d), (\d\d:\d\d) đến (\d\d:\d\d) \| ([^|]+) \| ")
start = archive.index(header)
body = archive[start:].split(EOL * 2)[0]
lines = [m.groups() + (line,) for line in body.splitlines() for m in [pattern.match(line)] if m][:8][::-1]
runs = []
for date, begin, finish, item, line in lines:
    minutes = int(finish[:2]) * 60 + int(finish[3:]) - (int(begin[:2]) * 60 + int(begin[3:]))
    suite = re.search(r"(\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", line)
    runs.append({"date": date, "start": begin, "end": finish, "item": item.strip(), "minutes": minutes if minutes >= 0 else minutes + 1440,
                 "suite_seconds": float(suite.group(4).replace(",", ".")) if suite else None})
kept = [r["minutes"] for r in runs if r["minutes"] <= 120]
excluded = [f"{r['start']} đến {r['end']} ({r['minutes']} phút)" for r in runs if r["minutes"] > 120]
suite = [r["suite_seconds"] for r in runs if r["suite_seconds"] is not None]
commits = git("log", "--format=%h", f"{base}..{end}").split()
kinds = Counter()
for commit in commits:
    files = git("show", "--name-only", "--format=", commit).split()
    if any(f.startswith(("app/", "migrations/", "catalog/")) for f in files):
        kinds["touches app, migrations or catalog"] += 1
    elif any(f.startswith("tests/") for f in files):
        kinds["tests and documents"] += 1
    else:
        kinds["documents only"] += 1
by = defaultdict(lambda: [0, 0])
for line in git("diff", "--numstat", f"{base}..{end}").splitlines():
    add, delete, path = line.split("\t")
    if add.isdigit():
        by[path.split("/")[0]][0] += int(add)
        by[path.split("/")[0]][1] += int(delete)
added = git("diff", "--name-only", "--diff-filter=A", f"{base}..{end}", "--", "tests/").split()
tests = {name: len(re.findall(r"^def test_", (repo / name).read_text(encoding="utf-8"), re.M)) for name in added}
lessons_now = len(re.findall(r"^\d+\. ", (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8"), re.M))
lessons_then = len(re.findall(r"^\d+\. ", git("show", f"{base}:docs/AMC-AUTO-DEV-LESSONS.md"), re.M))
blocks = [n for n, line in enumerate(archive.splitlines()) if line.startswith("**Review quản trị")]
# The first block is the 32-run review; the third eight-run review is the next one, and its time statement sits in its second item.
third = archive.splitlines()[blocks[1]:blocks[2]]
previous = int(next(re.search(r"dùng (\d+) phút", line).group(1) for line in third if re.search(r"dùng (\d+) phút", line)))
facts = {
    "runs": len(runs), "items": [r["item"] for r in runs], "first": f"{runs[0]['start']} ngày {runs[0]['date']}", "last": f"{runs[-1]['end']} ngày {runs[-1]['date']}",
    "minutes": kept, "total": sum(kept), "mean": round(sum(kept) / len(kept), 1), "longest": max(kept), "over20": sum(1 for m in kept if m > 20), "excluded": excluded,
    "suite_runs": len(suite), "suite_seconds": suite, "suite_total": round(sum(suite)), "suite_min": round(min(suite)), "suite_max": round(max(suite)),
    "no_model_rows": sum(1 for *_, line in lines if "không gọi mô hình" in line), "not_red_rows": sum(1 for *_, line in lines if "không làm đỏ" in line),
    "commits": len(commits), "kinds": dict(kinds), "by": dict(by), "tests": tests, "test_total": sum(tests.values()), "test_files": len(tests),
    "lessons_now": lessons_now, "lessons_then": lessons_then, "previous_total": previous,
}
out.write_text(json.dumps(facts, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(facts, indent=1, ensure_ascii=False))
