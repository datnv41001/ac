"""Old releases that keep serving while their database is upgraded, on a database of its own that exists for one test.

A release refuses to start on a schema newer than its own, so the only process of it that can meet today's schema is one that was already
running when today's publisher ran. That is what happens here: publish the pinned release, start its unchanged API, then publish today's."""
from contextlib import ExitStack, contextmanager
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid4
import warnings

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
import pytest
from sqlalchemy import event
from sqlalchemy.engine import make_url

from c3_fixtures import capture
from check_c3_cutover import PUBLISH, ROOT, unpack

PREFIX = "amc_test_roll_"


def publish(source, env):
    result = subprocess.run(PUBLISH, cwd=source, env=env | {"PYTHONPATH": str(source)}, capture_output=True, text=True, encoding="utf8")
    assert result.returncode == 0, result.stderr[-1500:]


def capture_by_id(api, admin, prepared):
    """Since 256a424a a manifest numbers its facts as the requester lists the claims; releases before it number them by revision id and
    refuse (409) a manifest listed otherwise. A requester who lists them by id gives both releases the same manifest."""
    prepared["params"]["claims"].sort()
    return capture(api, admin, prepared)


@contextmanager
def own_database():
    dsn = os.environ["AMC_MIGRATION_DSN"]
    with psycopg.connect(dsn, autocommit=True) as control:
        assert control.info.host in {"127.0.0.1", "localhost", "::1"} and control.info.dbname.startswith("amc_test")
        # Another run may be using these, so they are named and never dropped here.
        if others := [row[0] for row in control.execute("SELECT datname FROM pg_database WHERE starts_with(datname, %s)", (PREFIX,))]:
            warnings.warn("Other rolling-upgrade databases present: " + ", ".join(others))
        name = PREFIX + uuid4().hex[:12]
        control.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(name)))
        try:
            yield name, make_conninfo(dsn, dbname=name)
        finally:
            # Exactly the database created above; FORCE ends only connections to it.
            control.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


@contextmanager
def rolling_upgrade(*releases):
    """Each release is (pin, serve): serve(source, env) is a context manager around a running API of that source. Oldest first.
    Yields what every serve gave, with this process's own engine and DSN on the upgraded database."""
    if os.environ.get("AMC_TEST_PG") != "1":
        pytest.skip("Set AMC_TEST_PG=1 to run PostgreSQL acceptance tests")
    from app.database import engine

    with TemporaryDirectory() as folder, own_database() as (name, dsn), pytest.MonkeyPatch.context() as patch:
        url = make_url(os.environ["DATABASE_URL"]).set(database=name).render_as_string(hide_password=False)
        env = os.environ | {"DATABASE_URL": url, "AMC_MIGRATION_DSN": dsn}

        def redirect(_dialect, _record, _args, params):
            params["dbname"] = name

        with ExitStack() as running:
            served = []
            for pin, serve in releases:
                source = unpack(pin, Path(folder))
                publish(source, env)
                served.append(running.enter_context(serve(source, env | {"PYTHONPATH": str(source)})))
            publish(ROOT, env)
            patch.setenv("DATABASE_URL", url)
            patch.setenv("AMC_MIGRATION_DSN", dsn)
            for user in ("campaign_planner_fixtures.capture", "test_studio_postgres.capture"):
                patch.setattr(user, capture_by_id)
            engine.dispose()
            event.listen(engine, "do_connect", redirect)
            try:
                yield served
            finally:
                event.remove(engine, "do_connect", redirect)
                engine.dispose()
