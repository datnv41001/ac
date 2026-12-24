"""Read-only: print the installed plan policy expression."""
import os
import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    row = conn.execute("SELECT polpermissive::text, pg_get_expr(polwithcheck, polrelid) FROM pg_policy WHERE polrelid='public.client_reviews'::regclass AND polname='review_plan_context'").fetchone()
print("permissive:", row[0]); print(row[1])
