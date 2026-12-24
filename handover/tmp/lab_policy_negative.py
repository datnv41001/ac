"""Evidence only, lab only, rolled back: try three direct inserts into client_reviews as the runtime role.

A = the block the application writes; B = the horizon changed to 21 days; C = an extra budget key.
The document is the approved, never shared deliverable of the run whose first share was refused (13:39).
"""
import json
import os
import uuid
from datetime import timedelta

import psycopg

DOC = "09413583-1415-4790-bbda-4331df5d138e"
ADMIN = "4fc04c04-3a96-4c74-9da6-7052155d6a67"
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as owner:
    doc = owner.execute(
        "SELECT d.tenant_id,d.campaign_id,d.title,d.content->>'client_preview',d.qa_approved_digest,d.reviewed_by,c.brand_id,b.client_id,"
        "(r.knowledge::jsonb)->'campaign_commission' FROM public.deliverables d JOIN public.campaigns c ON c.id=d.campaign_id"
        " JOIN public.brands b ON b.id=c.brand_id JOIN public.workforce_runs r ON r.deliverable_id=d.id WHERE d.id=%s", (DOC,)).fetchone()
tenant, campaign, title, preview, digest, qa_by, brand, client, commission = doc
plan = owner.execute("SELECT result FROM public.knowledge_commands WHERE operation='campaign_plan' AND result->>'id'=%s", (commission["plan_id"],)).fetchone()[0]
block = {k: plan[k] for k in ("id", "revision", "digest", "objective", "target_outcome", "duration_days")}
print("document status:", owner.execute("SELECT status FROM public.deliverables WHERE id=%s", (DOC,)).fetchone()[0])
runtime_url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://")
INSERT = (
    "INSERT INTO public.client_reviews(id,tenant_id,client_id,brand_id,campaign_id,deliverable_id,version,title,preview,digest,requested_by,qa_by,created_at,expires_at,plan)"
    " VALUES(%s,%s,%s,%s,%s,%s,9,%s,%s,%s,%s,%s,now(),now()+interval '1 day',%s::jsonb)"
)
cases = {"A_application_block": block, "B_horizon_changed_to_21": block | {"duration_days": 21}, "C_extra_budget_key": block | {"budget_vnd": 50000}}
for name, value in cases.items():
    with psycopg.connect(runtime_url) as runtime:
        runtime.execute("SELECT set_config('amc.user_id',%s,true),set_config('amc.tenant_id',%s,true),set_config('amc.delivery_protocol','c3/5',true)", (ADMIN, tenant))
        try:
            runtime.execute(INSERT, (str(uuid.uuid4()), tenant, client, brand, campaign, DOC, title, preview, digest, ADMIN, qa_by, json.dumps(value)))
        except psycopg.errors.InsufficientPrivilege as exc:
            print(name, "-> REFUSED:", str(exc).split("\n")[0][:110])
        else:
            print(name, "-> accepted by the policies (rolled back)")
        runtime.rollback()
print("rows afterwards:", owner.execute("SELECT count(*) FROM public.client_reviews WHERE deliverable_id=%s", (DOC,)).fetchone()[0])
