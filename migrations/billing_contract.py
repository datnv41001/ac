"""The billing line is installed whole when its own version table holds versions 1 to 5: the subscription of 001, the
invoicing of 002, the trial with the credit ledger of 003, the payments with the refunds and the dunning of 004, and the
note of a refund decision of 005."""

from sqlalchemy import text


def billing_installed(conn):
    """Startup and its test read the same two facts. A missing table reads as not installed, never as an error."""
    if not conn.scalar(text("SELECT to_regclass('amc_acl.billing_versions') IS NOT NULL")):
        return False
    return list(conn.scalars(text("SELECT version FROM amc_acl.billing_versions ORDER BY version"))) == [1, 2, 3, 4, 5]
