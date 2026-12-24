"""Read-only: state of the newest workforce runs in the lab database."""
import os
import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    cols = [r[0] for r in conn.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name='workforce_runs' ORDER BY ordinal_position")]
    picks = [c for c in ("id", "state", "workflow", "checkpoint_count", "last_error", "attempt", "heartbeat_at", "updated_at") if c in cols]
    rows = conn.execute("SELECT " + ",".join(picks) + " FROM public.workforce_runs ORDER BY created_at DESC LIMIT 3").fetchall()
print("columns:", cols)
print("picks:", picks)
for row in rows:
    print({k: (str(v)[:300] if v is not None else None) for k, v in zip(picks, row)})
