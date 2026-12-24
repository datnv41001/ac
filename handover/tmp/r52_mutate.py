"""Mutation check of the SQL-level plan policy tests (run 52): remove one comparison from the policy on the lab
database, the one that binds the block's digest to the commission's plan digest; expect the acceptance test red at
the "another digest" pair; restore by re-executing migration 027 and compare the definition with the one saved before.
Usage: r52_mutate.py <repo> <log prefix>"""
import os
import re
import subprocess
import sys
from pathlib import Path

import psycopg

repo, log = Path(sys.argv[1]), Path(sys.argv[2])
POLICY = """SELECT policyname, permissive, roles, cmd, qual, with_check FROM pg_policies
            WHERE schemaname='public' AND tablename='client_reviews' AND policyname='review_plan_context'"""
LINE = "AND (r.knowledge::jsonb)->'campaign_commission'->>'plan_digest' = client_reviews.plan->>'digest'\n"
TEST = "tests/test_review_plan_context_policy.py::test_insert_policy_accepts_the_block_of_the_commission_of_a_run_of_this_document"


def definition():
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
        return conn.execute(POLICY).fetchall()


def run(label):
    out = log.with_name(log.name + "-" + label + ".log")
    with out.open("w", encoding="utf-8") as handle:
        code = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short", TEST],
                              cwd=repo, stdout=handle, stderr=subprocess.STDOUT).returncode
    lines = out.read_text(encoding="utf-8").strip().splitlines()
    body = out.read_text(encoding="utf-8")
    print(label, "exit", code, "|", lines[-1])
    print("    pairs:", re.findall(r"\('(another [a-z ]+)', (None|'42501')\)", body))
    return code


sql = (repo / "migrations" / "027_review_plan_context.sql").read_text(encoding="utf-8")
assert sql.count(LINE) == 1, sql.count(LINE)
mutated = sql.replace(LINE, "")
before = definition()
assert len(before) == 1, before
red = None
try:
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as conn:
        conn.execute(mutated)
    during = definition()
    assert len(during) == 1 and during != before, during
    red = run("mutated")
finally:
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as conn:
        conn.execute(sql)
after = definition()
print("definition restored equal:", after == before)
green = run("restored")
print("MUTATION", "red as expected" if red != 0 else "NOT DETECTED", "| restored run", "green" if green == 0 else "RED")
