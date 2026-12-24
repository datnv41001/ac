"""Mutation check of the SQL-level plan policy test (run 26): drop the policy on the lab database, expect the test red,
restore it by re-executing migration 027 and compare the definition with the one saved before.
Usage: r26_mutate.py <repo> <log prefix>"""
import os
import subprocess
import sys
from pathlib import Path

import psycopg

repo, log = Path(sys.argv[1]), Path(sys.argv[2])
POLICY = """SELECT policyname, permissive, roles, cmd, qual, with_check FROM pg_policies
            WHERE schemaname='public' AND tablename='client_reviews' AND policyname='review_plan_context'"""


def definition():
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
        return conn.execute(POLICY).fetchall()


def run(label):
    out = log.with_name(log.name + "-" + label + ".log")
    with out.open("w", encoding="utf-8") as handle:
        code = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_review_plan_context_policy.py"],
                              cwd=repo, stdout=handle, stderr=subprocess.STDOUT).returncode
    lines = out.read_text(encoding="utf-8").strip().splitlines()
    print(label, "exit", code, "|", lines[-1])
    return code


before = definition()
assert len(before) == 1, before
try:
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as conn:
        conn.execute("DROP POLICY review_plan_context ON public.client_reviews")
    assert definition() == []
    red = run("mutated")
finally:
    sql = (repo / "migrations" / "027_review_plan_context.sql").read_text(encoding="utf-8")
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as conn:
        conn.execute(sql)
after = definition()
print("definition restored equal:", after == before)
green = run("restored")
print("MUTATION", "red as expected" if red != 0 else "NOT DETECTED", "| restored run", "green" if green == 0 else "RED")
