"""Read-only: print the order of facts and the hypothesis stored in each measured run's projection (lab database).

Usage: ad25_projection_order.py <evidence folder>
Needs AMC_MIGRATION_DSN in the environment (load the lab env file first). Reads workforce_runs only.
"""

import json
import os
import sys
from pathlib import Path

import psycopg

folder = Path(sys.argv[1])
dsn = os.environ["AMC_MIGRATION_DSN"]
with psycopg.connect(dsn) as db:
    assert db.info.host in {"localhost", "127.0.0.1", "::1"} and db.info.dbname.startswith("amc_test"), (db.info.host, db.info.dbname)
    for path in sorted(folder.glob("run-*.json"), key=lambda item: int(item.stem.split("-")[1])):
        run = json.loads(path.read_text(encoding="utf-8"))
        row = db.execute("select knowledge->'c3_projection' from workforce_runs where id=%s", (run["run"]["id"],)).fetchone()
        projection = row[0]
        facts = [(fact["id"], fact.get("category", "description"), fact["wording"][:28]) for fact in projection["facts"]]
        claims = db.execute("select count(*) from amc_ops.knowledge_claims where campaign_id=%s", (run["brief"]["id"],)).fetchone() if False else None
        print(f"run {run['number']}: facts={facts} hypotheses={projection.get('hypotheses')} gaps={len(projection.get('gaps', []))} keys={len(projection)}")
