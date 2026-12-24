"""r64: move the support desk startup check into a contract module, add its fence test and update two document lines."""
import sys
from pathlib import Path

repo = Path(sys.argv[1])


def patch(relative, pairs):
    path = repo / relative
    text = path.read_bytes().decode("utf-8")
    crlf = "\r\n" in text
    body = text.replace("\r\n", "\n")
    for old, new in pairs:
        assert body.count(old) == 1, (relative, old[:60], body.count(old))
        body = body.replace(old, new)
    path.write_bytes(body.replace("\n", "\r\n").encode("utf-8") if crlf else body.encode("utf-8"))
    print("patched", relative, "crlf" if crlf else "lf")


(repo / "migrations" / "support_contract.py").write_bytes('''"""The support desk line is installed whole when its own version table exists and holds version 1 alone."""

from sqlalchemy import text


def support_installed(conn):
    """Startup and its test read the same two facts. A missing table reads as not installed, never as an error."""
    if not conn.scalar(text("SELECT to_regclass('amc_acl.support_versions') IS NOT NULL")):
        return False
    return list(conn.scalars(text("SELECT version FROM amc_acl.support_versions ORDER BY version"))) == [1]
'''.encode("utf-8"))
print("written migrations/support_contract.py")

patch("app/database.py", [(
    '''        # The support desk keeps its own version table; a partial install must not start.
        if not conn.scalar(text("SELECT to_regclass('amc_acl.support_versions') IS NOT NULL")) or list(conn.scalars(text("SELECT version FROM amc_acl.support_versions ORDER BY version"))) != [1]:
            raise RuntimeError("Run the migration publisher to install the support desk")
''',
    '''        # The support desk keeps its own version table; a partial install must not start.
        from migrations.support_contract import support_installed
        if not support_installed(conn):
            raise RuntimeError("Run the migration publisher to install the support desk")
''')])

patch("tests/test_support_desk.py", [
    ('''from contextlib import closing
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from agency_fixtures import account, create
from agency_fixtures import invite_member
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.access import set_context
from app.database import get_db
''',
     '''from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
import os
from uuid import uuid4

import psycopg
import pytest
from agency_fixtures import account, create
from agency_fixtures import invite_member
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app.access import set_context
from app.database import engine, get_db, prepare_database
'''),
    ('''from app.support_models import SupportIncident

''',
     '''from app.support_models import SupportIncident
from migrations.support_contract import support_installed

'''),
])

path = repo / "tests" / "test_support_desk.py"
raw = path.read_bytes().decode("utf-8")
crlf = "\r\n" in raw
body = raw.replace("\r\n", "\n")
assert body.endswith('")\n') or body.endswith("\n"), body[-80:]
body = body.rstrip("\n") + '''


class SameConnection:
    """A bind whose only connection is the one the test holds, so startup reads the uncommitted partial state."""

    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_support_desk_line():
    """With the support desk line installed whole the API starts; without its version table, or with another version, the
    same startup check refuses. Each partial state exists only inside one transaction of the migration owner, which is
    rolled back, and the check runs there as the unprivileged login the API uses."""
    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test")
            assert support_installed(owner)
            for statement in ("DROP TABLE amc_acl.support_versions", "UPDATE amc_acl.support_versions SET version = 2",
                              "INSERT INTO amc_acl.support_versions VALUES (2)"):
                owner.begin()
                owner.execute(text(statement))
                assert not support_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the support desk"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
                assert support_installed(owner)
        prepare_database(engine)
    finally:
        admin.dispose()
'''
path.write_bytes(body.replace("\n", "\r\n").encode("utf-8") if crlf else body.encode("utf-8"))
print("appended the fence test", "crlf" if crlf else "lf")
