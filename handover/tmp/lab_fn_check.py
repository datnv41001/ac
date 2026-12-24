"""Read-only: which candidates() definition the lab holds, and pool roles left behind."""
import os
import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    src = conn.execute("SELECT prosrc FROM pg_proc WHERE proname='candidates' AND pronamespace='amc_ops'::regnamespace").fetchone()[0]
    print("candidates() mentions guide:", "guide" in src, "| length:", len(src))
    print("pool roles left:", conn.execute("SELECT count(*) FROM pg_roles WHERE rolname LIKE 'pool_%' OR rolname LIKE 'dispatch_%' OR rolname LIKE 'amc_%' AND rolname NOT IN ('amc_runtime','amc_dispatch','amc_pool_worker')").fetchone()[0])
    print("readiness rows:", conn.execute("SELECT count(*) FROM amc_ops.readiness").fetchone()[0])
    print("routes:", conn.execute("SELECT count(*) FROM amc_ops.routes").fetchone()[0], "| open attempts:", conn.execute("SELECT count(*) FROM amc_ops.attempts WHERE status<>'closed'").fetchone()[0])
