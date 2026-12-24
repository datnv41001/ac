"""Run 108, read-only: the inventory of the influence line for the module document, read from the code (no name typed by hand).
Routes of app/influence.py with their handler, role rule and body model; tables, policies, functions, triggers, grants and CHECK
constraints of migrations/influence/*.sql; the version contract; test functions per file; functions of the page script.
Usage: r108_inventory.py <repo> <out>"""
import ast
import json
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])


def read(name):
    return (repo / name).read_text(encoding="utf-8")


lines = []
# --- app/influence.py: routes -----------------------------------------------------------------------------------------
src = read("app/influence.py")
tree = ast.parse(src)
ROLES = re.findall(r"^(?:def|class) (\w+)", src, re.M)
lines.append(f"app/influence.py: {len(src.splitlines())} lines; top-level names: {ROLES}")
for node in tree.body:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        decos = [ast.unparse(d) for d in node.decorator_list]
        if decos:
            args = [(a.arg, ast.unparse(a.annotation) if a.annotation else "") for a in node.args.args + node.args.kwonlyargs]
            lines.append(f"  ROUTE {node.name}: {decos} | args {args}")
EVENTS = sorted(set(re.findall(r'"(influence\.[a-z_]+)"', src)))
lines.append(f"  audit events: {EVENTS}")
DETAILS = sorted(set(re.findall(r'detail="([^"]+)"', src)))
lines.append(f"  error details ({len(DETAILS)}): {DETAILS}")
# --- migrations -------------------------------------------------------------------------------------------------------
for path in sorted((repo / "migrations" / "influence").glob("*.sql")):
    sql = read(path.as_posix())
    names = lambda pattern: sorted(set(re.findall(pattern, sql, re.I | re.S)))  # noqa: E731
    lines.append(f"{path.name}: tables {names(r'CREATE TABLE (?:IF NOT EXISTS )?(\w+)')} | policies {len(names(r'CREATE POLICY (\w+)'))} {names(r'CREATE POLICY (\w+)')}")
    lines.append(f"  functions {names(r'CREATE (?:OR REPLACE )?FUNCTION [\w.]*?(\w+)\(')} | triggers {len(names(r'CREATE TRIGGER (\w+)'))} {names(r'CREATE TRIGGER (\w+)')}")
    lines.append(f"  grants {names(r'GRANT ([^;]+?) TO amc_runtime')}")
    lines.append(f"  checks {names(r'CHECK \(([^)]+)\)')}")
    lines.append(f"  uniques {names(r'CONSTRAINT (\w+) UNIQUE')}")
    vers = re.findall(r"INSERT INTO [\w.]*influence_versions[^\n]*", sql, re.I)
    lines.append(f"  version inserts {vers[:3]}")
contract = read("migrations/influence_contract.py")
lines.append(f"migrations/influence_contract.py ({len(contract.splitlines())} lines): " + " ".join(line.strip() for line in contract.splitlines() if line.strip() and not line.strip().startswith("#"))[:900])
LOCKDOC = json.loads(read("migrations/registry-runtime.lock.json"))
KEYS = list(LOCKDOC["fingerprints"])
lines.append(f"registry-runtime.lock.json: {len(KEYS)} fingerprints, last {KEYS[-1][:12]}")
# --- tests -------------------------------------------------------------------------------------------------------------
for name in ("tests/test_influence.py", "tests/test_influence_execution.py", "tests/browser_influence.py", "tests/browser_influence_execution.py"):
    t = read(name)
    fns = re.findall(r"^def (test_\w+)", t, re.M)
    lines.append(f"{name}: {len(t.splitlines())} lines, {len(fns)} test functions: {fns}")
# --- page --------------------------------------------------------------------------------------------------------------
js = read("app/static/influence-desk.js")
lines.append(f"app/static/influence-desk.js: {len(js.splitlines())} lines; functions {re.findall(r'function (\w+)\(', js)}; const helpers {[m for m in re.findall(r'const (\w+)=(?:async )?\(', js)]}")
# --- models ------------------------------------------------------------------------------------------------------------
for name in ("app/influence_models.py", "app/influence_execution_models.py"):
    t = read(name)
    mt = ast.parse(t)
    lines.append(f"{name}: classes {[n.name for n in mt.body if isinstance(n, ast.ClassDef)]}")
    for n in mt.body:
        if isinstance(n, ast.ClassDef):
            fields = [stmt.target.id for stmt in n.body if isinstance(stmt, ast.AnnAssign)]
            lines.append(f"  {n.name}: {fields}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("inventory lines", len(lines))
