"""Read-only: the row policies of brands and clients in the lab database, with their SQL definition. Prints no DSN."""
import os
import psycopg
from psycopg.rows import dict_row

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], row_factory=dict_row) as conn:
    for row in conn.execute("""SELECT tablename, policyname, permissive, roles, cmd, qual, with_check FROM pg_policies
                               WHERE schemaname='public' AND tablename IN ('brands','clients','support_incidents') ORDER BY 1,2"""):
        print(row["tablename"], "|", row["policyname"], "|", row["permissive"], "|", row["roles"], "|", row["cmd"])
        print("   using:", (row["qual"] or "")[:600])
