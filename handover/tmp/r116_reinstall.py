"""Run 116, lab only: remove the objects that the first, uncommitted draft of migrations/billing/002_invoicing.sql installed in the
lab database of this run (the lab arm found «column reference "id" is ambiguous» in amc_acl.invoice_open_draft: a local variable
carried the name of a column), so that the corrected file installs them again. Refuses unless the billing line holds versions
1 and 2; prints how many synthetic test rows the lab arm of this run wrote through the draft it removes. Everything runs in one
transaction: a failing statement leaves the lab as it was. Prints no DSN.
Usage (with the lab environment loaded): python r116_reinstall.py"""
import os

import psycopg

FUNCTIONS = ("amc_acl.billing_tax_rate_fixed()", "amc_acl.billing_invoice_line_fixed()", "amc_acl.billing_invoice_line_first()",
             "amc_acl.billing_invoice_first()", "amc_acl.billing_invoice_step()",
             "amc_acl.billing_tax_rate_add(varchar,varchar,integer,timestamptz,varchar,varchar)", "amc_acl.invoice_open_draft(varchar,varchar)",
             "amc_acl.invoice_issue(varchar,varchar,integer,varchar)", "amc_acl.invoice_void(varchar,varchar,integer,varchar,varchar)")
NAMES = tuple(name.split("(")[0].split(".")[1] for name in FUNCTIONS)
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    assert conn.info.dbname.startswith("amc_test"), "not the lab database"
    assert conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall() == [(1,), (2,)], "not the draft of this run"
    for table in ("billing_tax_rates", "billing_invoices", "billing_invoice_lines"):
        print(f"synthetic test rows the lab arm wrote through the draft into {table}, removed with it:", conn.execute(f"SELECT count(*) FROM public.{table}").fetchone()[0])
    conn.execute("DROP TABLE public.billing_invoice_lines")
    conn.execute("DROP TABLE public.billing_invoices")
    conn.execute("DROP TABLE public.billing_tax_rates")
    conn.execute("DROP POLICY subscription_period_owner_read ON public.subscription_periods")
    for function in FUNCTIONS:
        conn.execute(f"DROP FUNCTION {function}")
    conn.execute("ALTER TABLE public.billing_plans DROP COLUMN price_minor, DROP COLUMN price_kind")
    conn.execute("DELETE FROM amc_acl.billing_versions WHERE version = 2")
    print("billing versions now:", conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall())
    print("columns of billing_plans now:", [row[0] for row in conn.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name='billing_plans' ORDER BY ordinal_position")])
    print("functions of the draft left in amc_acl:", conn.execute(
        "SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='amc_acl' AND p.proname = ANY(%s)", (list(NAMES),)).fetchone()[0])
    print("tables of the draft left in public:", conn.execute(
        "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relname = ANY(%s) AND c.relkind='r'",
        (["billing_tax_rates", "billing_invoices", "billing_invoice_lines"],)).fetchone()[0])
    print("policies on subscription_periods now:", conn.execute("SELECT count(*) FROM pg_policies WHERE schemaname='public' AND tablename='subscription_periods'").fetchone()[0])
