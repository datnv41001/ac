"""Read-only: evaluate each operand of the plan policy for the refused share, and list workforce_runs RLS."""
import json
import os
import psycopg

DOC = "09413583-1415-4790-bbda-4331df5d138e"
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as conn:
    cur = conn.execute("SELECT r.tenant_id, r.knowledge::jsonb->'campaign_commission' AS c FROM public.workforce_runs r WHERE r.deliverable_id=%s", (DOC,))
    rows = cur.fetchall()
    print("runs for the document:", len(rows))
    tenant, commission = rows[0]
    print("commission:", json.dumps(commission, ensure_ascii=False)[:400])
    cmd = conn.execute(
        "SELECT result FROM public.knowledge_commands WHERE operation='campaign_plan' AND result->>'id'=%s", (commission["plan_id"],)
    ).fetchone()
    plan = cmd[0] if cmd else {}
    print("plan row keys:", sorted(plan) if isinstance(plan, dict) else plan)
    print("plan fields:", {k: plan.get(k) for k in ("id", "revision", "digest", "objective", "target_outcome", "duration_days")})
    block = json.dumps({k: plan.get(k) for k in ("id", "revision", "digest", "objective", "target_outcome", "duration_days")})
    cur = conn.execute(
        "SELECT "
        " (%(p)s::jsonb - ARRAY['id','revision','digest','objective','target_outcome','duration_days']) = '{}'::jsonb AS only_six_keys,"
        " jsonb_typeof(%(p)s::jsonb->'id') t_id, jsonb_typeof(%(p)s::jsonb->'digest') t_digest, jsonb_typeof(%(p)s::jsonb->'objective') t_objective,"
        " jsonb_typeof(%(p)s::jsonb->'target_outcome') t_outcome, jsonb_typeof(%(p)s::jsonb->'revision') t_revision, jsonb_typeof(%(p)s::jsonb->'duration_days') t_days,"
        " (SELECT count(*) FROM public.workforce_runs r WHERE r.tenant_id=%(t)s AND r.deliverable_id=%(d)s"
        "   AND (r.knowledge::jsonb)->'campaign_commission'->>'plan_id' = %(p)s::jsonb->>'id'"
        "   AND (r.knowledge::jsonb)->'campaign_commission'->>'revision' = %(p)s::jsonb->>'revision'"
        "   AND (r.knowledge::jsonb)->'campaign_commission'->>'plan_digest' = %(p)s::jsonb->>'digest'"
        "   AND (r.knowledge::jsonb)->'campaign_commission'->>'target_outcome' = %(p)s::jsonb->>'target_outcome'"
        "   AND (r.knowledge::jsonb)->'campaign_commission'->>'duration_days' = %(p)s::jsonb->>'duration_days') AS matching_runs",
        {"p": block, "t": tenant, "d": DOC},
    )
    names = [d.name for d in cur.description]
    print(dict(zip(names, cur.fetchone())))
    print("workforce_runs RLS:", conn.execute("SELECT relrowsecurity,relforcerowsecurity FROM pg_class WHERE oid='public.workforce_runs'::regclass").fetchone())
    for row in conn.execute("SELECT polname, polcmd::text, polpermissive::text, pg_get_expr(polqual, polrelid), pg_get_expr(polwithcheck, polrelid) FROM pg_policy WHERE polrelid='public.workforce_runs'::regclass").fetchall():
        print("  policy:", row[0], row[1], row[2], "| using:", str(row[3])[:230], "| check:", str(row[4])[:120])
    print("runtime table privileges on workforce_runs:", conn.execute("SELECT privilege_type FROM information_schema.role_table_grants WHERE grantee='amc_runtime' AND table_name='workforce_runs'").fetchall())
    print("runtime column privileges on workforce_runs:", conn.execute("SELECT column_name,privilege_type FROM information_schema.role_column_grants WHERE grantee='amc_runtime' AND table_name='workforce_runs' ORDER BY 1,2").fetchall())
