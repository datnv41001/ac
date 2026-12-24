"""Run 68, read-only inventory for AD-08 (SAA-05 Subscription & Billing in the sandbox): which code already speaks of
subscription, billing, plan, entitlement, invoice, cancel, upgrade, downgrade, period, seat or payment; and the shape of the
commercial module and of the support desk module (the pattern of this stage). Output is a UTF-8 report and one JSON line
of counts on stdout (the counts are registered as facts by the sheet script).
Usage: r68_inventory.py <repo> <out>"""
import json
import re
import sys
from pathlib import Path

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
L = []
KEYS = {
    "subscription": r"subscription|subscribe", "billing": r"billing|\binvoice\b|hóa đơn", "plan": r"\bplan_code\b|plan_id|\bservice_plan\b|pricing plan|subscription_plan|\bplan\b",
    "entitlement": r"entitlement", "cancel": r"\bcancel(?:lation|led)?\b|\bhủy\b", "upgrade": r"upgrade|downgrade|\bđổi gói\b", "period": r"billing_period|billing_cycle|current_period|renewal",
    "seat": r"\bseats?\b", "payment": r"\bpayment\b|\bPSP\b|checkout|charge", "meter": r"\busage\b|quota|limit_per",
}
folders = ("app", "migrations", "catalog", "tests")
files = {folder: sorted(p for p in (repo / folder).rglob("*") if p.is_file() and p.suffix in (".py", ".sql", ".json", ".js", ".html", ".css")) for folder in folders}
texts = {p: p.read_text(encoding="utf-8", errors="replace") for group in files.values() for p in group}
L.append("=== files and keyword hits (files with at least one hit; occurrences in all files) ===")
COUNTS = {"files": {folder: len(group) for folder, group in files.items()}}
for name, pattern in KEYS.items():
    rx = re.compile(pattern, re.I)
    cells = []
    COUNTS[name] = {}
    for folder, group in files.items():
        hits = [(p, len(rx.findall(texts[p]))) for p in group if rx.search(texts[p])]
        COUNTS[name][folder] = len(hits)
        cells.append(f"{folder}: {len(hits)} files, {sum(n for _, n in hits)} hits of {len(group)}")
    L.append(f"{name:12} " + " | ".join(cells))
L.append("")
for name in KEYS:
    rx = re.compile(KEYS[name], re.I)
    hits = sorted(((len(rx.findall(texts[p])), p.relative_to(repo).as_posix()) for p in files["app"] + files["migrations"] if rx.search(texts[p])), reverse=True)
    L.append(f"--- {name} in app/ and migrations/: " + ", ".join(f"{p} ({n})" for n, p in hits[:16]))
L.append("")
L.append("=== tables of the schema that speak of plan, subscription, billing, entitlement, quota, limit ===")
for p in files["migrations"]:
    for n, line in enumerate(texts[p].split("\n")):
        if re.search(r"CREATE TABLE", line, re.I) and re.search(r"plan|subscr|billing|entitle|quota|limit|package|price|invoice", line, re.I):
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {line.strip()[:160]}")
L.append("")
L.append("=== every CREATE TABLE in app/database.py and in migrations (name only, with file and line) ===")
for p in [repo / "app" / "database.py"] + files["migrations"]:
    for n, line in enumerate(texts.get(p) or p.read_text(encoding="utf-8", errors="replace").split("\n")):
        m = re.search(r"CREATE TABLE(?: IF NOT EXISTS)?\s+([a-z_\.]+)", line, re.I)
        if m:
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {m.group(1)}")
L.append("")
L.append("=== routes of the app that mention plan, subscription, billing, entitlement, invoice, cancel, seat, payment ===")
for p in files["app"]:
    for n, line in enumerate(texts[p].split("\n")):
        if re.search(r"@(router|\w+)\.(get|post|put|patch|delete)\(", line) and re.search(r"plan|subscr|billing|entitle|invoice|cancel|seat|payment|checkout|package", line, re.I):
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {line.strip()[:160]}")
L.append("")
L.append("=== catalog lines that speak of subscription, billing, plan, entitlement, invoice, renewal ===")
for p in files["catalog"]:
    for n, line in enumerate(texts[p].split("\n")):
        if re.search(r"subscr|billing|entitle|invoice|renewal|đổi gói|hủy gói|service plan", line, re.I):
            L.append(f"{p.relative_to(repo).as_posix()}:{n + 1}: {line.strip()[:240]}")
L.append("")
for module, sql in (("commercial", "migrations/commercial/001_sow.sql"), ("support_desk", "migrations/support_desk/001_incidents.sql")):
    src = (repo / "app" / f"{module}.py").read_text(encoding="utf-8").split("\n")
    L.append(f"=== shape of app/{module}.py: {len(src)} lines ===")
    for n, line in enumerate(src):
        if re.match(r"^(from |import |def |async def |class |router = |[A-Z_]+ = )", line):
            L.append(f"{n + 1}: {line[:170]}")
    models = (repo / "app" / f"{module}_models.py")
    if models.exists():
        rows = models.read_text(encoding="utf-8").split("\n")
        L.append(f"--- app/{module}_models.py: {len(rows)} lines")
        for n, line in enumerate(rows):
            if re.match(r"^(from |import |class |    __tablename__|[A-Z_]+ = )", line):
                L.append(f"{n + 1}: {line[:170]}")
    rows = (repo / sql).read_text(encoding="utf-8").split("\n")
    L.append(f"--- {sql}: {len(rows)} lines")
    for n, line in enumerate(rows):
        if re.search(r"CREATE (TABLE|POLICY|FUNCTION|TRIGGER|UNIQUE INDEX|INDEX|OR REPLACE FUNCTION|SCHEMA)|ALTER TABLE|INSERT INTO|GRANT|REVOKE|DROP", line):
            L.append(f"{n + 1}: {line.strip()[:170]}")
    L.append("")
for name in ("migrations/apply.py", "app/main.py", "app/database.py", "migrations/commercial_contract.py", "app/audit.py", "app/models.py", "migrations/registry-runtime.lock.json"):
    p = repo / name
    if not p.exists():
        L.append(f"--- {name}: ABSENT")
        continue
    rows = p.read_text(encoding="utf-8").split("\n")
    L.append(f"--- {name}: {len(rows)} lines")
    if name.endswith(".json"):
        L.append(f"first line: {rows[0][:200]}")
        continue
    for n, line in enumerate(rows):
        if re.search(r"support|commercial|include_router|def audit|class AuditEvent|module|MODULE", line):
            L.append(f"{n + 1}: {line.strip()[:170]}")
L.append("")
for name in ("tests/test_commercial.py", "tests/conftest.py", "tests/agency_fixtures.py"):
    p = repo / name
    if not p.exists():
        L.append(f"--- {name}: ABSENT")
        continue
    rows = p.read_text(encoding="utf-8").split("\n")
    L.append(f"--- {name}: {len(rows)} lines")
    for n, line in enumerate(rows):
        if re.match(r"^(def |async def |class |from |import |@pytest|[A-Z_]+ = )", line) or re.search(r"^\s+def (api|agency|client|pool)\b", line):
            L.append(f"{n + 1}: {line.strip()[:170]}")
    L.append("")
p = repo / "tests" / "test_body_identifier_inventory.py"
rows = p.read_text(encoding="utf-8").split("\n")
L.append(f"--- tests/test_body_identifier_inventory.py: {len(rows)} lines; entries {sum(bool(re.match(r'^\s+\"(POST|PUT|PATCH|DELETE) ', r)) for r in rows)}")
for n, line in enumerate(rows[:60]):
    L.append(f"{n + 1}: {line[:170]}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(json.dumps({"counts": COUNTS, "report_lines": len(L)}))
