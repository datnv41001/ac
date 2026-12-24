"""Run 68, read-only on the lab database of the migration publisher: the levels of the three module lines, the tables of the
billing module with their row-policy flags, the number of their policies and the plan catalogue the migration seeded.
Run with the lab environment (AMC_MIGRATION_DSN) of `lab/auto.env`. Output: one JSON file. Nothing is printed to the console
besides the file name.
Usage: r68_lab_facts.py <out>"""
import json
import os
import sys
from pathlib import Path

import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as db:
    name = db.info.dbname
    assert name.startswith("amc_test"), "not a test database"
    facts = {"database_kind": "amc_test", "role": db.execute("SELECT current_user").fetchone()[0]}
    for line in ("support", "commercial", "billing"):
        facts[f"{line}_versions"] = [row[0] for row in db.execute(f"SELECT version FROM amc_acl.{line}_versions ORDER BY version").fetchall()]
    facts["tables"] = [list(row) for row in db.execute(
        "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relnamespace='public'::regnamespace "
        "AND relname IN ('billing_plans','subscriptions','subscription_periods','work_grants') ORDER BY relname").fetchall()]
    facts["policies"] = sorted(row[0] for row in db.execute(
        "SELECT policyname FROM pg_policies WHERE schemaname='public' AND tablename IN ('billing_plans','subscriptions','subscription_periods','work_grants')").fetchall())
    facts["plans"] = [list(row) for row in db.execute("SELECT code, period_days, grants_per_period FROM billing_plans ORDER BY grants_per_period").fetchall()]
    facts["triggers"] = sorted(row[0] for row in db.execute(
        "SELECT tgname FROM pg_trigger WHERE tgrelid IN ('public.subscriptions'::regclass, 'public.subscription_periods'::regclass, "
        "'public.work_grants'::regclass) AND NOT tgisinternal").fetchall())
Path(sys.argv[1]).write_text(json.dumps(facts, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("written", Path(sys.argv[1]).name)
