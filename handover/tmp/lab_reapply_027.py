"""Apply the re-runnable migration 027 to the lab database once more (the lab took the first draft)."""
import os
import sys
from pathlib import Path

import psycopg

sql = Path(sys.argv[1]).read_text(encoding="utf-8")
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    conn.execute(sql)
    text = conn.execute("SELECT pg_get_expr(polwithcheck, polrelid) FROM pg_policy WHERE polrelid='public.client_reviews'::regclass AND polname='review_plan_context'").fetchone()[0]
    version = conn.execute("SELECT max(version), count(*) FROM amc_schema_versions").fetchone()
print("policy now compares against client_reviews.plan:", "r.plan" not in text and "client_reviews.plan ->> 'id'" in text)
print("schema versions max/count:", version)
