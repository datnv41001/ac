-- Quotes version 3 (AD-58, part two of AGY-03): contracts generated from signed statements of work and numbered annexes
-- attached to an active contract. Shares the independent quote module version table (amc_acl.quote_versions -> 3).
CREATE TABLE public.commercial_contracts (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 client_id varchar(36) NOT NULL,
 sow_id varchar(36) NOT NULL,
 sow_revision integer NOT NULL,
 sow_digest varchar(64) NOT NULL,
 title varchar(160) NOT NULL,
 terms_body text NOT NULL,
 base_price_minor bigint NOT NULL,
 currency varchar(3) NOT NULL,
 base_scope text NOT NULL,
 effective_from varchar(10) NOT NULL,
 effective_until varchar(10),
 state varchar(16) NOT NULL,
 digest varchar(64) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 sent_at timestamptz,
 signed_by varchar(36) REFERENCES public.users(id),
 signed_at timestamptz,
 terminated_at timestamptz,
 CONSTRAINT uq_commercial_contracts_tenant_id UNIQUE (tenant_id, id),
 FOREIGN KEY (tenant_id, client_id) REFERENCES public.clients (tenant_id, id),
 FOREIGN KEY (tenant_id, sow_id) REFERENCES public.sow_documents (tenant_id, id),
 CONSTRAINT uq_commercial_contracts_request UNIQUE (tenant_id, author_id, request_key),
 CONSTRAINT commercial_contracts_title CHECK (length(trim(title)) > 0),
 CONSTRAINT commercial_contracts_terms CHECK (length(trim(terms_body)) > 0),
 CONSTRAINT commercial_contracts_scope CHECK (length(trim(base_scope)) > 0),
 CONSTRAINT commercial_contracts_price CHECK (base_price_minor >= 0),
 CONSTRAINT commercial_contracts_currency CHECK (length(currency) = 3),
 CONSTRAINT commercial_contracts_from CHECK (length(effective_from) = 10),
 CONSTRAINT commercial_contracts_until CHECK (effective_until IS NULL OR (length(effective_until) = 10 AND effective_until >= effective_from)),
 CONSTRAINT commercial_contracts_state CHECK (state IN ('draft','sent','active','terminated')),
 CONSTRAINT commercial_contracts_digest CHECK (length(digest) = 64 AND length(sow_digest) = 64),
 CONSTRAINT commercial_contracts_sow_rev CHECK (sow_revision > 0)
);
CREATE INDEX ix_commercial_contracts_client ON public.commercial_contracts (tenant_id, client_id, created_at);
ALTER TABLE public.commercial_contracts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.commercial_contracts FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.commercial_contracts FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.commercial_contracts TO amc_runtime;
GRANT UPDATE (title, terms_body, effective_from, effective_until, state, digest, updated_at, sent_at, signed_by, signed_at, terminated_at) ON public.commercial_contracts TO amc_runtime;

CREATE POLICY contract_read ON public.commercial_contracts FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND coalesce(current_setting('amc.worker_campaign',true),'')=''
 AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
      OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id)
          AND state <> 'draft' AND sent_at IS NOT NULL)));

CREATE POLICY contract_add ON public.commercial_contracts FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND author_id=current_setting('amc.user_id',true) AND state='draft'
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.sow_documents d
             JOIN public.sow_signoffs s ON (s.tenant_id, s.sow_id, s.revision)=(d.tenant_id, d.id, d.current_revision)
             WHERE (d.tenant_id, d.id)=(commercial_contracts.tenant_id, commercial_contracts.sow_id)
               AND d.client_id=commercial_contracts.client_id
               AND commercial_contracts.sow_revision=d.current_revision
               AND commercial_contracts.sow_digest=s.digest));

CREATE POLICY contract_change ON public.commercial_contracts FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

CREATE POLICY contract_answer ON public.commercial_contracts FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id)
        AND sent_at IS NOT NULL)
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id)
        AND sent_at IS NOT NULL);

CREATE FUNCTION amc_acl.contract_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; contact boolean; wanted text;
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.client_id IS DISTINCT FROM OLD.client_id
    OR NEW.sow_id IS DISTINCT FROM OLD.sow_id OR NEW.sow_revision IS DISTINCT FROM OLD.sow_revision OR NEW.sow_digest IS DISTINCT FROM OLD.sow_digest
    OR NEW.base_price_minor IS DISTINCT FROM OLD.base_price_minor OR NEW.currency IS DISTINCT FROM OLD.currency OR NEW.base_scope IS DISTINCT FROM OLD.base_scope
    OR NEW.author_id IS DISTINCT FROM OLD.author_id OR NEW.request_key IS DISTINCT FROM OLD.request_key
    OR NEW.request_digest IS DISTINCT FROM OLD.request_digest OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'A contract keeps its tenant, client, SOW snapshot and author' USING ERRCODE='55000';
 END IF;
 staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
 contact := amc_acl.client_scope(NEW.tenant_id) IS NOT NULL AND NEW.client_id = amc_acl.client_scope(NEW.tenant_id);
 IF NEW.state IS NOT DISTINCT FROM OLD.state THEN
   IF NEW.title IS DISTINCT FROM OLD.title OR NEW.terms_body IS DISTINCT FROM OLD.terms_body
      OR NEW.effective_from IS DISTINCT FROM OLD.effective_from OR NEW.effective_until IS DISTINCT FROM OLD.effective_until
      OR NEW.digest IS DISTINCT FROM OLD.digest THEN
     IF OLD.state <> 'draft' THEN RAISE EXCEPTION 'Only a draft contract changes its terms' USING ERRCODE='55000'; END IF;
     IF NOT staff THEN RAISE EXCEPTION 'Only staff change the terms of a contract' USING ERRCODE='42501'; END IF;
   END IF;
   IF OLD.state IN ('active','terminated') AND (NEW.sent_at IS DISTINCT FROM OLD.sent_at OR NEW.signed_by IS DISTINCT FROM OLD.signed_by
      OR NEW.signed_at IS DISTINCT FROM OLD.signed_at OR NEW.terminated_at IS DISTINCT FROM OLD.terminated_at) THEN
     RAISE EXCEPTION 'A signed or terminated contract is not signed again' USING ERRCODE='55000';
   END IF;
   RETURN NEW;
 END IF;
 wanted := CASE
   WHEN OLD.state = 'draft' AND NEW.state IN ('sent','terminated') THEN 'staff'
   WHEN OLD.state = 'sent' AND NEW.state = 'terminated' THEN 'staff'
   WHEN OLD.state = 'active' AND NEW.state = 'terminated' THEN 'staff'
   WHEN OLD.state = 'sent' AND NEW.state = 'active' THEN 'contact'
   ELSE 'nobody' END;
 IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) OR (wanted = 'contact' AND NOT contact) THEN
   RAISE EXCEPTION 'This change of state is not allowed here' USING ERRCODE='42501';
 END IF;
 IF NEW.title IS DISTINCT FROM OLD.title OR NEW.terms_body IS DISTINCT FROM OLD.terms_body
    OR NEW.effective_from IS DISTINCT FROM OLD.effective_from OR NEW.effective_until IS DISTINCT FROM OLD.effective_until
    OR NEW.digest IS DISTINCT FROM OLD.digest THEN
   RAISE EXCEPTION 'A contract changes its state as it stands' USING ERRCODE='55000';
 END IF;
 IF NEW.state = 'sent' AND NEW.sent_at IS NULL THEN
   RAISE EXCEPTION 'A sent contract names the time it was sent' USING ERRCODE='55000';
 END IF;
 IF NEW.state = 'active' AND (NEW.signed_at IS NULL OR NEW.signed_by IS DISTINCT FROM current_setting('amc.user_id',true)) THEN
   RAISE EXCEPTION 'A signed contract names its signer and time' USING ERRCODE='42501';
 END IF;
 IF NEW.state = 'terminated' AND NEW.terminated_at IS NULL THEN
   RAISE EXCEPTION 'A terminated contract names the time it was terminated' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.contract_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER contract_step BEFORE UPDATE ON public.commercial_contracts
 FOR EACH ROW EXECUTE FUNCTION amc_acl.contract_step();

CREATE TABLE public.commercial_annexes (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 contract_id varchar(36) NOT NULL,
 annex_number integer NOT NULL,
 title varchar(160) NOT NULL,
 change_summary text NOT NULL,
 price_delta_minor bigint NOT NULL,
 currency varchar(3) NOT NULL,
 state varchar(16) NOT NULL,
 digest varchar(64) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 signed_by varchar(36) REFERENCES public.users(id),
 signed_at timestamptz,
 closed_at timestamptz,
 FOREIGN KEY (tenant_id, contract_id) REFERENCES public.commercial_contracts (tenant_id, id),
 CONSTRAINT uq_commercial_annexes_number UNIQUE (tenant_id, contract_id, annex_number),
 CONSTRAINT uq_commercial_annexes_request UNIQUE (tenant_id, author_id, request_key),
 CONSTRAINT commercial_annexes_number CHECK (annex_number > 0),
 CONSTRAINT commercial_annexes_title CHECK (length(trim(title)) > 0),
 CONSTRAINT commercial_annexes_summary CHECK (length(trim(change_summary)) > 0),
 CONSTRAINT commercial_annexes_currency CHECK (length(currency) = 3),
 CONSTRAINT commercial_annexes_state CHECK (state IN ('sent','signed','withdrawn')),
 CONSTRAINT commercial_annexes_digest CHECK (length(digest) = 64)
);
CREATE INDEX ix_commercial_annexes_contract ON public.commercial_annexes (tenant_id, contract_id, annex_number);
ALTER TABLE public.commercial_annexes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.commercial_annexes FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.commercial_annexes FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.commercial_annexes TO amc_runtime;
GRANT UPDATE (state, signed_by, signed_at, closed_at, updated_at) ON public.commercial_annexes TO amc_runtime;

CREATE POLICY annex_read ON public.commercial_annexes FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.commercial_contracts c WHERE (c.tenant_id, c.id)=(commercial_annexes.tenant_id, commercial_annexes.contract_id)));

CREATE POLICY annex_add ON public.commercial_annexes FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND author_id=current_setting('amc.user_id',true) AND state='sent'
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.commercial_contracts c
             WHERE (c.tenant_id, c.id)=(commercial_annexes.tenant_id, commercial_annexes.contract_id)
               AND c.state='active' AND c.currency=commercial_annexes.currency));

CREATE POLICY annex_change ON public.commercial_annexes FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

CREATE POLICY annex_answer ON public.commercial_annexes FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.client_scope(tenant_id) IS NOT NULL
        AND EXISTS (SELECT 1 FROM public.commercial_contracts c
                    WHERE (c.tenant_id, c.id)=(commercial_annexes.tenant_id, commercial_annexes.contract_id)
                      AND c.client_id IS NOT DISTINCT FROM amc_acl.client_scope(commercial_annexes.tenant_id)))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.client_scope(tenant_id) IS NOT NULL
        AND EXISTS (SELECT 1 FROM public.commercial_contracts c
                    WHERE (c.tenant_id, c.id)=(commercial_annexes.tenant_id, commercial_annexes.contract_id)
                      AND c.client_id IS NOT DISTINCT FROM amc_acl.client_scope(commercial_annexes.tenant_id)));

CREATE FUNCTION amc_acl.annex_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; contact boolean; wanted text;
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.contract_id IS DISTINCT FROM OLD.contract_id
    OR NEW.annex_number IS DISTINCT FROM OLD.annex_number OR NEW.title IS DISTINCT FROM OLD.title
    OR NEW.change_summary IS DISTINCT FROM OLD.change_summary OR NEW.price_delta_minor IS DISTINCT FROM OLD.price_delta_minor
    OR NEW.currency IS DISTINCT FROM OLD.currency OR NEW.digest IS DISTINCT FROM OLD.digest
    OR NEW.author_id IS DISTINCT FROM OLD.author_id OR NEW.request_key IS DISTINCT FROM OLD.request_key
    OR NEW.request_digest IS DISTINCT FROM OLD.request_digest OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'An annex keeps its content and numbering' USING ERRCODE='55000';
 END IF;
 staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
 contact := amc_acl.client_scope(NEW.tenant_id) IS NOT NULL AND EXISTS (
   SELECT 1 FROM public.commercial_contracts c
   WHERE (c.tenant_id, c.id)=(NEW.tenant_id, NEW.contract_id)
     AND c.client_id = amc_acl.client_scope(NEW.tenant_id));
 IF NEW.state IS NOT DISTINCT FROM OLD.state THEN
   IF OLD.state IN ('signed','withdrawn') AND (NEW.signed_by IS DISTINCT FROM OLD.signed_by OR NEW.signed_at IS DISTINCT FROM OLD.signed_at
      OR NEW.closed_at IS DISTINCT FROM OLD.closed_at) THEN
     RAISE EXCEPTION 'A closed annex is not changed again' USING ERRCODE='55000';
   END IF;
   RETURN NEW;
 END IF;
 wanted := CASE
   WHEN OLD.state = 'sent' AND NEW.state = 'withdrawn' THEN 'staff'
   WHEN OLD.state = 'sent' AND NEW.state = 'signed' THEN 'contact'
   ELSE 'nobody' END;
 IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) OR (wanted = 'contact' AND NOT contact) THEN
   RAISE EXCEPTION 'This change of state is not allowed here' USING ERRCODE='42501';
 END IF;
 IF NEW.state = 'signed' THEN
   IF NEW.signed_at IS NULL OR NEW.closed_at IS NULL OR NEW.signed_by IS DISTINCT FROM current_setting('amc.user_id',true) THEN
     RAISE EXCEPTION 'A signed annex names its signer and time' USING ERRCODE='42501';
   END IF;
   IF NOT EXISTS (SELECT 1 FROM public.commercial_contracts c WHERE (c.tenant_id, c.id)=(NEW.tenant_id, NEW.contract_id) AND c.state='active') THEN
     RAISE EXCEPTION 'Only an annex of an active contract can be signed' USING ERRCODE='55000';
   END IF;
 END IF;
 IF NEW.state = 'withdrawn' AND NEW.closed_at IS NULL THEN
   RAISE EXCEPTION 'A withdrawn annex names the time it was closed' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.annex_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER annex_step BEFORE UPDATE ON public.commercial_annexes
 FOR EACH ROW EXECUTE FUNCTION amc_acl.annex_step();

INSERT INTO amc_acl.quote_versions VALUES (3);
