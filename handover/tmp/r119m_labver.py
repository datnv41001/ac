"""Run 119: read the billing line version the lab database answers (one SELECT on amc_acl.billing_versions; the DSN comes
from the environment the caller sources and is never printed). The last line of the output is
«billing_versions [..]». Usage (env sourced): r119m_labver.py <out file>"""
import os
import sys
from datetime import datetime

import psycopg

out = sys.argv[1]
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    versions = [row[0] for row in conn.execute("SELECT * FROM amc_acl.billing_versions ORDER BY 1").fetchall()]
conn.close()
text = f"read at {datetime.now().strftime('%H:%M:%S')} on {datetime.now().strftime('%Y-%m-%d')} | one SELECT on amc_acl.billing_versions (lab, env sourced; no DSN printed)\n" \
       f"billing_versions {versions}\n"
with open(out, "w", encoding="utf-8", newline="\n") as handle:
    handle.write(text)
sys.stdout.write(text)
