"""Run 116, under the lock, after the first lab arm: the two faults the lab found in the item files.
(1) migrations/billing/002_invoicing.sql, amc_acl.invoice_open_draft: the local variables `id` and `number` carry the names of
    columns of the tables the function reads, and PL/pgSQL refuses a column reference that matches a variable («column reference
    "id" is ambiguous»; six lab tests answered 500). The variables take a v_ prefix and the columns of that function are qualified.
    The SQLite arm cannot show this: it never runs PL/pgSQL.
(2) tests/test_billing.py, the startup gate: «UPDATE amc_acl.billing_versions SET version = 2» made the line [1, 2] as long as
    version 2 did not exist; it now makes [1, 3] instead, which the gate refuses.
Usage: r116_patch3.py <repo or clone>"""
import sys
from pathlib import Path

repo = Path(sys.argv[1])
sql = repo / "migrations" / "billing" / "002_invoicing.sql"
text = sql.read_text(encoding="utf-8")
PAIRS = [
    ("        number integer; id varchar(36);\n",
     "        v_number integer; v_id varchar(36);  -- a v_ prefix: a variable named like a column makes the column reference ambiguous\n"),
    (" WHERE id=p_period AND tenant_id=p_tenant;\n",
     " WHERE subscription_periods.id=p_period AND subscription_periods.tenant_id=p_tenant;\n"),
    (" SELECT coalesce(max(number),0) + 1 INTO number FROM public.billing_invoices WHERE tenant_id=p_tenant;\n",
     " SELECT coalesce(max(billing_invoices.number),0) + 1 INTO v_number FROM public.billing_invoices WHERE billing_invoices.tenant_id=p_tenant;\n"),
    (" id := pg_catalog.gen_random_uuid()::text;\n", " v_id := pg_catalog.gen_random_uuid()::text;\n"),
    (" VALUES (id,p_tenant,p_period,number,'draft',1,plan.price_minor,clock_timestamp());\n",
     " VALUES (v_id,p_tenant,p_period,v_number,'draft',1,plan.price_minor,clock_timestamp());\n"),
    (" VALUES (pg_catalog.gen_random_uuid()::text,p_tenant,id,'period_price',", " VALUES (pg_catalog.gen_random_uuid()::text,p_tenant,v_id,'period_price',"),
    (" RETURN id;\nEND $$;\n", " RETURN v_id;\nEND $$;\n"),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (repr(old[:60]), text.count(old))
    text = text.replace(old, new)
body = text[text.index("CREATE FUNCTION amc_acl.invoice_open_draft"):text.index("REVOKE ALL ON FUNCTION amc_acl.invoice_open_draft")]
assert " RETURN v_id;" in body and "INTO v_number" in body and " v_id := " in body and " number integer; id " not in body
sql.write_text(text, encoding="utf-8", newline="\n")
test = repo / "tests" / "test_billing.py"
t = test.read_text(encoding="utf-8")
old = '"UPDATE amc_acl.billing_versions SET version = 2",'
assert t.count(old) == 1, t.count(old)
test.write_text(t.replace(old, '"UPDATE amc_acl.billing_versions SET version = 3",'), encoding="utf-8", newline="\n")
print(f"patched {repo}: migration 7 edits, test 1 edit")
