"""Lab only, run 63: remove the support desk objects that the first, uncommitted draft of migrations/support_desk/001_incidents.sql
installed in the lab database of this run, so that the corrected file installs them again. Refuses unless the module line holds
nothing but its version 1 and reports the row counts it removes. Prints no DSN.
Usage (with the lab environment loaded): python r63_reinstall.py"""
import os

import psycopg

OBJECTS = ("public.support_incident_events", "public.support_recovery_conditions", "public.support_incidents")
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    assert conn.execute("SELECT version FROM amc_acl.support_versions").fetchall() == [(1,)], "not the draft of this run"
    counts = [conn.execute(f"SELECT count(*) FROM {name}").fetchone()[0] for name in OBJECTS]
    print("rows removed with the draft objects:", dict(zip(OBJECTS, counts)))
    conn.execute("DROP TABLE public.support_incident_events, public.support_recovery_conditions, public.support_incidents")
    conn.execute("DROP FUNCTION amc_acl.support_incident_transition()")
    conn.execute("DROP FUNCTION amc_acl.support_history_fixed()")
    conn.execute("DROP TABLE amc_acl.support_versions")
    print("draft objects removed")
