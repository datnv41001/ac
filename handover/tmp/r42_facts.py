"""Facts for the fifth eight-run review: the eight newest journal rows, commits and lines since the fourth review, tests added, suite time,
the growth of the ledger and of the AD-05 brief, the 108 identifier fields of row 3 by status, and the existing tests that already call (POST)
the routes the third inventory added.
Usage: r42_facts.py <repo> <W> <base> <end> <v2 json> <v3 json> <out facts json> <out cross-read json>"""
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

EOL = chr(10)
repo, W, base, end = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
rows2, rows3 = (json.loads(Path(name).read_text(encoding="utf-8")) for name in (sys.argv[5], sys.argv[6]))
out, out_cross = Path(sys.argv[7]), Path(sys.argv[8])
git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8").stdout
archive = (repo / "docs" / "AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
header = "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"
pattern = re.compile(r"^\| (2026-12-1\d), (\d\d:\d\d) đến (\d\d:\d\d) \| ([^|]+) \| ")
start = archive.index(header)
body = archive[start:].split(EOL * 2)[0]
all_rows = [m.groups() + (line,) for line in body.splitlines() for m in [pattern.match(line)] if m]
journal = all_rows[:8][::-1]
runs = []
for date, begin, finish, item, line in journal:
    minutes = int(finish[:2]) * 60 + int(finish[3:]) - (int(begin[:2]) * 60 + int(begin[3:]))
    suite = re.search(r"(\d+) đạt, (\d+) bỏ qua, 0 lỗi(?:, 0 xfail)?, (\d+) subtest đạt \(([\d,]+) s\)", line)
    runs.append({"date": date, "start": begin, "end": finish, "item": item.strip(), "minutes": minutes if minutes >= 0 else minutes + 1440,
                 "suite_seconds": float(suite.group(4).replace(",", ".")) if suite else None})
excluded = [f"{r['start']} đến {r['end']} ({r['minutes']} phút)" for r in runs if r["minutes"] > 120]
kept = [r["minutes"] for r in runs if r["minutes"] <= 120]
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
arows = archive.splitlines()
blocks = [n for n, line in enumerate(arows) if line.startswith("**Review quản trị")]
# The newest review block sits right under the run table, so the first block is the fourth eight-run review.
fourth = arows[blocks[0]:blocks[1]]
previous = int(next(re.search(r"dùng (\d+) phút", line).group(1) for line in fourth if re.search(r"dùng (\d+) phút", line)))
prefixes = ["AD-05n", "AD-05o", "AD-05p", "AD-05q", "AD-05r", "AD-05s", "AD-05t", "AD-05u"]
model_zero = sum(1 for name in prefixes if re.search(r"after: 0", (W / "logs" / f"{name}-model-after.txt").read_text(encoding="utf-8")))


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


then, now = brief_chars(git("show", f"{base}:docs/AMC-AUTO-DEV-LEDGER.md")), brief_chars((repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8"))
growth = {key: [then[key], now[key]] for key in now}

# --- the identifier fields of row 3 by status ---------------------------------------------------------------------------------------------
name_of = lambda row: f"{row['method'].upper()} {row['path']}"
v2 = {name_of(row): row["ids"] for row in rows2 if row["ids"]}
v3 = {name_of(row): sorted(row["fields"]) for row in rows3 if row["fields"]}
name_rule = lambda where: where.rsplit(".", 1)[-1].endswith(("id", "_ids"))
group = lambda keys: {"routes": len(keys), "fields": sum(len(v3[k]) for k in keys)}
new = sorted(k for k in v3 if k not in v2)
studio = sorted(k for k in v3 if "/studio/production/" in k)
not_applied = sorted(k for k in v3 if k.endswith("/members"))
partial = sorted(k for k in v3 if "sandbox/commands" in k)
swept = sorted(set(v3) - set(new) - set(studio) - set(not_applied) - set(partial))
# Fields the third inventory adds to a route the second one already knew: never compared with a row-3 test.
extra = {k: sorted(set(v3[k]) - set(v2[k])) for k in sorted(v2) if set(v3[k]) - set(v2[k])}
swept_extra = {k: v for k, v in extra.items() if k in swept}
row3 = {
    "routes": len(v3), "fields": sum(len(f) for f in v3.values()), "nested": sum(1 for f in v3.values() for w in f if "." in w),
    "old_routes": len(v2), "old_fields": sum(len(f) for f in v2.values()),
    "new": group(new), "studio": group(studio), "not_applied": group(not_applied), "partial": group(partial), "swept": group(swept),
    "swept_known_fields": sum(len(v2[k]) for k in swept),
    "unchecked_swept_routes": len(swept_extra), "unchecked_swept_fields": sum(len(v) for v in swept_extra.values()),
    "unchecked_by_type": sum(1 for v in swept_extra.values() for w in v if not name_rule(w)),
    "unchecked_by_name_nested": sum(1 for v in swept_extra.values() for w in v if name_rule(w)),
    "unchecked_partial_fields": sum(len(extra[k]) for k in partial),
    "extra": {k.replace("/api/tenants/{tenant_id}/", "…/"): v for k, v in extra.items()},
}
row3["unchecked_old_route_fields"] = row3["unchecked_swept_fields"] + row3["unchecked_partial_fields"]
row3["unchecked_total"] = row3["unchecked_old_route_fields"] + row3["new"]["fields"]
row3["unswept"] = len(studio) + len(new)

# --- existing tests that already call the new routes by POST ----------------------------------------------------------------------------
sources = {path.relative_to(repo).as_posix(): path.read_text(encoding="utf-8").replace("\r\n", EOL).split(EOL) for path in sorted((repo / "tests").rglob("*.py"))}
VERB = re.compile(r"(?<![\w.])(post|get|put|patch|delete)\(|\.(post|get|put|patch|delete)\(")
GENERIC = {"run", "events"}


def route_regex(path):
    """The end of the path as tests write it after a base variable: the literal segments around or after the last path parameter."""
    # Two literal segments after the last parameter name the route; one segment does too, unless it is a generic name (`run`, `events`),
    # which takes the segment before the parameter so that it is not confused with another route.
    after = path.rsplit("}", 1)[-1].lstrip("/").split("/") if "{" in path else path.split("/api/", 1)[1].split("/")
    if len(after) >= 2:
        return re.compile(r"(?<![\w-])" + re.escape(after[-2]) + "/" + re.escape(after[-1]) + r"(?![/\w-])")
    if after[0] in GENERIC:
        return re.compile(re.escape(path.split("/")[-3]) + r"/[^/\s]+?/" + re.escape(after[0]) + r"(?![/\w-])")
    # The tail follows a slash of the base variable (`company + "/company-objectives"`); it must not be the end of a longer segment.
    return re.compile(r"(?<![\w-])" + re.escape(after[0]) + r"(?![/\w-])")


def body_from(source_lines, at):
    """The test function that holds line ``at``: its name and the status codes it compares with a literal."""
    for n in range(at, -1, -1):
        stripped = source_lines[n].lstrip()
        if not stripped.startswith("def test_"):
            continue
        indent = len(source_lines[n]) - len(stripped)
        # A line at or outside the function's indentation before ``at`` means the definition lies above, not around.
        if any(source_lines[k].strip() and len(source_lines[k]) - len(source_lines[k].lstrip()) <= indent for k in range(n + 1, at)):
            return None, []
        last = n + 1
        while last < len(source_lines) and (not source_lines[last].strip() or len(source_lines[last]) - len(source_lines[last].lstrip()) > indent):
            last += 1
        return re.search(r"def (test_\w+)", stripped).group(1), sorted(set(re.findall(r"status_code == (\d{3})", EOL.join(source_lines[n:last]))))
    return None, []


def verb_of(source_lines, at):
    """The HTTP verb of the call written on line ``at`` or just above it."""
    for back in range(0, 4):
        found = list(VERB.finditer(source_lines[at - back])) if at - back >= 0 else []
        if found:
            return found[-1].group(1) or found[-1].group(2)
    return "?"


def calls(key):
    """The POST call sites of one route in the test sources, by text search."""
    method, path = key.split(" ", 1)
    needle, found = route_regex(path), {}
    for name, source_lines in sources.items():
        for n, line in enumerate(source_lines):
            if not needle.search(line) or verb_of(source_lines, n) != method.lower():
                continue
            test, codes = body_from(source_lines, n)
            entry = found.setdefault(f"{name}::{test or '<outside a test function>'}", {"codes": set(), "lines": 0})
            entry["codes"].update(codes)
            entry["lines"] += 1
    return {"route": key, "calls": sum(e["lines"] for e in found.values()),
            "tests": {place: {"codes": sorted(e["codes"]), "lines": e["lines"]} for place, e in sorted(found.items())}}


cross = [calls(key) for key in new]
# Control: the same search over the swept routes, which all have a row-3 test, shows how much a text search misses.
control = [calls(key) for key in swept]
called = [c for c in cross if c["calls"]]
in_tests = [c for c in cross if any("<outside" not in place for place in c["tests"])]

facts = {
    "runs": len(runs), "items": [r["item"] for r in runs], "first": f"{runs[0]['start']} ngày {runs[0]['date']}", "last": f"{runs[-1]['end']} ngày {runs[-1]['date']}",
    "minutes": kept, "total": sum(kept), "mean": round(sum(kept) / len(kept), 1), "longest": max(kept), "over20": sum(1 for m in kept if m > 20), "excluded": excluded,
    "longest_runs": [m for m in kept if m > 60], "steady_total": sum(m for m in kept if m <= 60), "steady_runs": sum(1 for m in kept if m <= 60),
    "steady_mean": round(sum(m for m in kept if m <= 60) / max(1, sum(1 for m in kept if m <= 60)), 1),
    "suite_runs": len(suite), "suite_seconds": suite, "suite_total": round(sum(suite)), "suite_min": round(min(suite)), "suite_max": round(max(suite)),
    "not_red_rows": sum(1 for *_, line in journal if re.search(r"không đỏ|không làm đỏ|phép thử xanh|còn xanh", line)),
    "inventory_rows": sum(1 for *_, line in journal if "kiểm kê" in line and "không có phép thử âm mới" in line),
    "model_zero_runs": model_zero,
    "commits": len(commits), "kinds": dict(kinds), "by": dict(by), "tests": tests, "test_total": sum(tests.values()), "test_files": len(tests),
    "lessons_now": lessons_now, "lessons_then": lessons_then, "previous_total": previous,
    "ad05_rows": sum(1 for row in all_rows if row[3].strip() == "AD-05"),
    "growth": growth, "row3": row3, "new_routes": len(cross), "called_routes": len(called), "called_in_tests": len(in_tests),
    "uncalled_routes": [c["route"] for c in cross if not c["calls"]],
    "called_tests": len({place for c in called for place in c["tests"]}),
    "swept_routes": len(control), "swept_found_by_search": sum(1 for c in control if c["calls"]),
    "swept_missed_by_search": [c["route"] for c in control if not c["calls"]],
}
out.write_text(json.dumps(facts, indent=1, ensure_ascii=False), encoding="utf-8")
out_cross.write_text(json.dumps(cross, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(facts, indent=1, ensure_ascii=False))
print("--- cross-read")
for c in cross:
    print(c["route"].replace("/api/tenants/{tenant_id}", "…"), "| POST calls:", c["calls"])
    for place, e in c["tests"].items():
        print("     ", place, "| codes", e["codes"], "| lines", e["lines"])
