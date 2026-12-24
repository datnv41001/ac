"""Read-only: which registry releases the lab database already holds."""
import os
import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    rows = conn.execute("SELECT workflow, left(digest,12) FROM amc_ops.registry_releases ORDER BY workflow").fetchall()
print(len(rows), "releases:", rows)
