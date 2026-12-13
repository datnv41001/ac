-- Billing (module SAA-05, sandbox without a payment provider), an independent product-module line like the commercial
-- module: the core sequence stays at 27. A tenant holds at most one subscription, divided into numbered periods; each period
-- runs on one plan and counts the work granted in it. A plan change is written as the plan waiting for the next period; a
-- cancellation keeps the entitlement until the current period ends. Before work is granted, the ledger of periods is brought
-- up to the clock. Work grants take inserts only. Re-run only through the migration publisher.
CREATE TABLE amc_acl.billing_versions (version integer PRIMARY KEY);
REVOKE ALL ON amc_acl.billing_versions FROM PUBLIC,amc_runtime;
GRANT SELECT ON amc_acl.billing_versions TO amc_runtime;

-- The plan catalogue is reference data common to every tenant, with no price: the same rows are named by the application.
-- It is seeded before its row policy exists. The policy is not forced on the owner of the table, who keeps the rows for a
-- later migration; the runtime role never receives a write on it.
CREATE TABLE public.billing_plans (
 code varchar(32) PRIMARY KEY,
 name varchar(80) NOT NULL,
 period_days integer NOT NULL,
 grants_per_period integer NOT NULL,
 CONSTRAINT billing_plans_days CHECK (period_days > 0),
 CONSTRAINT billing_plans_grants CHECK (grants_per_period > 0)
);
INSERT INTO public.billing_plans (code, name, period_days, grants_per_period) VALUES
 ('sandbox-starter', 'Starter (sandbox)', 30, 20),
 ('sandbox-team', 'Team (sandbox)', 30, 100),
 ('sandbox-scale', 'Scale (sandbox)', 30, 500);

ALTER TABLE public.billing_plans ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.billing_plans FROM PUBLIC,amc_runtime;
GRANT SELECT ON public.billing_plans TO amc_runtime;
-- Staff of any tenant read the catalogue; a client contact, who has no business with the subscription of the agency, does not.
CREATE POLICY billing_plan_read ON public.billing_plans FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND amc_acl.member_role(current_setting('amc.tenant_id',true)) IN ('viewer','editor','admin','owner'));

-- One subscription per tenant. The plan waiting for the next period is kept apart from the plan in force.
CREATE TABLE public.subscriptions (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 plan_code varchar(32) NOT NULL REFERENCES public.billing_plans(code),
 pending_plan varchar(32) REFERENCES public.billing_plans(code),
 status varchar(12) NOT NULL,
 version integer NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 ended_at timestamptz,
 CONSTRAINT uq_subscriptions_tenant UNIQUE (tenant_id, id),
 CONSTRAINT uq_subscriptions_one UNIQUE (tenant_id),
 CONSTRAINT subscriptions_status CHECK (status IN ('active','canceled','ended')),
 CONSTRAINT subscriptions_version CHECK (version > 0),
 CONSTRAINT subscriptions_running CHECK (status <> 'ended' OR ended_at IS NOT NULL),
 CONSTRAINT subscriptions_open CHECK (status = 'ended' OR ended_at IS NULL)
);
CREATE INDEX ix_subscriptions_tenant ON public.subscriptions (tenant_id, created_at);

ALTER TABLE public.subscriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.subscriptions FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.subscriptions FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.subscriptions TO amc_runtime;
-- Everything but the plan in force, the waiting plan, the status and the version is fixed once written.
GRANT UPDATE (plan_code, pending_plan, status, version, ended_at) ON public.subscriptions TO amc_runtime;
-- Staff of the tenant read its subscription. The scope is looked up in the membership, never taken from the row.
CREATE POLICY subscription_read ON public.subscriptions FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
-- Only an administrator or the owner starts a subscription: active, on its plan, version 1.
CREATE POLICY subscription_add ON public.subscriptions FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND author_id=current_setting('amc.user_id',true)
 AND version=1 AND status='active' AND pending_plan IS NULL AND ended_at IS NULL
 AND amc_acl.member_role(tenant_id) IN ('admin','owner'));
-- Staff who grant work also bring the ledger of periods up to the clock, so an editor passes here too; which moves an
-- editor may make is kept by the trigger of the subscription (a row policy sees neither the old nor the new row).
CREATE POLICY subscription_change ON public.subscriptions FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

-- A subscription moves one step at a time, and every move is the next version: a plan waits for the next period (or gives
-- way to another, or is withdrawn), then takes over; an active subscription is cancelled, a cancelled one ends. An editor
-- makes only the two moves the clock makes as work is granted: the waiting plan takes over, a cancelled subscription ends.
CREATE FUNCTION amc_acl.subscription_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.author_id IS DISTINCT FROM OLD.author_id
    OR NEW.created_at IS DISTINCT FROM OLD.created_at OR NEW.version <> OLD.version + 1 THEN
   RAISE EXCEPTION 'A subscription is fixed; a move is the next version' USING ERRCODE='42501';
 END IF;
 IF OLD.status = 'active' THEN
   IF NOT ((NEW.status = 'active' AND NEW.plan_code = OLD.plan_code AND NEW.ended_at IS NULL)
           OR (NEW.status = 'active' AND NEW.plan_code IS NOT DISTINCT FROM OLD.pending_plan AND NEW.pending_plan IS NULL
               AND NEW.plan_code IS DISTINCT FROM OLD.plan_code AND NEW.ended_at IS NULL)
           OR (NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)) THEN
     RAISE EXCEPTION 'A plan waits for the next period before it takes over; an active subscription is cancelled before it ends' USING ERRCODE='42501';
   END IF;
 ELSIF OLD.status = 'canceled' THEN
   IF NOT (NEW.status = 'ended' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NOT NULL) THEN
     RAISE EXCEPTION 'A cancelled subscription ends when its period is over' USING ERRCODE='42501';
   END IF;
 ELSE
   RAISE EXCEPTION 'An ended subscription stays ended' USING ERRCODE='55000';
 END IF;
 IF amc_acl.member_role(NEW.tenant_id) = 'editor' AND NOT (
      (NEW.status = 'active' AND NEW.plan_code IS NOT DISTINCT FROM OLD.pending_plan AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)
      OR NEW.status = 'ended') THEN
   RAISE EXCEPTION 'An editor does not decide the plan or the cancellation of a subscription' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER subscription_step BEFORE UPDATE ON public.subscriptions
 FOR EACH ROW EXECUTE FUNCTION amc_acl.subscription_step();

-- The ledger of periods: number, plan and bounds are fixed once written; the count of work moves one unit at a time while
-- the period is open, and the period closes once, after its end.
CREATE TABLE public.subscription_periods (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 subscription_id varchar(36) NOT NULL,
 period integer NOT NULL,
 plan_code varchar(32) NOT NULL REFERENCES public.billing_plans(code),
 starts_at timestamptz NOT NULL,
 ends_at timestamptz NOT NULL,
 closed_at timestamptz,
 granted integer NOT NULL DEFAULT 0,
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, subscription_id) REFERENCES public.subscriptions (tenant_id, id),
 CONSTRAINT uq_subscription_periods UNIQUE (tenant_id, subscription_id, period),
 CONSTRAINT subscription_periods_number CHECK (period > 0),
 CONSTRAINT subscription_periods_order CHECK (ends_at > starts_at),
 CONSTRAINT subscription_periods_count CHECK (granted >= 0),
 CONSTRAINT subscription_periods_closed CHECK (closed_at IS NULL OR closed_at >= ends_at)
);
CREATE INDEX ix_subscription_periods_subscription ON public.subscription_periods (tenant_id, subscription_id, period);
-- One period of a subscription is open at a time.
CREATE UNIQUE INDEX uq_subscription_periods_open ON public.subscription_periods (tenant_id, subscription_id) WHERE closed_at IS NULL;

ALTER TABLE public.subscription_periods ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.subscription_periods FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.subscription_periods FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.subscription_periods TO amc_runtime;
GRANT UPDATE (granted, closed_at) ON public.subscription_periods TO amc_runtime;
CREATE POLICY subscription_period_read ON public.subscription_periods FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.subscriptions s
         WHERE (s.tenant_id,s.id)=(subscription_periods.tenant_id,subscription_periods.subscription_id)));
-- Staff who grant work also open the next period, so they write periods on the plan in force of an active subscription.
CREATE POLICY subscription_period_add ON public.subscription_periods FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.subscriptions s
             WHERE (s.tenant_id,s.id)=(subscription_periods.tenant_id,subscription_periods.subscription_id)
               AND s.status='active' AND s.plan_code=subscription_periods.plan_code));
CREATE POLICY subscription_period_change ON public.subscription_periods FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
        AND EXISTS (SELECT 1 FROM public.subscriptions s
                    WHERE (s.tenant_id,s.id)=(subscription_periods.tenant_id,subscription_periods.subscription_id)))
 WITH CHECK (amc_acl.authenticated_actor() AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
        AND EXISTS (SELECT 1 FROM public.subscriptions s
                    WHERE (s.tenant_id,s.id)=(subscription_periods.tenant_id,subscription_periods.subscription_id)));

-- A period starts open, with no work counted, on the plan in force; it follows the last period of its subscription and
-- starts where that one ended, once it closed.
CREATE FUNCTION amc_acl.subscription_period_first() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.granted <> 0 OR NEW.closed_at IS NOT NULL OR NEW.ends_at <= NEW.starts_at THEN
   RAISE EXCEPTION 'A period starts open, with no work counted, and ends after it starts' USING ERRCODE='42501';
 END IF;
 IF NOT EXISTS (SELECT 1 FROM public.subscriptions s
                WHERE (s.tenant_id,s.id)=(NEW.tenant_id,NEW.subscription_id) AND s.status='active' AND s.plan_code=NEW.plan_code) THEN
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
CREATE TRIGGER subscription_period_first BEFORE INSERT ON public.subscription_periods
 FOR EACH ROW EXECUTE FUNCTION amc_acl.subscription_period_first();

CREATE FUNCTION amc_acl.subscription_period_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.subscription_id IS DISTINCT FROM OLD.subscription_id
    OR NEW.period IS DISTINCT FROM OLD.period OR NEW.plan_code IS DISTINCT FROM OLD.plan_code
    OR NEW.starts_at IS DISTINCT FROM OLD.starts_at OR NEW.ends_at IS DISTINCT FROM OLD.ends_at
    OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'The number, the plan and the bounds of a period are fixed' USING ERRCODE='55000';
 END IF;
 IF NEW.granted IS DISTINCT FROM OLD.granted
    AND (NEW.granted <> OLD.granted + 1 OR OLD.closed_at IS NOT NULL OR NEW.closed_at IS NOT NULL) THEN
   RAISE EXCEPTION 'Work is counted one unit at a time, in an open period' USING ERRCODE='42501';
 END IF;
 IF NEW.closed_at IS DISTINCT FROM OLD.closed_at
    AND (OLD.closed_at IS NOT NULL OR NEW.closed_at IS NULL OR NEW.closed_at < NEW.ends_at) THEN
   RAISE EXCEPTION 'A period closes once, after its end' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER subscription_period_step BEFORE UPDATE ON public.subscription_periods
 FOR EACH ROW EXECUTE FUNCTION amc_acl.subscription_period_step();

-- One row per unit of work granted. The request key is unique in the tenant: a request sent again is the same grant and is
-- never counted twice. The policy itself requires what the acceptance signal asks: work is granted in the open period of a
-- subscription that has not ended (a cancelled one keeps its entitlement until its period is over), by the actor who asks.
CREATE TABLE public.work_grants (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 subscription_id varchar(36) NOT NULL,
 period integer NOT NULL,
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 work varchar(160) NOT NULL,
 actor_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, subscription_id, period) REFERENCES public.subscription_periods (tenant_id, subscription_id, period),
 CONSTRAINT uq_work_grants UNIQUE (tenant_id, subscription_id, id),
 CONSTRAINT uq_work_grants_request UNIQUE (tenant_id, request_key),
 CONSTRAINT work_grants_work CHECK (length(trim(work)) > 0),
 CONSTRAINT work_grants_digest CHECK (length(request_digest) = 64)
);
CREATE INDEX ix_work_grants_period ON public.work_grants (tenant_id, subscription_id, period);

ALTER TABLE public.work_grants ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.work_grants FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.work_grants FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.work_grants TO amc_runtime;
CREATE POLICY work_grant_read ON public.work_grants FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.subscription_periods p
         WHERE (p.tenant_id,p.subscription_id,p.period)=(work_grants.tenant_id,work_grants.subscription_id,work_grants.period)));
CREATE POLICY work_grant_add ON public.work_grants FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND actor_id=current_setting('amc.user_id',true)
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.subscription_periods p JOIN public.subscriptions s ON (s.tenant_id,s.id)=(p.tenant_id,p.subscription_id)
             WHERE (p.tenant_id,p.subscription_id,p.period)=(work_grants.tenant_id,work_grants.subscription_id,work_grants.period)
               AND p.closed_at IS NULL AND s.status<>'ended' AND s.plan_code=p.plan_code));

-- Work is granted in the open period of a subscription that has not ended: the database checks it on both sides of the API.
CREATE FUNCTION amc_acl.work_grant_open() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM public.subscription_periods p JOIN public.subscriptions s ON (s.tenant_id,s.id)=(p.tenant_id,p.subscription_id)
                WHERE (p.tenant_id,p.subscription_id,p.period)=(NEW.tenant_id,NEW.subscription_id,NEW.period)
                  AND p.closed_at IS NULL AND s.status<>'ended' AND s.plan_code=p.plan_code) THEN
   RAISE EXCEPTION 'Work is granted in the open period of a subscription that has not ended' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER work_grant_open BEFORE INSERT ON public.work_grants
 FOR EACH ROW EXECUTE FUNCTION amc_acl.work_grant_open();

CREATE FUNCTION amc_acl.work_grant_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Work grants are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.work_grant_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER work_grant_fixed BEFORE UPDATE OR DELETE ON public.work_grants
 FOR EACH ROW EXECUTE FUNCTION amc_acl.work_grant_fixed();

INSERT INTO amc_acl.billing_versions VALUES (1);
