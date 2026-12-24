"""Run 111, read-only: (1) every backticked name of docs/INFLUENCE-OPERATIONS.md must exist verbatim in the repository — a file path
must exist, an identifier or a quoted message must appear in app/, migrations/ or tests/; routes are matched with either quote
style of the decorators; node ids must name a test function; (2) the statements of the document that a command can check are
checked and the numbers it cites are recomputed (code, migrations, logs of runs 109 and 110, the evidence folder, the ledger).
Usage: r111_doccheck.py <repo> <W> <out>"""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
DOC = "docs/INFLUENCE-OPERATIONS.md"
raw = (repo / DOC).read_bytes()
doc = raw.decode("utf-8").replace("\r\n", "\n")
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
MIGRATIONS = ("001_briefs.sql", "002_execution.sql", "003_drafts.sql", "004_agreements.sql", "005_event_tasks.sql", "006_outcomes.sql", "007_withdrawal.sql")
SQL = "\n".join(sources[f"migrations/influence/{n}"] for n in MIGRATIONS)
SEVEN = sources["migrations/influence/007_withdrawal.sql"]
tables = sorted(set(re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?[\w.]+\.(\w+)", SQL)))
policies = re.findall(r"CREATE POLICY (\w+)", SQL)
triggers = re.findall(r"CREATE TRIGGER (\w+)", SQL)
funcs = sorted(set(re.findall(r"CREATE (?:OR REPLACE )?FUNCTION [\w.]*?(\w+)\(", SQL)))
rls = len(re.findall(r"ENABLE ROW LEVEL SECURITY", SQL))
force = len(re.findall(r"FORCE ROW LEVEL SECURITY", SQL))
deletes = len(re.findall(r"GRANT[^;]*\bDELETE\b", SQL))
replaced = re.findall(r"CREATE (?:OR REPLACE )FUNCTION [\w.]*?(\w+)\(", SEVEN)
routes = {}
for name in ("app/influence.py", "app/influence_execution.py"):
    tree = ast.parse(sources[name])
    routes[name] = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and any(re.search(r"router\.(get|post|put|delete)\(", ast.unparse(d)) for d in node.decorator_list)]
tests = {n: len(re.findall(r"^def (test_\w+)", sources[n], re.M)) for n in ("tests/test_influence.py", "tests/test_influence_execution.py")}
journeys = sum(len(re.findall(r"^def (test_\w+)", sources[n], re.M)) for n in ("tests/browser_influence.py", "tests/browser_influence_execution.py"))
last = W / "evidence" / "AD-60" / "screens-110"
obs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(last.glob("browser-observations*.json"))]
steps = sorted(v for o in obs for v in o["steps"].values())
ratios = [r["minimum_ratio"] for o in obs for r in o["readings"]]
led = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md").replace("\r\n", "\n")
san = next(line for line in led.split("\n") if line.startswith("| Sàn test |"))
floor = re.search(r"trên cây sạch `([0-9a-f]{7})` \([^)]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest", san)
lock = json.loads(sources["migrations/registry-runtime.lock.json"])["fingerprints"]
reported = re.search(r"fingerprint\s*: ([0-9a-f]{64})", (W / "tmp" / "r111-fpcheck.out").read_text(encoding="utf-8")).group(1)
docfp = re.search(r"Fingerprint runtime hiện là `([0-9a-f]{12})`", doc)
lab = (W / "logs" / "AD-60p-lab-2.log").read_text(encoding="utf-8", errors="replace")
mut = (W / "logs" / "AD-60p-mutations.log").read_text(encoding="utf-8", errors="replace")
widths = (W / "logs" / "AD-60p-widths.log").read_text(encoding="utf-8", errors="replace")
page = sources["app/static/influence-desk.js"]
doubled = [m.group(0) for m in re.finditer(r"\b(\w{3,})\s+\1\b", doc, re.I) if m.group(1).lower() not in ("đã", "của", "và")]
node_ids = re.findall(r"(tests/\S+\.py)::(test_\w+)", doc)
node_ok = sum(1 for f, t in node_ids if f"def {t}(" in sources.get(f, ""))
CHECKS = [
    ("the document decodes as UTF-8 without a replacement character", "\ufffd" not in doc and raw.decode("utf-8", errors="strict") is not None, ""),
    ("no doubled word in the document", not doubled, doubled[:3]),
    (f"14 business tables with ROW LEVEL SECURITY and FORCE (and the version table of the line)", len(tables) == 15 and rls == 14 and force == 14, f"tables with a schema {len(tables)} rls {rls} force {force}"),
    ("35 policies, 23 triggers in the seven migrations; migration 7 adds no table, policy or trigger and replaces two functions", len(policies) == 35 and len(triggers) == 23 and not re.search(r"CREATE (TABLE|POLICY|TRIGGER)", SEVEN) and replaced == ["influence_outcome_fixed", "influence_outcome_reconcile"], f"policies {len(policies)} triggers {len(triggers)} replaced {replaced}"),
    ("no DELETE grant in the line", deletes == 0, f"delete grants {deletes}"),
    ("7 + 30 routes; withdraw_outcome among them", len(routes["app/influence.py"]) == 7 and len(routes["app/influence_execution.py"]) == 30 and "withdraw_outcome" in routes["app/influence_execution.py"], f"routes {len(routes['app/influence.py'])} + {len(routes['app/influence_execution.py'])}"),
    ("28 API test functions (4 + 24) and 6 Chromium journeys", tests["tests/test_influence.py"] == 4 and tests["tests/test_influence_execution.py"] == 24 and journeys == 6, f"tests {tests} journeys {journeys}"),
    (f"every node id of the document names a test function: {node_ok}", node_ok == len(node_ids) and len(node_ids) >= 14, f"{node_ok} of {len(node_ids)}"),
    ("the contract admits versions 1 to 7 only", "== [1, 2, 3, 4, 5, 6, 7]" in sources["migrations/influence_contract.py"] and "`[1, 2, 3, 4, 5, 6, 7]`" in doc, ""),
    ("migration 7 adds three columns, resets two constraints, adds one, grants the three columns", SEVEN.count(" ADD COLUMN ") == 3 and "ADD COLUMN withdraw_reason varchar(240)" in SEVEN and SEVEN.count("DROP CONSTRAINT") == 2 and SEVEN.count("ADD CONSTRAINT") == 3 and "GRANT UPDATE (status, receipt_digest, reconciled_at, reconciled_by, withdraw_reason, withdrawn_at, withdrawn_by, version, updated_at)" in SEVEN, ""),
    ("wanted = 'nobody' appears in the line's triggers", "wanted = 'nobody'" in SQL, ""),
    ("migrations/apply.py names migration 7", '"007_withdrawal.sql"' in sources["migrations/apply.py"], ""),
    ("the page computes a digest with crypto.subtle, names the panel «Pha thực thi» and the button «Rút lại kết quả đo» and the label «Đã rút lại»", "crypto.subtle" in page and "Pha thực thi" in page and "Rút lại kết quả đo" in page and "Đã rút lại" in page, ""),
    ("the audit event of the withdrawal is in the code and in the document", '"influence.outcome_withdrawn"' in sources["app/influence_execution.py"] and "`influence.outcome_withdrawn`" in doc, ""),
    ("five block headings of the execution panel are asserted by the journey file", all(h in sources["tests/browser_influence_execution.py"] for h in ("Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận", "Việc của sự kiện", "Đo lường kết quả")), ""),
    ("90 pictures and 5 observation files of the last run", len(list(last.glob("*.png"))) == 90 and len(obs) == 5, f"{len(list(last.glob('*.png')))} png {len(obs)} json"),
    (f"last run: min ratio {min(ratios)}, steps {steps[0]} to {steps[-1]} ms", f"tỷ lệ tương phản thấp nhất {min(ratios):.3f}" in doc and f"các bước ghi mất {steps[0]} đến {steps[-1]} ms" in doc, f"{min(ratios)} {steps[0]} {steps[-1]}"),
    (f"floor at the head of the floor row: {floor.group(1)} {floor.group(2)}/{floor.group(3)}/{floor.group(4)}/{floor.group(5)}", bool(floor) and f"trên cây `{floor.group(1)}` chạy {floor.group(2)} collected, {floor.group(3)} passed, {floor.group(4)} skipped, 43 subtests" in doc, floor.group(0)[:90] if floor else ""),
    ("the fingerprint in the document is the one the runtime check reported, a key of the registry lock", bool(docfp) and reported.startswith(docfp.group(1)) and reported in lock and lock[reported]["python"] == "cpython-3.12.16", f"doc {docfp.group(1) if docfp else None} reported {reported[:12]} entries {len(lock)}"),
    ("54/54 on the lab and 8 of 8 mutations and 15 widths are in the logs of run 109", "54 passed" in lab and "RESULT: 8 of 8 mutations killed" in mut and len(re.findall(r"(?m)^ok ", widths)) == 15, ""),
]
bad = 0
for label, okc, detail in CHECKS:
    bad += not okc
    L.append(f"{'ok  ' if okc else 'FAIL'} | {label} | {detail}")
CITED = ("1238 collected, 761 passed, 477 skipped, 43 subtests", "18/18, 26/26, 34/34, 42/42, 50/50 và 54/54", "phần một 5/5, phần hai 6/6, phần ba 6/6, phần bốn 5/5, phần năm 4/4, lối rút lại 8/8", "27, 21, 23, 10 và 13 cột; 15 cột của bảng kết quả đo",
         "(29 route", "29 route")
for text in CITED[:4]:
    L.append(f"{'ok  ' if text in doc else 'FAIL'} | cited in the document: {text}")
    bad += text not in doc
for text in CITED[4:]:
    L.append(f"{'ok  ' if text not in doc else 'FAIL'} | no longer in the document: {text}")
    bad += text in doc
L.append("doc lines: " + str(len(doc.splitlines())) + " | headings: " + str([line for line in doc.splitlines() if line.startswith("## ")]))
L.append(f"RESULT: names {ok}/{len(seen)}; statement checks {len(CHECKS) + 6 - bad} ok, {bad} failed")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(L[-1])
print(L[0])
