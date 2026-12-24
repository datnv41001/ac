import re, sys
from pathlib import Path
repo = Path(sys.argv[1])
def read(n): return (repo / n).read_bytes().decode("utf-8").replace("\r\n", "\n")
SQL = {n: read(f"migrations/billing/{n}") for n in ("001_subscription.sql", "002_invoicing.sql", "003_balance.sql", "004_payments.sql", "005_refund_note.sql")}
ALLSQL = "\n".join(SQL.values())
W = ["billing_tax_rate_add", "invoice_open_draft", "invoice_issue", "invoice_void", "credit_add", "payment_add", "refund_add", "refund_decide", "refund_record", "dunning_policy_set", "dunning_run"]
for f in W:
    print(f, bool(re.search(rf"CREATE (?:OR REPLACE )FUNCTION amc_acl\.{f}\(", ALLSQL)))
for f in ("billing_covered", "billing_reconcile"):
    print(f, "revoke:", bool(re.search(rf"REVOKE ALL ON FUNCTION amc_acl\.{f}\(", ALLSQL)), "create:", bool(re.search(rf"CREATE (?:OR REPLACE )FUNCTION amc_acl\.{f}\(", ALLSQL)))
for t in ("subscription_step", "billing_invoice_step", "billing_credit_first", "billing_payment_first", "billing_refund_first"):
    print(t, bool(re.search(rf"CREATE TRIGGER {t} ", ALLSQL)))
ROUTE = r'@router\.(?:get|post|put|delete)\(\s*"([^"]+)"'
for f in ("", "_invoicing", "_balance", "_payments"):
    print(f, len(re.findall(ROUTE, read(f"app/billing{f}.py"))))
