"""Read back the stored rows behind each browser receipt. SELECT only, on the disposable database.

Usage: python db_readback.py <env file> <browser evidence folder> <output json>
"""

import json
import sys
from pathlib import Path

import psycopg


def rows(conn, sql, params):
    with conn.cursor() as cur:
        cur.execute(sql, params)
        names = [column.name for column in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchall()]


def main(env_file, evidence, output):
    env = dict(line.strip().split("=", 1) for line in Path(env_file).read_text(encoding="utf-8").splitlines() if "=" in line)
    result = {"source": "read-only SELECT on the disposable PostgreSQL database", "runs": []}
    with psycopg.connect(env["AMC_MIGRATION_DSN"]) as conn:
        conn.read_only = True
        for receipt_file in sorted(Path(evidence).glob("*/receipt.json")):
            receipt = json.loads(receipt_file.read_text(encoding="utf-8"))
            before = json.loads(receipt_file.with_name("approved-before-commission.json").read_text(encoding="utf-8"))
            tenant, campaign = receipt["scope"]["tenant_id"], receipt["scope"]["campaign_id"]
            run_id, plan_id = receipt["run"]["id"], receipt["approved_plan"]["id"]
            manifest = receipt["manifest"]
            commands = {}
            for label, where, value in (
                ("queue_receipt", "id", receipt["queue_receipt"]),
                ("plan_approval_receipt", "id", before["approved_plan"]["approval"]["receipt"]),
                # Plan approval stores an opaque reservation under a deterministic key, not its own id.
                ("commission_reservation", "key", "commission:" + plan_id + ":" + manifest["id"]),
            ):
                found = rows(conn, f"select * from knowledge_commands where {where} = %s", (value,))
                commands[label] = found[0] if found else None
            attempts = rows(conn, "select count(*) as attempts from amc_ops.attempts where run = %s", (run_id,))[0]["attempts"]
            ledger = rows(conn, "select count(*) as rows from amc_ops.ledger where tenant = %s", (tenant,))[0]["rows"]
            run = rows(
                conn,
                """select id, tenant_id, campaign_id, brief_id, state, execution_mode, deliverable_id, attempts, budget_microusd,
                          reserved_microusd, lease, ready_at, plan, checkpoints, journal,
                          knowledge->'campaign_commission' as campaign_commission,
                          knowledge->'registry'->>'workflow' as release_workflow,
                          knowledge->'registry'->>'manifest_digest' as release_digest,
                          knowledge->'c3_manifest' as c3_manifest
                   from workforce_runs where id = %s""",
                (run_id,),
            )[0]
            queue = commands["queue_receipt"]
            held = queue["result"] if queue else {}
            checks = {
                "queue_receipt_is_c3_queue": queue is not None and queue["operation"] == "c3_queue",
                "queue_receipt_run_id": held.get("run_id") == run_id,
                "queue_receipt_plan_digest": held.get("campaign_plan_digest") == receipt["approved_plan"]["digest"],
                "queue_receipt_manifest_digest": held.get("manifest_digest") == manifest["digest"],
                "queue_receipt_release_digest": held.get("release_digest") == receipt["registry"]["manifest_digest"],
                "run_commission_equals_api": run["campaign_commission"] == receipt["commission"],
                "run_c3_manifest_equals_api": run["c3_manifest"] == {"id": manifest["id"], "digest": manifest["digest"]},
                "run_queued_without_deliverable": run["state"] == "queued" and run["deliverable_id"] is None,
                "no_dispatcher_attempt": attempts == 0,
                "no_ledger_row": ledger == 0,
            }
            result["runs"].append({
                "width": receipt["width"], "run_id": run_id, "checks": checks, "run_row": run, "commands": commands,
                "campaign_deliverables": rows(
                    conn, "select id, title, status, qa_revision, created_by from deliverables where tenant_id = %s and campaign_id = %s order by id", (tenant, campaign)
                ),
                "dag_plan": rows(conn, "select template, revision, deliverable is not null as has_deliverable from amc_ops.dag_plans where run = %s", (run_id,)),
                "dag_nodes": rows(conn, "select node_id, position, slot, skill_type from amc_ops.dag_nodes where run = %s order by position", (run_id,)),
                "dispatcher_attempts": attempts,
                "tenant_ledger_rows": ledger,
                "pool_tasks_open": rows(conn, "select count(*) as open_tasks from amc_ops.tasks where run = %s and not done", (run_id,))[0]["open_tasks"],
            })
    Path(output).write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    for item in result["runs"]:
        run = item["run_row"]
        print(
            f"width={item['width']} run={item['run_id'][:8]} state={run['state']} mode={run['execution_mode']} "
            f"deliverable_id={run['deliverable_id']} attempts={item['dispatcher_attempts']} ledger_rows={item['tenant_ledger_rows']} "
            f"open_tasks={item['pool_tasks_open']} deliverables_in_campaign={len(item['campaign_deliverables'])} "
            f"checks={sum(item['checks'].values())}/{len(item['checks'])} failed={[k for k, v in item['checks'].items() if not v]}"
        )


if __name__ == "__main__":
    main(*sys.argv[1:4])
