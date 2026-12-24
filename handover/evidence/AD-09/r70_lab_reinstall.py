"""Run 70: remove the influence line from the lab database of the migration publisher so that the corrected migration file of this
run (not committed yet) is installed again by the publisher. The line was installed minutes earlier in this same run and holds
only synthetic rows of the lab test run. Only the objects that this run's migration file creates are touched: four tables, three
functions and one version table. The script looks first (prints every object with its row count), refuses anything unexpected,
and prints nothing that could be a secret.
Run with the lab environment (AMC_MIGRATION_DSN) of `lab/auto.env`.
Usage: r70_lab_reinstall.py [--drop]"""
import os
import sys

import psycopg

TABLES = ("influence_approvals", "influence_item_revisions", "influence_items", "influence_briefs")
FUNCTIONS = ("influence_brief_step()", "influence_history_fixed()", "influence_item_step()")
DROP = "--drop" in sys.argv[1:]
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as db:
    name = db.info.dbname
    assert name.startswith("amc_test"), "not a test database"
    versions = db.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall()
    assert versions == [(1,)], versions
    tables = sorted(row[0] for row in db.execute(
        "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename LIKE 'influence%'").fetchall())
    assert tables == sorted(TABLES), tables
    functions = sorted(row[0] for row in db.execute(
        "SELECT proname || '(' || pg_get_function_identity_arguments(oid) || ')' FROM pg_proc WHERE pronamespace='amc_acl'::regnamespace AND proname LIKE 'influence%'").fetchall())
    assert functions == sorted(FUNCTIONS), functions
    others = db.execute(
        "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE c.relkind='r' AND c.relname LIKE 'influence%%' "
        "AND NOT (n.nspname='public' AND c.relname = ANY(%s)) AND NOT (n.nspname='amc_acl' AND c.relname='influence_versions')", (list(TABLES),)).fetchone()[0]
    assert others == 0, others
    print("database", name, "| influence_versions", versions, "| other relations named influence*", others)
    for table in TABLES:
        print("table", table, "rows", db.execute(f"SELECT count(*) FROM public.{table}").fetchone()[0])
    print("functions", functions)
    if DROP:
        with db.cursor() as cur:
            cur.execute("DROP TABLE public.influence_approvals, public.influence_item_revisions, public.influence_items, public.influence_briefs")
            cur.execute("DROP FUNCTION amc_acl.influence_brief_step(), amc_acl.influence_history_fixed(), amc_acl.influence_item_step()")
            cur.execute("DROP TABLE amc_acl.influence_versions")
        db.commit()
        left = db.execute(
            "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE c.relkind IN ('r','i') AND c.relname LIKE 'influence%'").fetchone()[0] + db.execute(
            "SELECT count(*) FROM pg_proc WHERE proname LIKE 'influence%'").fetchone()[0]
        print("dropped; objects named influence* left:", left)
        assert left == 0, left
print("written" if DROP else "looked")
