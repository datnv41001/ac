"""Read-only check of the new column and policy on the lab database. Never prints the DSN."""
import os
import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    column = conn.execute("SELECT data_type,is_nullable FROM information_schema.columns WHERE table_schema='public' AND table_name='client_reviews' AND column_name='plan'").fetchone()
    policy = conn.execute("SELECT polname,polcmd::text,polpermissive::text FROM pg_policy WHERE polrelid='public.client_reviews'::regclass ORDER BY polname").fetchall()
    version = conn.execute("SELECT max(version) FROM amc_schema_versions").fetchone()[0]
    grants = conn.execute("SELECT privilege_type FROM information_schema.role_table_grants WHERE grantee='amc_runtime' AND table_name='client_reviews' ORDER BY 1").fetchall()
print("plan column:", column, "| schema version:", version)
print("policies:", policy)
print("runtime grants:", grants)
