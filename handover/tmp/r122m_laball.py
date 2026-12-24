"""Run 122 (main session): read the versions a lab database answers after a rebuild — the core sequence
(public.amc_schema_versions), every line table amc_acl.*_versions with its rows, and the number of tables of the public
schema. The DSN comes from the environment the caller sources and is never printed. The output file gets one fact per
line. Usage (env sourced): r122m_laball.py <out file>"""
import os
import sys
from datetime import datetime

import psycopg

out = sys.argv[1]
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    core = [row[0] for row in conn.execute("SELECT version FROM public.amc_schema_versions ORDER BY 1").fetchall()]
    tables = [row[0] for row in conn.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'amc_acl' AND tablename LIKE '%\\_versions' ORDER BY 1").fetchall()]
    lines = {}
    for table in tables:
        lines[table] = [row[0] for row in conn.execute(f'SELECT * FROM amc_acl."{table}" ORDER BY 1').fetchall()]
    public_tables = conn.execute("SELECT count(*) FROM pg_tables WHERE schemaname = 'public'").fetchone()[0]
    roles = [row[0] for row in conn.execute("SELECT rolname FROM pg_roles WHERE rolname LIKE 'amc%' ORDER BY 1").fetchall()]
conn.close()
text = [f"read at {datetime.now().strftime('%H:%M:%S')} on {datetime.now().strftime('%Y-%m-%d')} | SELECTs on the version tables (env sourced; no DSN printed)",
        f"amc_schema_versions {core} ({len(core)} rows)",
        f"public tables {public_tables} | amc roles {roles}"]
text += [f"{name} {rows}" for name, rows in lines.items()]
with open(out, "w", encoding="utf-8", newline="\n") as handle:
    handle.write("\n".join(text) + "\n")
sys.stdout.write("\n".join(text) + "\n")
