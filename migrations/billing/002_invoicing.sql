-- Billing line version 2 (AD-59, part one: assumed prices, invoices, tax as tenant data), an independent product-module line
-- like the commercial module: the core sequence stays at 27. Shares amc_acl.billing_versions -> [1, 2]. The catalogue gains
-- its assumed sandbox prices (integer minor units, seeded here; the label «giá giả định» is shown by the page of a later run).
-- Tax rates are tenant data and take inserts only: the rate in force at a moment is the row with the greatest
-- effective_from <= that moment, and no row means rate 0. Every open period of a subscription holds exactly one draft invoice
-- with one line for the price of the period. Issuing moves draft -> open, records the tax in force at that moment and the
-- three totals; voiding moves open -> void with a reason; nothing else changes on an issued invoice but its version. Money is
-- integer minor units everywhere and the tax is rounded half up in integers. Re-run only through the migration publisher.

-- The catalogue is the reference data of 001, whose policy is not forced on the owner of the table so that this migration
-- keeps the rows; PostgreSQL holds no trigger on it (the runtime role keeps SELECT only, so the catalogue stays fixed for the
-- application), and the SQLite guard billing_plan_fixed keeps forbidding price changes from the application.
ALTER TABLE public.billing_plans
 ADD COLUMN price_minor integer NOT NULL DEFAULT 0 CHECK (price_minor >= 0),
 ADD COLUMN price_kind varchar(16) NOT NULL DEFAULT 'assumed' CHECK (price_kind = 'assumed');
UPDATE public.billing_plans SET price_minor = 199000 WHERE code = 'sandbox-starter';
UPDATE public.billing_plans SET price_minor = 799000 WHERE code = 'sandbox-team';
UPDATE public.billing_plans SET price_minor = 2990000 WHERE code = 'sandbox-scale';

-- Tax rates are data of one tenant, named and entered by its administrators: a percentage in per mille, in force from a
-- moment. The request key is unique in the tenant, like the request key of a work grant: the same key with the same content
-- is the same rate and is never written twice; with other content it is a conflict. Rates take inserts only.
CREATE TABLE public.billing_tax_rates (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 name varchar(80) NOT NULL,
 rate_per_mille integer NOT NULL,
 effective_from timestamptz NOT NULL,
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 created_by varchar(36) NOT NULL REFERENCES public.users(id),
 CONSTRAINT uq_billing_tax_rates_key UNIQUE (tenant_id, request_key),
 CONSTRAINT uq_billing_tax_rates_effective UNIQUE (tenant_id, effective_from),
 CONSTRAINT billing_tax_rates_named CHECK (length(trim(name)) > 0),
 CONSTRAINT billing_tax_rates_rate CHECK (rate_per_mille BETWEEN 0 AND 1000),
 CONSTRAINT billing_tax_rates_digest CHECK (length(request_digest) = 64)
);
CREATE INDEX ix_billing_tax_rates_tenant ON public.billing_tax_rates (tenant_id, effective_from);

ALTER TABLE public.billing_tax_rates ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.billing_tax_rates FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.billing_tax_rates FROM PUBLIC,amc_runtime;
GRANT SELECT ON public.billing_tax_rates TO amc_runtime;
-- Staff of the tenant read its rates. The scope is looked up in the membership, never taken from the row.
CREATE POLICY billing_tax_rate_read ON public.billing_tax_rates FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
-- The runtime role never writes a rate: it arrives only through the SECURITY DEFINER function below, as the owner, whose
-- reads and writes carry these two policies (the same pattern as the owner's grant of 017).
CREATE POLICY billing_tax_rate_owner_read ON public.billing_tax_rates FOR SELECT TO CURRENT_USER USING (true);
CREATE POLICY billing_tax_rate_owner_add ON public.billing_tax_rates FOR INSERT TO CURRENT_USER WITH CHECK (
 tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.authenticated_actor());

-- One invoice per period of the subscription. The number is given when the draft is created, the greatest number of the
-- tenant plus one, computed inside the function that holds the row of the subscription. Issuing records the tax in force at
-- that moment and the three totals; voiding records the reason; nothing else moves but the version.
CREATE TABLE public.billing_invoices (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 period_id varchar(36) NOT NULL REFERENCES public.subscription_periods(id),
 number integer NOT NULL,
 status varchar(12) NOT NULL DEFAULT 'draft',
 version integer NOT NULL DEFAULT 1,
 subtotal_minor integer NOT NULL DEFAULT 0,
 tax_name varchar(80),
 tax_rate_per_mille integer,
 tax_minor integer,
 total_minor integer,
 issued_at timestamptz,
 issued_by varchar(36) REFERENCES public.users(id),
 voided_at timestamptz,
 void_reason varchar(200),
 created_at timestamptz NOT NULL,
 CONSTRAINT uq_billing_invoices_period UNIQUE (tenant_id, period_id),
 CONSTRAINT uq_billing_invoices_number UNIQUE (tenant_id, number),
 CONSTRAINT billing_invoices_status CHECK (status IN ('draft','open','void')),
 CONSTRAINT billing_invoices_version CHECK (version > 0),
 CONSTRAINT billing_invoices_number CHECK (number > 0),
 CONSTRAINT billing_invoices_subtotal CHECK (subtotal_minor >= 0),
 CONSTRAINT billing_invoices_tax CHECK (tax_rate_per_mille IS NULL OR tax_rate_per_mille BETWEEN 0 AND 1000),
 CONSTRAINT billing_invoices_named CHECK (tax_name IS NULL OR length(trim(tax_name)) > 0),
 CONSTRAINT billing_invoices_total CHECK (total_minor IS NULL OR total_minor = subtotal_minor + tax_minor),
 CONSTRAINT billing_invoices_reason CHECK (void_reason IS NULL OR length(trim(void_reason)) > 0),
 CONSTRAINT billing_invoices_shape CHECK ((status = 'draft') = (issued_at IS NULL AND issued_by IS NULL AND tax_name IS NULL
                                              AND tax_rate_per_mille IS NULL AND tax_minor IS NULL AND total_minor IS NULL)),
 CONSTRAINT billing_invoices_voided CHECK ((status = 'void') = (voided_at IS NOT NULL AND void_reason IS NOT NULL))
);
CREATE INDEX ix_billing_invoices_tenant ON public.billing_invoices (tenant_id, number);

ALTER TABLE public.billing_invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.billing_invoices FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.billing_invoices FROM PUBLIC,amc_runtime;
GRANT SELECT ON public.billing_invoices TO amc_runtime;
-- Only the state machine may move an invoice; which moves exist is kept by its trigger, not by the column list.
GRANT UPDATE (status, version, subtotal_minor, tax_name, tax_rate_per_mille, tax_minor, total_minor, issued_at, issued_by,
              voided_at, void_reason) ON public.billing_invoices TO amc_runtime;
-- Staff of the tenant read its invoices; the draft of a period is opened for every reader, so a reader passes here too.
CREATE POLICY billing_invoice_read ON public.billing_invoices FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
-- Only an administrator or the owner issues or voids; an editor is refused by the policy, the API refuses the same way.
CREATE POLICY billing_invoice_change ON public.billing_invoices FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('admin','owner'));
-- The owner writes the drafts and their moves through the SECURITY DEFINER functions below.
CREATE POLICY billing_invoice_owner_read ON public.billing_invoices FOR SELECT TO CURRENT_USER USING (true);
CREATE POLICY billing_invoice_owner_add ON public.billing_invoices FOR INSERT TO CURRENT_USER WITH CHECK (
 tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.authenticated_actor());
CREATE POLICY billing_invoice_owner_change ON public.billing_invoices FOR UPDATE TO CURRENT_USER
 USING (tenant_id=current_setting('amc.tenant_id',true))
 WITH CHECK (tenant_id=current_setting('amc.tenant_id',true));

-- One row per kind of line, written when the draft is opened, and never changed nor deleted.
CREATE TABLE public.billing_invoice_lines (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 invoice_id varchar(36) NOT NULL REFERENCES public.billing_invoices(id),
 kind varchar(20) NOT NULL,
 label varchar(120) NOT NULL,
 quantity integer NOT NULL,
 unit_amount_minor integer NOT NULL,
 amount_minor integer NOT NULL,
 period_start timestamptz NOT NULL,
 period_end timestamptz NOT NULL,
 created_at timestamptz NOT NULL,
 CONSTRAINT uq_billing_invoice_lines UNIQUE (invoice_id, kind),
 CONSTRAINT billing_invoice_lines_kind CHECK (kind = 'period_price'),
 CONSTRAINT billing_invoice_lines_count CHECK (quantity = 1),
 CONSTRAINT billing_invoice_lines_amount CHECK (amount_minor = unit_amount_minor * quantity AND amount_minor >= 0),
 CONSTRAINT billing_invoice_lines_order CHECK (period_end > period_start),
 CONSTRAINT billing_invoice_lines_label CHECK (length(trim(label)) > 0)
);
CREATE INDEX ix_billing_invoice_lines_invoice ON public.billing_invoice_lines (tenant_id, invoice_id);

ALTER TABLE public.billing_invoice_lines ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.billing_invoice_lines FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.billing_invoice_lines FROM PUBLIC,amc_runtime;
GRANT SELECT ON public.billing_invoice_lines TO amc_runtime;
-- A line is read by whoever reads its invoice; the policy of the invoice narrows the lookup.
CREATE POLICY billing_invoice_line_read ON public.billing_invoice_lines FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.billing_invoices i
         WHERE (i.tenant_id,i.id)=(billing_invoice_lines.tenant_id,billing_invoice_lines.invoice_id)));
CREATE POLICY billing_invoice_line_owner_read ON public.billing_invoice_lines FOR SELECT TO CURRENT_USER USING (true);
CREATE POLICY billing_invoice_line_owner_add ON public.billing_invoice_lines FOR INSERT TO CURRENT_USER WITH CHECK (
 tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.authenticated_actor());

-- The functions read the periods of 001 as their owner, so the owner carries a read of that table; the runtime role gains
-- nothing.
CREATE POLICY subscription_period_owner_read ON public.subscription_periods FOR SELECT TO CURRENT_USER USING (true);

-- A tax rate is never updated nor deleted, by anyone.
CREATE FUNCTION amc_acl.billing_tax_rate_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Tax rates are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_tax_rate_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_tax_rate_fixed BEFORE UPDATE OR DELETE ON public.billing_tax_rates
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_tax_rate_fixed();

-- An invoice line is never updated nor deleted, by anyone.
CREATE FUNCTION amc_acl.billing_invoice_line_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Invoice lines are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_invoice_line_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER billing_invoice_line_fixed BEFORE UPDATE OR DELETE ON public.billing_invoice_lines
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_invoice_line_fixed();

-- A line is one unit at the price of the period of a draft whose subtotal is exactly that price.
CREATE FUNCTION amc_acl.billing_invoice_line_first() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE invoice public.billing_invoices%ROWTYPE;
BEGIN
 IF NEW.kind <> 'period_price' OR NEW.quantity <> 1 OR NEW.amount_minor <> NEW.unit_amount_minor * NEW.quantity
    OR NEW.amount_minor < 0 OR NEW.period_end <= NEW.period_start THEN
   RAISE EXCEPTION 'A line is one unit at the price of the period' USING ERRCODE='42501';
 END IF;
 SELECT * INTO invoice FROM public.billing_invoices WHERE (tenant_id,id)=(NEW.tenant_id,NEW.invoice_id);
 IF NOT FOUND OR invoice.status <> 'draft' OR invoice.subtotal_minor <> NEW.amount_minor THEN
   RAISE EXCEPTION 'The line of a draft is the subtotal of that draft' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER billing_invoice_line_first BEFORE INSERT ON public.billing_invoice_lines
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_invoice_line_first();

-- An invoice starts as a draft of a period of its own tenant, at version 1, with its subtotal and no totals.
CREATE FUNCTION amc_acl.billing_invoice_first() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.status <> 'draft' OR NEW.version <> 1 OR NEW.number < 1 OR NEW.subtotal_minor < 0
    OR NEW.issued_at IS NOT NULL OR NEW.issued_by IS NOT NULL OR NEW.voided_at IS NOT NULL OR NEW.void_reason IS NOT NULL
    OR NEW.tax_name IS NOT NULL OR NEW.tax_rate_per_mille IS NOT NULL OR NEW.tax_minor IS NOT NULL OR NEW.total_minor IS NOT NULL THEN
   RAISE EXCEPTION 'An invoice starts as a draft, at version 1, with its subtotal and no totals' USING ERRCODE='42501';
 END IF;
 IF NOT EXISTS (SELECT 1 FROM public.subscription_periods p WHERE (p.tenant_id,p.id)=(NEW.tenant_id,NEW.period_id)) THEN
   RAISE EXCEPTION 'An invoice belongs to a period of its own tenant' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER billing_invoice_first BEFORE INSERT ON public.billing_invoices
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_invoice_first();

-- An invoice moves draft -> open (the tax in force and the three totals are recorded) or open -> void (the reason is named)
-- and nothing else moves on it but the version. The arithmetic is integer arithmetic, half up at the invoice.
CREATE FUNCTION amc_acl.billing_invoice_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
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
   IF NOT (NEW.status = 'void' AND NEW.voided_at IS NOT NULL AND length(trim(NEW.void_reason)) > 0
           AND NEW.subtotal_minor = OLD.subtotal_minor AND NEW.issued_at = OLD.issued_at AND NEW.issued_by = OLD.issued_by
           AND NEW.tax_name = OLD.tax_name AND NEW.tax_rate_per_mille = OLD.tax_rate_per_mille
           AND NEW.tax_minor = OLD.tax_minor AND NEW.total_minor = OLD.total_minor) THEN
     RAISE EXCEPTION 'A voided invoice keeps what was issued and names its reason' USING ERRCODE='42501';
   END IF;
 ELSE
   RAISE EXCEPTION 'A voided invoice stays void' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER billing_invoice_step BEFORE UPDATE ON public.billing_invoices
 FOR EACH ROW EXECUTE FUNCTION amc_acl.billing_invoice_step();

-- Adds one tax rate of the tenant as an administrator or the owner, or returns the one the request key already made. The
-- replay is decided by the stored fields themselves; the digest kept beside them is computed from the epoch of the moment,
-- whose text does not depend on the zone of the session. A key sent again with other content is a conflict, a key sent
-- again with the same content writes nothing. The route reads the row and audits only a new one.
CREATE FUNCTION amc_acl.billing_tax_rate_add(p_tenant varchar, p_name varchar, p_rate integer, p_from timestamptz,
                                             p_key varchar, p_actor varchar) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE prior public.billing_tax_rates%ROWTYPE; digest varchar(64);
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true)
    OR p_actor IS DISTINCT FROM current_setting('amc.user_id',true)
    OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator or the owner of the tenant adds a tax rate' USING ERRCODE='42501';
 END IF;
 IF length(trim(p_name)) = 0 OR p_rate NOT BETWEEN 0 AND 1000 THEN
   RAISE EXCEPTION 'A tax rate is named and between 0 and 1000 per mille' USING ERRCODE='42501';
 END IF;
 digest := encode(pg_catalog.sha256(pg_catalog.convert_to(p_name || ':' || p_rate::text || ':' || extract(epoch from p_from)::text,'UTF8')),'hex');
 SELECT * INTO prior FROM public.billing_tax_rates WHERE tenant_id=p_tenant AND request_key=p_key;
 IF FOUND THEN
   IF prior.name IS DISTINCT FROM p_name OR prior.rate_per_mille IS DISTINCT FROM p_rate
      OR prior.effective_from IS DISTINCT FROM p_from THEN
     RAISE EXCEPTION 'The request key was already used for other content' USING ERRCODE='23505';
   END IF;
   RETURN false;
 END IF;
 INSERT INTO public.billing_tax_rates (id,tenant_id,name,rate_per_mille,effective_from,request_key,request_digest,created_at,created_by)
 VALUES (pg_catalog.gen_random_uuid()::text,p_tenant,p_name,p_rate,p_from,p_key,digest,clock_timestamp(),p_actor);
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION amc_acl.billing_tax_rate_add(varchar,varchar,integer,timestamptz,varchar,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.billing_tax_rate_add(varchar,varchar,integer,timestamptz,varchar,varchar) TO amc_runtime;

-- Opens the draft of one period, or returns the draft the period already has. The writes of one tenant run one at a time:
-- the advisory lock of the tenant is held until commit, so the greatest number moves by one under one writer, the way 001
-- holds the row of the subscription for its own writes. The line is the price of the plan the period runs on, as 001
-- recorded it.
CREATE FUNCTION amc_acl.invoice_open_draft(p_tenant varchar, p_period varchar) RETURNS varchar
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE held public.subscription_periods%ROWTYPE; plan public.billing_plans%ROWTYPE; prior public.billing_invoices%ROWTYPE;
        v_number integer; v_id varchar(36);  -- a v_ prefix: a variable named like a column makes the column reference ambiguous
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true) THEN
   RAISE EXCEPTION 'The periods of another tenant are never invoiced' USING ERRCODE='42501';
 END IF;
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_tenant,42));
 SELECT * INTO held FROM public.subscription_periods WHERE subscription_periods.id=p_period AND subscription_periods.tenant_id=p_tenant;
 IF NOT FOUND THEN
   RAISE EXCEPTION 'The period is not part of this tenant' USING ERRCODE='42501';
 END IF;
 SELECT * INTO prior FROM public.billing_invoices WHERE tenant_id=p_tenant AND period_id=p_period;
 IF FOUND THEN RETURN prior.id; END IF;
 SELECT * INTO plan FROM public.billing_plans WHERE code=held.plan_code;
 SELECT coalesce(max(billing_invoices.number),0) + 1 INTO v_number FROM public.billing_invoices WHERE billing_invoices.tenant_id=p_tenant;
 v_id := pg_catalog.gen_random_uuid()::text;
 INSERT INTO public.billing_invoices (id,tenant_id,period_id,number,status,version,subtotal_minor,created_at)
 VALUES (v_id,p_tenant,p_period,v_number,'draft',1,plan.price_minor,clock_timestamp());
 INSERT INTO public.billing_invoice_lines (id,tenant_id,invoice_id,kind,label,quantity,unit_amount_minor,amount_minor,
                                           period_start,period_end,created_at)
 VALUES (pg_catalog.gen_random_uuid()::text,p_tenant,v_id,'period_price',plan.name || ' — kỳ ' || held.period::text,1,
         plan.price_minor,plan.price_minor,held.starts_at,held.ends_at,clock_timestamp());
 RETURN v_id;
END $$;
REVOKE ALL ON FUNCTION amc_acl.invoice_open_draft(varchar,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.invoice_open_draft(varchar,varchar) TO amc_runtime;

-- Issues a draft: the tax in force at this moment of the server clock is recorded with the three totals, half up in
-- integers, and the invoice becomes open at its next version. A stale version or a draft that is gone is refused.
CREATE FUNCTION amc_acl.invoice_issue(p_tenant varchar, p_invoice varchar, p_version integer, p_actor varchar) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE held public.billing_invoices%ROWTYPE; t_name varchar(80); t_rate integer; t_tax integer; t_now timestamptz;
BEGIN
 IF amc_acl.authenticated_actor() IS NOT TRUE OR p_tenant IS DISTINCT FROM current_setting('amc.tenant_id',true)
    OR p_actor IS DISTINCT FROM current_setting('amc.user_id',true)
    OR amc_acl.member_role(p_tenant) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator or the owner of the tenant issues an invoice' USING ERRCODE='42501';
 END IF;
 SELECT * INTO held FROM public.billing_invoices WHERE tenant_id=p_tenant AND id=p_invoice FOR UPDATE;
 IF NOT FOUND THEN
   RAISE EXCEPTION 'The invoice is not part of this tenant' USING ERRCODE='42501';
 END IF;
 IF p_version IS DISTINCT FROM held.version THEN
   RAISE EXCEPTION 'The invoice changed since it was read' USING ERRCODE='55000';
 END IF;
 IF held.status <> 'draft' THEN
   RAISE EXCEPTION 'An invoice is issued once, from its draft' USING ERRCODE='55000';
 END IF;
 -- One moment decides: the rate in force at it is the snapshot, and it is the moment written into issued_at, so the
 -- trigger never sees a rate that starts between two readings of the clock.
 t_now := clock_timestamp();
 SELECT name, rate_per_mille INTO t_name, t_rate FROM public.billing_tax_rates
  WHERE tenant_id=p_tenant AND effective_from <= t_now ORDER BY effective_from DESC LIMIT 1;
 IF NOT FOUND THEN
   t_name := 'Chưa có tỷ lệ thuế'; t_rate := 0;
 END IF;
 t_tax := (held.subtotal_minor::bigint * t_rate * 2 + 1000) / 2000;
 UPDATE public.billing_invoices SET status='open', version=held.version + 1, issued_at=t_now, issued_by=p_actor,
        tax_name=t_name, tax_rate_per_mille=t_rate, tax_minor=t_tax, total_minor=held.subtotal_minor + t_tax
  WHERE tenant_id=p_tenant AND id=p_invoice;
END $$;
REVOKE ALL ON FUNCTION amc_acl.invoice_issue(varchar,varchar,integer,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.invoice_issue(varchar,varchar,integer,varchar) TO amc_runtime;

-- Voids an open invoice with its reason, at its next version. A stale version, a draft or an invoice that is already void
-- is refused, and nothing is written.
CREATE FUNCTION amc_acl.invoice_void(p_tenant varchar, p_invoice varchar, p_version integer, p_reason varchar,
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
 UPDATE public.billing_invoices SET status='void', version=held.version + 1, voided_at=clock_timestamp(), void_reason=p_reason
  WHERE tenant_id=p_tenant AND id=p_invoice;
END $$;
REVOKE ALL ON FUNCTION amc_acl.invoice_void(varchar,varchar,integer,varchar,varchar) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.invoice_void(varchar,varchar,integer,varchar,varchar) TO amc_runtime;

INSERT INTO amc_acl.billing_versions VALUES (2);
