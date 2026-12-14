-- Influence line version 2 (AD-60, part one of MKT-14 beyond its acceptance signal): the research list and the shortlist of a
-- brief that was handed over. Shares amc_acl.influence_versions -> [1, 2]; the core sequence stays at 27.
-- A prospect is what staff know about a KOL, a KOC or a media outlet; every change moves its version by one. The contact of
-- the client approves or rejects a shortlisted prospect by naming the digest of the content read; the decision that counts
-- is the newest one for the content that is current, so an edit makes every earlier decision stop counting. Staff record the
-- outcome (contacted, then agreed or declined) on a shortlisted prospect the client approved at its current content; after
-- agreed or declined the prospect keeps its content and its list. Decisions take inserts only.

CREATE TABLE public.influence_prospects (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 brief_id varchar(36) NOT NULL,
 kind varchar(8) NOT NULL,
 name varchar(160) NOT NULL,
 outlet varchar(120) NOT NULL,
 topic varchar(160) NOT NULL,
 region varchar(80) NOT NULL,
 language varchar(32) NOT NULL,
 audience varchar(80) NOT NULL,
 fee varchar(80) NOT NULL,
 source_note varchar(400) NOT NULL,
 fit_reason varchar(400) NOT NULL,
 status varchar(12) NOT NULL,
 version integer NOT NULL,
 outcome varchar(12),
 outcome_at timestamptz,
 outcome_by varchar(36),
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 content_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, brief_id) REFERENCES public.influence_briefs (tenant_id, id),
 CONSTRAINT uq_influence_prospects_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_prospects_request UNIQUE (tenant_id, author_id, request_key),
 CONSTRAINT influence_prospects_kind CHECK (kind IN ('kol','koc','media')),
 CONSTRAINT influence_prospects_status CHECK (status IN ('researched','shortlisted')),
 CONSTRAINT influence_prospects_version CHECK (version > 0),
 CONSTRAINT influence_prospects_outcome CHECK (outcome IS NULL OR outcome IN ('contacted','agreed','declined')),
 CONSTRAINT influence_prospects_outcome_named CHECK ((outcome IS NULL AND outcome_at IS NULL AND outcome_by IS NULL)
                                                   OR (outcome IS NOT NULL AND outcome_at IS NOT NULL AND outcome_by IS NOT NULL)),
 CONSTRAINT influence_prospects_content CHECK (length(trim(name)) > 0 AND length(trim(outlet)) > 0 AND length(trim(topic)) > 0
                                               AND length(trim(region)) > 0 AND length(trim(language)) > 0 AND length(trim(audience)) > 0
                                               AND length(trim(fee)) > 0 AND length(trim(source_note)) > 0 AND length(trim(fit_reason)) > 0),
 CONSTRAINT influence_prospects_digest CHECK (length(request_digest) = 64 AND length(content_digest) = 64)
);
CREATE INDEX ix_influence_prospects_brief ON public.influence_prospects (tenant_id, brief_id, status);
ALTER TABLE public.influence_prospects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_prospects FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_prospects FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_prospects TO amc_runtime;
-- A prospect is never removed and keeps its brief, its kind, its author and its request; nothing is deleted.
GRANT UPDATE (name, outlet, topic, region, language, audience, fee, source_note, fit_reason, status, version, outcome, outcome_at, outcome_by,
              content_digest, updated_at) ON public.influence_prospects TO amc_runtime;
-- A prospect is read by whoever reads its brief; the policy of the brief narrows the lookup.
CREATE POLICY influence_prospect_read ON public.influence_prospects FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_briefs b WHERE (b.tenant_id,b.id)=(influence_prospects.tenant_id,influence_prospects.brief_id)));
-- Only staff write a prospect, at its first version, as researched without an outcome, in a brief that was handed over.
CREATE POLICY influence_prospect_add ON public.influence_prospects FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND author_id=current_setting('amc.user_id',true)
 AND version=1 AND status='researched' AND outcome IS NULL AND outcome_at IS NULL AND outcome_by IS NULL
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.influence_briefs b
             WHERE (b.tenant_id,b.id)=(influence_prospects.tenant_id,influence_prospects.brief_id) AND b.status='handed_over'));
CREATE POLICY influence_prospect_change ON public.influence_prospects FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

-- Every change moves the version by one and changes something; the digest moves with the content. A prospect that ended in an
-- outcome keeps its content and its list. A listing step and an outcome step name who may make them; an outcome is recorded on a
-- shortlisted prospect whose newest decision for its current content is an approval.
CREATE FUNCTION amc_acl.influence_prospect_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; changed boolean; wanted text;
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.brief_id IS DISTINCT FROM OLD.brief_id
    OR NEW.kind IS DISTINCT FROM OLD.kind OR NEW.author_id IS DISTINCT FROM OLD.author_id
    OR NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.request_digest IS DISTINCT FROM OLD.request_digest
    OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'A prospect keeps its brief, its kind, its author and its request' USING ERRCODE='55000';
 END IF;
 staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
 IF NOT staff THEN
   RAISE EXCEPTION 'Only staff change a prospect' USING ERRCODE='42501';
 END IF;
 IF NEW.version <> OLD.version + 1 THEN
   RAISE EXCEPTION 'Every change of a prospect moves its version by one' USING ERRCODE='55000';
 END IF;
 changed := NEW.name IS DISTINCT FROM OLD.name OR NEW.outlet IS DISTINCT FROM OLD.outlet OR NEW.topic IS DISTINCT FROM OLD.topic
    OR NEW.region IS DISTINCT FROM OLD.region OR NEW.language IS DISTINCT FROM OLD.language OR NEW.audience IS DISTINCT FROM OLD.audience
    OR NEW.fee IS DISTINCT FROM OLD.fee OR NEW.source_note IS DISTINCT FROM OLD.source_note OR NEW.fit_reason IS DISTINCT FROM OLD.fit_reason;
 IF changed <> (NEW.content_digest IS DISTINCT FROM OLD.content_digest) THEN
   RAISE EXCEPTION 'The digest of a prospect moves with its content' USING ERRCODE='55000';
 END IF;
 IF NOT changed AND NEW.status IS NOT DISTINCT FROM OLD.status AND NEW.outcome IS NOT DISTINCT FROM OLD.outcome THEN
   RAISE EXCEPTION 'A change of a prospect changes something' USING ERRCODE='55000';
 END IF;
 IF changed AND OLD.outcome IN ('agreed','declined') THEN
   RAISE EXCEPTION 'A prospect that ended in an outcome keeps its content' USING ERRCODE='55000';
 END IF;
 IF NEW.status IS DISTINCT FROM OLD.status THEN
   wanted := CASE WHEN (OLD.status, NEW.status) IN (('researched','shortlisted'),('shortlisted','researched')) THEN 'staff' ELSE 'nobody' END;
   IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) THEN
     RAISE EXCEPTION 'A prospect moves between the research list and the shortlist' USING ERRCODE='42501';
   END IF;
   IF OLD.outcome IN ('agreed','declined') THEN
     RAISE EXCEPTION 'A prospect that ended in an outcome keeps its list' USING ERRCODE='55000';
   END IF;
 END IF;
 IF NEW.outcome IS DISTINCT FROM OLD.outcome THEN
   wanted := CASE WHEN OLD.outcome IS NULL AND NEW.outcome = 'contacted' THEN 'staff'
                 WHEN OLD.outcome = 'contacted' AND NEW.outcome IN ('agreed','declined') THEN 'staff'
                 ELSE 'nobody' END;
   IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) THEN
     RAISE EXCEPTION 'An outcome goes from nothing to contacted, then to agreed or declined' USING ERRCODE='42501';
   END IF;
   IF NEW.outcome_at IS NULL OR NEW.outcome_by IS DISTINCT FROM current_setting('amc.user_id',true) THEN
     RAISE EXCEPTION 'An outcome names its time and the staff member who recorded it' USING ERRCODE='55000';
   END IF;
   IF NEW.status <> 'shortlisted' OR NOT EXISTS (
      SELECT 1 FROM public.influence_prospect_decisions d
      WHERE (d.tenant_id,d.prospect_id)=(NEW.tenant_id,NEW.id) AND d.decision='approved' AND d.digest=NEW.content_digest
        AND d.seq=(SELECT max(x.seq) FROM public.influence_prospect_decisions x WHERE (x.tenant_id,x.prospect_id)=(NEW.tenant_id,NEW.id))) THEN
     RAISE EXCEPTION 'An outcome is recorded on a shortlisted prospect the client approved at its current content' USING ERRCODE='42501';
   END IF;
 ELSIF NEW.outcome_at IS DISTINCT FROM OLD.outcome_at OR NEW.outcome_by IS DISTINCT FROM OLD.outcome_by THEN
   RAISE EXCEPTION 'The time and the author of an outcome are written with the outcome' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_prospect_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_prospect_step BEFORE UPDATE ON public.influence_prospects
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_prospect_step();

-- One decision per step of the list of a prospect. The policy itself requires what the brief asks: the decider is a contact of
-- the client of this brief, the prospect is on the shortlist, and the decision names the digest of the content that is current.
CREATE TABLE public.influence_prospect_decisions (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 prospect_id varchar(36) NOT NULL,
 seq integer NOT NULL,
 decision varchar(12) NOT NULL,
 prospect_version integer NOT NULL,
 digest varchar(64) NOT NULL,
 reason varchar(400),
 decider_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, prospect_id) REFERENCES public.influence_prospects (tenant_id, id),
 CONSTRAINT uq_influence_prospect_decisions_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_prospect_decisions_seq UNIQUE (tenant_id, prospect_id, seq),
 CONSTRAINT influence_prospect_decisions_seq CHECK (seq > 0),
 CONSTRAINT influence_prospect_decisions_name CHECK (decision IN ('approved','rejected')),
 CONSTRAINT influence_prospect_decisions_version CHECK (prospect_version > 0),
-- A NULL reason is no reason: `length(trim(NULL)) > 0` is NULL and a check passes on NULL.
 CONSTRAINT influence_prospect_decisions_reason CHECK (decision <> 'rejected' OR coalesce(length(trim(reason)), 0) > 0),
 CONSTRAINT influence_prospect_decisions_digest CHECK (length(digest) = 64)
);
CREATE INDEX ix_influence_prospect_decisions_prospect ON public.influence_prospect_decisions (tenant_id, prospect_id, seq);
ALTER TABLE public.influence_prospect_decisions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_prospect_decisions FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_prospect_decisions FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_prospect_decisions TO amc_runtime;
CREATE POLICY influence_decision_read ON public.influence_prospect_decisions FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_prospects p
         WHERE (p.tenant_id,p.id)=(influence_prospect_decisions.tenant_id,influence_prospect_decisions.prospect_id)));
CREATE POLICY influence_decision_add ON public.influence_prospect_decisions FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND decider_id=current_setting('amc.user_id',true)
 AND amc_acl.client_scope(tenant_id) IS NOT NULL
 AND EXISTS (SELECT 1 FROM public.influence_prospects p JOIN public.influence_briefs b ON (b.tenant_id,b.id)=(p.tenant_id,p.brief_id)
             WHERE (p.tenant_id,p.id)=(influence_prospect_decisions.tenant_id,influence_prospect_decisions.prospect_id)
               AND b.status='handed_over' AND b.client_id = amc_acl.client_scope(influence_prospect_decisions.tenant_id)
               AND p.status='shortlisted' AND influence_prospect_decisions.digest = p.content_digest));

CREATE FUNCTION amc_acl.influence_decision_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'The decisions of the client on a prospect are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_decision_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_decision_fixed BEFORE UPDATE OR DELETE ON public.influence_prospect_decisions
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_decision_fixed();

INSERT INTO amc_acl.influence_versions VALUES (2);
