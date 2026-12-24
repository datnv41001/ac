"""Read-only: definition of amc_acl.knowledge_read."""
import os
import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    text = conn.execute("SELECT pg_get_functiondef('amc_acl.knowledge_read(text,text)'::regprocedure)").fetchone()[0]
print(text[:1800])
