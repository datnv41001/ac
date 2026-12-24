"""Read-only: attempts, tasks, routes and journal of the stuck run."""
import json
import os
import psycopg

RUN = "22835c52-39de-426a-9a50-0fe54a8a82d2"
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    cols = [r[0] for r in conn.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='amc_ops' AND table_name='attempts' ORDER BY ordinal_position")]
    print("attempt columns:", cols)
    picks = [c for c in ("id", "step", "worker", "status", "outcome", "error", "reserved", "deadline", "started") if c in cols]
    rows = conn.execute("SELECT " + ",".join(picks) + " FROM amc_ops.attempts WHERE run=%s ORDER BY deadline", (RUN,)).fetchall()
    print("attempts for the run:", len(rows))
    for row in rows[:6]:
        print("  ", {k: (str(v)[:200] if v is not None else None) for k, v in zip(picks, row)})
    print("tasks:", conn.execute("SELECT step,done,skill FROM amc_ops.tasks WHERE run=%s ORDER BY step", (RUN,)).fetchall())
    print("routes for the campaign:", conn.execute(
        "SELECT d.worker,d.operator FROM amc_ops.routes d JOIN public.workforce_runs r ON (r.tenant_id,r.client_id,r.brand_id,r.campaign_id)=(d.tenant,d.client,d.brand,d.campaign) WHERE r.id=%s", (RUN,)).fetchall())
    journal = conn.execute("SELECT journal FROM public.workforce_runs WHERE id=%s", (RUN,)).fetchone()[0]
    print("journal:", (json.dumps(journal)[:500] if journal is not None else None))
    print("agency:", conn.execute("SELECT a.enabled,a.capacity,(SELECT count(*) FROM amc_ops.attempts x WHERE x.tenant=a.tenant AND x.status<>'closed') AS open_attempts FROM amc_ops.agencies a JOIN public.workforce_runs r ON r.tenant_id=a.tenant WHERE r.id=%s", (RUN,)).fetchone())
    print("ledger for tenant:", conn.execute("SELECT event,held,spent FROM amc_ops.ledger l JOIN public.workforce_runs r ON r.tenant_id=l.tenant WHERE r.id=%s LIMIT 5", (RUN,)).fetchall())
