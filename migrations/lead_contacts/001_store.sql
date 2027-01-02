-- Contacts of the lead desk (B9), an independent product-module line like the staff directory: the core sequence stays at 27.
-- What a person typed about themselves lies here and no longer in the append-only journal, so it can be erased: the full contact for
-- the administrators, the masked copy for the staff. Nobody changes a row. A row leaves only through amc_acl.decide_lead_erasure,
-- after one administrator asked and another one agreed; the trigger of the tables asks for that decision again, whoever deletes.
CREATE TABLE amc_acl.lead_contact_versions (version integer PRIMARY KEY);
REVOKE ALL ON amc_acl.lead_contact_versions FROM PUBLIC,amc_runtime;
GRANT SELECT ON amc_acl.lead_contact_versions TO amc_runtime;

CREATE TABLE public.lead_contacts (
 form_id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 client_id varchar(36) NOT NULL,
 brand_id varchar(36) NOT NULL,
 name varchar(200) NOT NULL,
 phone varchar(60),
 email varchar(320),
 need varchar(1000) NOT NULL,
 recorded_by varchar(36) NOT NULL REFERENCES public.users(id),
 recorded_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, client_id, brand_id) REFERENCES public.brands (tenant_id, client_id, id),
 CONSTRAINT uq_lead_contacts_scope UNIQUE (tenant_id, client_id, form_id),
 CONSTRAINT lead_contact_channel CHECK (phone IS NOT NULL OR email IS NOT NULL)
);
-- The masked copy cannot outlive the contact: it names it.
CREATE TABLE public.lead_contact_masks (
 form_id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 client_id varchar(36) NOT NULL,
 name text NOT NULL,
 phone text,
 email text,
 need text NOT NULL,
 keep_until date,
 CONSTRAINT lead_mask_contact FOREIGN KEY (tenant_id, client_id, form_id) REFERENCES public.lead_contacts (tenant_id, client_id, form_id)
);
CREATE INDEX ix_lead_contact_masks_keep ON public.lead_contact_masks (tenant_id, client_id, keep_until);

-- One request is one row with the forms it names, so nobody adds a form to what somebody else asked for.
CREATE TABLE public.lead_erasure_requests (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 client_id varchar(36) NOT NULL,
 lead_id varchar(36) NOT NULL,
 scope varchar(8) NOT NULL,
 form_ids jsonb NOT NULL,
 reason varchar(200) NOT NULL,
 request_key varchar(96) NOT NULL,
 asked_by varchar(36) NOT NULL REFERENCES public.users(id),
 asked_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, client_id) REFERENCES public.clients (tenant_id, id),
 CONSTRAINT uq_lead_erasure_requests_key UNIQUE (tenant_id, client_id, asked_by, request_key),
 CONSTRAINT uq_lead_erasure_requests_asker UNIQUE (tenant_id, client_id, id, asked_by),
 CONSTRAINT lead_erasure_scope CHECK (scope IN ('forms','person')),
 CONSTRAINT lead_erasure_reason CHECK (length(btrim(reason)) > 0),
 CONSTRAINT lead_erasure_forms CHECK (jsonb_typeof(form_ids)='array' AND jsonb_array_length(form_ids) BETWEEN 1 AND 100)
);
-- The decision carries who asked, held to the request by its key, so two different people are a rule of the row itself.
CREATE TABLE public.lead_erasure_decisions (
 request_id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 client_id varchar(36) NOT NULL,
 asked_by varchar(36) NOT NULL,
 decision varchar(9) NOT NULL,
 decided_by varchar(36) NOT NULL REFERENCES public.users(id),
 decided_at timestamptz NOT NULL,
 CONSTRAINT lead_erasure_asked FOREIGN KEY (tenant_id, client_id, request_id, asked_by)
  REFERENCES public.lead_erasure_requests (tenant_id, client_id, id, asked_by),
 CONSTRAINT lead_erasure_decision CHECK (decision IN ('approved','rejected','withdrawn')),
 CONSTRAINT lead_erasure_two_people CHECK ((decision='withdrawn')=(asked_by=decided_by))
);

DO $install$
DECLARE rel name;
BEGIN
 FOREACH rel IN ARRAY ARRAY['lead_contacts','lead_contact_masks','lead_erasure_requests','lead_erasure_decisions'] LOOP
   EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY',rel);
   EXECUTE format('ALTER TABLE public.%I FORCE ROW LEVEL SECURITY',rel);
   EXECUTE format('REVOKE ALL ON public.%I FROM PUBLIC,amc_runtime',rel);
   EXECUTE format('GRANT SELECT ON public.%I TO amc_runtime',rel);
   -- The functions below run as the owner of the tables, which the row policies hold too.
   EXECUTE format('CREATE POLICY lead_store_owner_read ON public.%I FOR SELECT TO CURRENT_USER USING (true)',rel);
 END LOOP;
END $install$;
GRANT INSERT ON public.lead_contacts, public.lead_contact_masks, public.lead_erasure_requests TO amc_runtime;
CREATE POLICY lead_contact_owner_erase ON public.lead_contacts FOR DELETE TO CURRENT_USER USING (true);
CREATE POLICY lead_mask_owner_erase ON public.lead_contact_masks FOR DELETE TO CURRENT_USER USING (true);
CREATE POLICY lead_decision_owner_add ON public.lead_erasure_decisions FOR INSERT TO CURRENT_USER
 WITH CHECK (decided_by=current_setting('amc.user_id',true));

CREATE POLICY lead_contact_read ON public.lead_contacts FOR SELECT TO amc_runtime USING (amc_acl.knowledge_read(tenant_id,'restricted'));
CREATE POLICY lead_mask_read ON public.lead_contact_masks FOR SELECT TO amc_runtime USING (amc_acl.knowledge_read(tenant_id,'internal'));
CREATE POLICY lead_request_read ON public.lead_erasure_requests FOR SELECT TO amc_runtime USING (amc_acl.knowledge_read(tenant_id,'internal'));
CREATE POLICY lead_decision_read ON public.lead_erasure_decisions FOR SELECT TO amc_runtime USING (amc_acl.knowledge_read(tenant_id,'internal'));
CREATE POLICY lead_contact_add ON public.lead_contacts FOR INSERT TO amc_runtime
 WITH CHECK (amc_acl.knowledge_read(tenant_id,'restricted') AND recorded_by=current_setting('amc.user_id',true));
CREATE POLICY lead_mask_add ON public.lead_contact_masks FOR INSERT TO amc_runtime WITH CHECK (amc_acl.knowledge_read(tenant_id,'restricted'));
CREATE POLICY lead_request_add ON public.lead_erasure_requests FOR INSERT TO amc_runtime
 WITH CHECK (amc_acl.knowledge_read(tenant_id,'restricted') AND asked_by=current_setting('amc.user_id',true));

CREATE FUNCTION amc_acl.lead_erasure_agreed(t text, c text, f text) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog, pg_temp AS $$
 SELECT EXISTS (SELECT 1 FROM public.lead_erasure_requests q JOIN public.lead_erasure_decisions d ON d.request_id=q.id
  WHERE (q.tenant_id,q.client_id)=(t,c) AND q.form_ids ? f AND d.decision='approved' AND d.decided_by<>q.asked_by)
$$;
REVOKE ALL ON FUNCTION amc_acl.lead_erasure_agreed(text,text,text) FROM PUBLIC,amc_runtime;

-- For both contact tables: no row is changed, a row leaves only by an agreed request, and what was erased does not come back.
CREATE FUNCTION amc_acl.lead_contact_fixed() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog, pg_temp AS $$
BEGIN
 IF TG_OP='UPDATE' THEN
   RAISE EXCEPTION 'A recorded contact is not changed' USING ERRCODE='55000';
 END IF;
 IF TG_OP='DELETE' THEN
   IF NOT amc_acl.lead_erasure_agreed(OLD.tenant_id,OLD.client_id,OLD.form_id) THEN
     RAISE EXCEPTION 'A contact is erased only after two administrators agreed' USING ERRCODE='42501';
   END IF;
   RETURN OLD;
 END IF;
 IF amc_acl.lead_erasure_agreed(NEW.tenant_id,NEW.client_id,NEW.form_id) THEN
   RAISE EXCEPTION 'The contact of this form was erased' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.lead_contact_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER lead_contact_fixed BEFORE INSERT OR UPDATE OR DELETE ON public.lead_contacts
 FOR EACH ROW EXECUTE FUNCTION amc_acl.lead_contact_fixed();
CREATE TRIGGER lead_mask_fixed BEFORE INSERT OR UPDATE OR DELETE ON public.lead_contact_masks
 FOR EACH ROW EXECUTE FUNCTION amc_acl.lead_contact_fixed();

CREATE FUNCTION amc_acl.lead_erasure_history_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog, pg_temp AS $$
BEGIN RAISE EXCEPTION 'The history of erasures is append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.lead_erasure_history_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER lead_request_fixed BEFORE UPDATE OR DELETE ON public.lead_erasure_requests
 FOR EACH ROW EXECUTE FUNCTION amc_acl.lead_erasure_history_fixed();
CREATE TRIGGER lead_decision_fixed BEFORE UPDATE OR DELETE ON public.lead_erasure_decisions
 FOR EACH ROW EXECUTE FUNCTION amc_acl.lead_erasure_history_fixed();

-- A request names forms of this customer whose contact is still kept and that no open request names. The clock is read here.
CREATE FUNCTION amc_acl.lead_erasure_asked() RETURNS trigger
LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path=pg_catalog, pg_temp AS $$
BEGIN
 IF amc_acl.knowledge_read(NEW.tenant_id,'restricted') IS NOT TRUE OR NEW.asked_by IS DISTINCT FROM current_setting('amc.user_id',true) THEN
   RAISE insufficient_privilege;
 END IF;
 IF jsonb_typeof(NEW.form_ids) IS DISTINCT FROM 'array' THEN
   RAISE EXCEPTION 'Name the forms in a list' USING ERRCODE='23514';
 END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('leads:'||NEW.tenant_id||':'||NEW.client_id,145));
 IF (SELECT count(*) FROM public.lead_contacts k WHERE (k.tenant_id,k.client_id)=(NEW.tenant_id,NEW.client_id) AND NEW.form_ids ? k.form_id::text)
    <> jsonb_array_length(NEW.form_ids) THEN
   RAISE EXCEPTION 'Name each form once, and only forms whose contact is kept' USING ERRCODE='55000';
 END IF;
 IF EXISTS (SELECT 1 FROM public.lead_erasure_requests q WHERE (q.tenant_id,q.client_id)=(NEW.tenant_id,NEW.client_id)
     AND q.form_ids ?| ARRAY(SELECT jsonb_array_elements_text(NEW.form_ids))
     AND NOT EXISTS (SELECT 1 FROM public.lead_erasure_decisions d WHERE d.request_id=q.id)) THEN
   RAISE EXCEPTION 'A request for this form is already waiting' USING ERRCODE='55000';
 END IF;
 NEW.asked_at := clock_timestamp();
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.lead_erasure_asked() FROM PUBLIC,amc_runtime;
CREATE TRIGGER lead_erasure_asked BEFORE INSERT ON public.lead_erasure_requests
 FOR EACH ROW EXECUTE FUNCTION amc_acl.lead_erasure_asked();

-- The only door to an erasure. Who decides is the signed person of the transaction, never an argument. It answers how many forms
-- lost their contact: all that the request names, or nothing happens.
CREATE FUNCTION amc_acl.decide_lead_erasure(r text, d text) RETURNS integer
LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path=pg_catalog, pg_temp AS $$
DECLARE u text:=current_setting('amc.user_id',true); t text:=current_setting('amc.tenant_id',true);
 q public.lead_erasure_requests%ROWTYPE; gone integer:=0; masks integer;
BEGIN
 IF amc_acl.knowledge_read(t,'restricted') IS NOT TRUE THEN RAISE insufficient_privilege; END IF;
 SELECT * INTO q FROM public.lead_erasure_requests WHERE tenant_id=t AND id=r;
 IF NOT FOUND THEN RAISE insufficient_privilege; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('leads:'||q.tenant_id||':'||q.client_id,145));
 PERFORM 1 FROM public.memberships WHERE tenant_id=t AND user_id=u AND role IN ('admin','owner') FOR SHARE;
 IF NOT FOUND THEN RAISE insufficient_privilege; END IF;
 IF d='approved' THEN
   IF q.asked_by=u THEN
     RAISE EXCEPTION 'The person who asked does not approve' USING ERRCODE='42501';
   END IF;
   PERFORM 1 FROM public.memberships WHERE tenant_id=t AND user_id=q.asked_by AND role IN ('admin','owner') FOR SHARE;
   IF NOT FOUND THEN
     RAISE EXCEPTION 'The person who asked is no longer an administrator' USING ERRCODE='42501';
   END IF;
 END IF;
 -- The primary key refuses a second decision, the checks of the table every other pair of people.
 INSERT INTO public.lead_erasure_decisions (request_id,tenant_id,client_id,asked_by,decision,decided_by,decided_at)
  VALUES (q.id,q.tenant_id,q.client_id,q.asked_by,d,u,clock_timestamp());
 IF d='approved' THEN
   DELETE FROM public.lead_contact_masks k WHERE (k.tenant_id,k.client_id)=(q.tenant_id,q.client_id) AND q.form_ids ? k.form_id::text;
   GET DIAGNOSTICS masks = ROW_COUNT;
   DELETE FROM public.lead_contacts k WHERE (k.tenant_id,k.client_id)=(q.tenant_id,q.client_id) AND q.form_ids ? k.form_id::text;
   GET DIAGNOSTICS gone = ROW_COUNT;
   IF gone <> jsonb_array_length(q.form_ids) OR masks <> gone THEN
     RAISE EXCEPTION 'The contacts of this request changed' USING ERRCODE='55000';
   END IF;
 END IF;
 RETURN gone;
END $$;
REVOKE ALL ON FUNCTION amc_acl.decide_lead_erasure(text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.decide_lead_erasure(text,text) TO amc_runtime;

INSERT INTO amc_acl.lead_contact_versions VALUES (1);
