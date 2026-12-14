-- Influence line version 6 (AD-60, part five of MKT-14 beyond its acceptance signal): the outcomes of a brief that was
-- handed over. Shares amc_acl.influence_versions -> [1, 2, 3, 4, 5, 6]; the core sequence stays at 27.
-- An outcome is about one prospect or one draft of the brief: where and when a post was published (the address is text and is
-- never loaded), the declared figures (reach, views, interactions, reposts), the source of the figures and its date. It is
-- declared until the digest of a receipt is recorded; then it is reconciled and takes no change. Totals are computed when they
-- are read, never stored. The contact of the client reads.

CREATE TABLE public.influence_outcomes (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 brief_id varchar(36) NOT NULL,
 prospect_id varchar(36),
 draft_id varchar(36),
 post_address varchar(240) NOT NULL,
 posted_on date NOT NULL,
 reach bigint NOT NULL,
 views bigint NOT NULL,
 interactions bigint NOT NULL,
 reposts bigint NOT NULL,
 source varchar(160) NOT NULL,
 source_date date NOT NULL,
 status varchar(10) NOT NULL,
 receipt_digest varchar(64),
 reconciled_at timestamptz,
 reconciled_by varchar(36) REFERENCES public.users(id),
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 version integer NOT NULL,
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, brief_id) REFERENCES public.influence_briefs (tenant_id, id),
 FOREIGN KEY (tenant_id, prospect_id) REFERENCES public.influence_prospects (tenant_id, id),
 FOREIGN KEY (tenant_id, draft_id) REFERENCES public.influence_drafts (tenant_id, id),
 CONSTRAINT uq_influence_outcomes_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_outcomes_request UNIQUE (tenant_id, author_id, request_key),
-- An outcome is about one prospect or one draft, never both and never neither.
 CONSTRAINT influence_outcomes_subject CHECK ((prospect_id IS NULL) <> (draft_id IS NULL)),
 CONSTRAINT influence_outcomes_address CHECK (length(trim(post_address)) > 0),
-- Every measurement names its source and the date of that source.
 CONSTRAINT influence_outcomes_source CHECK (length(trim(source)) > 0),
 CONSTRAINT influence_outcomes_figures CHECK (reach >= 0 AND views >= 0 AND interactions >= 0 AND reposts >= 0),
 CONSTRAINT influence_outcomes_dates CHECK (source_date >= posted_on),
 CONSTRAINT influence_outcomes_status CHECK (status IN ('declared','reconciled')),
-- A reconciled outcome carries the digest of its receipt, the time and the author of the reconcile; a declared one carries none.
 CONSTRAINT influence_outcomes_receipt CHECK ((status = 'reconciled' AND receipt_digest IS NOT NULL AND reconciled_at IS NOT NULL AND reconciled_by IS NOT NULL)
                                              OR (status = 'declared' AND receipt_digest IS NULL AND reconciled_at IS NULL AND reconciled_by IS NULL)),
 CONSTRAINT influence_outcomes_digest CHECK (receipt_digest IS NULL OR receipt_digest ~ '^[0-9a-f]{64}$'),
 CONSTRAINT influence_outcomes_version CHECK (version > 0),
 CONSTRAINT influence_outcomes_request CHECK (length(request_digest) = 64)
);
CREATE INDEX ix_influence_outcomes_brief ON public.influence_outcomes (tenant_id, brief_id, posted_on);
ALTER TABLE public.influence_outcomes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_outcomes FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_outcomes FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_outcomes TO amc_runtime;
-- An outcome keeps its post, its figures, its source, its author and its request; only the receipt and the version move.
GRANT UPDATE (status, receipt_digest, reconciled_at, reconciled_by, version, updated_at) ON public.influence_outcomes TO amc_runtime;
-- An outcome is read by whoever reads its brief; the policy of the brief narrows the lookup.
CREATE POLICY influence_outcome_read ON public.influence_outcomes FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_briefs b WHERE (b.tenant_id,b.id)=(influence_outcomes.tenant_id,influence_outcomes.brief_id)));
-- Only staff declare an outcome: at its first version, declared, on a brief that was handed over, about a prospect or a draft
-- of that brief.
CREATE POLICY influence_outcome_add ON public.influence_outcomes FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND author_id=current_setting('amc.user_id',true)
 AND version=1 AND status='declared' AND receipt_digest IS NULL AND reconciled_at IS NULL AND reconciled_by IS NULL
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.influence_briefs b
             WHERE (b.tenant_id,b.id)=(influence_outcomes.tenant_id,influence_outcomes.brief_id) AND b.status='handed_over')
 AND ((prospect_id IS NOT NULL AND draft_id IS NULL
       AND EXISTS (SELECT 1 FROM public.influence_prospects p
                   WHERE (p.tenant_id,p.id)=(influence_outcomes.tenant_id,influence_outcomes.prospect_id) AND p.brief_id=influence_outcomes.brief_id))
   OR (draft_id IS NOT NULL AND prospect_id IS NULL
       AND EXISTS (SELECT 1 FROM public.influence_drafts d
                   WHERE (d.tenant_id,d.id)=(influence_outcomes.tenant_id,influence_outcomes.draft_id) AND d.brief_id=influence_outcomes.brief_id))));
-- An outcome is changed by staff.
CREATE POLICY influence_outcome_change ON public.influence_outcomes FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

-- An outcome is fixed but for its receipt and its version; a change changes something; a reconciled outcome takes no change;
-- the receipt is written with the reconcile.
CREATE FUNCTION amc_acl.influence_outcome_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.brief_id IS DISTINCT FROM OLD.brief_id
    OR NEW.prospect_id IS DISTINCT FROM OLD.prospect_id OR NEW.draft_id IS DISTINCT FROM OLD.draft_id
    OR NEW.post_address IS DISTINCT FROM OLD.post_address OR NEW.posted_on IS DISTINCT FROM OLD.posted_on
    OR NEW.reach IS DISTINCT FROM OLD.reach OR NEW.views IS DISTINCT FROM OLD.views
    OR NEW.interactions IS DISTINCT FROM OLD.interactions OR NEW.reposts IS DISTINCT FROM OLD.reposts
    OR NEW.source IS DISTINCT FROM OLD.source OR NEW.source_date IS DISTINCT FROM OLD.source_date
    OR NEW.author_id IS DISTINCT FROM OLD.author_id OR NEW.request_key IS DISTINCT FROM OLD.request_key
    OR NEW.request_digest IS DISTINCT FROM OLD.request_digest OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'An outcome keeps its post, its figures, its source, its author and its request' USING ERRCODE='55000';
 END IF;
 IF NEW.status IS NOT DISTINCT FROM OLD.status AND NEW.receipt_digest IS NOT DISTINCT FROM OLD.receipt_digest
    AND NEW.reconciled_at IS NOT DISTINCT FROM OLD.reconciled_at AND NEW.reconciled_by IS NOT DISTINCT FROM OLD.reconciled_by THEN
   RAISE EXCEPTION 'A change of an outcome changes something' USING ERRCODE='55000';
 END IF;
 IF OLD.status = 'reconciled' THEN
   RAISE EXCEPTION 'A reconciled outcome takes no change' USING ERRCODE='55000';
 END IF;
 IF NEW.status IS NOT DISTINCT FROM OLD.status AND (NEW.receipt_digest IS DISTINCT FROM OLD.receipt_digest
    OR NEW.reconciled_at IS DISTINCT FROM OLD.reconciled_at OR NEW.reconciled_by IS DISTINCT FROM OLD.reconciled_by) THEN
   RAISE EXCEPTION 'The receipt of an outcome is written with its reconcile' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_outcome_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_outcome_fixed BEFORE UPDATE ON public.influence_outcomes
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_outcome_fixed();

-- An outcome is reconciled once, with the digest of its receipt, by the staff member who reconciles it; it never goes back.
CREATE FUNCTION amc_acl.influence_outcome_reconcile() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; wanted text;
BEGIN
 IF NEW.status IS DISTINCT FROM OLD.status THEN
   staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
   wanted := CASE WHEN OLD.status = 'declared' AND NEW.status = 'reconciled' AND NEW.receipt_digest IS NOT NULL
                       AND NEW.reconciled_at IS NOT NULL AND NEW.reconciled_by IS NOT NULL
                  THEN 'staff' ELSE 'nobody' END;
   IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) THEN
     RAISE EXCEPTION 'An outcome is reconciled once, with the digest of its receipt; it never goes back to declared' USING ERRCODE='42501';
   END IF;
   IF NEW.reconciled_by IS DISTINCT FROM current_setting('amc.user_id',true) THEN
     RAISE EXCEPTION 'The author of the reconcile is the staff member who reconciles the outcome' USING ERRCODE='55000';
   END IF;
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_outcome_reconcile() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_outcome_reconcile BEFORE UPDATE ON public.influence_outcomes
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_outcome_reconcile();

-- Every change moves the version by one.
CREATE FUNCTION amc_acl.influence_outcome_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.version <> OLD.version + 1 THEN
   RAISE EXCEPTION 'Every change of an outcome moves its version by one' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_outcome_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_outcome_step BEFORE UPDATE ON public.influence_outcomes
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_outcome_step();

INSERT INTO amc_acl.influence_versions VALUES (6);
