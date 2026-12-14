"""The support desk line is installed whole when its own version table exists and holds versions 1, 2 and 3."""

from sqlalchemy import text


def support_installed(conn):
    """Startup and its test read the same two facts. A missing table reads as not installed, never as an error."""
    if not conn.scalar(text("SELECT to_regclass('amc_acl.support_versions') IS NOT NULL")):
        return False
    return list(conn.scalars(text("SELECT version FROM amc_acl.support_versions ORDER BY version"))) == [1, 2, 3]
