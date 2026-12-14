-- Influence line version 4 (AD-60, part three of MKT-14 beyond its acceptance signal): the agreement file of a prospect.
-- Shares amc_acl.influence_versions -> [1, 2, 3, 4]; the core sequence stays at 27.
-- An agreement line stands on a prospect of a brief that was handed over. A revision of the line names the consent form and
-- its digest and a fee with its currency and its unit; revisions take inserts only, so a change of content is a new revision.
-- The contact of the client approves a line by the number and the digest of its current revision, once per revision; whether
-- an approval counts is computed when the line is read, never stored. The contract of the line goes drafted, then
-- sent_outside, then signed; the database itself refuses signed on a line without an approval for the revision that is
-- current. A signed line is fixed. Nothing is sent or signed here: sent_outside only records that it happened elsewhere.

CREATE TABLE public.influence_agreements (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 brief_id varchar(36) NOT NULL,
 prospect_id varchar(36) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 current_revision integer NOT NULL,
 contract varchar(12) NOT NULL,
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, brief_id) REFERENCES public.influence_briefs (tenant_id, id),
 FOREIGN KEY (tenant_id, prospect_id) REFERENCES public.influence_prospects (tenant_id, id),
 CONSTRAINT uq_influence_agreements_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_agreements_request UNIQUE (tenant_id, author_id, request_key),
 CONSTRAINT influence_agreements_number CHECK (current_revision > 0),
 CONSTRAINT influence_agreements_contract CHECK (contract IN ('drafted','sent_outside','signed')),
 CONSTRAINT influence_agreements_digest CHECK (length(request_digest) = 64)
);
CREATE INDEX ix_influence_agreements_brief ON public.influence_agreements (tenant_id, brief_id, prospect_id);
ALTER TABLE public.influence_agreements ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_agreements FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_agreements FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_agreements TO amc_runtime;
-- A line is never removed and keeps its brief, its prospect, its author and its request; only the pointer to the current
-- revision and the contract move.
GRANT UPDATE (current_revision, contract, updated_at) ON public.influence_agreements TO amc_runtime;
-- A line is read by whoever reads its brief; the policy of the brief narrows the lookup.
CREATE POLICY influence_agreement_read ON public.influence_agreements FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_briefs b WHERE (b.tenant_id,b.id)=(influence_agreements.tenant_id,influence_agreements.brief_id)));
-- Only staff write a line, at its first revision, drafted, on a prospect of its own brief that was handed over.
CREATE POLICY influence_agreement_add ON public.influence_agreements FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND author_id=current_setting('amc.user_id',true)
 AND current_revision=1 AND contract='drafted'
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.influence_prospects p JOIN public.influence_briefs b ON (b.tenant_id,b.id)=(p.tenant_id,p.brief_id)
             WHERE (p.tenant_id,p.id)=(influence_agreements.tenant_id,influence_agreements.prospect_id)
               AND p.brief_id=influence_agreements.brief_id AND b.status='handed_over'));
CREATE POLICY influence_agreement_change ON public.influence_agreements FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

-- A line is fixed but for its pointer and its contract; a change changes something.
CREATE FUNCTION amc_acl.influence_agreement_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.brief_id IS DISTINCT FROM OLD.brief_id
    OR NEW.prospect_id IS DISTINCT FROM OLD.prospect_id OR NEW.author_id IS DISTINCT FROM OLD.author_id
    OR NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.request_digest IS DISTINCT FROM OLD.request_digest
    OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'An agreement line keeps its brief, its prospect, its author and its request' USING ERRCODE='55000';
 END IF;
 IF NEW.current_revision IS NOT DISTINCT FROM OLD.current_revision AND NEW.contract IS NOT DISTINCT FROM OLD.contract THEN
   RAISE EXCEPTION 'A change of an agreement line changes something' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_agreement_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_agreement_fixed BEFORE UPDATE ON public.influence_agreements
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_agreement_fixed();

-- The pointer moves one step at a time, to the next revision, written by the staff member who moves it, on a line whose
-- contract is not signed yet.
CREATE FUNCTION amc_acl.influence_agreement_pointer() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; wanted text;
BEGIN
 IF NEW.current_revision IS DISTINCT FROM OLD.current_revision THEN
   IF NEW.current_revision <> OLD.current_revision + 1 THEN
     RAISE EXCEPTION 'Every change of an agreement line moves its revision by one' USING ERRCODE='55000';
   END IF;
   staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
   wanted := CASE WHEN OLD.contract <> 'signed'
                       AND EXISTS (SELECT 1 FROM public.influence_prospects p JOIN public.influence_briefs b ON (b.tenant_id,b.id)=(p.tenant_id,p.brief_id)
                                   WHERE (p.tenant_id,p.id)=(NEW.tenant_id,NEW.prospect_id) AND p.brief_id=NEW.brief_id AND b.status='handed_over')
                       AND EXISTS (SELECT 1 FROM public.influence_agreement_revisions r
                                   WHERE (r.tenant_id,r.agreement_id,r.revision)=(NEW.tenant_id,NEW.id,NEW.current_revision)
                                     AND r.author_id=current_setting('amc.user_id',true))
                  THEN 'staff' ELSE 'nobody' END;
   IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) THEN
     RAISE EXCEPTION 'The current revision of an agreement line moves to the next revision, written by the staff member who moves it, before the contract is signed' USING ERRCODE='42501';
   END IF;
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_agreement_pointer() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_agreement_pointer BEFORE UPDATE ON public.influence_agreements
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_agreement_pointer();

-- The contract goes drafted, then sent outside, then signed, and never back; signed only on a line that carries an approval
-- for the revision that is current, with the digest of that revision. Who steps a contract is kept by the update policy.
CREATE FUNCTION amc_acl.influence_agreement_contract() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.contract IS DISTINCT FROM OLD.contract THEN
   IF NOT ((OLD.contract='drafted' AND NEW.contract='sent_outside') OR (OLD.contract='sent_outside' AND NEW.contract='signed')) THEN
     RAISE EXCEPTION 'A contract goes from drafted to sent outside, then to signed; it never goes back' USING ERRCODE='42501';
   END IF;
   IF NEW.contract='signed' AND NOT EXISTS (
        SELECT 1 FROM public.influence_agreement_approvals a
        JOIN public.influence_agreement_revisions r ON (r.tenant_id,r.agreement_id,r.revision)=(a.tenant_id,a.agreement_id,a.revision)
        WHERE (a.tenant_id,a.agreement_id,a.revision)=(NEW.tenant_id,NEW.id,NEW.current_revision) AND r.digest=a.digest) THEN
     RAISE EXCEPTION 'A contract is recorded as signed only on a line the client approved at its current revision' USING ERRCODE='42501';
   END IF;
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_agreement_contract() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_agreement_contract BEFORE UPDATE ON public.influence_agreements
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_agreement_contract();

-- A revision of a line is written by staff: the first one by the author of the line, each later one as the next number,
-- before the contract is signed.
CREATE TABLE public.influence_agreement_revisions (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 agreement_id varchar(36) NOT NULL,
 revision integer NOT NULL,
 consent_form varchar(200) NOT NULL,
 consent_digest varchar(64) NOT NULL,
 fee_amount varchar(40) NOT NULL,
 fee_currency varchar(3) NOT NULL,
 fee_unit varchar(80) NOT NULL,
 digest varchar(64) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, agreement_id) REFERENCES public.influence_agreements (tenant_id, id),
 CONSTRAINT uq_influence_agreement_revisions_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_agreement_revisions UNIQUE (tenant_id, agreement_id, revision),
 CONSTRAINT influence_agreement_revisions_number CHECK (revision > 0),
 CONSTRAINT influence_agreement_revisions_content CHECK (length(trim(consent_form)) > 0 AND length(trim(fee_unit)) > 0),
 CONSTRAINT influence_agreement_revisions_digest CHECK (length(consent_digest) = 64 AND length(digest) = 64)
);
CREATE INDEX ix_influence_agreement_revisions_agreement ON public.influence_agreement_revisions (tenant_id, agreement_id, revision);
ALTER TABLE public.influence_agreement_revisions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_agreement_revisions FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_agreement_revisions FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_agreement_revisions TO amc_runtime;
CREATE POLICY influence_agreement_revision_read ON public.influence_agreement_revisions FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_agreements a WHERE (a.tenant_id,a.id)=(influence_agreement_revisions.tenant_id,influence_agreement_revisions.agreement_id)));
CREATE POLICY influence_agreement_revision_add ON public.influence_agreement_revisions FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND author_id=current_setting('amc.user_id',true)
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.influence_agreements a
             JOIN public.influence_prospects p ON (p.tenant_id,p.id)=(a.tenant_id,a.prospect_id)
             JOIN public.influence_briefs b ON (b.tenant_id,b.id)=(p.tenant_id,p.brief_id)
             WHERE (a.tenant_id,a.id)=(influence_agreement_revisions.tenant_id,influence_agreement_revisions.agreement_id)
               AND p.brief_id=a.brief_id AND b.status='handed_over' AND a.contract <> 'signed'
               AND (influence_agreement_revisions.revision = a.current_revision + 1
                    OR (influence_agreement_revisions.revision = 1 AND a.current_revision = 1 AND a.author_id = influence_agreement_revisions.author_id))));

-- One approval of the client per revision, each naming the revision and the digest that were current when it was given.
CREATE TABLE public.influence_agreement_approvals (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 agreement_id varchar(36) NOT NULL,
 revision integer NOT NULL,
 digest varchar(64) NOT NULL,
 approver_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, agreement_id) REFERENCES public.influence_agreements (tenant_id, id),
 CONSTRAINT uq_influence_agreement_approvals_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_agreement_approvals UNIQUE (tenant_id, agreement_id, revision),
 CONSTRAINT influence_agreement_approvals_number CHECK (revision > 0),
 CONSTRAINT influence_agreement_approvals_digest CHECK (length(digest) = 64)
);
CREATE INDEX ix_influence_agreement_approvals_agreement ON public.influence_agreement_approvals (tenant_id, agreement_id, revision);
ALTER TABLE public.influence_agreement_approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_agreement_approvals FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_agreement_approvals FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_agreement_approvals TO amc_runtime;
CREATE POLICY influence_agreement_approval_read ON public.influence_agreement_approvals FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_agreements a WHERE (a.tenant_id,a.id)=(influence_agreement_approvals.tenant_id,influence_agreement_approvals.agreement_id)));
-- An approval is written by the contact of the client of the brief, for the revision that is current, with the digest of that
-- revision, on a line that is not signed.
CREATE POLICY influence_agreement_approval_add ON public.influence_agreement_approvals FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND approver_id=current_setting('amc.user_id',true)
 AND amc_acl.client_scope(tenant_id) IS NOT NULL
 AND EXISTS (SELECT 1 FROM public.influence_agreements a
             JOIN public.influence_briefs b ON (b.tenant_id,b.id)=(a.tenant_id,a.brief_id)
             JOIN public.influence_agreement_revisions r ON (r.tenant_id,r.agreement_id,r.revision)=(a.tenant_id,a.id,a.current_revision)
             WHERE (a.tenant_id,a.id)=(influence_agreement_approvals.tenant_id,influence_agreement_approvals.agreement_id)
               AND b.status='handed_over' AND b.client_id = amc_acl.client_scope(influence_agreement_approvals.tenant_id)
               AND a.contract <> 'signed'
               AND influence_agreement_approvals.revision = a.current_revision AND influence_agreement_approvals.digest = r.digest));

-- Revisions and approvals take inserts only.
CREATE FUNCTION amc_acl.influence_agreement_history_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Revisions and approvals of an agreement line are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_agreement_history_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_agreement_revision_fixed BEFORE UPDATE OR DELETE ON public.influence_agreement_revisions
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_agreement_history_fixed();
CREATE TRIGGER influence_agreement_approval_fixed BEFORE UPDATE OR DELETE ON public.influence_agreement_approvals
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_agreement_history_fixed();

INSERT INTO amc_acl.influence_versions VALUES (4);
