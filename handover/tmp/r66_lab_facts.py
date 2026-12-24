"""Read-only facts of the lab database and containers for the records of run 66. Prints JSON without any DSN: the versions of
the module lines, the objects of the commercial module and the state of the two containers.
Usage (with the lab environment loaded): python r66_lab_facts.py <out json>"""
import json
import os
import subprocess
import sys

import psycopg

with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    assert conn.info.dbname.startswith("amc_test"), conn.info.dbname
    facts = {
        "support_versions": [row[0] for row in conn.execute("SELECT version FROM amc_acl.support_versions ORDER BY version").fetchall()],
        "commercial_versions": [row[0] for row in conn.execute("SELECT version FROM amc_acl.commercial_versions ORDER BY version").fetchall()],
        "commercial_tables": conn.execute("SELECT count(*) FROM information_schema.tables WHERE table_name IN ('sow_documents','sow_revisions','sow_signoffs')").fetchone()[0],
        "commercial_policies": conn.execute("SELECT count(*) FROM pg_policies WHERE tablename IN ('sow_documents','sow_revisions','sow_signoffs')").fetchone()[0],
        "commercial_triggers": conn.execute("SELECT count(*) FROM information_schema.triggers WHERE event_object_table IN ('sow_documents','sow_revisions','sow_signoffs')").fetchone()[0],
        "commercial_functions": conn.execute("SELECT count(*) FROM pg_proc WHERE pronamespace = 'amc_acl'::regnamespace AND proname LIKE 'sow%'").fetchone()[0],
        "sow_rows": conn.execute("SELECT (SELECT count(*) FROM sow_documents), (SELECT count(*) FROM sow_revisions), (SELECT count(*) FROM sow_signoffs)").fetchone(),
    }
names = subprocess.run(["docker", "ps", "-a", "--format", "{{.Names}}\t{{.State}}"], capture_output=True, text=True).stdout.split("\n")
facts["containers"] = dict(line.split("\t") for line in names if line.startswith("amc-auto-"))
open(sys.argv[1], "w", encoding="utf-8").write(json.dumps(facts, ensure_ascii=False, indent=1, default=list) + "\n")
print(json.dumps(facts, ensure_ascii=False, default=list))
