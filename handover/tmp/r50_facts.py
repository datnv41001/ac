"""Facts for the sixth eight-run review: the eight newest journal rows, the real lock time of each run, commits and lines since the fifth
review, tests added, suite time, the growth of the ledger and of the AD-05 brief, the outcome of every mutation log read from the log
itself, and the identifier fields of row 3 by status across the four classification files.
Usage: r50_facts.py <repo> <W> <base> <end> <evidence dir> <out facts json>"""
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

EOL = chr(10)
repo, W, base, end, evidence = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], Path(sys.argv[5])
out = Path(sys.argv[6])
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8").stdout
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
header = "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"
pattern = re.compile(r"^\| (2026-12-1\d), (\d\d:\d\d) đến (\d\d:\d\d) \| ([^|]+) \| ")
start = archive.index(header)
body = archive[start:].split(EOL * 2)[0]
all_rows = [m.groups() + (line,) for line in body.splitlines() for m in [pattern.match(line)] if m]
journal = all_rows[:8][::-1]

# --- 1. journal rows and the default suite ------------------------------------------------------------------------------------------------
runs = []
for n, (day, begin, finish, item, line) in enumerate(journal):
    minutes = int(finish[:2]) * 60 + int(finish[3:]) - (int(begin[:2]) * 60 + int(begin[3:]))
    suite = re.search(r"(\d+) đạt, (\d+) bỏ qua, 0 lỗi(?:, 0 xfail)?, (\d+) subtest đạt \(([\d,]+) s\)", line)
    runs.append({"run": 42 + n, "date": day, "start": begin, "end": finish, "item": item.strip(), "label_minutes": minutes,
                 "suite_seconds": float(suite.group(4).replace(",", ".")) if suite else None,
                 "new_tests": re.search(r"SQLite (\d+) đạt", line).group(1) if re.search(r"SQLite (\d+) đạt", line) else None})
suite = [r["suite_seconds"] for r in runs if r["suite_seconds"] is not None]

# --- 2. the real lock time of each run, read from the masked lock copy and the release log -------------------------------------------------------
prefixes = ["AD-05v", "AD-05w", "AD-05y", "AD-05z", "AD-05aa", "AD-05ab", "AD-05ac", "AD-05ad"]
clock = []
for n, prefix in enumerate(prefixes):
    lock_text = (W / "logs" / f"{prefix}-lock.txt").read_text(encoding="utf-8", errors="replace")
    release_text = (W / "logs" / f"{prefix}-release.log").read_text(encoding="utf-8", errors="replace")
    began = datetime.fromisoformat(re.search(r"started=(\S+)", lock_text).group(1))
    released = datetime.fromisoformat(began.date().isoformat() + "T" + re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release_text).group(1))
    clock.append({"run": 42 + n, "prefix": prefix, "began": began.strftime("%H:%M:%S"), "released": released.strftime("%H:%M:%S"),
                  "minutes": round((released - began).total_seconds() / 60, 1)})
real = [c["minutes"] for c in clock]

# --- 3. commits, lines, tests, lessons --------------------------------------------------------------------------------------------------------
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
lessons_text = lambda text: len(re.findall(r"^\d+\. ", text, re.M))
lessons_now = lessons_text((repo / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8"))
lessons_then = lessons_text(git("show", f"{base}:docs/AMC-AUTO-DEV-LESSONS.md"))


def brief_chars(text):
    """Characters of the whole ledger and of five fields of the AD-05 brief."""
    rows = text.replace("\r\n", EOL).split(EOL)
    sizes = {"ledger": len(text.replace("\r\n", EOL))}
    begin = next(n for n, row in enumerate(rows) if row.startswith("### AD-05 · "))
    for n in range(begin, len(rows)):
        for field in ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff"):
            if rows[n].startswith(f"| {field} |"):
                sizes[field.split(".")[0]] = len(rows[n])
        if rows[n].startswith("## 9."):
            break
    return sizes


ledger_now = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8")
ledger_then = git("show", f"{base}:docs/AMC-AUTO-DEV-LEDGER.md")
then, now = brief_chars(ledger_then), brief_chars(ledger_now)
growth = {key: [then[key], now[key]] for key in now}

# --- 4. counters and the default-suite numbers at the base and now -----------------------------------------------------------------------
COUNTERS = ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
            "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")


def counter_values(text):
    rows = text.replace("\r\n", EOL).split(EOL)
    values = []
    for label in COUNTERS:
        found = [row for row in rows if row.startswith(f"| {label} |")]
        assert len(found) == 1, (label, len(found))
        values.append(int(found[0].split("|")[2].strip()))
    return values


def suite_row(text):
    found = [row for row in text.replace("\r\n", EOL).split(EOL) if row.startswith("| Kiểm thử |")]
    assert len(found) == 1, len(found)
    m = re.search(r"Mặc định (\d+) phép thử trên SQLite: (\d+) đạt, (\d+) bỏ qua, (\d+) lỗi", found[0])
    return {"collected": int(m.group(1)), "passed": int(m.group(2)), "skipped": int(m.group(3)), "failed": int(m.group(4))}


counters = {"labels": COUNTERS, "then": counter_values(ledger_then), "now": counter_values(ledger_now)}
suite_numbers = {"then": suite_row(ledger_then), "now": suite_row(ledger_now)}

# --- 5. model calls and the fires without a lock -------------------------------------------------------------------------------------------
model_zero = sum(1 for name in prefixes if re.search(r"after: 0", (W / "logs" / f"{name}-model-after.txt").read_text(encoding="utf-8")))
tally = [line.split() for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
first_began = datetime.fromisoformat(re.search(r"started=(\S+)", (W / "logs" / "AD-05v-lock.txt").read_text(encoding="utf-8", errors="replace")).group(1))
busy_in_cycle = [line for line in tally if line[0][:10] == first_began.date().isoformat() and line[0][11:] >= first_began.strftime("%H:%M:%S") and line[1] == "BUSY"]

# --- 6. every mutation log of the cycle, with the outcome read from the log ------------------------------------------------------------------
# The mutation tools keep the plain pytest summary line of their last line (`1 failed, 1 skipped in 5.31s`), without the rule of `=`.
SUMMARY = re.compile(r"^(.*?) in ([\d,.]+)s\s*$", re.M)
COUNT = re.compile(r"(\d+) (passed|failed|errors?|skipped)")


def outcome_of(text):
    """Outcome of one mutation log read from its pytest summary line; a trace file has none."""
    found = [m for m in SUMMARY.finditer(text) if COUNT.search(m.group(1))]
    if not found:
        return "no summary line", None
    counts = Counter({kind: int(number) for number, kind in COUNT.findall(found[-1].group(1))})
    outcome = "red" if counts["failed"] else "error" if counts["error"] else "green" if counts["passed"] else "no test ran"
    return outcome, float(found[-1].group(2).replace(",", "."))


mutations = []
for n, prefix in enumerate(prefixes):
    for path in sorted((W / "logs").glob(f"{prefix}-mutation*")):
        if path.suffix not in (".log", ".txt"):
            continue
        outcome, seconds = outcome_of(path.read_text(encoding="utf-8", errors="replace"))
        if path.suffix == ".txt":
            outcome = "trace"
        mutations.append({"run": 42 + n, "log": path.name, "outcome": outcome, "seconds": seconds,
                          "trace": path.suffix == ".txt" or "trace" in path.name})
by_outcome = Counter(m["outcome"] for m in mutations)
mutation_seconds = sum(m["seconds"] or 0 for m in mutations)
mutation_by_run = Counter(m["run"] for m in mutations)
diag = sorted(p.name for n, prefix in enumerate(prefixes) for p in (W / "logs").glob(f"{prefix}-*") if re.search(r"diag|probe", p.name))

# --- 7. the identifier fields of row 3 by status and kind across the four classification files --------------------------------------
FILES = ("row3-knowledge-group-classification.json", "row3-workspace-group-classification.json", "row3-workforce-group-classification.json",
         "row3-unchecked-fields-classification.json")
data = {name: json.loads((evidence / name).read_text(encoding="utf-8")) for name in FILES}
short = lambda route: route.replace("/api/tenants/{tenant_id}", "…")
groups, status_total, kind_total = {}, Counter(), Counter()
for name, content in data.items():
    rows = content["fields"]
    groups[name] = {"fields": len(rows), "routes": len({r["route"] for r in rows}), "status": dict(Counter(r["status"] for r in rows)),
                    "kind": dict(Counter(r["kind"] for r in rows)), "open": [f"{short(r['route'])} {r['field']}" for r in rows if r["status"] == "open"]}
    status_total.update(r["status"] for r in rows)
    kind_total.update(r["kind"] for r in rows)
# The knowledge file was written before run 44 closed one of its open fields; the workspace file names that field.
suffix, closed_field = data["row3-workspace-group-classification.json"]["closes_open_field"].split(" ", 1)
closed_elsewhere = [r for r in data[FILES[0]]["fields"] if r["status"] == "open" and r["route"].endswith(suffix) and r["field"] == closed_field]
assert len(closed_elsewhere) == 1, closed_elsewhere
status_effective = {"tested": status_total["tested"] + len(closed_elsewhere), "reason": status_total["reason"], "open": status_total["open"] - len(closed_elsewhere)}
assert sum(status_effective.values()) == 54, status_effective
rows3 = json.loads((evidence / "body-id-routes-v3.json").read_text(encoding="utf-8"))
rows2 = json.loads((evidence / "body-id-routes-v2.json").read_text(encoding="utf-8"))
name_of = lambda row: f"{row['method'].upper()} {row['path']}"
v2 = {name_of(row): row["ids"] for row in rows2 if row["ids"]}
v3 = {name_of(row): sorted(row["fields"]) for row in rows3 if row["fields"]}
new = sorted(k for k in v3 if k not in v2)
studio = sorted(k for k in v3 if "/studio/production/" in k)
not_applied = sorted(k for k in v3 if k.endswith("/members"))
partial = sorted(k for k in v3 if "sandbox/commands" in k)
swept = sorted(set(v3) - set(new) - set(studio) - set(not_applied) - set(partial))
group = lambda keys: {"routes": len(keys), "fields": sum(len(v3[k]) for k in keys)}
row3 = {"routes": len(v3), "fields": sum(len(f) for f in v3.values()), "new": group(new), "studio": group(studio), "not_applied": group(not_applied),
        "partial": group(partial), "swept": group(swept), "studio_routes": [short(k) for k in studio],
        "studio_fields": {short(k): v3[k] for k in studio}}
# A new route is closed when a classification file holds one of its fields as tested or as a reason.
closed_routes = {short(r["route"]) for content in data.values() for r in content["fields"] if r["status"] in ("tested", "reason")}
row3["new_open_routes"] = [short(k) for k in new if short(k) not in closed_routes]
row3["new_closed_routes"] = len(new) - len(row3["new_open_routes"])

facts = {
    "runs": runs, "suite_runs": len(suite), "suite_seconds": suite, "suite_total": round(sum(suite)), "suite_min": round(min(suite)), "suite_max": round(max(suite)),
    "clock": clock, "real_minutes": real, "real_total": round(sum(real), 1), "real_mean": round(sum(real) / len(real), 1), "real_longest": max(real),
    "real_over30": sum(1 for m in real if m > 30), "suite_share_of_real": round(sum(suite) / 60 / sum(real), 3),
    "model_zero_runs": model_zero, "busy_in_cycle": len(busy_in_cycle), "busy_lines": [" ".join(line) for line in busy_in_cycle],
    "commits": len(commits), "kinds": dict(kinds), "by": dict(by), "tests": tests, "test_total": sum(tests.values()), "test_files": len(tests),
    "lessons_now": lessons_now, "lessons_then": lessons_then,
    "ad05_rows": sum(1 for row in all_rows if row[3].strip() == "AD-05"),
    "ad05_streak": next((n for n, row in enumerate(all_rows) if row[3].strip() != "AD-05"), len(all_rows)),
    "growth": growth, "counters": counters, "suite_numbers": suite_numbers,
    "mutations": mutations, "mutation_outcomes": dict(by_outcome), "mutation_logs": len(mutations), "mutation_seconds": round(mutation_seconds),
    "mutation_by_run": dict(sorted(mutation_by_run.items())), "diag_logs": diag, "mutation_traces": sum(1 for m in mutations if m["outcome"] == "trace"),
    "groups": groups, "status_total": dict(status_total), "status_effective": status_effective, "kind_total": dict(kind_total), "row3": row3,
}
out.write_text(json.dumps(facts, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(facts, indent=1, ensure_ascii=False))
