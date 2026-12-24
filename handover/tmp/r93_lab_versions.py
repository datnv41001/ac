"""Lab only, run 93: read the version tables of the independent module lines of the lab database. Prints no DSN.
Usage (with the lab environment loaded): python r93_lab_versions.py"""
import os

import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    assert conn.info.dbname.startswith("amc_test"), "not the lab database"
    for line in ("support", "commercial", "billing", "influence", "webhook", "quote"):
        print(line, [row[0] for row in conn.execute(f"SELECT version FROM amc_acl.{line}_versions ORDER BY version").fetchall()])
    print("core schema", conn.execute("SELECT to_regclass('amc_acl.influence_versions') IS NOT NULL").fetchone()[0])
