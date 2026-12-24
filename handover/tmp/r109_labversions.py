"""Run 109, lab only: the versions of the influence line in the lab database and the definition of the trigger function the first
lab run found broken, read back after the second migrate. Prints no DSN.
Usage (with the lab environment loaded): python r109_labversions.py"""
import os

import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    assert conn.info.dbname.startswith("amc_test"), "not the lab database"
    print("influence versions:", conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall())
    columns = [row[0] for row in conn.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name='influence_outcomes' ORDER BY ordinal_position")]
    print("columns of influence_outcomes:", len(columns), "| withdrawal columns present:", all(name in columns for name in ("withdraw_reason", "withdrawn_at", "withdrawn_by")))
    for name in ("influence_outcome_fixed", "influence_outcome_reconcile", "influence_outcome_step"):
        source = conn.execute("SELECT prosrc FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='amc_acl' AND p.proname=%s", (name,)).fetchone()[0]
        bare = [word for word in ("withdraw_reason", "withdrawn_at", "withdrawn_by") if f" {word} " in source or f"({word} " in source]
        print(f"{name}: mentions of the three new columns without NEW.: {bare} | has 'NEW.withdraw_reason IS NULL': {'NEW.withdraw_reason IS NULL' in source}")
    grants = conn.execute("SELECT privilege_type, column_name FROM information_schema.column_privileges WHERE grantee='amc_runtime' AND table_schema='public' AND table_name='influence_outcomes' ORDER BY 1, 2").fetchall()
    print("column privileges of amc_runtime:", grants)
