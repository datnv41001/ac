"""Run 126 (main session): counts of the billing line by command (for the handbook's prose numbers and for the document check).
Read-only. Usage: r126m_counts.py <repo>"""
import re
import subprocess
import sys
from pathlib import Path

repo = Path(sys.argv[1])
SQL = {n: (repo / "migrations" / "billing" / n).read_text(encoding="utf-8") for n in ("001_subscription.sql", "002_invoicing.sql", "003_balance.sql", "004_payments.sql", "005_refund_note.sql")}
allsql = "\n".join(SQL.values())
print("tables per migration (CREATE TABLE):", {n: len(re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?", t)) for n, t in SQL.items()})
print("CREATE TABLE names:", re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+\.\w+|\w+)", allsql))
print("ENABLE RLS:", len(re.findall(r"ENABLE ROW LEVEL SECURITY", allsql)), "| FORCE RLS:", len(re.findall(r"FORCE ROW LEVEL SECURITY", allsql)))
print("CREATE POLICY:", len(re.findall(r"CREATE POLICY (\w+)", allsql)), "| CREATE TRIGGER:", len(re.findall(r"CREATE TRIGGER (\w+)", allsql)))
print("CREATE [OR REPLACE] FUNCTION:", len(re.findall(r"CREATE (?:OR REPLACE )?FUNCTION (\w+\.\w+)", allsql)), "| distinct:", len(set(re.findall(r"CREATE (?:OR REPLACE )?FUNCTION (\w+\.\w+)", allsql))))
print("SECURITY DEFINER:", len(re.findall(r"SECURITY DEFINER", allsql)))
ROUTE = r"@router\.(?:get|post|put|delete)\("
for f in ("billing", "billing_invoicing", "billing_balance", "billing_payments"):
    src = (repo / "app" / f"{f}.py").read_text(encoding="utf-8")
    print(f"routes app/{f}.py:", len(re.findall(ROUTE, src)), re.findall(r'@router\.(?:get|post|put|delete)\("([^"]+)"', src))
for f in ("test_billing", "test_billing_invoicing", "test_billing_balance", "test_billing_payments", "browser_billing"):
    src = (repo / "tests" / f"{f}.py").read_text(encoding="utf-8")
    print(f"test functions tests/{f}.py:", len(re.findall(r"^def (test_\w+)", src, re.M)))
appall = "\n".join((repo / "app" / f).read_text(encoding="utf-8") for f in ("billing.py", "billing_invoicing.py", "billing_balance.py", "billing_payments.py", "billing_models.py"))
print("audit events:", sorted(set(re.findall(r'"(billing\.[a-z_]+)"', appall))))
js = (repo / "app" / "static" / "billing-desk.js").read_text(encoding="utf-8")
print("decision_note in billing-desk.js:", js.count("decision_note"), "| in app/billing_payments.py:", (repo / "app" / "billing_payments.py").read_text(encoding="utf-8").count("decision_note"))
print("prefix:", re.findall(r'prefix="([^"]+)"', (repo / "app" / "billing.py").read_text(encoding="utf-8")))
