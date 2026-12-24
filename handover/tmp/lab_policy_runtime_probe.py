"""Read-only: evaluate the policy's run lookup as the runtime role with the sharing admin's session settings."""
import os

import psycopg
from psycopg.rows import dict_row

TENANT = "c26c6a6b-e0d4-483d-8c7c-cfff6f4c9b21"
DOC = "09413583-1415-4790-bbda-4331df5d138e"
with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as owner:
    admins = owner.execute("SELECT user_id, role FROM public.memberships WHERE tenant_id=%s AND role IN ('owner','admin') ORDER BY role", (TENANT,)).fetchall()
print("admins:", admins)
runtime_url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://")
LOOKUP = (
    "SELECT count(*) FROM public.workforce_runs r WHERE r.tenant_id=%(t)s AND r.deliverable_id=%(d)s"
    " AND (r.knowledge::jsonb)->'campaign_commission'->>'plan_id' = %(plan_id)s"
)
for user_id, role in admins:
    with psycopg.connect(runtime_url) as runtime:
        runtime.execute("SELECT set_config('amc.user_id',%s,false), set_config('amc.tenant_id',%s,false)", (user_id, TENANT))
        settings = runtime.execute("SELECT name, setting FROM pg_settings WHERE name LIKE 'amc.%'").fetchall()
        total = runtime.execute("SELECT count(*) FROM public.workforce_runs WHERE tenant_id=%s", (TENANT,)).fetchone()[0]
        found = runtime.execute(LOOKUP, {"t": TENANT, "d": DOC, "plan_id": "1bf03357-1ac4-4913-8a30-2257043c88d1"}).fetchone()[0]
        role_now = runtime.execute("SELECT amc_acl.member_role(%s)", (TENANT,)).fetchone()[0]
        print(role, "member_role:", role_now, "| runs of tenant visible:", total, "| policy lookup:", found, "| amc settings:", settings)
