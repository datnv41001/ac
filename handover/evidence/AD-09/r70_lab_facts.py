"""Run 70, read-only on the lab database of the migration publisher: the levels of the four module lines, the tables of the
influence module with their row-policy flags, the names of their policies and triggers, the functions of the module and the
privileges of the runtime role on its tables. Run with the lab environment (AMC_MIGRATION_DSN) of `lab/auto.env`.
Output: one JSON file. Nothing is printed to the console besides the file name.
Usage: r70_lab_facts.py <out>"""
import json
import os
import sys
from pathlib import Path

import psycopg

TABLES = ("influence_approvals", "influence_briefs", "influence_item_revisions", "influence_items")
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as db:
    name = db.info.dbname
    assert name.startswith("amc_test"), "not a test database"
    facts = {"database_kind": "amc_test", "role": db.execute("SELECT current_user").fetchone()[0]}
    for line in ("support", "commercial", "billing", "influence"):
        facts[f"{line}_versions"] = [row[0] for row in db.execute(f"SELECT version FROM amc_acl.{line}_versions ORDER BY version").fetchall()]
    facts["tables"] = [list(row) for row in db.execute(
        "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relnamespace='public'::regnamespace "
        "AND relname = ANY(%s) ORDER BY relname", (list(TABLES),)).fetchall()]
    facts["policies"] = sorted((row[0], row[1], row[2]) for row in db.execute(
        "SELECT tablename, policyname, cmd FROM pg_policies WHERE schemaname='public' AND tablename = ANY(%s)", (list(TABLES),)).fetchall())
    facts["triggers"] = sorted((row[0], row[1]) for row in db.execute(
        "SELECT tgrelid::regclass::text, tgname FROM pg_trigger WHERE NOT tgisinternal AND tgrelid = ANY(%s::regclass[])",
        (["public." + name for name in TABLES],)).fetchall())
    facts["functions"] = sorted(row[0] for row in db.execute(
        "SELECT proname FROM pg_proc WHERE pronamespace='amc_acl'::regnamespace AND proname LIKE 'influence%'").fetchall())
    facts["grants"] = sorted((row[0], row[1]) for row in db.execute(
        "SELECT table_name, string_agg(privilege_type, ',' ORDER BY privilege_type) FROM information_schema.role_table_grants "
        "WHERE grantee='amc_runtime' AND table_name = ANY(%s) GROUP BY table_name", (list(TABLES),)).fetchall())
    facts["columns"] = sorted((row[0], row[1], row[2]) for row in db.execute(
        "SELECT table_name, string_agg(column_name, ',' ORDER BY column_name), privilege_type FROM information_schema.role_column_grants "
        "WHERE grantee='amc_runtime' AND table_name = ANY(%s) GROUP BY table_name, privilege_type", (list(TABLES),)).fetchall())
    facts["kind_width"] = db.execute(
        "SELECT character_maximum_length FROM information_schema.columns WHERE table_schema='public' AND table_name='influence_items' "
        "AND column_name='kind'").fetchone()[0]
Path(sys.argv[1]).write_text(json.dumps(facts, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("written", Path(sys.argv[1]).name)
