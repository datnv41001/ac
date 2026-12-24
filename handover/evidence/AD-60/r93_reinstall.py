"""Lab only, run 93: remove the objects that the first, uncommitted draft of migrations/influence/002_execution.sql installed in
the lab database of this run, so that the corrected file installs them again. Refuses unless the influence line holds versions
1 and 2 and reports the row counts it removes. Prints no DSN.
Usage (with the lab environment loaded): python r93_reinstall.py"""
import os

import psycopg

TABLES = ("public.influence_prospects", "public.influence_prospect_decisions")
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    assert conn.info.dbname.startswith("amc_test"), "not the lab database"
    assert conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall() == [(1,), (2,)], "not the draft of this run"
    counts = {name: conn.execute(f"SELECT count(*) FROM {name}").fetchone()[0] for name in TABLES}
    print("rows removed with the draft objects:", counts)
    conn.execute("DROP TABLE public.influence_prospect_decisions, public.influence_prospects")
    conn.execute("DROP FUNCTION amc_acl.influence_prospect_step()")
    conn.execute("DROP FUNCTION amc_acl.influence_decision_fixed()")
    conn.execute("DELETE FROM amc_acl.influence_versions WHERE version = 2")
    print("influence versions now:", conn.execute("SELECT version FROM amc_acl.influence_versions ORDER BY version").fetchall())
