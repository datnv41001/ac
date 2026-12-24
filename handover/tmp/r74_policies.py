"""Run 74, read-only: the database layer of the four sandbox modules as the migration files state it, for the threat model of AD-19 —
tables, row-level security, every policy with its roles and clauses, every trigger with its function, the unique and check
constraints — plus the application gate `require_tenant` and the proof it sets, and the list of test functions per test file with
their parameter kinds. Nothing is counted by eye: the script prints what it finds.
Usage: r74_policies.py <repo> <out>"""
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out_lines = []
MODULES = {"support_desk": "migrations/support_desk/001_incidents.sql", "commercial": "migrations/commercial/001_sow.sql",
           "billing": "migrations/billing/001_subscription.sql", "influence": "migrations/influence/001_briefs.sql"}
for name, path in MODULES.items():
    sql = (repo / path).read_text(encoding="utf-8").replace("\r\n", "\n")
    out_lines.append(f"##### {name}: {path} ({len(sql.splitlines())} lines)")
    out_lines.append("tables: " + ", ".join(re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+)", sql)))
    out_lines.append("rls enabled: " + ", ".join(re.findall(r"ALTER TABLE (\w+) ENABLE ROW LEVEL SECURITY", sql)) + " | forced: " + ", ".join(re.findall(r"ALTER TABLE (\w+) FORCE ROW LEVEL SECURITY", sql)))
    for m in re.finditer(r"CREATE POLICY (\w+) ON (\w+)(?:\s+FOR (\w+))?(?:\s+TO ([^USINGW\n]+?))?\s*(?:USING \((.*?)\))?\s*(?:WITH CHECK \((.*?)\))?\s*;", sql, re.S):
        roles = " ".join(m.group(4).split()) if m.group(4) else "(public)"
        using = " ".join(m.group(5).split())[:330] if m.group(5) else "-"
        check = " ".join(m.group(6).split())[:330] if m.group(6) else "-"
        out_lines.append(f"POLICY {m.group(1)} | table {m.group(2)} | for {m.group(3) or 'ALL'} | to {roles} | using {using} | check {check}")
    for m in re.finditer(r"CREATE (?:OR REPLACE )?FUNCTION (\w+)\(\) RETURNS trigger AS \$\w*\$(.*?)\$\w*\$\s*LANGUAGE plpgsql", sql, re.S):
        body = [line.strip() for line in m.group(2).splitlines() if line.strip() and not line.strip().startswith("--")]
        out_lines.append(f"FUNCTION {m.group(1)}: " + " ".join(body)[:900])
    for m in re.finditer(r"CREATE (?:CONSTRAINT )?TRIGGER (\w+)\s+(\w+) (?:OR \w+ )*?ON (\w+)(?:\s+FOR EACH ROW)?(?:\s+WHEN \((.*?)\))?\s*EXECUTE (?:FUNCTION|PROCEDURE) (\w+)\(\)", sql, re.S):
        out_lines.append(f"TRIGGER {m.group(1)} | {m.group(2)} | on {m.group(3)} | when {' '.join(m.group(4).split())[:200] if m.group(4) else '-'} | function {m.group(5)}")
    for m in re.finditer(r"ALTER TABLE (\w+) ADD CONSTRAINT (\w+)\s+(UNIQUE[^\n;]*|CHECK \(.*?)\s*(?:NOT VALID|;)", sql, re.S):
        out_lines.append(f"CONSTRAINT {m.group(2)} | table {m.group(1)} | {' '.join(m.group(3).split())[:260]}")
    for m in re.finditer(r"CREATE UNIQUE INDEX (\w+) ON (\w+)\s*\((.*?)\)(?:\s+WHERE (.*?));", sql, re.S):
        out_lines.append(f"UNIQUE INDEX {m.group(1)} | table {m.group(2)} | ({' '.join(m.group(3).split())}) | where {' '.join(m.group(4).split())[:160] if m.group(4) else '-'}")
    inline = re.findall(r"\n\s*(\w+)\s+(?:uuid|text|varchar\(\d+\)|integer|boolean|timestamptz|numeric\(\d+,\d+\)|jsonb)\s+[^,\n]*?UNIQUE", sql)
    out_lines.append("inline UNIQUE columns: " + ", ".join(inline))
    out_lines.append("comments: " + " | ".join(" ".join(c.split())[:220] for c in re.findall(r"--[^\n]+", sql)[:14]))
    out_lines.append("")
security = (repo / "app" / "security.py").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
for needle in ("def require_tenant", "def current_user", "def prove", "ROLE_ORDER", "RANK", "def role_at_least", "def has_role"):
    for n, line in enumerate(security):
        if line.startswith(needle):
            out_lines.append(f"##### app/security.py line {n + 1}")
            out_lines += [f"{n + 1 + k}: {security[n + k]}" for k in range(0, 34) if n + k < len(security) and (k == 0 or not re.match(r"^(def |class |[A-Z_]+ = )", security[n + k]) and security[n + k].strip())]
            break
for n, line in enumerate(security):
    if "set_config" in line or "proof" in line.lower() and ("def " in line or "set_" in line):
        out_lines.append(f"security.py {n + 1}: {line.strip()[:200]}")
for n, line in enumerate((repo / "app" / "database.py").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")):
    if "set_config" in line or "proof" in line.lower():
        out_lines.append(f"database.py {n + 1}: {line.strip()[:200]}")
for name in ("support_desk", "commercial", "billing", "influence"):
    tests = (repo / "tests" / f"test_{name}.py").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    out_lines.append(f"##### tests/test_{name}.py")
    for n, line in enumerate(tests):
        if line.startswith("def test_"):
            doc = next((tests[k].strip() for k in range(n + 1, min(n + 6, len(tests))) if tests[k].strip().startswith('"""')), "")
            marks = [tests[k].strip() for k in range(max(0, n - 3), n) if tests[k].strip().startswith(("@pytest.mark", "pytestmark"))]
            out_lines.append(f"{n + 1}: {line.strip()[:150]} | {doc[:230]} | {' '.join(marks)[:120]}")
Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(len(out_lines), "lines ->", Path(out).name)
