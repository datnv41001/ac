"""Read-only: definition of amc_acl.authenticated_actor."""
import os
import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    oid = conn.execute("SELECT 'amc_acl.authenticated_actor()'::regprocedure").fetchone()[0]
    print(conn.execute("SELECT pg_get_functiondef(%s)", (oid,)).fetchone()[0][:900])
