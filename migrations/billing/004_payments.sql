-- Billing line version 4 (AD-59, part three: the assumed gateway, payments, refunds and dunning), an independent
-- product-module line like the commercial module: the core sequence stays at 27. Shares amc_acl.billing_versions ->
-- [1, 2, 3, 4]. Money is integer minor units everywhere. A payment is written pending and decided in the same
-- transaction: the row itself carries the answer of the one assumed gateway (simulated_outcome, and the reference or
-- the failure that answer implies). covered(invoice) is the uses of credit on it plus its succeeded payments less
-- their recorded refunds; an open invoice is paid exactly when covered reaches total_minor, and a recorded refund
-- that makes it short opens it again. An invoice that carries a use of credit or a succeeded payment is never voided:
-- the rule the part-two route checked at the path is the law of the table now, kept by the trigger and, under the
-- advisory lock of the tenant, by invoice_void. A failed payment moves an active subscription to past_due at once and
-- opens a schedule of three attempts by the policy of the tenant (3, 7, 14 days by default); past_due still grants
-- work; a schedule that has run out freezes the subscription to unpaid, which pays again or is cancelled. A refund is
-- requested, then approved or rejected, then recorded. The runtime role only reads the four new tables: every write
-- goes through one SECURITY DEFINER function that holds the writes of the tenant one at a time and replays a request
-- key, like the ledger of 003. Re-run only through the migration publisher.

-- A subscription that owes is not a new kind of subscription: past_due is active with a debt and still grants work,
-- unpaid is frozen and only pays again or is cancelled. The status check of 001 widens; the functions of this migration
-- move the subscription as the owner of the table, whose reads and writes carry these two policies (the same pattern as
-- the owner's read of the periods in 002); the staff policies of 001 are unchanged.
ALTER TABLE public.subscriptions DROP CONSTRAINT subscriptions_status;
ALTER TABLE public.subscriptions
 ADD CONSTRAINT subscriptions_status CHECK (status IN ('active','canceled','ended','past_due','unpaid'));
CREATE POLICY subscription_owner_read ON public.subscriptions FOR SELECT TO CURRENT_USER USING (true);
CREATE POLICY subscription_owner_change ON public.subscriptions FOR UPDATE TO CURRENT_USER USING (true) WITH CHECK (true);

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

-- The step of a subscription learns the two states of a debt. A move to past_due, active or unpaid keeps the plan in
-- force and the waiting plan exactly as they are (a plan still waits for the next period of an active subscription, and
-- only an active subscription hands over to it); a move to cancelled keeps the plan in force and clears the waiting
-- plan, as before; every move is the next version. Field 10 of the sheet decides: the failure moves to past_due at once.
-- A subscription past due runs as an active one with a debt, so the plan that waits takes over at its next period too.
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
           OR (NEW.status = 'past_due' AND NEW.plan_code = OLD.plan_code
               AND NEW.pending_plan IS NOT DISTINCT FROM OLD.pending_plan AND NEW.ended_at IS NULL)
           OR (NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)) THEN
     RAISE EXCEPTION 'A plan waits for the next period before it takes over; an active subscription is cancelled before it ends' USING ERRCODE='42501';
   END IF;
 ELSIF OLD.status = 'past_due' THEN
   IF NOT ((NEW.status = 'active' AND NEW.plan_code = OLD.plan_code
            AND NEW.pending_plan IS NOT DISTINCT FROM OLD.pending_plan AND NEW.ended_at IS NULL)
           OR (NEW.status = 'unpaid' AND NEW.plan_code = OLD.plan_code
               AND NEW.pending_plan IS NOT DISTINCT FROM OLD.pending_plan AND NEW.ended_at IS NULL)
           OR (NEW.status = 'past_due' AND NEW.plan_code IS NOT DISTINCT FROM OLD.pending_plan AND NEW.pending_plan IS NULL
               AND NEW.plan_code IS DISTINCT FROM OLD.plan_code AND NEW.ended_at IS NULL)
           OR (NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)) THEN
     RAISE EXCEPTION 'A subscription that owes goes active or unpaid, or is cancelled' USING ERRCODE='42501';
   END IF;
 ELSIF OLD.status = 'unpaid' THEN
   IF NOT ((NEW.status = 'active' AND NEW.plan_code = OLD.plan_code
            AND NEW.pending_plan IS NOT DISTINCT FROM OLD.pending_plan AND NEW.ended_at IS NULL)
           OR (NEW.status = 'canceled' AND NEW.plan_code = OLD.plan_code AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)) THEN
     RAISE EXCEPTION 'An unpaid subscription pays again or is cancelled' USING ERRCODE='42501';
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
      OR (NEW.status = 'past_due' AND NEW.plan_code IS NOT DISTINCT FROM OLD.pending_plan AND NEW.pending_plan IS NULL AND NEW.ended_at IS NULL)
      OR NEW.status = 'ended') THEN
   RAISE EXCEPTION 'An editor does not decide the plan or the cancellation of a subscription' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;

-- An invoice carries paid_at once it is paid, and the status check gains paid. paid_at moves with the status of the
-- invoice; which moves exist is kept by its trigger, not by the column list.
ALTER TABLE public.billing_invoices
 ADD COLUMN paid_at timestamptz,
 ADD CONSTRAINT billing_invoices_paid CHECK ((status = 'paid') = (paid_at IS NOT NULL));
ALTER TABLE public.billing_invoices DROP CONSTRAINT billing_invoices_status;
ALTER TABLE public.billing_invoices
 ADD CONSTRAINT billing_invoices_status CHECK (status IN ('draft','open','void','paid'));
GRANT UPDATE (paid_at) ON public.billing_invoices TO amc_runtime;

-- One payment of one invoice, written pending and decided in the same transaction. Status, reference, failure and
-- decided_at are the only columns that ever move, and a decided row never moves again. The request key is unique in
-- the tenant, like every request key of the billing line: the same key with the same content is the same payment and
-- is never written twice; with other content it is a conflict.
CREATE TABLE public.billing_payments (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 invoice_id varchar(36) NOT NULL REFERENCES public.billing_invoices(id),
 amount_minor integer NOT NULL,
 status varchar(9) NOT NULL,
 simulated_outcome varchar(9) NOT NULL,
 gateway varchar(16) NOT NULL,
 reference varchar(80) NOT NULL DEFAULT '',
 failure varchar(40) NOT NULL DEFAULT '',
 note varchar(160) NOT NULL DEFAULT '',
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_by varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 decided_at timestamptz,
 CONSTRAINT uq_billing_payments UNIQUE (tenant_id, id),
 CONSTRAINT uq_billing_payments_request UNIQUE (tenant_id, request_key),
 CONSTRAINT billing_payments_amount CHECK (amount_minor > 0),
 CONSTRAINT billing_payments_status CHECK (status IN ('pending','succeeded','failed')),
 CONSTRAINT billing_payments_outcome CHECK (simulated_outcome IN ('succeeded','failed')),
 CONSTRAINT billing_payments_gateway CHECK (gateway = 'assumed'),
 CONSTRAINT billing_payments_digest CHECK (length(request_digest) = 64),
 CONSTRAINT billing_payment_decided CHECK ((status = 'pending') = (decided_at IS NULL))
);
CREATE INDEX ix_billing_payments_tenant ON public.billing_payments (tenant_id, created_at);

ALTER TABLE public.billing_payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.billing_payments FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.billing_payments FROM PUBLIC,amc_runtime;
GRANT SELECT ON public.billing_payments TO amc_runtime;
-- Staff of the tenant read its payments. The scope is looked up in the membership, never taken from the row.
CREATE POLICY billing_payment_read ON public.billing_payments FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
-- The runtime role never writes a payment: it arrives only through the SECURITY DEFINER functions below, as the owner,
-- whose reads and writes carry these three policies (the same pattern as the owner's grant of 002).
CREATE POLICY billing_payment_owner_read ON public.billing_payments FOR SELECT TO CURRENT_USER USING (true);
CREATE POLICY billing_payment_owner_add ON public.billing_payments FOR INSERT TO CURRENT_USER WITH CHECK (
 tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.authenticated_actor());
CREATE POLICY billing_payment_owner_change ON public.billing_payments FOR UPDATE TO CURRENT_USER USING (true) WITH CHECK (true);

-- A payment is a payment of an invoice of its own tenant.
CREATE FUNCTION amc_acl.billing_payment_first() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM public.billing_invoices i WHERE (i.tenant_id,i.id)=(NEW.tenant_id,NEW.invoice_id)) THEN
   RAISE EXCEPTION 'A payment belongs to an invoice of its own tenant' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_payment_first() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_payment_first BEFORE INSERT ON public.billing_payments
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_payment_first();

-- A pending payment is decided once: to succeeded with a reference and no failure, or to failed with a failure and no
-- reference. Everything but the decision is fixed, and a decided row never moves again.
CREATE FUNCTION amc_acl.billing_payment_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.invoice_id IS DISTINCT FROM OLD.invoice_id
    OR NEW.amount_minor IS DISTINCT FROM OLD.amount_minor OR NEW.simulated_outcome IS DISTINCT FROM OLD.simulated_outcome
    OR NEW.gateway IS DISTINCT FROM OLD.gateway OR NEW.note IS DISTINCT FROM OLD.note
    OR NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.request_digest IS DISTINCT FROM OLD.request_digest
    OR NEW.created_by IS DISTINCT FROM OLD.created_by OR NEW.created_at IS DISTINCT FROM OLD.created_at
    OR NOT (OLD.status = 'pending'
            AND ((NEW.status = 'succeeded' AND NEW.reference <> '' AND NEW.failure = '')
              OR (NEW.status = 'failed' AND NEW.reference = '' AND NEW.failure <> ''))) THEN
   RAISE EXCEPTION 'payment_state' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_payment_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_payment_step BEFORE UPDATE ON public.billing_payments
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_payment_step();

-- A payment is never deleted, by anyone.
CREATE FUNCTION amc_acl.billing_payment_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Payments are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_payment_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_payment_fixed BEFORE DELETE ON public.billing_payments
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_payment_fixed();

-- One refund of one payment. A refund is requested, then approved or rejected by the staff, then recorded with the
-- reference of the gateway; the version moves with every one of those steps and is how the route says when it read the
-- row. The request key is unique in the tenant, like every request key of the billing line.
CREATE TABLE public.billing_refunds (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 payment_id varchar(36) NOT NULL REFERENCES public.billing_payments(id),
 amount_minor integer NOT NULL,
 status varchar(9) NOT NULL,
 reason varchar(200) NOT NULL,
 version integer NOT NULL,
 request_key varchar(96),
 request_digest varchar(64) NOT NULL,
 record_reference varchar(80) NOT NULL DEFAULT '',
 created_by varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 decided_by varchar(36) REFERENCES public.users(id),
 decided_at timestamptz,
 recorded_at timestamptz,
 CONSTRAINT uq_billing_refunds UNIQUE (tenant_id, id),
 CONSTRAINT uq_billing_refunds_request UNIQUE (tenant_id, request_key),
 CONSTRAINT billing_refunds_amount CHECK (amount_minor > 0),
 CONSTRAINT billing_refunds_status CHECK (status IN ('requested','approved','rejected','recorded')),
 CONSTRAINT billing_refunds_reason CHECK (length(trim(reason)) > 0),
 CONSTRAINT billing_refunds_version CHECK (version > 0),
 CONSTRAINT billing_refunds_digest CHECK (length(request_digest) = 64),
 CONSTRAINT billing_refunds_decided CHECK ((status = 'requested') = (decided_at IS NULL)),
 CONSTRAINT billing_refunds_recorded CHECK ((status = 'recorded') = (recorded_at IS NOT NULL))
);
CREATE INDEX ix_billing_refunds_tenant ON public.billing_refunds (tenant_id, created_at);

ALTER TABLE public.billing_refunds ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.billing_refunds FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.billing_refunds FROM PUBLIC,amc_runtime;
GRANT SELECT ON public.billing_refunds TO amc_runtime;
-- Staff of the tenant read its refunds. The scope is looked up in the membership, never taken from the row.
CREATE POLICY billing_refund_read ON public.billing_refunds FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
-- The runtime role never writes a refund: it arrives only through the SECURITY DEFINER functions below, as the owner,
-- whose reads and writes carry these three policies (the same pattern as the owner's grant of 002).
CREATE POLICY billing_refund_owner_read ON public.billing_refunds FOR SELECT TO CURRENT_USER USING (true);
CREATE POLICY billing_refund_owner_add ON public.billing_refunds FOR INSERT TO CURRENT_USER WITH CHECK (
 tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.authenticated_actor());
CREATE POLICY billing_refund_owner_change ON public.billing_refunds FOR UPDATE TO CURRENT_USER USING (true) WITH CHECK (true);

-- A refund is a refund of a payment of its own tenant.
CREATE FUNCTION amc_acl.billing_refund_first() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM public.billing_payments p WHERE (p.tenant_id,p.id)=(NEW.tenant_id,NEW.payment_id)) THEN
   RAISE EXCEPTION 'A refund belongs to a payment of its own tenant' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_refund_first() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_refund_first BEFORE INSERT ON public.billing_refunds
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_refund_first();

-- A refund moves requested -> approved or rejected, then approved -> recorded, at its next version. Everything but the
-- status, the version and the decision columns is fixed; a rejected refund never moves again.
CREATE FUNCTION amc_acl.billing_refund_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.payment_id IS DISTINCT FROM OLD.payment_id
    OR NEW.amount_minor IS DISTINCT FROM OLD.amount_minor OR NEW.reason IS DISTINCT FROM OLD.reason
    OR NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.request_digest IS DISTINCT FROM OLD.request_digest
    OR NEW.created_by IS DISTINCT FROM OLD.created_by OR NEW.created_at IS DISTINCT FROM OLD.created_at
    OR NEW.version <> OLD.version + 1
    OR NOT ((OLD.status = 'requested' AND NEW.status IN ('approved','rejected'))
            OR (OLD.status = 'approved' AND NEW.status = 'recorded')) THEN
   RAISE EXCEPTION 'refund_state' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_refund_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_refund_step BEFORE UPDATE ON public.billing_refunds
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_refund_step();

-- A refund is never deleted, by anyone.
CREATE FUNCTION amc_acl.billing_refund_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Refunds are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_refund_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_refund_fixed BEFORE DELETE ON public.billing_refunds
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_refund_fixed();

-- One attempt of the schedule a failed payment opens: the schedule runs from the failure, three tries at the days of
-- the policy of the tenant, one row per try. Only the state, the outcome and the decision moment ever move; the pair
-- invoice and attempt number is unique in the tenant, so a schedule that opens again on the same invoice is numbered
-- after the last attempt it already carries.
CREATE TABLE public.billing_dunning_attempts (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 invoice_id varchar(36) NOT NULL REFERENCES public.billing_invoices(id),
 payment_id varchar(36) NOT NULL REFERENCES public.billing_payments(id),
 attempt_no integer NOT NULL,
 scheduled_for timestamptz NOT NULL,
 state varchar(9) NOT NULL,
 outcome varchar(7),
 created_at timestamptz NOT NULL,
 decided_at timestamptz,
 CONSTRAINT uq_billing_dunning_attempts UNIQUE (tenant_id, id),
 CONSTRAINT uq_billing_dunning_attempts_attempt UNIQUE (tenant_id, invoice_id, attempt_no),
 CONSTRAINT billing_dunning_attempts_no CHECK (attempt_no > 0),
 CONSTRAINT billing_dunning_attempts_state CHECK (state IN ('scheduled','done','stopped')),
 CONSTRAINT billing_dunning_attempts_outcome CHECK (outcome IN ('paid','failed')),
 CONSTRAINT billing_dunning_attempts_decided CHECK ((state = 'scheduled') = (decided_at IS NULL)),
 CONSTRAINT billing_dunning_attempts_done CHECK ((state = 'done') = (outcome IS NOT NULL))
);
CREATE INDEX ix_billing_dunning_attempts_tenant ON public.billing_dunning_attempts (tenant_id, created_at);

ALTER TABLE public.billing_dunning_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.billing_dunning_attempts FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.billing_dunning_attempts FROM PUBLIC,amc_runtime;
GRANT SELECT ON public.billing_dunning_attempts TO amc_runtime;
-- Staff of the tenant read its schedule. The scope is looked up in the membership, never taken from the row.
CREATE POLICY billing_dunning_attempt_read ON public.billing_dunning_attempts FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
-- The runtime role never writes an attempt: it arrives only through the SECURITY DEFINER functions below, as the owner,
-- whose reads and writes carry these three policies (the same pattern as the owner's grant of 002).
CREATE POLICY billing_dunning_attempt_owner_read ON public.billing_dunning_attempts FOR SELECT TO CURRENT_USER USING (true);
CREATE POLICY billing_dunning_attempt_owner_add ON public.billing_dunning_attempts FOR INSERT TO CURRENT_USER WITH CHECK (
 tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.authenticated_actor());
CREATE POLICY billing_dunning_attempt_owner_change ON public.billing_dunning_attempts FOR UPDATE TO CURRENT_USER USING (true) WITH CHECK (true);

-- An attempt belongs to an invoice and a payment of its own tenant.
CREATE FUNCTION amc_acl.billing_dunning_attempt_first() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM public.billing_invoices i WHERE (i.tenant_id,i.id)=(NEW.tenant_id,NEW.invoice_id))
    OR NOT EXISTS (SELECT 1 FROM public.billing_payments p WHERE (p.tenant_id,p.id)=(NEW.tenant_id,NEW.payment_id)) THEN
   RAISE EXCEPTION 'A dunning attempt belongs to an invoice and a payment of its own tenant' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_dunning_attempt_first() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_dunning_attempt_first BEFORE INSERT ON public.billing_dunning_attempts
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_dunning_attempt_first();

-- A scheduled attempt is decided once: to done with an outcome, or to stopped without one. Everything but the state,
-- the outcome and the decision moment is fixed.
CREATE FUNCTION amc_acl.billing_dunning_attempt_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.invoice_id IS DISTINCT FROM OLD.invoice_id
    OR NEW.payment_id IS DISTINCT FROM OLD.payment_id OR NEW.attempt_no IS DISTINCT FROM OLD.attempt_no
    OR NEW.scheduled_for IS DISTINCT FROM OLD.scheduled_for OR NEW.created_at IS DISTINCT FROM OLD.created_at
    OR NOT (OLD.state = 'scheduled'
            AND ((NEW.state = 'done' AND NEW.outcome IS NOT NULL)
              OR (NEW.state = 'stopped' AND NEW.outcome IS NULL))) THEN
   RAISE EXCEPTION 'dunning_state' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_dunning_attempt_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_dunning_attempt_step BEFORE UPDATE ON public.billing_dunning_attempts
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_dunning_attempt_step();

-- An attempt is never deleted, by anyone.
CREATE FUNCTION amc_acl.billing_dunning_attempt_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Dunning attempts are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_dunning_attempt_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_dunning_attempt_fixed BEFORE DELETE ON public.billing_dunning_attempts
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_dunning_attempt_fixed();

-- The dunning policy of one tenant: three growing spaces of days, each from 1 to 60, by which the tries of a schedule
-- follow the failure. The row is created once and changed only by its next version, and it is never deleted.
CREATE TABLE public.billing_dunning_policies (
 tenant_id varchar(36) PRIMARY KEY REFERENCES public.tenants(id),
 day_1 integer NOT NULL,
 day_2 integer NOT NULL,
 day_3 integer NOT NULL,
 version integer NOT NULL,
 updated_by varchar(36) NOT NULL REFERENCES public.users(id),
 updated_at timestamptz NOT NULL,
 CONSTRAINT billing_dunning_policies_day_1 CHECK (day_1 BETWEEN 1 AND 60),
 CONSTRAINT billing_dunning_policies_day_2 CHECK (day_2 BETWEEN 1 AND 60),
 CONSTRAINT billing_dunning_policies_day_3 CHECK (day_3 BETWEEN 1 AND 60),
 CONSTRAINT billing_dunning_policies_order CHECK (day_1 < day_2 AND day_2 < day_3),
 CONSTRAINT billing_dunning_policies_version CHECK (version > 0)
);

ALTER TABLE public.billing_dunning_policies ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.billing_dunning_policies FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.billing_dunning_policies FROM PUBLIC,amc_runtime;
GRANT SELECT ON public.billing_dunning_policies TO amc_runtime;
-- Staff of the tenant read its policy. The scope is looked up in the membership, never taken from the row.
CREATE POLICY billing_dunning_policy_read ON public.billing_dunning_policies FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
-- The runtime role never writes a policy: it arrives only through the SECURITY DEFINER function below, as the owner,
-- whose reads and writes carry these three policies (the same pattern as the owner's grant of 002).
CREATE POLICY billing_dunning_policy_owner_read ON public.billing_dunning_policies FOR SELECT TO CURRENT_USER USING (true);
CREATE POLICY billing_dunning_policy_owner_add ON public.billing_dunning_policies FOR INSERT TO CURRENT_USER WITH CHECK (
 tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.authenticated_actor());
CREATE POLICY billing_dunning_policy_owner_change ON public.billing_dunning_policies FOR UPDATE TO CURRENT_USER USING (true) WITH CHECK (true);

-- A policy is changed by its next version: the tenant is fixed, and the version moves by one with every change.
CREATE FUNCTION amc_acl.billing_dunning_policy_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.version <> OLD.version + 1 THEN
   RAISE EXCEPTION 'A policy is changed by its next version' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_dunning_policy_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_dunning_policy_step BEFORE UPDATE ON public.billing_dunning_policies
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_dunning_policy_step();

-- A policy is never deleted, by anyone.
CREATE FUNCTION amc_acl.billing_dunning_policy_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'A dunning policy is never deleted' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_dunning_policy_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_dunning_policy_fixed BEFORE DELETE ON public.billing_dunning_policies
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_dunning_policy_fixed();

-- The one formula of the whole line: what an invoice is covered by. The uses of credit on the invoice, plus each of its
-- succeeded payments less the refunds recorded on that payment. A plain helper, invoked by the functions below in the
-- name they already run under: not executable by the runtime role, and never by the public.
CREATE FUNCTION amc_acl.billing_covered(p_tenant varchar, p_invoice varchar) RETURNS integer
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 RETURN (SELECT coalesce(sum(c.amount_minor),0) FROM public.billing_credits c
         WHERE c.tenant_id=p_tenant AND c.kind='use' AND c.invoice_id=p_invoice)
      + (SELECT coalesce(sum(p.amount_minor - coalesce((SELECT sum(r.amount_minor) FROM public.billing_refunds r
                                                       WHERE (r.tenant_id,r.payment_id)=(p_tenant,p.id)
                                                         AND r.status='recorded'),0)),0)
         FROM public.billing_payments p
         WHERE p.tenant_id=p_tenant AND p.invoice_id=p_invoice AND p.status='succeeded');
END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_covered(varchar,varchar) FROM PUBLIC,amc_runtime;

-- Brings the subscription back in line with the invoices it still owes: a past_due subscription whose schedule has run
-- out on an open invoice is frozen to unpaid, and a past_due or unpaid subscription that no longer owes an open invoice
-- with attempts on it pays its way back to active. Called by the functions below after the moves that can change the
-- answer; it is not granted to the runtime role.
CREATE FUNCTION amc_acl.billing_reconcile(p_tenant varchar) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 UPDATE public.subscriptions SET status='unpaid', version=version + 1
  WHERE tenant_id=p_tenant AND status='past_due'
    AND EXISTS (SELECT 1 FROM public.billing_invoices i
                WHERE i.tenant_id=p_tenant AND i.status='open'
                  AND EXISTS (SELECT 1 FROM public.billing_dunning_attempts a
                              WHERE (a.tenant_id,a.invoice_id)=(p_tenant,i.id))
                  AND NOT EXISTS (SELECT 1 FROM public.billing_dunning_attempts a
                                  WHERE (a.tenant_id,a.invoice_id)=(p_tenant,i.id) AND a.state='scheduled'));
 UPDATE public.subscriptions SET status='active', version=version + 1
  WHERE tenant_id=p_tenant AND status IN ('past_due','unpaid')
    AND NOT EXISTS (SELECT 1 FROM public.billing_invoices i
                    WHERE i.tenant_id=p_tenant AND i.status='open'
                      AND EXISTS (SELECT 1 FROM public.billing_dunning_attempts a
                                  WHERE (a.tenant_id,a.invoice_id)=(p_tenant,i.id)));
END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_reconcile(varchar) FROM PUBLIC;

-- Records one payment of one invoice as an administrator or the owner, or returns the one the request key already
-- made: the same key with the same content writes nothing, with other content it is a conflict. The writes of one
-- tenant run one at a time until commit, the way the draft of an invoice is opened. The row is written pending and
-- decided here: a success pays what was due, makes the invoice paid once covered reaches its total and stops its
-- scheduled attempts; a failure moves an active subscription to past_due at once and opens the schedule of the tenant
-- (3, 7, 14 days where no policy says otherwise). The route reads the row and audits only a new one.
CREATE FUNCTION amc_acl.payment_add(p_tenant varchar, p_invoice varchar, p_amount integer, p_outcome varchar,
                                    p_reference varchar, p_failure varchar, p_key varchar, p_note varchar,
                                    p_now timestamptz, p_actor varchar) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE prior public.billing_payments%ROWTYPE; held public.billing_invoices%ROWTYPE;
        v_id varchar(36); digest varchar(64); v_day1 integer; v_day2 integer; v_day3 integer; v_base integer;
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true)
    OR p_actor IS DISTINCT FROM current_setting('amc.user_id',true)
    OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator or the owner of the tenant records a payment' USING ERRCODE='42501';
 END IF;
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_tenant,42));
 IF p_outcome IS NULL OR p_outcome NOT IN ('succeeded','failed') OR p_amount IS NULL OR p_amount <= 0
    OR p_note IS NULL OR length(p_note) > 160
    OR (p_outcome = 'succeeded' AND (coalesce(p_failure,'') <> '' OR coalesce(p_reference,'') = ''))
    OR (p_outcome = 'failed' AND (coalesce(p_reference,'') <> '' OR coalesce(p_failure,'') = '')) THEN
   RAISE EXCEPTION 'A payment carries the answer of the gateway' USING ERRCODE='42501';
 END IF;
 SELECT * INTO prior FROM public.billing_payments WHERE tenant_id=p_tenant AND request_key=p_key;
 IF FOUND THEN
   IF prior.invoice_id IS DISTINCT FROM p_invoice OR prior.amount_minor IS DISTINCT FROM p_amount
      OR prior.simulated_outcome IS DISTINCT FROM p_outcome OR prior.note IS DISTINCT FROM p_note THEN
     RAISE EXCEPTION 'The request key was already used for other content' USING ERRCODE='23505';
   END IF;
   RETURN false;
 END IF;
 SELECT * INTO held FROM public.billing_invoices WHERE tenant_id=p_tenant AND id=p_invoice FOR UPDATE;
 IF NOT FOUND THEN
   RAISE EXCEPTION 'The invoice is not part of this tenant' USING ERRCODE='42501';
 END IF;
 IF held.status = 'paid' THEN
   RAISE EXCEPTION 'payment_paid' USING ERRCODE='55000';
 END IF;
 IF held.status <> 'open' THEN
   RAISE EXCEPTION 'payment_invoice_open' USING ERRCODE='55000';
 END IF;
 IF p_amount > held.total_minor - amc_acl.billing_covered(p_tenant, p_invoice) THEN
   RAISE EXCEPTION 'payment_amount' USING ERRCODE='55000';
 END IF;
 digest := encode(pg_catalog.sha256(pg_catalog.convert_to(p_invoice || ':' || p_amount::text || ':' || p_outcome || ':'
                                   || p_note,'UTF8')),'hex');
 v_id := pg_catalog.gen_random_uuid()::text;
 INSERT INTO public.billing_payments (id,tenant_id,invoice_id,amount_minor,status,simulated_outcome,gateway,reference,failure,
                                      note,request_key,request_digest,created_by,created_at)
 VALUES (v_id,p_tenant,p_invoice,p_amount,'pending',p_outcome,'assumed',coalesce(p_reference,''),coalesce(p_failure,''),
         p_note,p_key,digest,p_actor,p_now);
 IF p_outcome = 'succeeded' THEN
   UPDATE public.billing_payments SET status='succeeded', reference=coalesce(p_reference,''), decided_at=p_now
    WHERE tenant_id=p_tenant AND id=v_id;
   IF amc_acl.billing_covered(p_tenant, p_invoice) >= held.total_minor THEN
     UPDATE public.billing_invoices SET status='paid', version=held.version + 1, paid_at=p_now
      WHERE tenant_id=p_tenant AND id=p_invoice;
     UPDATE public.billing_dunning_attempts SET state='stopped', decided_at=p_now
      WHERE tenant_id=p_tenant AND invoice_id=p_invoice AND state='scheduled';
   END IF;
   PERFORM amc_acl.billing_reconcile(p_tenant);
 ELSE
   UPDATE public.billing_payments SET status='failed', failure=coalesce(p_failure,''), decided_at=p_now
    WHERE tenant_id=p_tenant AND id=v_id;
   IF NOT EXISTS (SELECT 1 FROM public.billing_dunning_attempts a
                  WHERE a.tenant_id=p_tenant AND a.invoice_id=p_invoice AND a.state='scheduled') THEN
     SELECT day_1, day_2, day_3 INTO v_day1, v_day2, v_day3 FROM public.billing_dunning_policies WHERE tenant_id=p_tenant;
     IF NOT FOUND THEN v_day1 := 3; v_day2 := 7; v_day3 := 14; END IF;
     SELECT coalesce(max(attempt_no),0) INTO v_base FROM public.billing_dunning_attempts
      WHERE tenant_id=p_tenant AND invoice_id=p_invoice;
     INSERT INTO public.billing_dunning_attempts (id,tenant_id,invoice_id,payment_id,attempt_no,scheduled_for,state,created_at)
     VALUES (pg_catalog.gen_random_uuid()::text,p_tenant,p_invoice,v_id,v_base + 1,p_now + v_day1 * interval '1 day','scheduled',p_now),
            (pg_catalog.gen_random_uuid()::text,p_tenant,p_invoice,v_id,v_base + 2,p_now + v_day2 * interval '1 day','scheduled',p_now),
            (pg_catalog.gen_random_uuid()::text,p_tenant,p_invoice,v_id,v_base + 3,p_now + v_day3 * interval '1 day','scheduled',p_now);
   END IF;
   UPDATE public.subscriptions SET status='past_due', version=version + 1 WHERE tenant_id=p_tenant AND status='active';
 END IF;
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION amc_acl.payment_add(varchar,varchar,integer,varchar,varchar,varchar,varchar,varchar,timestamptz,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.payment_add(varchar,varchar,integer,varchar,varchar,varchar,varchar,varchar,timestamptz,varchar) TO amc_runtime;

-- Asks for the refund of one succeeded payment as an administrator or the owner, or returns the one the request key
-- already made: the same key with the same content writes nothing, with other content it is a conflict. The amount
-- never exceeds what the payment still carries once its approved and recorded refunds are taken; the rule is checked
-- again when the request is decided. The route reads the row and audits only a new one.
CREATE FUNCTION amc_acl.refund_add(p_tenant varchar, p_payment varchar, p_amount integer, p_reason varchar, p_key varchar,
                                   p_now timestamptz, p_actor varchar) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE prior public.billing_refunds%ROWTYPE; held public.billing_payments%ROWTYPE; digest varchar(64);
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true)
    OR p_actor IS DISTINCT FROM current_setting('amc.user_id',true)
    OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator or the owner of the tenant asks for a refund' USING ERRCODE='42501';
 END IF;
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_tenant,42));
 IF p_amount IS NULL OR p_amount <= 0 OR p_reason IS NULL OR length(trim(p_reason)) = 0 OR length(p_reason) > 200 THEN
   RAISE EXCEPTION 'A refund carries a positive amount and a reason that fits' USING ERRCODE='42501';
 END IF;
 SELECT * INTO prior FROM public.billing_refunds WHERE tenant_id=p_tenant AND request_key=p_key;
 IF FOUND THEN
   IF prior.payment_id IS DISTINCT FROM p_payment OR prior.amount_minor IS DISTINCT FROM p_amount
      OR prior.reason IS DISTINCT FROM p_reason THEN
     RAISE EXCEPTION 'The request key was already used for other content' USING ERRCODE='23505';
   END IF;
   RETURN false;
 END IF;
 SELECT * INTO held FROM public.billing_payments WHERE tenant_id=p_tenant AND id=p_payment FOR UPDATE;
 IF NOT FOUND THEN
   RAISE EXCEPTION 'The payment is not part of this tenant' USING ERRCODE='42501';
 END IF;
 IF held.status <> 'succeeded' THEN
   RAISE EXCEPTION 'refund_payment' USING ERRCODE='55000';
 END IF;
 IF p_amount > held.amount_minor - coalesce((SELECT sum(r.amount_minor) FROM public.billing_refunds r
                                             WHERE (r.tenant_id,r.payment_id)=(p_tenant,held.id)
                                               AND r.status IN ('approved','recorded')),0) THEN
   RAISE EXCEPTION 'refund_amount' USING ERRCODE='55000';
 END IF;
 digest := encode(pg_catalog.sha256(pg_catalog.convert_to(p_payment || ':' || p_amount::text || ':' || p_reason,'UTF8')),'hex');
 INSERT INTO public.billing_refunds (id,tenant_id,payment_id,amount_minor,status,reason,version,request_key,request_digest,
                                     created_by,created_at)
 VALUES (pg_catalog.gen_random_uuid()::text,p_tenant,p_payment,p_amount,'requested',p_reason,1,p_key,digest,p_actor,p_now);
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION amc_acl.refund_add(varchar,varchar,integer,varchar,varchar,timestamptz,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.refund_add(varchar,varchar,integer,varchar,varchar,timestamptz,varchar) TO amc_runtime;

-- Decides a requested refund as an administrator or the owner: approved, or rejected. A stale version or a refund that
-- is no longer requested is refused. An approval never lets the approved and recorded refunds of the payment go past
-- what the payment carries, so two requests approved together cannot overdraw it.
CREATE FUNCTION amc_acl.refund_decide(p_tenant varchar, p_refund varchar, p_decision varchar, p_note varchar,
                                      p_version integer, p_now timestamptz, p_actor varchar) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE held public.billing_refunds%ROWTYPE; held_payment public.billing_payments%ROWTYPE;
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true)
    OR p_actor IS DISTINCT FROM current_setting('amc.user_id',true)
    OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator or the owner of the tenant decides a refund' USING ERRCODE='42501';
 END IF;
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_tenant,42));
 IF p_decision IS NULL OR p_decision NOT IN ('approve','reject') OR p_note IS NULL OR length(p_note) > 160 THEN
   RAISE EXCEPTION 'A decision approves or rejects, with a note that fits' USING ERRCODE='42501';
 END IF;
 SELECT * INTO held FROM public.billing_refunds WHERE tenant_id=p_tenant AND id=p_refund FOR UPDATE;
 IF NOT FOUND THEN
   RAISE EXCEPTION 'The refund is not part of this tenant' USING ERRCODE='42501';
 END IF;
 IF p_version IS DISTINCT FROM held.version THEN
   RAISE EXCEPTION 'refund_version' USING ERRCODE='55000';
 END IF;
 IF held.status <> 'requested' THEN
   RAISE EXCEPTION 'refund_state' USING ERRCODE='55000';
 END IF;
 SELECT * INTO held_payment FROM public.billing_payments WHERE tenant_id=p_tenant AND id=held.payment_id;
 IF p_decision = 'approve'
    AND coalesce((SELECT sum(r.amount_minor) FROM public.billing_refunds r
                  WHERE (r.tenant_id,r.payment_id)=(p_tenant,held_payment.id)
                    AND r.status IN ('approved','recorded') AND r.id <> held.id),0) + held.amount_minor > held_payment.amount_minor THEN
   RAISE EXCEPTION 'refund_amount' USING ERRCODE='55000';
 END IF;
 UPDATE public.billing_refunds SET status=(CASE p_decision WHEN 'approve' THEN 'approved' ELSE 'rejected' END),
        decided_by=p_actor, decided_at=p_now, version=held.version + 1
  WHERE tenant_id=p_tenant AND id=held.id;
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION amc_acl.refund_decide(varchar,varchar,varchar,varchar,integer,timestamptz,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.refund_decide(varchar,varchar,varchar,varchar,integer,timestamptz,varchar) TO amc_runtime;

-- Records an approved refund with the reference of the gateway. A refund recorded on a payment of a paid invoice can
-- make the invoice short: then the invoice opens again, at its next version, with no paid_at — and no schedule opens
-- for it, and the subscription is left alone.
CREATE FUNCTION amc_acl.refund_record(p_tenant varchar, p_refund varchar, p_reference varchar, p_version integer,
                                      p_now timestamptz, p_actor varchar) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE held public.billing_refunds%ROWTYPE; held_payment public.billing_payments%ROWTYPE; held_invoice public.billing_invoices%ROWTYPE;
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true)
    OR p_actor IS DISTINCT FROM current_setting('amc.user_id',true)
    OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator or the owner of the tenant records a refund' USING ERRCODE='42501';
 END IF;
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_tenant,42));
 IF p_reference IS NULL OR length(trim(p_reference)) = 0 OR length(p_reference) > 80 THEN
   RAISE EXCEPTION 'A recorded refund names its reference' USING ERRCODE='42501';
 END IF;
 SELECT * INTO held FROM public.billing_refunds WHERE tenant_id=p_tenant AND id=p_refund FOR UPDATE;
 IF NOT FOUND THEN
   RAISE EXCEPTION 'The refund is not part of this tenant' USING ERRCODE='42501';
 END IF;
 IF p_version IS DISTINCT FROM held.version THEN
   RAISE EXCEPTION 'refund_version' USING ERRCODE='55000';
 END IF;
 IF held.status <> 'approved' THEN
   RAISE EXCEPTION 'refund_state' USING ERRCODE='55000';
 END IF;
 UPDATE public.billing_refunds SET status='recorded', recorded_at=p_now, record_reference=p_reference, version=held.version + 1
  WHERE tenant_id=p_tenant AND id=held.id;
 SELECT * INTO held_payment FROM public.billing_payments WHERE tenant_id=p_tenant AND id=held.payment_id;
 SELECT * INTO held_invoice FROM public.billing_invoices WHERE tenant_id=p_tenant AND id=held_payment.invoice_id FOR UPDATE;
 IF held_invoice.status = 'paid' AND amc_acl.billing_covered(p_tenant, held_invoice.id) < held_invoice.total_minor THEN
   UPDATE public.billing_invoices SET status='open', version=held_invoice.version + 1, paid_at=NULL
    WHERE tenant_id=p_tenant AND id=held_invoice.id;
 END IF;
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION amc_acl.refund_record(varchar,varchar,varchar,integer,timestamptz,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.refund_record(varchar,varchar,varchar,integer,timestamptz,varchar) TO amc_runtime;

-- Sets the dunning policy of the tenant, or creates it: the expected version is 0 where no row exists yet. The days
-- are three growing spaces, each from 1 to 60. True is returned when the row was created, false when it was changed.
CREATE FUNCTION amc_acl.dunning_policy_set(p_tenant varchar, p_day1 integer, p_day2 integer, p_day3 integer,
                                           p_version integer, p_now timestamptz, p_actor varchar) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE prior public.billing_dunning_policies%ROWTYPE;
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true)
    OR p_actor IS DISTINCT FROM current_setting('amc.user_id',true)
    OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator or the owner of the tenant sets the dunning policy' USING ERRCODE='42501';
 END IF;
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_tenant,42));
 IF p_day1 IS NULL OR p_day2 IS NULL OR p_day3 IS NULL OR p_day1 NOT BETWEEN 1 AND 60 OR p_day2 NOT BETWEEN 1 AND 60
    OR p_day3 NOT BETWEEN 1 AND 60 OR p_day1 >= p_day2 OR p_day2 >= p_day3 THEN
   RAISE EXCEPTION 'Three growing spaces of days, each from 1 to 60' USING ERRCODE='42501';
 END IF;
 SELECT * INTO prior FROM public.billing_dunning_policies WHERE tenant_id=p_tenant;
 IF FOUND THEN
   IF p_version IS DISTINCT FROM prior.version THEN
     RAISE EXCEPTION 'policy_version' USING ERRCODE='55000';
   END IF;
   UPDATE public.billing_dunning_policies SET day_1=p_day1, day_2=p_day2, day_3=p_day3, version=prior.version + 1,
          updated_by=p_actor, updated_at=p_now
    WHERE tenant_id=p_tenant;
   RETURN false;
 END IF;
 IF p_version IS DISTINCT FROM 0 THEN
   RAISE EXCEPTION 'policy_version' USING ERRCODE='55000';
 END IF;
 INSERT INTO public.billing_dunning_policies (tenant_id,day_1,day_2,day_3,version,updated_by,updated_at)
 VALUES (p_tenant,p_day1,p_day2,p_day3,1,p_actor,p_now);
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION amc_acl.dunning_policy_set(varchar,integer,integer,integer,integer,timestamptz,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.dunning_policy_set(varchar,integer,integer,integer,integer,timestamptz,varchar) TO amc_runtime;

-- Runs every scheduled attempt of the tenant that has come due, by the clock of the server, with one answer of the
-- gateway for all of them. A try that succeeds records one payment of what the invoice still owes, makes the invoice
-- paid once covered reaches its total, stops the other attempts of that invoice and pays the subscription back to
-- active; a try that fails is only written down. When the schedule has run out and the invoice is still open, the
-- subscription is frozen to unpaid after the run. The count returned is the number of attempts that were run.
CREATE FUNCTION amc_acl.dunning_run(p_tenant varchar, p_now timestamptz, p_outcome varchar, p_reference varchar,
                                    p_failure varchar, p_actor varchar) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE held public.billing_dunning_attempts%ROWTYPE; fresh public.billing_dunning_attempts%ROWTYPE;
        held_invoice public.billing_invoices%ROWTYPE; v_id varchar(36); v_due integer; v_ran integer;
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true)
    OR p_actor IS DISTINCT FROM current_setting('amc.user_id',true)
    OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator or the owner of the tenant runs the dunning schedule' USING ERRCODE='42501';
 END IF;
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_tenant,42));
 IF p_outcome IS NULL OR p_outcome NOT IN ('succeeded','failed')
    OR (p_outcome = 'succeeded' AND (coalesce(p_failure,'') <> '' OR coalesce(p_reference,'') = ''))
    OR (p_outcome = 'failed' AND (coalesce(p_reference,'') <> '' OR coalesce(p_failure,'') = '')) THEN
   RAISE EXCEPTION 'A payment carries the answer of the gateway' USING ERRCODE='42501';
 END IF;
 v_ran := 0;
 FOR held IN SELECT * FROM public.billing_dunning_attempts
             WHERE tenant_id=p_tenant AND state='scheduled' AND scheduled_for <= p_now
             ORDER BY scheduled_for, invoice_id, attempt_no LOOP
   -- The rows of the loop were read before the stops this run makes, so each attempt is read again under its lock:
   -- one stopped already (its invoice was paid by an earlier attempt of the same run) is not run again.
   SELECT * INTO fresh FROM public.billing_dunning_attempts WHERE tenant_id=p_tenant AND id=held.id FOR UPDATE;
   IF NOT FOUND OR fresh.state <> 'scheduled' THEN CONTINUE; END IF;
   held := fresh;
   SELECT * INTO held_invoice FROM public.billing_invoices WHERE tenant_id=p_tenant AND id=held.invoice_id FOR UPDATE;
   IF NOT FOUND OR held_invoice.status <> 'open' THEN
     UPDATE public.billing_dunning_attempts SET state='stopped', decided_at=p_now
      WHERE tenant_id=p_tenant AND id=held.id;
   ELSIF p_outcome = 'succeeded' THEN
     v_due := held_invoice.total_minor - amc_acl.billing_covered(p_tenant, held_invoice.id);
     v_id := pg_catalog.gen_random_uuid()::text;
     INSERT INTO public.billing_payments (id,tenant_id,invoice_id,amount_minor,status,simulated_outcome,gateway,reference,failure,
                                          note,request_key,request_digest,created_by,created_at,decided_at)
     VALUES (v_id,p_tenant,held_invoice.id,v_due,'succeeded','succeeded','assumed',p_reference || ':' || held.attempt_no::text,'',
             'dunning','dunning:' || held.id,repeat('0',64),p_actor,p_now,p_now);
     UPDATE public.billing_dunning_attempts SET state='done', outcome='paid', decided_at=p_now
      WHERE tenant_id=p_tenant AND id=held.id;
     IF amc_acl.billing_covered(p_tenant, held_invoice.id) >= held_invoice.total_minor THEN
       UPDATE public.billing_invoices SET status='paid', version=held_invoice.version + 1, paid_at=p_now
        WHERE tenant_id=p_tenant AND id=held_invoice.id;
       UPDATE public.billing_dunning_attempts SET state='stopped', decided_at=p_now
        WHERE tenant_id=p_tenant AND invoice_id=held_invoice.id AND state='scheduled';
     END IF;
     PERFORM amc_acl.billing_reconcile(p_tenant);
     v_ran := v_ran + 1;
   ELSE
     UPDATE public.billing_dunning_attempts SET state='done', outcome='failed', decided_at=p_now
      WHERE tenant_id=p_tenant AND id=held.id;
     v_ran := v_ran + 1;
   END IF;
 END LOOP;
 PERFORM amc_acl.billing_reconcile(p_tenant);
 RETURN v_ran;
END $$;
REVOKE ALL ON FUNCTION amc_acl.dunning_run(varchar,timestamptz,varchar,varchar,varchar,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.dunning_run(varchar,timestamptz,varchar,varchar,varchar,varchar) TO amc_runtime;

-- The step of an invoice keeps the moves of 002 and learns the three of part three: open -> paid once the invoice is
-- covered, paid -> open once a recorded refund made it short, and the rule that an invoice carrying a use of credit or
-- a succeeded payment is never voided — the law the part-two route only checked at the path, now decided here for raw
-- SQL too. The function runs as the owner of the tables so that it can read the covered formula of the ledger and the
-- payments from a runtime session as well.
CREATE OR REPLACE FUNCTION amc_acl.billing_invoice_step() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE t_name varchar(80); t_rate integer;
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.period_id IS DISTINCT FROM OLD.period_id
    OR NEW.number IS DISTINCT FROM OLD.number OR NEW.created_at IS DISTINCT FROM OLD.created_at OR NEW.version <> OLD.version + 1 THEN
   RAISE EXCEPTION 'The period and the number of an invoice are fixed; a move is the next version' USING ERRCODE='55000';
 END IF;
 IF amc_acl.member_role(NEW.tenant_id) = 'editor' THEN
   RAISE EXCEPTION 'An editor does not issue or void an invoice' USING ERRCODE='42501';
 END IF;
 IF OLD.status = 'draft' THEN
   -- The law holds for raw SQL too: the snapshot must be the rate in force at the moment written into issued_at, read
   -- again here by whoever runs the statement; no row means rate 0 under the default name.
   t_name := 'Chưa có tỷ lệ thuế'; t_rate := 0;
   SELECT name, rate_per_mille INTO t_name, t_rate FROM public.billing_tax_rates
    WHERE tenant_id=NEW.tenant_id AND effective_from <= NEW.issued_at ORDER BY effective_from DESC LIMIT 1;
   IF NOT FOUND THEN t_name := 'Chưa có tỷ lệ thuế'; t_rate := 0; END IF;
   IF NOT (NEW.status = 'open' AND NEW.issued_at IS NOT NULL
           AND NEW.issued_by IS NOT DISTINCT FROM current_setting('amc.user_id',true)
           AND NEW.tax_name IS NOT DISTINCT FROM t_name AND NEW.tax_rate_per_mille IS NOT DISTINCT FROM t_rate
           AND NEW.tax_rate_per_mille BETWEEN 0 AND 1000
           AND NEW.tax_minor = (NEW.subtotal_minor::bigint * NEW.tax_rate_per_mille * 2 + 1000) / 2000
           AND NEW.total_minor = NEW.subtotal_minor + NEW.tax_minor
           AND NEW.subtotal_minor = OLD.subtotal_minor
           AND NEW.voided_at IS NULL AND NEW.void_reason IS NULL) THEN
     RAISE EXCEPTION 'Issuing records the tax in force at the moment of issuing, by the user of the session, and nothing else moves' USING ERRCODE='42501';
   END IF;
 ELSIF OLD.status = 'open' THEN
   IF NEW.status = 'void' THEN
     IF NOT (NEW.voided_at IS NOT NULL AND length(trim(NEW.void_reason)) > 0
             AND NEW.subtotal_minor = OLD.subtotal_minor AND NEW.issued_at = OLD.issued_at AND NEW.issued_by = OLD.issued_by
             AND NEW.tax_name = OLD.tax_name AND NEW.tax_rate_per_mille = OLD.tax_rate_per_mille
             AND NEW.tax_minor = OLD.tax_minor AND NEW.total_minor = OLD.total_minor) THEN
       RAISE EXCEPTION 'A voided invoice keeps what was issued and names its reason' USING ERRCODE='42501';
     END IF;
     IF EXISTS (SELECT 1 FROM public.billing_credits c WHERE c.tenant_id=NEW.tenant_id AND c.kind='use' AND c.invoice_id=NEW.id)
        OR EXISTS (SELECT 1 FROM public.billing_payments p WHERE p.tenant_id=NEW.tenant_id AND p.invoice_id=NEW.id
                     AND p.status='succeeded') THEN
       RAISE EXCEPTION 'invoice_void_covered' USING ERRCODE='55000';
     END IF;
   ELSIF NEW.status = 'paid' THEN
     IF NOT (NEW.paid_at IS NOT NULL AND NEW.voided_at IS NULL AND NEW.void_reason IS NULL
             AND NEW.subtotal_minor = OLD.subtotal_minor AND NEW.issued_at = OLD.issued_at AND NEW.issued_by = OLD.issued_by
             AND NEW.tax_name = OLD.tax_name AND NEW.tax_rate_per_mille = OLD.tax_rate_per_mille
             AND NEW.tax_minor = OLD.tax_minor AND NEW.total_minor = OLD.total_minor) THEN
       RAISE EXCEPTION 'An invoice is paid without anything else moving on it' USING ERRCODE='42501';
     END IF;
     IF amc_acl.billing_covered(NEW.tenant_id, NEW.id) < NEW.total_minor THEN
       RAISE EXCEPTION 'invoice_uncovered' USING ERRCODE='55000';
     END IF;
   ELSE
     RAISE EXCEPTION 'An open invoice is paid once it is covered, or voided with its reason' USING ERRCODE='42501';
   END IF;
 ELSIF OLD.status = 'paid' THEN
   IF NOT (NEW.status = 'open' AND NEW.paid_at IS NULL AND NEW.voided_at IS NULL AND NEW.void_reason IS NULL
           AND NEW.subtotal_minor = OLD.subtotal_minor AND NEW.issued_at = OLD.issued_at AND NEW.issued_by = OLD.issued_by
           AND NEW.tax_name = OLD.tax_name AND NEW.tax_rate_per_mille = OLD.tax_rate_per_mille
           AND NEW.tax_minor = OLD.tax_minor AND NEW.total_minor = OLD.total_minor) THEN
     RAISE EXCEPTION 'A paid invoice reopens only when a recorded refund made it short' USING ERRCODE='42501';
   END IF;
   IF amc_acl.billing_covered(NEW.tenant_id, NEW.id) >= NEW.total_minor THEN
     RAISE EXCEPTION 'invoice_covered' USING ERRCODE='55000';
   END IF;
 ELSE
   RAISE EXCEPTION 'A voided invoice stays void' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;

-- Voids an open invoice with its reason, at its next version — as 002 wrote it, with the rule of part three decided
-- here under the advisory lock of the tenant, before the row is even read: a void would take a use of credit or a
-- succeeded payment away, so the invoice keeps them and stays open. A void also stops the scheduled attempts of the
-- invoice and brings the subscription back in line with what it still owes.
CREATE OR REPLACE FUNCTION amc_acl.invoice_void(p_tenant varchar, p_invoice varchar, p_version integer, p_reason varchar,
                                                p_actor varchar) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE held public.billing_invoices%ROWTYPE;
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true)
    OR p_actor IS DISTINCT FROM current_setting('amc.user_id',true)
    OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator or the owner of the tenant voids an invoice' USING ERRCODE='42501';
 END IF;
 IF length(trim(p_reason)) = 0 THEN
   RAISE EXCEPTION 'A voided invoice names its reason' USING ERRCODE='42501';
 END IF;
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_tenant,42));
 SELECT * INTO held FROM public.billing_invoices WHERE tenant_id=p_tenant AND id=p_invoice FOR UPDATE;
 IF NOT FOUND THEN
   RAISE EXCEPTION 'The invoice is not part of this tenant' USING ERRCODE='42501';
 END IF;
 IF p_version IS DISTINCT FROM held.version THEN
   RAISE EXCEPTION 'The invoice changed since it was read' USING ERRCODE='55000';
 END IF;
 IF held.status <> 'open' THEN
   RAISE EXCEPTION 'Only an open invoice is voided' USING ERRCODE='55000';
 END IF;
 IF EXISTS (SELECT 1 FROM public.billing_credits c WHERE c.tenant_id=p_tenant AND c.kind='use' AND c.invoice_id=p_invoice)
    OR EXISTS (SELECT 1 FROM public.billing_payments p WHERE p.tenant_id=p_tenant AND p.invoice_id=p_invoice
                 AND p.status='succeeded') THEN
   RAISE EXCEPTION 'invoice_void_covered' USING ERRCODE='55000';
 END IF;
 UPDATE public.billing_invoices SET status='void', version=held.version + 1, voided_at=clock_timestamp(), void_reason=p_reason
  WHERE tenant_id=p_tenant AND id=p_invoice;
 UPDATE public.billing_dunning_attempts SET state='stopped', decided_at=clock_timestamp()
  WHERE tenant_id=p_tenant AND invoice_id=p_invoice AND state='scheduled';
 PERFORM amc_acl.billing_reconcile(p_tenant);
END $$;
REVOKE ALL ON FUNCTION amc_acl.invoice_void(varchar,varchar,integer,varchar,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.invoice_void(varchar,varchar,integer,varchar,varchar) TO amc_runtime;

INSERT INTO amc_acl.billing_versions VALUES (4);
