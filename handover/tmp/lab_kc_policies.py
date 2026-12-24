"""Read-only: SELECT policies on knowledge_commands."""
import os
import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    for row in conn.execute("SELECT polname, polpermissive::text, pg_get_expr(polqual, polrelid) FROM pg_policy WHERE polrelid='public.knowledge_commands'::regclass AND polcmd IN ('r','*') ORDER BY 1").fetchall():
        print(row[0], "permissive=" + row[1], "|", str(row[2])[:420])
        print()
