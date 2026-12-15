-- Billing line version 3 (AD-59, part two: the trial, the proration preview and the credit ledger), an independent
-- product-module line like the commercial module: the core sequence stays at 27. Shares amc_acl.billing_versions ->
-- [1, 2, 3]. A subscription may start with a trial: period 1 then lasts trial_days, grants work under the limit of the
-- plan and gets no invoice; trial_end is written once when the subscription starts and is fixed afterwards (the column
-- grant of 001 already lists the updatable columns, so this one is never updated by the runtime role). Credits are the
-- tenant's append-only ledger: a grant carries a positive amount and an optional expiry, a use pays one open invoice of
-- the tenant, an expire writes off part of one grant; the balance is the grants not yet expired less the uses and the
-- expires and never goes below zero. The owner of the table writes through one SECURITY DEFINER function that holds the
-- writes of the tenant one at a time and replays a request key; the runtime role only reads the ledger. Re-run only
-- through the migration publisher.

-- The trial end is written once, when the subscription starts, and never moves afterwards.
ALTER TABLE public.subscriptions
 ADD COLUMN trial_end timestamptz,
 ADD CONSTRAINT subscriptions_trial CHECK (trial_end IS NULL OR trial_end > created_at);

-- The step of a subscription keeps one more column fixed: the trial end belongs to what is written once at the start.
CREATE OR REPLACE FUNCTION amc_acl.subscription_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.author_id IS DISTINCT FROM OLD.author_id
    OR NEW.created_at IS DISTINCT FROM OLD.created_at OR NEW.trial_end IS DISTINCT FROM OLD.trial_end
    OR NEW.version <> OLD.version + 1 THEN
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

-- One row of the credit ledger. The kind fixes the shape of the row: a grant carries no reference and may carry an
-- expiry, a use pays an invoice of the tenant and carries no expiry, an expire writes off one grant of the tenant and
-- carries no expiry. The request key is unique in the tenant, like every request key of the billing line: the same key
-- with the same content is the same row and is never written twice; with other content it is a conflict. Money is
-- integer minor units.
CREATE TABLE public.billing_credits (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 kind varchar(8) NOT NULL,
 amount_minor integer NOT NULL,
 invoice_id varchar(36) REFERENCES public.billing_invoices(id),
 credit_id varchar(36) REFERENCES public.billing_credits(id),
 note varchar(160) NOT NULL DEFAULT '',
 expires_at timestamptz,
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_by varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 CONSTRAINT uq_billing_credits UNIQUE (tenant_id, id),
 CONSTRAINT uq_billing_credits_request UNIQUE (tenant_id, request_key),
 CONSTRAINT billing_credits_kind CHECK (kind IN ('grant','use','expire')),
 CONSTRAINT billing_credits_amount CHECK (amount_minor > 0),
 CONSTRAINT billing_credits_grant CHECK (kind <> 'grant' OR (invoice_id IS NULL AND credit_id IS NULL)),
 CONSTRAINT billing_credits_use CHECK (kind <> 'use' OR (invoice_id IS NOT NULL AND credit_id IS NULL AND expires_at IS NULL)),
 CONSTRAINT billing_credits_expire CHECK (kind <> 'expire' OR (invoice_id IS NULL AND credit_id IS NOT NULL AND expires_at IS NULL))
);
CREATE INDEX ix_billing_credits_tenant ON public.billing_credits (tenant_id, created_at);

ALTER TABLE public.billing_credits ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.billing_credits FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.billing_credits FROM PUBLIC,amc_runtime;
GRANT SELECT ON public.billing_credits TO amc_runtime;
-- Staff of the tenant read its ledger. The scope is looked up in the membership, never taken from the row.
CREATE POLICY billing_credit_read ON public.billing_credits FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
-- The runtime role never writes a credit: it arrives only through the SECURITY DEFINER function below, as the owner,
-- whose reads and writes carry these two policies (the same pattern as the owner's grant of 002).
CREATE POLICY billing_credit_owner_read ON public.billing_credits FOR SELECT TO CURRENT_USER USING (true);
CREATE POLICY billing_credit_owner_add ON public.billing_credits FOR INSERT TO CURRENT_USER WITH CHECK (
 tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.authenticated_actor());

-- A credit is never updated nor deleted, by anyone.
CREATE FUNCTION amc_acl.billing_credit_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Credits are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_credit_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_credit_fixed BEFORE UPDATE OR DELETE ON public.billing_credits
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_credit_fixed();

-- A reference of a credit is a row of the same tenant: the invoice a use pays and the grant an expire writes off.
CREATE FUNCTION amc_acl.billing_credit_first() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.invoice_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM public.billing_invoices i
                                              WHERE (i.tenant_id,i.id)=(NEW.tenant_id,NEW.invoice_id)) THEN
   RAISE EXCEPTION 'The invoice of a credit is an invoice of its own tenant' USING ERRCODE='42501';
 END IF;
 IF NEW.credit_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM public.billing_credits c
                                              WHERE (c.tenant_id,c.id)=(NEW.tenant_id,NEW.credit_id)) THEN
   RAISE EXCEPTION 'The grant of an expire is a credit of its own tenant' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER billing_credit_first BEFORE INSERT ON public.billing_credits
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_credit_first();

-- Records one row of the ledger as an administrator or the owner, or returns the one the request key already made: the
-- same key with the same content writes nothing, with other content it is a conflict. The writes of one tenant run one at
-- a time until commit, the way the draft of an invoice is opened. A use pays the open invoices of the tenant in their
-- number order, in full, one after another, and never more than the invoice carries; an expire writes off no more than the
-- grant still carries; neither pushes the balance below zero. The route reads the row and audits only a new one.
CREATE FUNCTION amc_acl.credit_add(p_tenant varchar, p_kind varchar, p_amount integer, p_invoice varchar, p_credit varchar,
                                   p_expires timestamptz, p_key varchar, p_note varchar, p_actor varchar) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE prior public.billing_credits%ROWTYPE; held public.billing_invoices%ROWTYPE; grant_row public.billing_credits%ROWTYPE;
        v_balance bigint; v_now timestamptz; digest varchar(64);
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true)
    OR p_actor IS DISTINCT FROM current_setting('amc.user_id',true)
    OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator or the owner of the tenant records a credit' USING ERRCODE='42501';
 END IF;
 IF p_kind NOT IN ('grant','use','expire') OR p_amount <= 0 OR p_note IS NULL OR length(p_note) > 160
    OR (p_kind = 'grant' AND (p_invoice IS NOT NULL OR p_credit IS NOT NULL))
    OR (p_kind = 'use' AND (p_invoice IS NULL OR p_credit IS NOT NULL OR p_expires IS NOT NULL))
    OR (p_kind = 'expire' AND (p_invoice IS NOT NULL OR p_credit IS NULL OR p_expires IS NOT NULL)) THEN
   RAISE EXCEPTION 'A credit carries the shape of its kind, a positive amount and a note that fits' USING ERRCODE='42501';
 END IF;
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_tenant,42));
 v_now := clock_timestamp();
 SELECT * INTO prior FROM public.billing_credits WHERE tenant_id=p_tenant AND request_key=p_key;
 IF FOUND THEN
   IF prior.kind IS DISTINCT FROM p_kind OR prior.amount_minor IS DISTINCT FROM p_amount
      OR prior.invoice_id IS DISTINCT FROM p_invoice OR prior.credit_id IS DISTINCT FROM p_credit
      OR prior.expires_at IS DISTINCT FROM p_expires OR prior.note IS DISTINCT FROM p_note THEN
     RAISE EXCEPTION 'The request key was already used for other content' USING ERRCODE='23505';
   END IF;
   RETURN false;
 END IF;
 IF p_kind = 'grant' THEN
   IF p_expires IS NOT NULL AND p_expires <= v_now THEN
     RAISE EXCEPTION 'A grant expires after now' USING ERRCODE='42501';
   END IF;
 ELSIF p_kind = 'use' THEN
   SELECT * INTO held FROM public.billing_invoices WHERE tenant_id=p_tenant AND id=p_invoice;
   IF NOT FOUND OR held.status <> 'open' THEN
     RAISE EXCEPTION 'credit_invoice_open' USING ERRCODE='55000';
   END IF;
   IF EXISTS (SELECT 1 FROM public.billing_invoices i
              WHERE i.tenant_id=p_tenant AND i.status='open' AND i.number < held.number
                AND (SELECT coalesce(sum(c.amount_minor),0) FROM public.billing_credits c
                     WHERE c.tenant_id=p_tenant AND c.kind='use' AND c.invoice_id=i.id) <> i.total_minor) THEN
     RAISE EXCEPTION 'credit_order' USING ERRCODE='55000';
   END IF;
   IF (SELECT coalesce(sum(c.amount_minor),0) FROM public.billing_credits c
       WHERE c.tenant_id=p_tenant AND c.kind='use' AND c.invoice_id=held.id) + p_amount > held.total_minor THEN
     RAISE EXCEPTION 'credit_invoice' USING ERRCODE='55000';
   END IF;
 ELSE
   SELECT * INTO grant_row FROM public.billing_credits WHERE tenant_id=p_tenant AND id=p_credit;
   IF NOT FOUND OR grant_row.kind <> 'grant'
      OR p_amount > grant_row.amount_minor - (SELECT coalesce(sum(c.amount_minor),0) FROM public.billing_credits c
                                              WHERE c.tenant_id=p_tenant AND c.kind='expire' AND c.credit_id=grant_row.id) THEN
     RAISE EXCEPTION 'credit_expire' USING ERRCODE='55000';
   END IF;
 END IF;
 IF p_kind <> 'grant' THEN
   -- The balance: the grants not yet expired, less the uses and the expires.
   v_balance := (SELECT coalesce(sum(amount_minor),0) FROM public.billing_credits
                 WHERE tenant_id=p_tenant AND kind='grant' AND (expires_at IS NULL OR expires_at > v_now))
              - (SELECT coalesce(sum(amount_minor),0) FROM public.billing_credits WHERE tenant_id=p_tenant AND kind='use')
              - (SELECT coalesce(sum(amount_minor),0) FROM public.billing_credits WHERE tenant_id=p_tenant AND kind='expire');
   IF v_balance - p_amount < 0 THEN
     RAISE EXCEPTION 'credit_balance' USING ERRCODE='55000';
   END IF;
 END IF;
 digest := encode(pg_catalog.sha256(pg_catalog.convert_to(p_kind || ':' || p_amount::text || ':' || coalesce(p_invoice,'') || ':'
                                   || coalesce(p_credit,'') || ':' || coalesce(trunc(extract(epoch from p_expires))::text,'')
                                   || ':' || p_note,'UTF8')),'hex');
 INSERT INTO public.billing_credits (id,tenant_id,kind,amount_minor,invoice_id,credit_id,note,expires_at,request_key,request_digest,created_by,created_at)
 VALUES (pg_catalog.gen_random_uuid()::text,p_tenant,p_kind,p_amount,p_invoice,p_credit,p_note,p_expires,p_key,digest,p_actor,clock_timestamp());
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION amc_acl.credit_add(varchar,varchar,integer,varchar,varchar,timestamptz,varchar,varchar,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.credit_add(varchar,varchar,integer,varchar,varchar,timestamptz,varchar,varchar,varchar) TO amc_runtime;

INSERT INTO amc_acl.billing_versions VALUES (3);
