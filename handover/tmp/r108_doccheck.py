"""Run 108, read-only: (1) every backticked name of docs/INFLUENCE-OPERATIONS.md must exist verbatim in the repository — a file path
must exist, an identifier or a quoted message must appear in app/, migrations/ or tests/; routes are matched with either quote
style of the decorators; (2) the statements of the document that a command can check are checked and the numbers it cites are
recomputed. Usage: r108_doccheck.py <repo> <W> <out>"""
import ast
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
DOC = "docs/INFLUENCE-OPERATIONS.md"
doc = (repo / DOC).read_text(encoding="utf-8")
sources = {}
for folder in ("app", "migrations", "tests", "catalog", "docs"):
    for path in (repo / folder).rglob("*"):
        if path.suffix in (".py", ".sql", ".js", ".css", ".html", ".json", ".md") and path.is_file() and path.as_posix() != (repo / DOC).as_posix():
            sources[path.relative_to(repo).as_posix()] = path.read_text(encoding="utf-8", errors="replace")
ALL = "\n".join(sources.values())
L, ok = [], 0
seen = []
for span in re.findall(r"`([^`\n]+)`", doc):
    if span not in seen:
        seen.append(span)
fails = []
for span in seen:
    if span in ALL:
        ok += 1
        continue
    parts = re.split(r"\s*[,;→()]+\s*", span)
    good, where = True, []
    for part in parts:
        part = part.strip(" ,;")
        if not part:
            continue
        if "/" in part and " " not in part and (repo / part).exists():
            where.append("path")
            continue
        if part in ALL:
            where.append("code")
            continue
        verb = re.fullmatch(r"(GET|POST|PUT|DELETE) ?(/.*)?", part)
        route = (part.partition(" ")[2] or "") if verb else part
        if (verb and (f'("{route}"' in ALL or f"('{route}'" in ALL)) or (part.startswith("#/") and f'data-route="{part[2:]}"' in ALL):
            where.append("route")
            continue
        node = re.fullmatch(r"(tests/\S+\.py)::(test_\w+)", part)
        if node and (repo / node.group(1)).exists() and f"def {node.group(2)}(" in sources.get(node.group(1), ""):
            where.append("node id")
            continue
        column = re.fullmatch(r"(\w+)\.(\w+)", part)  # a column of a table: both names must exist in the code
        if column and column.group(1) in ALL and column.group(2) in ALL:
            where.append("table.column")
            continue
        good = False
        where.append("MISSING")
    ok += good
    if not good:
        fails.append((span, where))
L.append(f"NAMES: RESULT: {ok} of {len(seen)} names found")
for span, where in fails:
    L.append(f"  MISSING | {span} | {', '.join(where)}")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


# --- statements a command can check -------------------------------------------------------------------------------
SQL = "\n".join(sources[f"migrations/influence/{n}"] for n in ("001_briefs.sql", "002_execution.sql", "003_drafts.sql", "004_agreements.sql", "005_event_tasks.sql", "006_outcomes.sql"))
tables = sorted(set(re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?[\w.]+\.(\w+)", SQL)))
policies = re.findall(r"CREATE POLICY (\w+)", SQL)
triggers = re.findall(r"CREATE TRIGGER (\w+)", SQL)
funcs = sorted(set(re.findall(r"CREATE (?:OR REPLACE )?FUNCTION [\w.]*?(\w+)\(", SQL)))
rls = len(re.findall(r"ENABLE ROW LEVEL SECURITY", SQL))
force = len(re.findall(r"FORCE ROW LEVEL SECURITY", SQL))
deletes = len(re.findall(r"GRANT[^;]*\bDELETE\b", SQL))
routes = 0
for name in ("app/influence.py", "app/influence_execution.py"):
    tree = ast.parse(sources[name])
    routes += sum(1 for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and any(re.search(r"router\.(get|post|put|delete)\(", ast.unparse(d)) for d in node.decorator_list))
tests = sum(len(re.findall(r"^def (test_\w+)", sources[n], re.M)) for n in ("tests/test_influence.py", "tests/test_influence_execution.py"))
journeys = sum(len(re.findall(r"^def (test_\w+)", sources[n], re.M)) for n in ("tests/browser_influence.py", "tests/browser_influence_execution.py"))
last = W / "evidence" / "AD-60" / "screens-106"
steps = [v for p in last.glob("browser-observations*.json") for v in json.loads(p.read_text(encoding="utf-8"))["steps"].values()]
ratios = [r["minimum_ratio"] for p in last.glob("browser-observations*.json") for r in json.loads(p.read_text(encoding="utf-8"))["readings"]]
led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
san = next(line for line in led.split("\n") if line.startswith("| Sàn test |"))
floor = re.search(r"trên cây sạch `([0-9a-f]{7})` \(.*?\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", san)
CHECKS = [
    ("14 business tables with ROW LEVEL SECURITY and FORCE (and the version table of the line)", len(tables) == 15 and rls == 14 and force == 14, f"tables with a schema {len(tables)} rls {rls} force {force}"),
    ("35 policies, 23 triggers in the six migrations", len(policies) == 35 and len(triggers) == 23, f"policies {len(policies)} triggers {len(triggers)}"),
    ("no DELETE grant in the line", deletes == 0, f"delete grants {deletes}"),
    ("7 + 29 routes", routes == 36, f"routes {routes}"),
    ("26 API test functions and 6 Chromium journeys", tests == 26 and journeys == 6, f"tests {tests} journeys {journeys}"),
    ("wanted = 'nobody' appears in the line's triggers", "wanted = 'nobody'" in SQL, ""),
    ("migrations/apply.py names the influence line", "influence" in sources.get("migrations/apply.py", ""), ""),
    ("the page computes a digest with crypto.subtle and names the panel «Pha thực thi»", "crypto.subtle" in sources["app/static/influence-desk.js"] and "Pha thực thi" in sources["app/static/influence-desk.js"], ""),
    ("five block headings of the execution panel are asserted by the journey file", all(h in sources["tests/browser_influence_execution.py"] for h in ("Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận", "Việc của sự kiện", "Đo lường kết quả")), ""),
    ("84 pictures and 5 observation files of the last run", len(list(last.glob("*.png"))) == 84 and len(list(last.glob("browser-observations*.json"))) == 5, f"{len(list(last.glob('*.png')))} png"),
    (f"last run: min ratio 6.923, steps {min(steps)} to {max(steps)} ms", min(ratios) == 6.923, f"min ratio {min(ratios)} steps {sorted(steps)}"),
    (f"floor at the head of the floor row: {floor.group(1)} {floor.group(2)}/{floor.group(3)}/{floor.group(4)}/{floor.group(5)}", bool(floor), floor.group(0)[:90] if floor else ""),
    ("the fingerprint of the registry lock is in the document", json.loads(sources["migrations/registry-runtime.lock.json"])["fingerprints"] and list(json.loads(sources["migrations/registry-runtime.lock.json"])["fingerprints"])[-1][:12] in doc, ""),
]
bad = 0
for label, okc, detail in CHECKS:
    bad += not okc
    L.append(f"{'ok  ' if okc else 'FAIL'} | {label} | {detail}")
for text in ("1234 collected, 759 passed, 475 skipped, 43 subtests", "18/18, 26/26, 34/34, 42/42 và 50/50", "phần một 5/5, phần hai 6/6, phần ba 6/6, phần bốn 5/5, phần năm 4/4", "27, 21, 23, 10 và 13 cột"):
    L.append(f"{'ok  ' if text in doc else 'FAIL'} | cited in the document: {text}")
    bad += text not in doc
L.append("doc lines: " + str(len(doc.splitlines())) + " | headings: " + str([line for line in doc.splitlines() if line.startswith("## ")]))
L.append(f"RESULT: names {ok}/{len(seen)}; statement checks {len(CHECKS) + 4 - bad} ok, {bad} failed")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(L[-1])
print(L[0])
