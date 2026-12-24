-- Billing line version 3 (AD-59, part two: the trial of a subscription and the append-only credits ledger of one tenant),
-- an independent product-module line like the commercial module: the core sequence stays at 27. Shares
-- amc_acl.billing_versions -> [1, 2, 3]. PLACEHOLDER of the records rehearsal of run 119: the shape of part two, not
-- its final text — the real migration is written by the code agent. The trial keeps one column on the subscription
-- (written once at subscribe time, never updated) and the credits table takes inserts only: the owner of the table
-- writes through one SECURITY DEFINER function that holds the tenant's advisory lock, the runtime role reads.
-- Re-run only through the migration publisher.

ALTER TABLE public.subscriptions
 ADD COLUMN trial_end timestamptz,
 ADD CONSTRAINT subscriptions_trial_end CHECK (trial_end IS NULL OR trial_end > created_at);

CREATE OR REPLACE FUNCTION amc_acl.subscription_step() RETURNS trigger AS $$
BEGIN
  -- the fixed columns of 001 plus the trial end, which never moves after subscribe time
  IF NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.plan_code IS DISTINCT FROM OLD.plan_code
     OR NEW.status IS DISTINCT FROM OLD.status OR NEW.version IS DISTINCT FROM OLD.version
     OR NEW.author_id IS DISTINCT FROM OLD.author_id OR NEW.created_at IS DISTINCT FROM OLD.created_at
     OR NEW.ended_at IS DISTINCT FROM OLD.ended_at OR NEW.pending_plan IS DISTINCT FROM OLD.pending_plan
     OR NEW.trial_end IS DISTINCT FROM OLD.trial_end THEN
    RAISE EXCEPTION SQLSTATE '55000' USING MESSAGE = 'The subscription carries only its own writes';
  END IF;
  RETURN NEW;
END $$ LANGUAGE plpgsql;

CREATE TABLE public.billing_credits (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 kind varchar(8) NOT NULL CHECK (kind IN ('grant','use','expire')),
 amount_minor integer NOT NULL CHECK (amount_minor > 0),
 invoice_id varchar(36) REFERENCES public.billing_invoices(id),
 credit_id varchar(36) REFERENCES public.billing_credits(id),
 note varchar(160) NOT NULL DEFAULT '',
 expires_at timestamptz,
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_by varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 UNIQUE (tenant_id, id),
 UNIQUE (tenant_id, request_key),
 CHECK (kind <> 'grant' OR (invoice_id IS NULL AND credit_id IS NULL)),
 CHECK (kind <> 'use' OR (invoice_id IS NOT NULL AND credit_id IS NULL AND expires_at IS NULL)),
 CHECK (kind <> 'expire' OR (invoice_id IS NULL AND credit_id IS NOT NULL AND expires_at IS NULL))
);
ALTER TABLE public.billing_credits ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.billing_credits FORCE ROW LEVEL SECURITY;
CREATE POLICY billing_credit_owner_read ON public.billing_credits FOR SELECT TO CURRENT_USER USING (true);
CREATE POLICY billing_credit_owner_add ON public.billing_credits FOR INSERT TO CURRENT_USER WITH CHECK (true);

CREATE FUNCTION amc_acl.billing_credit_fixed() RETURNS trigger AS $$
BEGIN RAISE EXCEPTION SQLSTATE '55000' USING MESSAGE = 'The credits ledger takes inserts only'; END $$ LANGUAGE plpgsql;
CREATE TRIGGER billing_credit_fixed BEFORE UPDATE OR DELETE ON public.billing_credits
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_credit_fixed();

INSERT INTO amc_acl.billing_versions VALUES (3);
