"""Read-only: shapes of the knowledge commands and rows of one shared commissioned document (keys only)."""
import json
import os
import psycopg

E = os.environ["CHAIN_EVIDENCE"]
shared = json.load(open(E + "/shared.json", encoding="utf-8"))["response"]
after = json.load(open(E + "/after-run.json", encoding="utf-8"))
review_id, doc_id, run_id, plan_id = shared["id"], shared["deliverable_id"], after["run"]["id"], after["plan"]["id"]
print("ids:", review_id, doc_id, run_id, plan_id)
def shape(value, depth=2):
    if isinstance(value, dict):
        return {k: shape(v, depth - 1) for k, v in value.items()} if depth > 0 else "{…%d keys}" % len(value)
    if isinstance(value, list):
        return "[%d items]" % len(value)
    return type(value).__name__ if not isinstance(value, (int, bool, type(None))) else (str(value)[:10] if isinstance(value, str) else value)
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    cur = conn.execute("SELECT id, deliverable_id, version, digest, title, qa_by, plan FROM public.client_reviews WHERE id=%s", (review_id,))
    print("review:", [d.name for d in cur.description], "| row shape:", shape(dict(zip([d.name for d in cur.description], cur.fetchone())), 1))
    cur = conn.execute("SELECT status, qa_revision, qa_approved_revision, qa_approved_digest, reviewed_by, content::jsonb->>'workforce_run_id' AS run_ref, content::jsonb->'studio'->>'delivery_version' AS dv, content::jsonb->'studio'->'approvals' AS approvals, qa_evidence::jsonb AS qa FROM public.deliverables WHERE id=%s", (doc_id,))
    names = [d.name for d in cur.description]; row = cur.fetchone()
    print("document:", dict(zip(names, [shape(v, 0) if isinstance(v, (dict, list)) else v for v in row])))
    print("  approvals shape:", shape(row[names.index("approvals")], 2))
    print("  qa_evidence keys:", sorted((row[names.index("qa")] or {}).keys()))
    cur = conn.execute("SELECT state, deliverable_id, brief_id, jsonb_array_length(checkpoints::jsonb) AS cp, knowledge::jsonb->'campaign_commission' AS c, knowledge::jsonb->'c3_manifest' AS m, knowledge::jsonb->'registry' AS r FROM public.workforce_runs WHERE id=%s", (run_id,))
    names = [d.name for d in cur.description]; row = cur.fetchone()
    print("run:", dict(zip(names, [shape(v, 1) if isinstance(v, (dict, list)) else v for v in row])))
    ops = ("c3_queue", "c3_qa", "c3_share", "campaign_plan", "campaign_plan_approve", "c3_commission")
    for op in ops:
        rows = conn.execute("SELECT key, actor, visibility, snapshot_id, result FROM public.knowledge_commands WHERE operation=%s AND (result->>'run_id'=%s OR result->>'id'=%s OR result->>'review_id'=%s OR result->>'brief_id'=%s OR key LIKE %s) ORDER BY effective_at", (op, run_id, plan_id, review_id, row[names.index("brief_id")], "queue:" + run_id)).fetchall()
        print(op, "rows:", len(rows))
        for r in rows[:4]:
            print("   key:", r[0][:50], "| result:", json.dumps(shape(r[4], 1), ensure_ascii=False)[:330])
