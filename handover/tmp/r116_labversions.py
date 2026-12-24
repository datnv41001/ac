"""Run 116, lab only: read back, after the migrate of this run, what the lab database holds for the billing line — the versions of
`amc_acl.billing_versions`, the row-level security flags, policies, triggers and the privileges of the runtime role on each table
named, and whether each named function is SECURITY DEFINER (the SQLite arm cannot show any of this). Metadata only: no business
row is read and no DSN is printed.
Usage (with the lab environment loaded): python r116_labversions.py <table>... -- <function name in amc_acl>..."""
import os
import sys

import psycopg

split = sys.argv.index("--")
tables, functions = sys.argv[1:split], sys.argv[split + 1:]
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    assert conn.info.dbname.startswith("amc_test"), "not the lab database"
    print("billing versions:", conn.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version").fetchall())
    for table in tables:
        flags = conn.execute("SELECT c.relrowsecurity, c.relforcerowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'public' AND c.relname = %s", (table,)).fetchone()
        policies = [row[0] for row in conn.execute("SELECT policyname FROM pg_policies WHERE schemaname = 'public' AND tablename = %s ORDER BY policyname", (table,))]
        triggers = [row[0] for row in conn.execute("SELECT tgname FROM pg_trigger WHERE tgrelid = %s::regclass AND NOT tgisinternal ORDER BY tgname", (f"public.{table}",))]
        privileges = conn.execute("SELECT privilege_type FROM information_schema.role_table_grants WHERE grantee = 'amc_runtime' AND table_schema = 'public' AND table_name = %s ORDER BY 1", (table,)).fetchall()
        print(f"{table}: row security enabled {flags[0]}, forced {flags[1]} | policies {len(policies)} {policies} | triggers {len(triggers)} {triggers} | table privileges of amc_runtime {[row[0] for row in privileges]}")
    for name in functions:
        row = conn.execute("SELECT prosecdef, proconfig FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'amc_acl' AND p.proname = %s", (name,)).fetchone()
        assert row is not None, f"function amc_acl.{name} is missing"
        print(f"amc_acl.{name}: security definer {row[0]} | config {row[1]}")
