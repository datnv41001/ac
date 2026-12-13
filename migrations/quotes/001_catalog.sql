-- Quotes (AD-58, the part of AGY-03 beyond its acceptance signal): an independent product-module line with its own version table,
-- like the commercial line. The core sequence stays at 27.
-- Four tables: the service catalog of a tenant; a quote whose priced lines snapshot the catalog; the lines of a quote, by version;
-- the order of a client contact. A sent quote is never edited (withdraw it and write a new one); lines and orders take inserts
-- only. The statement of work an order becomes is written by staff on the closed commercial line and is found again by the
-- request key "order:" with the id of the order. Re-run only through the migration publisher.
CREATE TABLE amc_acl.quote_versions (version integer PRIMARY KEY);
REVOKE ALL ON amc_acl.quote_versions FROM PUBLIC,amc_runtime;
GRANT SELECT ON amc_acl.quote_versions TO amc_runtime;

-- The service catalog: staff read and write it; a client contact never reads it.
CREATE TABLE public.service_items (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 name varchar(160) NOT NULL,
 description varchar(2000) NOT NULL,
 unit varchar(40) NOT NULL,
 unit_price_minor bigint NOT NULL,
 currency varchar(3) NOT NULL,
 active boolean NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 CONSTRAINT uq_service_items_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_service_items_request UNIQUE (tenant_id, author_id, request_key),
 CONSTRAINT service_items_name CHECK (length(trim(name)) > 0),
 CONSTRAINT service_items_unit CHECK (length(trim(unit)) > 0),
 CONSTRAINT service_items_price CHECK (unit_price_minor > 0),
 CONSTRAINT service_items_currency CHECK (length(currency) = 3)
);
CREATE INDEX ix_service_items_tenant ON public.service_items (tenant_id, created_at);
ALTER TABLE public.service_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.service_items FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.service_items FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.service_items TO amc_runtime;
-- The name, the description, the unit, the price, the currency and the flag may change; the identity of the entry does not.
GRANT UPDATE (name, description, unit, unit_price_minor, currency, active, updated_at) ON public.service_items TO amc_runtime;
-- The scope is looked up in the membership, never taken from the row: an unknown actor has no scope at all.
CREATE POLICY service_read ON public.service_items FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND coalesce(current_setting('amc.worker_campaign',true),'')=''
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
CREATE POLICY service_add ON public.service_items FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND author_id=current_setting('amc.user_id',true)
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));
CREATE POLICY service_change ON public.service_items FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

CREATE FUNCTION amc_acl.service_item_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.author_id IS DISTINCT FROM OLD.author_id
    OR NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.request_digest IS DISTINCT FROM OLD.request_digest
    OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'A catalog entry keeps its tenant, its author and its key' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.service_item_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER service_item_fixed BEFORE UPDATE ON public.service_items
 FOR EACH ROW EXECUTE FUNCTION amc_acl.service_item_fixed();

-- The quote. Its terms change only while it is a draft; who may move it from one state to the next is the trigger's rule.
CREATE TABLE public.quotes (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 client_id varchar(36) NOT NULL,
 title varchar(160) NOT NULL,
 cover_note varchar(2000) NOT NULL,
 currency varchar(3) NOT NULL,
 state varchar(16) NOT NULL,
 line_version integer NOT NULL,
 total_minor bigint NOT NULL,
 digest varchar(64) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 sent_at timestamptz,
 closed_at timestamptz,
 CONSTRAINT uq_quotes_tenant_id UNIQUE (tenant_id, id),
 FOREIGN KEY (tenant_id, client_id) REFERENCES public.clients (tenant_id, id),
 CONSTRAINT uq_quotes_request UNIQUE (tenant_id, author_id, request_key),
 CONSTRAINT quotes_title CHECK (length(trim(title)) > 0),
 CONSTRAINT quotes_currency CHECK (length(currency) = 3),
 CONSTRAINT quotes_state CHECK (state IN ('draft','sent','ordered','declined','withdrawn')),
 CONSTRAINT quotes_lines CHECK (line_version > 0),
 CONSTRAINT quotes_total CHECK (total_minor >= 0),
 CONSTRAINT quotes_digest CHECK (length(digest) = 64)
);
CREATE INDEX ix_quotes_client ON public.quotes (tenant_id, client_id, created_at);
ALTER TABLE public.quotes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.quotes FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.quotes FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.quotes TO amc_runtime;
GRANT UPDATE (title, cover_note, currency, state, line_version, total_minor, digest, updated_at, sent_at, closed_at) ON public.quotes TO amc_runtime;
-- Staff of the tenant read every quote; a client contact reads the quotes of the client named in their own membership once sent.
CREATE POLICY quote_read ON public.quotes FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND coalesce(current_setting('amc.worker_campaign',true),'')=''
 AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
      OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id) AND state <> 'draft')));
-- Only staff write a quote, and it starts as a draft.
CREATE POLICY quote_add ON public.quotes FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND author_id=current_setting('amc.user_id',true) AND state='draft' AND line_version=1
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));
-- Staff change a quote; the trigger keeps the terms for drafts. A client contact changes the state of a sent quote of their own
-- client only (decline, order): the policy keeps the scope, the trigger keeps the transitions.
CREATE POLICY quote_change ON public.quotes FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));
CREATE POLICY quote_answer ON public.quotes FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id));

CREATE FUNCTION amc_acl.quote_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; contact boolean; wanted text;
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.client_id IS DISTINCT FROM OLD.client_id
    OR NEW.author_id IS DISTINCT FROM OLD.author_id OR NEW.request_key IS DISTINCT FROM OLD.request_key
    OR NEW.request_digest IS DISTINCT FROM OLD.request_digest OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'A quote keeps its tenant, its client and its author' USING ERRCODE='55000';
 END IF;
 staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
 contact := amc_acl.client_scope(NEW.tenant_id) IS NOT NULL AND NEW.client_id = amc_acl.client_scope(NEW.tenant_id);
 IF NEW.state IS NOT DISTINCT FROM OLD.state THEN
   IF NEW.title IS DISTINCT FROM OLD.title OR NEW.cover_note IS DISTINCT FROM OLD.cover_note OR NEW.currency IS DISTINCT FROM OLD.currency
      OR NEW.line_version IS DISTINCT FROM OLD.line_version OR NEW.total_minor IS DISTINCT FROM OLD.total_minor OR NEW.digest IS DISTINCT FROM OLD.digest THEN
     IF OLD.state <> 'draft' THEN RAISE EXCEPTION 'Only a draft quote changes its terms' USING ERRCODE='55000'; END IF;
     IF NOT staff THEN RAISE EXCEPTION 'Only staff change the terms of a quote' USING ERRCODE='42501'; END IF;
   END IF;
   IF OLD.state IN ('ordered','declined','withdrawn') AND (NEW.closed_at IS DISTINCT FROM OLD.closed_at OR NEW.sent_at IS DISTINCT FROM OLD.sent_at) THEN
     RAISE EXCEPTION 'A closed quote is not changed again' USING ERRCODE='55000';
   END IF;
   RETURN NEW;
 END IF;
 -- A change of state names who may make it, and a quote is sent as it stands.
 wanted := CASE
   WHEN OLD.state = 'draft' AND NEW.state IN ('sent','withdrawn') THEN 'staff'
   WHEN OLD.state = 'sent' AND NEW.state = 'withdrawn' THEN 'staff'
   WHEN OLD.state = 'sent' AND NEW.state IN ('ordered','declined') THEN 'contact'
   ELSE 'nobody' END;
 IF (wanted = 'staff' AND NOT staff) OR (wanted = 'contact' AND NOT contact) THEN
   RAISE EXCEPTION 'This change of state is not allowed here' USING ERRCODE='42501';
 END IF;
 IF NEW.title IS DISTINCT FROM OLD.title OR NEW.cover_note IS DISTINCT FROM OLD.cover_note OR NEW.currency IS DISTINCT FROM OLD.currency
    OR NEW.line_version IS DISTINCT FROM OLD.line_version OR NEW.total_minor IS DISTINCT FROM OLD.total_minor OR NEW.digest IS DISTINCT FROM OLD.digest THEN
   RAISE EXCEPTION 'A quote changes its state as it stands' USING ERRCODE='55000';
 END IF;
 IF NEW.state = 'sent' AND NEW.sent_at IS NULL THEN
   RAISE EXCEPTION 'A sent quote names the time it was sent' USING ERRCODE='55000';
 END IF;
 IF NEW.state <> 'sent' AND NEW.state <> 'draft' AND NEW.closed_at IS NULL THEN
   RAISE EXCEPTION 'A closed quote names the time it was closed' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.quote_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER quote_step BEFORE UPDATE ON public.quotes
 FOR EACH ROW EXECUTE FUNCTION amc_acl.quote_step();

-- The lines of a quote, by version: an edit of a draft is a new version; the versions before stay as they were written.
CREATE TABLE public.quote_lines (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 quote_id varchar(36) NOT NULL,
 version integer NOT NULL,
 position integer NOT NULL,
 service_item_id varchar(36) NOT NULL REFERENCES public.service_items(id),
 name varchar(160) NOT NULL,
 unit varchar(40) NOT NULL,
 unit_price_minor bigint NOT NULL,
 quantity integer NOT NULL,
 amount_minor bigint NOT NULL,
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, quote_id) REFERENCES public.quotes (tenant_id, id),
 CONSTRAINT uq_quote_lines UNIQUE (tenant_id, quote_id, version, position),
 CONSTRAINT quote_lines_numbers CHECK (version > 0 AND position > 0 AND unit_price_minor > 0 AND quantity > 0),
 CONSTRAINT quote_lines_amount CHECK (amount_minor = unit_price_minor * quantity)
);
CREATE INDEX ix_quote_lines_quote ON public.quote_lines (tenant_id, quote_id);
ALTER TABLE public.quote_lines ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.quote_lines FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.quote_lines FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.quote_lines TO amc_runtime;
CREATE POLICY quote_line_read ON public.quote_lines FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.quotes q WHERE (q.tenant_id,q.id)=(quote_lines.tenant_id,quote_lines.quote_id)));
-- A line is written by staff into the current version of a draft quote.
CREATE POLICY quote_line_add ON public.quote_lines FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.quotes q WHERE (q.tenant_id,q.id)=(quote_lines.tenant_id,quote_lines.quote_id)
             AND q.state='draft' AND quote_lines.version=q.line_version));

-- The order of a client contact on a sent quote: it names the digest of the quote, and one quote carries one order.
CREATE TABLE public.orders (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 quote_id varchar(36) NOT NULL,
 digest varchar(64) NOT NULL,
 po_reference varchar(120),
 total_minor bigint NOT NULL,
 currency varchar(3) NOT NULL,
 ordered_by varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, quote_id) REFERENCES public.quotes (tenant_id, id),
 CONSTRAINT uq_orders_quote UNIQUE (tenant_id, quote_id),
 CONSTRAINT orders_digest CHECK (length(digest) = 64),
 CONSTRAINT orders_total CHECK (total_minor >= 0),
 CONSTRAINT orders_reference CHECK (po_reference IS NULL OR length(trim(po_reference)) > 0)
);
CREATE INDEX ix_orders_quote ON public.orders (tenant_id, quote_id);
ALTER TABLE public.orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.orders FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.orders FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.orders TO amc_runtime;
CREATE POLICY order_read ON public.orders FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.quotes q WHERE (q.tenant_id,q.id)=(orders.tenant_id,orders.quote_id)));
-- The policy itself requires what the sheet asks: the signer is a contact of the client of this quote, the quote is sent, and
-- the order names its digest.
CREATE POLICY order_add ON public.orders FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND ordered_by=current_setting('amc.user_id',true)
 AND amc_acl.client_scope(tenant_id) IS NOT NULL
 AND EXISTS (SELECT 1 FROM public.quotes q
             WHERE (q.tenant_id,q.id)=(orders.tenant_id,orders.quote_id)
               AND q.client_id = amc_acl.client_scope(orders.tenant_id)
               AND q.state = 'sent' AND orders.digest = q.digest));

CREATE FUNCTION amc_acl.quote_history_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'The lines of a quote and the orders are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.quote_history_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER quote_line_fixed BEFORE UPDATE OR DELETE ON public.quote_lines
 FOR EACH ROW EXECUTE FUNCTION amc_acl.quote_history_fixed();
CREATE TRIGGER order_fixed BEFORE UPDATE OR DELETE ON public.orders
 FOR EACH ROW EXECUTE FUNCTION amc_acl.quote_history_fixed();

INSERT INTO amc_acl.quote_versions VALUES (1);
