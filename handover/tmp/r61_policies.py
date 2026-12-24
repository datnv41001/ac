"""Run 61 (closing M3), read only: list the row policies of the lab database on the tables a client reviewer reads on the quote
approval path, to explain why the Client lookup of the workspace returns no row for the reviewer of another customer.
Prints schema, table, policy name, roles, command and the first 160 characters of the qualifying expression. No DSN is printed.
Usage (with the lab environment loaded): r61_policies.py <out json>"""
import json
import os
import sys
from pathlib import Path

import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as db:
    rows = db.execute(
        "select schemaname, tablename, policyname, roles::text, cmd, left(coalesce(qual, ''), 160) from pg_policies "
        "where tablename in ('clients', 'memberships', 'client_scopes') order by tablename, policyname"
    ).fetchall()
    enabled = db.execute("select relname, relrowsecurity from pg_class where relname in ('clients', 'memberships', 'client_scopes') order by 1").fetchall()
facts = [{"schema": r[0], "table": r[1], "policy": r[2], "roles": r[3], "command": r[4], "using": r[5]} for r in rows]
Path(sys.argv[1]).write_text(json.dumps({"rowsecurity": [list(e) for e in enabled], "policies": facts}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
for fact in facts:
    print(fact["table"], "|", fact["policy"], "|", fact["roles"], "|", fact["command"], "|", fact["using"][:110].replace("\n", " "))
print("rowsecurity", [list(e) for e in enabled])
