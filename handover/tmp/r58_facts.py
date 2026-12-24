"""Facts for the seventh eight-run review: the eight newest journal rows (runs 50 to 57), the real lock time of each run, commits and
lines since the sixth review, tests added, suite time, the growth of the ledger and of the AD-05 brief, the outcome of every mutation
and probe log read from the log itself, the dry runs and reruns of each run's closing, and the matrix rows added per run.
Usage: r58_facts.py <repo> <W> <base> <end> <out facts json>"""
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

EOL = chr(10)
repo, W, base, end = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
out = Path(sys.argv[5])
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8").stdout
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
header = "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"
pattern = re.compile(r"^\| (2026-12-1\d), (\d\d:\d\d) đến (\d\d:\d\d) \| ([^|]+) \| ")
start = archive.index(header)
body = archive[start:].split(EOL * 2)[0]
all_rows = [m.groups() + (line,) for line in body.splitlines() for m in [pattern.match(line)] if m]
FIRST = 50
journal = all_rows[:8][::-1]
assert len(journal) == 8, len(journal)
prefixes = ["AD-05ae", "AD-05af", "AD-05ag", "AD-05ah", "AD-05ai", "AD-05aj", "AD-05ak", "AD-05al"]

# --- 1. journal rows and the default suite ------------------------------------------------------------------------------------------------
runs = []
for n, (day, begin, finish, item, line) in enumerate(journal):
    minutes = int(finish[:2]) * 60 + int(finish[3:]) - (int(begin[:2]) * 60 + int(begin[3:]))
    suite = re.search(r"(\d+) đạt, (\d+) bỏ qua, 0 lỗi(?:, 0 xfail)?, (\d+) subtest đạt \(([\d,]+) s\)", line)
    runs.append({"run": FIRST + n, "date": day, "start": begin, "end": finish, "item": item.strip(), "label_minutes": minutes,
                 "suite_seconds": float(suite.group(4).replace(",", ".")) if suite else None,
                 "lab_seconds": float(m.group(1).replace(",", ".")) if (m := re.search(r"lab (?:cả tệp )?\d+ đạt \(([\d,]+) s\)", line)) else None})
suite = [r["suite_seconds"] for r in runs if r["suite_seconds"] is not None]

# --- 2. the real lock time of each run, read from the masked lock copy and the release log -------------------------------------------------------
clock = []
for n, prefix in enumerate(prefixes):
    lock_text = (W / "logs" / f"{prefix}-lock.txt").read_text(encoding="utf-8", errors="replace")
    release_text = (W / "logs" / f"{prefix}-release.log").read_text(encoding="utf-8", errors="replace")
    began = datetime.fromisoformat(re.search(r"started=(\S+)", lock_text).group(1))
    released = datetime.fromisoformat(began.date().isoformat() + "T" + re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release_text).group(1))
    clock.append({"run": FIRST + n, "prefix": prefix, "began": began.strftime("%H:%M:%S"), "released": released.strftime("%H:%M:%S"),
                  "minutes": round((released - began).total_seconds() / 60, 1)})
real = [c["minutes"] for c in clock]

# --- 3. commits, lines, tests, lessons --------------------------------------------------------------------------------------------------------
commits = git("log", "--format=%h", f"{base}..{end}").split()
kinds = Counter()
touched = []
for commit in commits:
    files = git("show", "--name-only", "--format=", commit).split()
    touched.append({"commit": commit, "files": files})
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
new_tests = re.findall(r"^\+def (test_\w+)", git("diff", f"{base}..{end}", "--", "tests/"), re.M)
changed = git("diff", "--name-only", f"{base}..{end}", "--", "tests/").split()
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
matrix_now = (repo / "docs" / "AMC-SECURITY-NEGATIVE-TEST-MATRIX.md").read_text(encoding="utf-8")
matrix_then = git("show", f"{base}:docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md")
matrix_rows_now = Counter(m.group(1) for line in matrix_now.splitlines() if (m := re.match(r"^\| (\d+) \|", line)))
matrix_rows_then = Counter(m.group(1) for line in matrix_then.splitlines() if (m := re.match(r"^\| (\d+) \|", line)))
matrix_rows = {str(run): matrix_rows_now[str(run)] for run in range(FIRST, FIRST + 8)}
tmp_scripts = len([p for p in (W / "tmp").glob("r5[0-7]*.py")])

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
first_began = datetime.fromisoformat(re.search(r"started=(\S+)", (W / "logs" / "AD-05ae-lock.txt").read_text(encoding="utf-8", errors="replace")).group(1))
last_released = datetime.fromisoformat("2026-12-12T" + re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", (W / "logs" / "AD-05al-release.log").read_text(encoding="utf-8")).group(1))
in_cycle = lambda stamp: first_began.strftime("%Y-%m-%d %H:%M:%S") <= stamp <= last_released.strftime("%Y-%m-%d %H:%M:%S")
busy_lines = [" ".join(line) for line in tally if len(line) > 2 and line[1] == "BUSY" and in_cycle(line[0][:10] + " " + line[0][11:19])]

# --- 6. every mutation and probe log of the cycle, with the outcome read from the log ------------------------------------------------------------------
SUMMARY = re.compile(r"^(.*?) in ([\d,.]+)s\s*$", re.M)
COUNT = re.compile(r"(\d+) (passed|failed|errors?|skipped)")


def outcome_of(text):
    """Outcome of one log read from its pytest summary line; a trace file has none. A probe ends with its own assertion when the
    test stayed green, so that case is read from the message."""
    if "stayed green" in text:
        return "green", None
    found = [m for m in SUMMARY.finditer(text) if COUNT.search(m.group(1))]
    if not found:
        return "no summary line", None
    counts = Counter({kind: int(number) for number, kind in COUNT.findall(found[-1].group(1))})
    outcome = "red" if counts["failed"] else "error" if counts["error"] or counts["errors"] else "green" if counts["passed"] else "no test ran"
    return outcome, float(found[-1].group(2).replace(",", "."))


mutations, closing = [], []
for n, prefix in enumerate(prefixes):
    for path in sorted((W / "logs").glob(f"{prefix}-mutation*")) + sorted((W / "logs").glob(f"{prefix}-probe*")):
        if path.suffix not in (".log", ".txt"):
            continue
        outcome, seconds = outcome_of(path.read_text(encoding="utf-8", errors="replace"))
        if path.suffix == ".txt" or "trace" in path.name:
            outcome = "trace"
        mutations.append({"run": FIRST + n, "log": path.name, "outcome": outcome, "seconds": seconds})
    dry = list((W / "logs").glob(f"{prefix}-close-dry*.log"))
    matrix_dry = list((W / "logs").glob(f"{prefix}-matrix-dry*.log"))
    not_clean = sum(1 for p in dry + matrix_dry if "Traceback" in p.read_text(encoding="utf-8", errors="replace") or not re.search(r"problems 0|dry run: nothing written", p.read_text(encoding="utf-8", errors="replace")))
    reruns = len([p for p in (W / "logs").glob(f"{prefix}-*.log") if re.search(r"-try\d|-probe(-a)?-\d|-probe-a\.log", p.name)])
    closing.append({"run": FIRST + n, "dry": len(dry), "matrix_dry": len(matrix_dry), "not_clean": not_clean, "reruns": reruns})
by_outcome = Counter(m["outcome"] for m in mutations)
mutation_seconds = sum(m["seconds"] or 0 for m in mutations if m["outcome"] != "trace")
mutation_by_run = defaultdict(Counter)
for m in mutations:
    mutation_by_run[m["run"]][m["outcome"]] += 1

# What each log is, read together with the matrix paragraphs of its run (the pytest summary alone cannot tell a probe's own
# assertion from the refusal assertion of the test).
CLASS = {
    "AD-05af-mutation-validation-tuple.log": "final red",
    "AD-05ag-mutation-digest.log": "control", "AD-05ag-mutation-digest-mutated.log": "final red", "AD-05ag-mutation-digest-restored.log": "control",
    "AD-05ag-mutation-digest-2.log": "control", "AD-05ag-mutation-digest-2-mutated.log": "final red", "AD-05ag-mutation-digest-2-restored.log": "control",
    "AD-05ah-mutation-action-role.log": "repeat", "AD-05ah-mutation-action-role-2.log": "final red", "AD-05ah-mutation-tenant-gate.log": "final green",
    "AD-05aj-mutation-storyboard-check.log": "final red", "AD-05aj-mutation-storyboard-memory.log": "own failure", "AD-05aj-mutation-storyboard-memory-2.log": "own failure",
    "AD-05aj-mutation-storyboard-memory-3.log": "final red",
    "AD-05ak-probe.log": "final red",
    "AD-05al-mutation-clarification-role.log": "final green", "AD-05al-probe.log": "own failure", "AD-05al-probe-2.log": "intermediate green", "AD-05al-probe-3.log": "own failure",
    "AD-05al-probe-4.log": "intermediate green", "AD-05al-probe-5.log": "final green", "AD-05al-probe-a.log": "error", "AD-05al-probe-a-2.log": "own failure",
    "AD-05al-probe-a-3.log": "final green",
}
assert sorted(CLASS) == sorted(m["log"] for m in mutations), sorted(set(CLASS) ^ {m["log"] for m in mutations})
for m in mutations:
    m["class"] = CLASS[m["log"]]
by_class = Counter(m["class"] for m in mutations)
# Run 57 checked the same mutation twice, by file and in memory; it is one check.
SAME_CHECK = ("AD-05al-mutation-clarification-role.log", "AD-05al-probe-a-3.log")
checks = by_class["final red"] + by_class["final green"] - 1
assert all(m["outcome"] == "red" for m in mutations if m["class"] in ("final red", "repeat", "own failure") and m["run"] != 57 or m["log"] == "AD-05al-probe-a-2.log"), [m for m in mutations if m["class"] in ("final red", "repeat", "own failure")]
assert all(m["outcome"] == "green" for m in mutations if m["class"] in ("final green", "intermediate green", "control")), [m for m in mutations if m["class"] in ("final green", "intermediate green", "control")]
assert (checks, by_class["final red"], by_class["final green"]) == (10, 7, 4), by_class

facts = {
    "runs": runs, "suite_runs": len(suite), "suite_seconds": suite, "suite_total": round(sum(suite)), "suite_min": round(min(suite)), "suite_max": round(max(suite)),
    "clock": clock, "real_minutes": real, "real_total": round(sum(real), 1), "real_mean": round(sum(real) / len(real), 1), "real_longest": max(real),
    "real_over30": sum(1 for m in real if m > 30), "suite_share_of_real": round(sum(suite) / 60 / sum(real), 3),
    "model_zero_runs": model_zero, "busy_in_cycle": len(busy_lines), "busy_lines": busy_lines,
    "commits": len(commits), "kinds": dict(kinds), "by": dict(by), "changed_tests": changed, "new_tests": new_tests, "test_total": len(new_tests),
    "lessons_now": lessons_now, "lessons_then": lessons_then,
    "ad05_rows": sum(1 for row in all_rows if row[3].strip() == "AD-05"),
    "ad05_streak": next((n for n, row in enumerate(all_rows) if row[3].strip() != "AD-05"), len(all_rows)),
    "journal_rows": len(all_rows),
    "growth": growth, "matrix_chars": [len(matrix_then.replace("\r\n", EOL)), len(matrix_now.replace("\r\n", EOL))], "matrix_rows": matrix_rows,
    "tmp_scripts": tmp_scripts, "counters": counters, "suite_numbers": suite_numbers,
    "mutations": mutations, "mutation_outcomes": dict(by_outcome), "mutation_logs": len(mutations), "mutation_seconds": round(mutation_seconds),
    "mutation_by_run": {run: dict(count) for run, count in sorted(mutation_by_run.items())}, "by_class": dict(by_class), "checks": checks,
    "checks_red": by_class["final red"], "checks_green": by_class["final green"] - 1, "not_evidence": by_class["repeat"] + by_class["own failure"] + by_class["error"],
    "dry_total": sum(row["dry"] + row["matrix_dry"] for row in closing), "dry_not_clean": sum(row["not_clean"] for row in closing), "reruns": sum(row["reruns"] for row in closing),
    "closing": closing,
}
out.write_text(json.dumps(facts, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({key: value for key, value in facts.items() if key not in ("mutations", "busy_lines", "changed_tests", "clock")}, indent=1, ensure_ascii=False))
print("--- mutations")
for m in mutations:
    print(m)
print("--- clock")
for c in clock:
    print(c)
