# r124m_scratch.py — run 124 (main session): rehearse migration 005_refund_note.sql on SCRATCH COPIES of the lab database before
# anything touches the lab itself. A copy lives in the lab server under a name that starts with "amc_test" (the fixture of the
# lab arm accepts such a name), is created from the lab database as its template, and is dropped at the end. The env file is
# sourced by the calling shell in a subshell; no value of it is ever printed: a database error is printed as its message and
# its CONTEXT line only, and the publisher's output is printed without any line that carries a DSN or a password.
# Usage: r124m_scratch.py create <name>                 drop and re-create the scratch copy <name> from the lab database
#        r124m_scratch.py versions <name>              print the billing version table of the scratch copy
#        r124m_scratch.py publish <clone> <name>       run migrations/apply.py OF THE CLONE against the scratch copy (the
#                                                        publisher path of «auto_lab.py migrate»), then print versions + facts
#        r124m_scratch.py facts <name>                 column, both function bodies, SECURITY DEFINER, privileges, policies
#        r124m_scratch.py arm <clone> <name> <tests>   run the lab arm against the scratch copy (AMC_TEST_PG=1), in this process
#        r124m_scratch.py control <clone> <name>       scratch copy at version 5 WITHOUT the new line of the trigger function
#                                                        (column + refund_decide new, billing_refund_step the one of 004)
#        r124m_scratch.py drop <name>                  drop the scratch copy
import os
import subprocess
import sys
from pathlib import Path

import psycopg
from psycopg import conninfo
from sqlalchemy.engine import make_url

SIG_DECIDE = "amc_acl.refund_decide(varchar,varchar,varchar,varchar,integer,timestamptz,varchar)"
SIG_STEP = "amc_acl.billing_refund_step()"


def dsn_of(database):
    return conninfo.make_conninfo(os.environ["AMC_MIGRATION_DSN"], dbname=database)


def report(exc):
    diag = getattr(exc, "diag", None)
    print("database error:", type(exc).__name__, "|", getattr(diag, "message_primary", None) or str(exc)[:300])
    context = getattr(diag, "context", None) if diag is not None else None
    if context:
        print("context:", context[:400])


def lab_name():
    lab = conninfo.conninfo_to_dict(os.environ["AMC_MIGRATION_DSN"])["dbname"]
    assert lab.startswith("amc_test"), "the lab database is not a test database"
    return lab


def versions(name):
    with psycopg.connect(dsn_of(name)) as db:
        return [row[0] for row in db.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version")]


def create(name):
    lab = lab_name()
    assert name.startswith("amc_test") and name != lab, "the name of the copy"
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as owner:
        busy = owner.execute("SELECT count(*) FROM pg_stat_activity WHERE datname=%s AND pid <> pg_backend_pid()", (lab,)).fetchone()[0]
        assert busy == 0, f"the lab database has {busy} other connection(s): nothing is terminated, the copy is not made"
        owner.execute(f'DROP DATABASE IF EXISTS "{name}"')
        owner.execute(f'CREATE DATABASE "{name}" TEMPLATE "{lab}"')
    with psycopg.connect(dsn_of(name)) as scratch:
        found = [row[0] for row in scratch.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version")]
        column = scratch.execute("SELECT count(*) FROM information_schema.columns WHERE table_schema='public' AND table_name='billing_refunds' AND column_name='decision_note'").fetchone()[0]
    print(f'scratch copy "{name}" created from the lab database: billing versions {found}, decision_note columns {column}')


def facts(name):
    with psycopg.connect(dsn_of(name)) as db:
        column = db.execute("SELECT data_type, character_maximum_length, is_nullable, column_default FROM information_schema.columns"
                            " WHERE table_schema='public' AND table_name='billing_refunds' AND column_name='decision_note'").fetchone()
        step = db.execute("SELECT position('decision_note' in pg_get_functiondef('amc_acl.billing_refund_step()'::regprocedure))").fetchone()[0]
        decide = db.execute("SELECT position('decision_note=p_note' in pg_get_functiondef(%s::regprocedure))", (SIG_DECIDE,)).fetchone()[0]
        security = db.execute("SELECT prosecdef, proconfig FROM pg_proc WHERE oid=%s::regprocedure", (SIG_DECIDE,)).fetchone()
        runtime = db.execute("SELECT has_function_privilege('amc_runtime', %s::regprocedure, 'EXECUTE'),"
                             " has_function_privilege('amc_runtime', 'amc_acl.billing_refund_step()'::regprocedure, 'EXECUTE'),"
                             " has_table_privilege('amc_runtime', 'public.billing_refunds', 'SELECT'),"
                             " has_table_privilege('amc_runtime', 'public.billing_refunds', 'INSERT'),"
                             " has_table_privilege('amc_runtime', 'public.billing_refunds', 'UPDATE')", (SIG_DECIDE,)).fetchone()
        policies = db.execute("SELECT count(*) FROM pg_policies WHERE schemaname='public' AND tablename='billing_refunds'").fetchone()[0]
        triggers = [row[0] for row in db.execute("SELECT trigger_name FROM information_schema.triggers WHERE event_object_schema='public' AND event_object_table='billing_refunds' ORDER BY 1")]
        rls = db.execute("SELECT relrowsecurity, relforcerowsecurity FROM pg_class WHERE oid='public.billing_refunds'::regclass").fetchone()
    return {"column": column, "note in step function": step, "note=p_note in decide function": decide,
            "decide security definer / config": security,
            "runtime: exec decide, exec step, select, insert, update": runtime, "policies": policies, "triggers": triggers,
            "rls on / forced": rls}


def publish(clone, name):
    env = dict(os.environ, AMC_MIGRATION_DSN=dsn_of(name), PYTHONUTF8="1")
    before = versions(name)
    assert before == [1, 2, 3, 4], f"the scratch copy is not at [1, 2, 3, 4]: {before}"
    run = subprocess.run([sys.executable, "-X", "utf8", "migrations/apply.py"], cwd=clone, env=env, capture_output=True, text=True, encoding="utf-8")
    safe = [line for line in (run.stdout + run.stderr).splitlines() if "postgresql://" not in line and "password" not in line.lower() and "dsn" not in line.lower()]
    print("publisher migrations/apply.py of the clone, exit", run.returncode, "|", " | ".join(safe)[-500:])
    print("versions after:", versions(name))
    for key, value in facts(name).items():
        print(f"  {key}: {value}")
    return run.returncode


def control(clone, name):
    """Version 5 without the line that fixes the note: the control a red test of the trigger must tell from the real one."""
    text = (Path(clone) / "migrations" / "billing" / "005_refund_note.sql").read_text(encoding="utf-8")
    start = text.index("CREATE OR REPLACE FUNCTION amc_acl.billing_refund_step()")
    revoke = "REVOKE ALL ON FUNCTION amc_acl.billing_refund_step() FROM PUBLIC,amc_runtime;"
    assert text.count(revoke) == 1
    end = text.index(revoke) + len(revoke)
    sql = text[:start] + text[end:]
    assert "billing_refund_step" not in sql and "decision_note=p_note" in sql and "ADD COLUMN decision_note" in sql
    with psycopg.connect(dsn_of(name)) as scratch:
        before = [row[0] for row in scratch.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version")]
        assert before == [1, 2, 3, 4], before
        scratch.execute(sql)
    print("control applied in one transaction and committed:", versions(name))
    for key, value in facts(name).items():
        print(f"  {key}: {value}")


def arm(clone, name, tests):
    os.environ["AMC_MIGRATION_DSN"] = dsn_of(name)
    os.environ["DATABASE_URL"] = make_url(os.environ["DATABASE_URL"]).set(database=name).render_as_string(hide_password=False)
    os.environ["AMC_TEST_PG"] = "1"
    sys.path.insert(0, clone)
    os.chdir(clone)
    import pytest

    return pytest.main(["-q", "-p", "no:cacheprovider", "--tb=short", "-rs", *tests])


def drop(name):
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as owner:
        owner.execute(f'DROP DATABASE IF EXISTS "{name}"')
        left = owner.execute("SELECT count(*) FROM pg_database WHERE datname=%s", (name,)).fetchone()[0]
        mine = [row[0] for row in owner.execute("SELECT datname FROM pg_database WHERE datname LIKE 'amc_test_r124%' ORDER BY 1")]
    print(f'scratch copy "{name}" dropped; databases left under its name: {left}; under amc_test_r124%: {mine}')


mode = sys.argv[1]
# create / versions / facts / drop take the name of the copy; publish / control / arm take the clone, then the name
clone, name = (sys.argv[2], sys.argv[3]) if mode in ("publish", "control", "arm") else ("", sys.argv[2] if len(sys.argv) > 2 else "")
assert name.startswith("amc_test"), f"refusing a database that is not a scratch copy: {name[:40]}"
try:
    if mode == "create":
        create(name)
    elif mode == "versions":
        print(name, versions(name))
    elif mode == "publish":
        sys.exit(publish(clone, name))
    elif mode == "facts":
        for key, value in facts(name).items():
            print(f"  {key}: {value}")
    elif mode == "control":
        control(clone, name)
    elif mode == "drop":
        drop(name)
    elif mode == "arm":
        sys.exit(arm(clone, name, sys.argv[4:]))
    else:
        raise SystemExit("unknown mode")
except psycopg.Error as exc:
    report(exc)
    sys.exit(1)
