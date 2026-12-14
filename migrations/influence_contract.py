"""The influence line is installed whole when its own version table exists and holds versions 1, 2, 3, 4, 5 and 6."""

from sqlalchemy import text


def influence_installed(conn):
    """Startup and its test read the same two facts. A missing table reads as not installed, never as an error."""
    if not conn.scalar(text("SELECT to_regclass('amc_acl.influence_versions') IS NOT NULL")):
        return False
    return list(conn.scalars(text("SELECT version FROM amc_acl.influence_versions ORDER BY version"))) == [1, 2, 3, 4, 5, 6]
