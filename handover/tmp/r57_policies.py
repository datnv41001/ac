"""Read-only: the row-level policies of the deliverables table on the lab (names and predicates; the DSN is never printed).
Run with the lab env file loaded: python r57_policies.py"""
import os

import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    print("rls enabled, forced:", conn.execute(
        "select relrowsecurity, relforcerowsecurity from pg_class where oid = 'deliverables'::regclass").fetchone())
    rows = conn.execute("select policyname, cmd, permissive, roles::text, qual, with_check from pg_policies "
                        "where schemaname = current_schema() and tablename = 'deliverables' order by policyname").fetchall()
    print("policies:", len(rows))
    for row in rows:
        print(" | ".join(str(value)[:460] for value in row))
