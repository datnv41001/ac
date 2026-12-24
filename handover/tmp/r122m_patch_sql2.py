# r122m_patch_sql2.py — run 122 (main session): second correction of migrations/billing/004_payments.sql on the code clone.
# The Python agent reported the gap: a subscription past due keeps running (periods, drafts and grants continue), but 001
# accepts a period only for an ACTIVE subscription, in its insert policy and in its trigger. Both are replaced here with
# the text of 001 for 'active' or 'past_due'. An unpaid subscription is frozen: where 001 refused work for an ended
# subscription only, the policy and the trigger of a grant now refuse an unpaid one too. Every anchor must match exactly
# once (asserted). Usage: r122m_patch_sql2.py <clone>
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "migrations" / "billing" / "004_payments.sql"
text = path.read_text(encoding="utf-8")

ANCHOR = "CREATE POLICY subscription_owner_change ON public.subscriptions FOR UPDATE TO CURRENT_USER USING (true) WITH CHECK (true);\n"
BLOCK = ANCHOR + """
-- A subscription past due keeps running: its periods are written as those of an active one. The insert policy and the
-- trigger of 001 read 'active'; both are replaced here with the text of 001 for 'active' or 'past_due'. An unpaid
-- subscription is frozen: where 001 refused the work of an ended subscription only, the policy and the trigger of a grant
-- now refuse an unpaid one as well (the route refuses it first).
DROP POLICY subscription_period_add ON public.subscription_periods;
CREATE POLICY subscription_period_add ON public.subscription_periods FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.subscriptions s
             WHERE (s.tenant_id,s.id)=(subscription_periods.tenant_id,subscription_periods.subscription_id)
               AND s.status IN ('active','past_due') AND s.plan_code=subscription_periods.plan_code));
CREATE OR REPLACE FUNCTION amc_acl.subscription_period_first() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.granted <> 0 OR NEW.closed_at IS NOT NULL OR NEW.ends_at <= NEW.starts_at THEN
   RAISE EXCEPTION 'A period starts open, with no work counted, and ends after it starts' USING ERRCODE='42501';
 END IF;
 IF NOT EXISTS (SELECT 1 FROM public.subscriptions s
                WHERE (s.tenant_id,s.id)=(NEW.tenant_id,NEW.subscription_id) AND s.status IN ('active','past_due')
                  AND s.plan_code=NEW.plan_code) THEN
   RAISE EXCEPTION 'A period runs on the plan in force of an active subscription' USING ERRCODE='42501';
 END IF;
 IF EXISTS (SELECT 1 FROM public.subscription_periods p
            WHERE (p.tenant_id,p.subscription_id)=(NEW.tenant_id,NEW.subscription_id) AND p.period >= NEW.period) THEN
   RAISE EXCEPTION 'A period follows the last one of its subscription' USING ERRCODE='42501';
 END IF;
 IF NEW.period > 1 AND NOT EXISTS (SELECT 1 FROM public.subscription_periods p
                                   WHERE (p.tenant_id,p.subscription_id)=(NEW.tenant_id,NEW.subscription_id)
                                     AND p.period = NEW.period - 1 AND p.ends_at = NEW.starts_at AND p.closed_at IS NOT NULL) THEN
   RAISE EXCEPTION 'A period starts where the last one ended, after that one closed' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
DROP POLICY work_grant_add ON public.work_grants;
CREATE POLICY work_grant_add ON public.work_grants FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND actor_id=current_setting('amc.user_id',true)
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.subscription_periods p JOIN public.subscriptions s ON (s.tenant_id,s.id)=(p.tenant_id,p.subscription_id)
             WHERE (p.tenant_id,p.subscription_id,p.period)=(work_grants.tenant_id,work_grants.subscription_id,work_grants.period)
               AND p.closed_at IS NULL AND s.status NOT IN ('ended','unpaid') AND s.plan_code=p.plan_code));
CREATE OR REPLACE FUNCTION amc_acl.work_grant_open() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM public.subscription_periods p JOIN public.subscriptions s ON (s.tenant_id,s.id)=(p.tenant_id,p.subscription_id)
                WHERE (p.tenant_id,p.subscription_id,p.period)=(NEW.tenant_id,NEW.subscription_id,NEW.period)
                  AND p.closed_at IS NULL AND s.status NOT IN ('ended','unpaid') AND s.plan_code=p.plan_code) THEN
   RAISE EXCEPTION 'Work is granted in the open period of a subscription that has not ended' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
"""
REPLACEMENTS = [(ANCHOR, BLOCK)]
for old, new in REPLACEMENTS:
    count = text.count(old)
    assert count == 1, f"expected exactly one match, found {count}: {old[:70]!r}"
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="\n")
print("patched", path.name, "| lines", text.count("\n") + 1, "| dollar-quote tokens", text.count("$$"),
      "| END $$; count", text.count("END $$;"), "| CREATE OR REPLACE", text.count("CREATE OR REPLACE"),
      "| DROP POLICY", text.count("DROP POLICY"), "| DROP FUNCTION", text.count("DROP FUNCTION"))
