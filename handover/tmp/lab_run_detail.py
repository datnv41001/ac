"""Read-only: details of the stuck queued run, other sessions and advisory locks."""
import os
import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    cur = conn.execute(
        "SELECT id,state,ready_at,attempts,created_at,execution_mode,budget_microusd,reserved_microusd,lease,"
        "knowledge::jsonb->'campaign_commission' IS NOT NULL AS commissioned,"
        "knowledge::jsonb->>'registry' IS NOT NULL AS has_registry,"
        "knowledge::jsonb->'registry'->>'workflow' AS registry_workflow "
        "FROM public.workforce_runs ORDER BY created_at DESC LIMIT 1"
    )
    names = [d.name for d in cur.description]
    print({k: (str(v)[:120] if v is not None else None) for k, v in zip(names, cur.fetchone())})
    print("now:", conn.execute("SELECT now()").fetchone()[0])
    print("other sessions:", conn.execute("SELECT usename,state,count(*) FROM pg_stat_activity WHERE pid<>pg_backend_pid() GROUP BY 1,2 ORDER BY 1,2").fetchall())
    print("advisory locks:", conn.execute("SELECT classid,objid,granted,count(*) FROM pg_locks WHERE locktype='advisory' GROUP BY 1,2,3").fetchall())
    print("runs by state:", conn.execute("SELECT state,count(*) FROM workforce_runs GROUP BY 1 ORDER BY 1").fetchall())
    print("tables like attempts:", conn.execute("SELECT table_schema,table_name FROM information_schema.tables WHERE table_name LIKE '%attempt%' OR table_name LIKE '%token%'").fetchall())
