# r122m_scratch.py — run 122 (main session): iterate the SQL of 004_payments.sql on a SCRATCH COPY of the lab database before
# anything touches the lab itself. The copy lives in the lab server under the name amc_test_r122_scratch (the fixture of the
# lab arm accepts a name that starts with "amc_test"), is created from the lab database as its template, and is dropped at
# the end. The env file is sourced by the calling shell in a subshell; no value of it is ever printed: a database error is
# printed as its message and its CONTEXT line only.
# Usage: r122m_scratch.py create <clone>            drop and re-create the scratch copy from the lab database
#        r122m_scratch.py apply <clone>             apply migrations/billing/004_payments.sql of the clone in ONE transaction
#                                                    and print the billing version table of the scratch copy
#        r122m_scratch.py arm <clone> <test files>   run the lab arm against the scratch copy (AMC_TEST_PG=1), in this process
#        r122m_scratch.py drop                       drop the scratch copy
import os
import sys
from pathlib import Path

import psycopg
from psycopg import conninfo
from sqlalchemy.engine import make_url

SCRATCH = "amc_test_r122_scratch"


def dsn_of(database):
    return conninfo.make_conninfo(os.environ["AMC_MIGRATION_DSN"], dbname=database)


def report(exc):
    diag = getattr(exc, "diag", None)
    print("database error:", type(exc).__name__, "|", getattr(diag, "message_primary", None) or str(exc)[:300])
    context = getattr(diag, "context", None) if diag is not None else None
    if context:
        print("context:", context[:400])


def create():
    lab = conninfo.conninfo_to_dict(os.environ["AMC_MIGRATION_DSN"])["dbname"]
    assert lab.startswith("amc_test") and lab != SCRATCH, "the lab database is not a test database"
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as owner:
        owner.execute(f'DROP DATABASE IF EXISTS "{SCRATCH}"')
        owner.execute(f'CREATE DATABASE "{SCRATCH}" TEMPLATE "{lab}"')
    with psycopg.connect(dsn_of(SCRATCH)) as scratch:
        versions = [row[0] for row in scratch.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version")]
        tenants = scratch.execute("SELECT count(*) FROM public.subscriptions").fetchone()[0]
    print(f"scratch copy created from the lab database: billing versions {versions}, subscriptions {tenants}")


def apply(clone):
    sql = (Path(clone) / "migrations" / "billing" / "004_payments.sql").read_text(encoding="utf-8")
    with psycopg.connect(dsn_of(SCRATCH)) as scratch:
        before = [row[0] for row in scratch.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version")]
        assert before == [1, 2, 3], f"the scratch copy is not at [1, 2, 3]: {before}"
        scratch.execute(sql)
        after = [row[0] for row in scratch.execute("SELECT version FROM amc_acl.billing_versions ORDER BY version")]
        tables = [row[0] for row in scratch.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_name LIKE 'billing_d%' OR table_name IN ('billing_payments','billing_refunds') ORDER BY 1")]
        functions = scratch.execute("SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='amc_acl' AND p.proname IN ('payment_add','refund_add','refund_decide','refund_record','dunning_run','dunning_policy_set','billing_covered','billing_reconcile')").fetchone()[0]
    print("004 applied in one transaction and committed on the scratch copy: versions", after, "| new tables", tables, "| new functions", functions)


def arm(clone, tests):
    os.environ["AMC_MIGRATION_DSN"] = dsn_of(SCRATCH)
    os.environ["DATABASE_URL"] = make_url(os.environ["DATABASE_URL"]).set(database=SCRATCH).render_as_string(hide_password=False)
    os.environ["AMC_TEST_PG"] = "1"
    sys.path.insert(0, clone)
    os.chdir(clone)
    import pytest

    return pytest.main(["-q", "-p", "no:cacheprovider", "--tb=short", "-rs", *tests])


def drop():
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as owner:
        owner.execute(f'DROP DATABASE IF EXISTS "{SCRATCH}"')
        left = owner.execute("SELECT count(*) FROM pg_database WHERE datname=%s", (SCRATCH,)).fetchone()[0]
    print("scratch copy dropped; databases left under its name:", left)


mode = sys.argv[1]
clone = sys.argv[2] if len(sys.argv) > 2 else ""
try:
    if mode == "create":
        create()
    elif mode == "apply":
        apply(clone)
    elif mode == "drop":
        drop()
    elif mode == "arm":
        sys.exit(arm(clone, sys.argv[3:]))
    else:
        raise SystemExit("unknown mode")
except psycopg.Error as exc:
    report(exc)
    sys.exit(1)
