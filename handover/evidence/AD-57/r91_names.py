"""Run 91, read-only: print the names the module document of AD-57 must quote verbatim (routes, tables, triggers, policies, guards, tests)."""
import re
import sys
from pathlib import Path

repo = Path(sys.argv[1])
out = []


def lines(path):
    return (repo / path).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


for path in ("app/support_ops.py", "app/support_flags.py"):
    src = lines(path)
    out.append(f"=== {path}: {len(src)} lines")
    route = None
    for n, line in enumerate(src, 1):
        m = re.match(r'@(router|app)\.(get|post|put|delete|patch)\("([^"]+)"(.*)', line)
        if m:
            route = (m.group(2).upper(), m.group(3))
            out.append(f"  L{n} {route[0]} {route[1]}{m.group(4)}")
        m2 = re.match(r"def (\w+)\(", line)
        if m2 and route and not m2.group(1).startswith("_"):
            body = "\n".join(src[n - 1:n + 4])
            rule = re.findall(r'require_tenant\([^)]*\)|raise HTTPException\((\d+), "([^"]+)"\)', body)
            out.append(f"      def {m2.group(1)} :: " + " ; ".join(f"{a or ''} {b or ''}".strip() for a, b in rule)[:260])
            route = None
    out.append("  prefix/roles: " + " | ".join(l.strip() for l in src if re.search(r"APIRouter\(|^STAFF|^WRITERS|^ADMINS|^[A-Z_]+ = \[|^[A-Z_]+ = \{|^WINDOW|^MAX_|Literal\[", l))[:600])

for path in ("migrations/support_desk/002_help_tickets.sql", "migrations/support_desk/003_feature_flags.sql"):
    src = lines(path)
    out.append(f"=== {path}: {len(src)} lines")
    for kind, pattern in (("table", r"CREATE TABLE (?:IF NOT EXISTS )?(\w+)"), ("policy", r"CREATE POLICY (\w+) ON (\w+)"), ("trigger", r"CREATE TRIGGER (\w+)"),
                          ("function", r"CREATE (?:OR REPLACE )?FUNCTION (\w+)"), ("constraint", r"CONSTRAINT (\w+)"), ("unique index", r"CREATE UNIQUE INDEX (\w+)"),
                          ("versions", r"support_versions[^;]{0,80}")):
        found = re.findall(pattern, "\n".join(src))
        out.append(f"  {kind}: " + ", ".join(".".join(f) if isinstance(f, tuple) else f for f in found)[:900])
    for n, line in enumerate(src, 1):
        if re.search(r"RAISE EXCEPTION", line):
            out.append(f"  L{n} raise: {line.strip()[:150]}")

for path in ("app/support_ops_models.py", "app/support_flags_models.py"):
    src = "\n".join(lines(path))
    out.append(f"=== {path}: tables {re.findall(r'__tablename__ = \"(\w+)\"', src)}; GUARDS={len(re.findall(r'^GUARDS', src, re.M))} guard entries={len(re.findall(r'^\s{4}\(\"', src, re.M))}; doc: {src.splitlines()[0][:200] if src.splitlines() else ''}")
    out.append("  head: " + " ".join(l.strip() for l in lines(path)[:6])[:500])

for path in ("tests/test_support_ops.py", "tests/test_support_flags.py", "tests/browser_support_ops.py", "tests/test_support_desk.py"):
    src = lines(path)
    names = [(n, re.match(r"def (test_\w+)\(", l).group(1)) for n, l in enumerate(src, 1) if re.match(r"def test_\w+\(", l)]
    out.append(f"=== {path}: {len(names)} test functions")
    for n, name in names:
        doc = next((x.strip() for x in src[n:n + 3] if x.strip().startswith('"""')), "")
        out.append(f"  L{n} {name} :: {doc.lstrip('\"')[:170]}")

for path in ("migrations/support_contract.py", "migrations/apply.py"):
    src = lines(path)
    out.append(f"=== {path}: " + " | ".join(l.strip() for l in src if re.search(r"support_versions|support_desk|002|003", l))[:700])
out.append("=== registry: " + str(re.findall(r'"(migrations/support_desk/[^"]+)"', (repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8")))[:300])
Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
