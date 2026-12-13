"""The commercial line is installed whole when its own version table exists and holds version 1 alone."""

from sqlalchemy import text


def commercial_installed(conn):
    """Startup and its test read the same two facts. A missing table reads as not installed, never as an error."""
    if not conn.scalar(text("SELECT to_regclass('amc_acl.commercial_versions') IS NOT NULL")):
        return False
    return list(conn.scalars(text("SELECT version FROM amc_acl.commercial_versions ORDER BY version"))) == [1]
