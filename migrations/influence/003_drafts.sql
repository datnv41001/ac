-- Influence line version 3 (AD-60, part two of MKT-14 beyond its acceptance signal): drafts of a brief that was handed over,
-- with the deterministic scope check. Shares amc_acl.influence_versions -> [1, 2, 3]; the core sequence stays at 27.
-- A draft (an outreach letter, a press release or a statement) carries numbered revisions, like an item of the brief. A scope
-- check names the revision and the digest of the draft it read and lists every quote and figure that is not in the wording
-- the client approved; whether a draft is within scope, and whether its mark counts, is computed when it is read, never
-- stored. One pass per revision. Revisions and checks take inserts only. The rule of the check runs in the application; the
-- database keeps what a check may name, and that its findings agree with its result.

CREATE TABLE public.influence_drafts (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 brief_id varchar(36) NOT NULL,
 kind varchar(16) NOT NULL,
 title varchar(160) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 current_revision integer NOT NULL,
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 checked_revision integer,
 checked_digest varchar(64),
 checked_at timestamptz,
 checked_by varchar(36) REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, brief_id) REFERENCES public.influence_briefs (tenant_id, id),
 CONSTRAINT uq_influence_drafts_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_drafts_request UNIQUE (tenant_id, author_id, request_key),
 CONSTRAINT influence_drafts_kind CHECK (kind IN ('outreach','press_release','statement')),
 CONSTRAINT influence_drafts_revision CHECK (current_revision > 0),
-- A mark names its revision, its digest, its time and its author together, or none of them.
 CONSTRAINT influence_drafts_mark CHECK ((checked_revision IS NULL AND checked_digest IS NULL AND checked_at IS NULL AND checked_by IS NULL)
                                         OR (checked_revision IS NOT NULL AND checked_revision > 0 AND checked_digest IS NOT NULL
                                             AND checked_at IS NOT NULL AND checked_by IS NOT NULL)),
 CONSTRAINT influence_drafts_digest CHECK (length(request_digest) = 64 AND length(coalesce(checked_digest, request_digest)) = 64)
);
CREATE INDEX ix_influence_drafts_brief ON public.influence_drafts (tenant_id, brief_id, kind);
ALTER TABLE public.influence_drafts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_drafts FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_drafts FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_drafts TO amc_runtime;
-- A draft is never removed and keeps its brief, its kind, its title, its author and its request; only the pointer to the
-- current revision and the mark move.
GRANT UPDATE (current_revision, checked_revision, checked_digest, checked_at, checked_by, updated_at) ON public.influence_drafts TO amc_runtime;
-- A draft is read by whoever reads its brief; the policy of the brief narrows the lookup.
CREATE POLICY influence_draft_read ON public.influence_drafts FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_briefs b WHERE (b.tenant_id,b.id)=(influence_drafts.tenant_id,influence_drafts.brief_id)));
-- Only staff write a draft, at its first revision, without a mark, in a brief that was handed over.
CREATE POLICY influence_draft_add ON public.influence_drafts FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND author_id=current_setting('amc.user_id',true)
 AND current_revision=1 AND checked_revision IS NULL
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.influence_briefs b
             WHERE (b.tenant_id,b.id)=(influence_drafts.tenant_id,influence_drafts.brief_id) AND b.status='handed_over'));
CREATE POLICY influence_draft_change ON public.influence_drafts FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

-- A draft is fixed but for its pointer and its mark; a change changes something; the time and the author of a mark are
-- written with the mark.
CREATE FUNCTION amc_acl.influence_draft_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean;
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.brief_id IS DISTINCT FROM OLD.brief_id
    OR NEW.kind IS DISTINCT FROM OLD.kind OR NEW.title IS DISTINCT FROM OLD.title OR NEW.author_id IS DISTINCT FROM OLD.author_id
    OR NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.request_digest IS DISTINCT FROM OLD.request_digest
    OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'A draft keeps its brief, its kind, its title, its author and its request' USING ERRCODE='55000';
 END IF;
 staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
 IF NOT staff THEN
   RAISE EXCEPTION 'Only staff change a draft' USING ERRCODE='42501';
 END IF;
 IF NEW.current_revision IS NOT DISTINCT FROM OLD.current_revision AND NEW.checked_revision IS NOT DISTINCT FROM OLD.checked_revision
    AND NEW.checked_digest IS NOT DISTINCT FROM OLD.checked_digest AND NEW.checked_at IS NOT DISTINCT FROM OLD.checked_at
    AND NEW.checked_by IS NOT DISTINCT FROM OLD.checked_by THEN
   RAISE EXCEPTION 'A change of a draft changes something' USING ERRCODE='55000';
 END IF;
 IF NEW.checked_revision IS NOT DISTINCT FROM OLD.checked_revision AND NEW.checked_digest IS NOT DISTINCT FROM OLD.checked_digest
    AND (NEW.checked_at IS DISTINCT FROM OLD.checked_at OR NEW.checked_by IS DISTINCT FROM OLD.checked_by) THEN
   RAISE EXCEPTION 'The time and the author of a mark are written with the mark' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_draft_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_draft_fixed BEFORE UPDATE ON public.influence_drafts
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_draft_fixed();

-- The pointer moves one step at a time, to the next revision, written by the staff member who moves it, in a brief that was
-- handed over.
CREATE FUNCTION amc_acl.influence_draft_pointer() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; wanted text;
BEGIN
 IF NEW.current_revision IS DISTINCT FROM OLD.current_revision THEN
   IF NEW.current_revision <> OLD.current_revision + 1 THEN
     RAISE EXCEPTION 'Every change of a draft moves its revision by one' USING ERRCODE='55000';
   END IF;
   staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
   wanted := CASE WHEN EXISTS (SELECT 1 FROM public.influence_briefs b
                                WHERE (b.tenant_id,b.id)=(NEW.tenant_id,NEW.brief_id) AND b.status='handed_over')
                       AND EXISTS (SELECT 1 FROM public.influence_draft_revisions r
                                   WHERE (r.tenant_id,r.draft_id,r.revision)=(NEW.tenant_id,NEW.id,NEW.current_revision)
                                     AND r.author_id=current_setting('amc.user_id',true))
                  THEN 'staff' ELSE 'nobody' END;
   IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) THEN
     RAISE EXCEPTION 'The current revision of a draft moves to the next revision, written by the staff member who moves it' USING ERRCODE='42501';
   END IF;
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_draft_pointer() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_draft_pointer BEFORE UPDATE ON public.influence_drafts
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_draft_pointer();

-- A mark names the revision that is current with its digest and a check that found it within scope; it is written for the
-- first time or moves forward, and it is never cleared.
CREATE FUNCTION amc_acl.influence_draft_mark() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; wanted text;
BEGIN
 IF NEW.checked_revision IS DISTINCT FROM OLD.checked_revision OR NEW.checked_digest IS DISTINCT FROM OLD.checked_digest
    OR NEW.checked_at IS DISTINCT FROM OLD.checked_at OR NEW.checked_by IS DISTINCT FROM OLD.checked_by THEN
   staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
   wanted := CASE WHEN NEW.checked_revision IS NOT NULL AND NEW.checked_revision = NEW.current_revision
                       AND (OLD.checked_revision IS NULL OR NEW.checked_revision > OLD.checked_revision)
                       AND NEW.checked_digest = (SELECT r.digest FROM public.influence_draft_revisions r
                                                 WHERE (r.tenant_id,r.draft_id,r.revision)=(NEW.tenant_id,NEW.id,NEW.checked_revision))
                       AND EXISTS (SELECT 1 FROM public.influence_scope_checks c
                                   WHERE (c.tenant_id,c.draft_id,c.revision,c.digest,c.result)
                                      =(NEW.tenant_id,NEW.id,NEW.checked_revision,NEW.checked_digest,'within_scope'))
                  THEN 'staff' ELSE 'nobody' END;
   IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) THEN
     RAISE EXCEPTION 'A draft is marked as checked for its current revision, with the digest a check found within scope; a mark only moves forward' USING ERRCODE='42501';
   END IF;
   IF NEW.checked_by IS DISTINCT FROM current_setting('amc.user_id',true) THEN
     RAISE EXCEPTION 'The author of a mark is the staff member who set it' USING ERRCODE='55000';
   END IF;
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_draft_mark() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_draft_mark BEFORE UPDATE ON public.influence_drafts
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_draft_mark();

-- A revision of a draft is written by staff: the first one by the author of the draft, each later one as the next number.
CREATE TABLE public.influence_draft_revisions (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 draft_id varchar(36) NOT NULL,
 revision integer NOT NULL,
 content text NOT NULL,
 digest varchar(64) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, draft_id) REFERENCES public.influence_drafts (tenant_id, id),
 CONSTRAINT uq_influence_draft_revisions_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_draft_revisions UNIQUE (tenant_id, draft_id, revision),
 CONSTRAINT influence_draft_revisions_number CHECK (revision > 0),
 CONSTRAINT influence_draft_revisions_content CHECK (length(trim(content)) > 0),
 CONSTRAINT influence_draft_revisions_digest CHECK (length(digest) = 64)
);
CREATE INDEX ix_influence_draft_revisions_draft ON public.influence_draft_revisions (tenant_id, draft_id, revision);
ALTER TABLE public.influence_draft_revisions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_draft_revisions FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_draft_revisions FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_draft_revisions TO amc_runtime;
CREATE POLICY influence_draft_revision_read ON public.influence_draft_revisions FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_drafts d WHERE (d.tenant_id,d.id)=(influence_draft_revisions.tenant_id,influence_draft_revisions.draft_id)));
CREATE POLICY influence_draft_revision_add ON public.influence_draft_revisions FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND author_id=current_setting('amc.user_id',true)
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.influence_drafts d JOIN public.influence_briefs b ON (b.tenant_id,b.id)=(d.tenant_id,d.brief_id)
             WHERE (d.tenant_id,d.id)=(influence_draft_revisions.tenant_id,influence_draft_revisions.draft_id) AND b.status='handed_over'
               AND (influence_draft_revisions.revision = d.current_revision + 1
                    OR (influence_draft_revisions.revision = 1 AND d.current_revision = 1 AND d.author_id = influence_draft_revisions.author_id))));

-- One scope check per request, each naming the revision and the digest of the draft it read. A pass has nothing to report
-- and a failure names something; there is at most one pass per revision.
CREATE TABLE public.influence_scope_checks (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 draft_id varchar(36) NOT NULL,
 seq integer NOT NULL,
 revision integer NOT NULL,
 digest varchar(64) NOT NULL,
 result varchar(16) NOT NULL,
 findings text NOT NULL,
 checked_by varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, draft_id) REFERENCES public.influence_drafts (tenant_id, id),
 CONSTRAINT uq_influence_scope_checks_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_scope_checks_seq UNIQUE (tenant_id, draft_id, seq),
 CONSTRAINT influence_scope_checks_number CHECK (seq > 0 AND revision > 0),
 CONSTRAINT influence_scope_checks_result CHECK (result IN ('within_scope','outside_scope')),
 CONSTRAINT influence_scope_checks_digest CHECK (length(digest) = 64),
 CONSTRAINT influence_scope_checks_findings CHECK (CASE WHEN result = 'within_scope' THEN findings = '[]' ELSE findings <> '[]' END)
);
CREATE INDEX ix_influence_scope_checks_draft ON public.influence_scope_checks (tenant_id, draft_id, seq);
CREATE UNIQUE INDEX uq_influence_scope_checks_pass ON public.influence_scope_checks (tenant_id, draft_id, revision) WHERE result = 'within_scope';
ALTER TABLE public.influence_scope_checks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_scope_checks FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_scope_checks FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_scope_checks TO amc_runtime;
CREATE POLICY influence_scope_check_read ON public.influence_scope_checks FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_drafts d WHERE (d.tenant_id,d.id)=(influence_scope_checks.tenant_id,influence_scope_checks.draft_id)));
-- A check is written by staff for the revision that is current, with the digest of that revision.
CREATE POLICY influence_scope_check_add ON public.influence_scope_checks FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND checked_by=current_setting('amc.user_id',true)
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.influence_drafts d
             JOIN public.influence_briefs b ON (b.tenant_id,b.id)=(d.tenant_id,d.brief_id)
             JOIN public.influence_draft_revisions r ON (r.tenant_id,r.draft_id,r.revision)=(d.tenant_id,d.id,d.current_revision)
             WHERE (d.tenant_id,d.id)=(influence_scope_checks.tenant_id,influence_scope_checks.draft_id) AND b.status='handed_over'
               AND influence_scope_checks.revision = d.current_revision AND influence_scope_checks.digest = r.digest));

-- Revisions and checks take inserts only.
CREATE FUNCTION amc_acl.influence_draft_history_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Revisions and scope checks of a draft are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_draft_history_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_draft_revision_fixed BEFORE UPDATE OR DELETE ON public.influence_draft_revisions
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_draft_history_fixed();
CREATE TRIGGER influence_scope_check_fixed BEFORE UPDATE OR DELETE ON public.influence_scope_checks
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_draft_history_fixed();

INSERT INTO amc_acl.influence_versions VALUES (3);
