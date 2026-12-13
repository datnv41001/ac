-- Tighten amc_acl.quote_step() so any disallowed state transition (wanted = 'nobody') raises 42501 instead of passing.
CREATE OR REPLACE FUNCTION amc_acl.quote_step() RETURNS trigger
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
 IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) OR (wanted = 'contact' AND NOT contact) THEN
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

INSERT INTO amc_acl.quote_versions VALUES (4);
