# r122m_scratch_policies.py — run 122: list the row policies of the four tables of 001 on the scratch copy (read-only;
# the DSN comes from the environment the caller sources and is never printed). Usage (env sourced): r122m_scratch_policies.py
import os
import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"].replace("/amc_test_auto", "/amc_test_r122_scratch")) as conn:
    assert conn.info.dbname == "amc_test_r122_scratch"
    rows = conn.execute("SELECT tablename, policyname, cmd, roles::text FROM pg_policies WHERE schemaname='public' "
                        "AND tablename IN ('billing_plans','subscriptions','subscription_periods','work_grants') ORDER BY 1,2").fetchall()
    n = conn.execute("SELECT count(*) FROM pg_policies WHERE schemaname='public' AND tablename IN ('billing_plans','subscriptions',"
                     "'subscription_periods','work_grants')").fetchone()[0]
for row in rows:
    print(row)
print("count", n)
