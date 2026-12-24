"""Facts for the 32-run review: every productive run's duration from the journal, commits and changed lines since the automation began, ledger counts.
Usage: r33_facts.py <repo> <base ref> <out json>"""
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

repo, base, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8").stdout
EOL, BLANK = chr(10), chr(10) * 2
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
header = "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"
pattern = re.compile(r"^\| (2026-12-1\d), (\d\d:\d\d) đến (?:sau )?(\d\d:\d\d)(?: \(khi ghi sổ\))? \| ([^|]+) \| ")
start = archive.index(header)
body = archive[start:].split(BLANK)[0]
rows = [m.groups() for m in map(pattern.match, body.splitlines()) if m]
runs = []
for date, start, end, item in rows[::-1]:
    minutes = int(end[:2]) * 60 + int(end[3:]) - (int(start[:2]) * 60 + int(start[3:]))
    runs.append({"date": date, "start": start, "end": end, "item": item.strip(), "minutes": minutes if minutes >= 0 else minutes + 1440})
spans = [r["minutes"] for r in runs]
kept = [m for m in spans if m <= 120]
long_spans = [f"{r['start']} đến {r['end']} ({r['minutes']} phút)" for r in runs if r["minutes"] > 120]
commits = git("log", "--format=%h", f"{base}..HEAD").split()
kinds = Counter()
for commit in commits:
    files = git("show", "--name-only", "--format=", commit).split()
    if any(f.startswith(("app/", "migrations/", "catalog/")) for f in files):
        kinds["touches app, migrations or catalog"] += 1
    elif any(f.startswith("tests/") for f in files):
        kinds["tests and documents"] += 1
    elif any(f.startswith("scripts/") for f in files):
        kinds["scripts and documents"] += 1
    else:
        kinds["documents only"] += 1
by = defaultdict(lambda: [0, 0])
for line in git("diff", "--numstat", f"{base}..HEAD").splitlines():
    add, delete, path = line.split("\t")
    if add.isdigit():
        by[path.split("/")[0] if "/" in path else "(root)"][0] += int(add)
        by[path.split("/")[0] if "/" in path else "(root)"][1] += int(delete)
ledger = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
states = Counter(state for _, state in re.findall(r"^\| (AD-\d+) \|.*\| (DONE|OPEN|IN_PROGRESS|BLOCKED-OWNER|BLOCKED-TECHNICAL|DROPPED) \|$", ledger, re.M))
stage = defaultdict(Counter)
for code, number, state in re.findall(r"^\| (AD-\d+) \| (\d) · .*?\| (DONE|OPEN|IN_PROGRESS|BLOCKED-OWNER|BLOCKED-TECHNICAL|DROPPED) \|$", ledger, re.M):
    stage[int(number)][state] += 1
cost = next(line for line in ledger.splitlines() if line.startswith("| Chi phí AI |"))
calls = [int(n) for n in re.findall(r"(\d+)\s+lượt gọi", cost)]
calls += [int(n) for n in re.findall(r"(\d+)\s+lần gọi", cost)]
tokens_in = sum(int(n.replace(" ", "")) for n in re.findall(r"([\d ]+) token vào", cost))
tokens_out = sum(int(n.replace(" ", "")) for n in re.findall(r"([\d ]+) token ra", cost))
floor = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", next(line for line in ledger.splitlines() if line.startswith("| Sàn test |"))).groups()
first = re.search(r"Số của lượt 15:53 ngày 11/12/2026: (\d+) phép thử, (\d+) đạt, (\d+) bỏ qua", next(line for line in ledger.splitlines() if line.startswith("| Kiểm thử |"))).groups()
names = ("test_error_response_hygiene.py", "test_body_identifier_scope.py", "test_body_identifier_grants.py", "test_body_identifier_misc.py", "test_review_plan_context_policy.py",
         "test_model_instruction_authority.py", "test_research_page_injection_authority.py", "test_client_decision_scope.py", "test_cross_tenant_resource_sweep.py",
         "test_plan_manifest_scope.py", "test_knowledge_authorize_scope.py")
tests = {name: len(re.findall(r"^def test_", (repo / "tests" / name).read_text(encoding="utf-8"), re.M)) for name in names}
section = ledger.split("## 10. ")[1].split("## 11. ")[0]
owner_rows = [line for line in section.splitlines() if line.startswith("| ") and not line.startswith(("| Việc |", "|---"))]
gtable = archive.split("| Mã | Chỗ sửa | Vấn đề | Trạng thái |")[1].split("\n\n")[0]
proposals = Counter(cell.strip()[:40] for line in gtable.splitlines()[2:] if line.startswith("| ") for cell in [line.rstrip("|").split("|")[-1]])
facts = {
    "runs": len(runs), "first": f"{runs[0]['start']} ngày {runs[0]['date']}", "last": f"{runs[-1]['end']} ngày {runs[-1]['date']}",
    "minutes": kept, "total": sum(kept), "mean": round(sum(kept) / len(kept), 1), "longest": max(kept), "over20": sum(1 for m in kept if m > 20), "over30": sum(1 for m in kept if m > 30),
    "excluded": long_spans, "items": dict(Counter(r["item"] for r in runs)), "commits": len(commits), "kinds": dict(kinds), "by": dict(by),
    "items_ledger": dict(states), "stage": {str(k): dict(v) for k, v in sorted(stage.items())}, "lessons": len(re.findall(r"^\d+\. ", (repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8"), re.M)),
    "floor": [int(x) for x in floor], "first_floor": [int(x) for x in first], "test_functions": tests, "test_total": sum(tests.values()), "test_files": len(names),
    "calls": calls, "calls_total": sum(calls), "tokens_in": tokens_in, "tokens_out": tokens_out, "untimed": body.count(EOL + "| 2026-12-11 | "), "owner_rows": len(owner_rows), "proposals": dict(proposals), "commit_list": commits,
}
out.write_text(json.dumps(facts, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: v for k, v in facts.items() if k not in ("commit_list", "minutes")}, indent=1, ensure_ascii=False))
