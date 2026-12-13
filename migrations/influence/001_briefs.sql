-- PR & Influence in the sandbox (module MKT-14), an independent product-module line like the commercial module: the core
-- sequence stays at 27. A communication brief of one client holds items of three kinds (image rights, a claim, a KOL
-- statement). An item carries numbered revisions. An approval names one revision and its digest and is accepted for the
-- current revision only, so a new revision makes every earlier approval stop counting. A brief is handed over once every
-- item is approved at its current revision; afterwards it does not change. Revisions and approvals take inserts only.
-- Re-run only through the migration publisher.
CREATE TABLE amc_acl.influence_versions (version integer PRIMARY KEY);
REVOKE ALL ON amc_acl.influence_versions FROM PUBLIC,amc_runtime;
GRANT SELECT ON amc_acl.influence_versions TO amc_runtime;

CREATE TABLE public.influence_briefs (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 client_id varchar(36) NOT NULL,
 brand_id varchar(36),
 title varchar(160) NOT NULL,
 status varchar(12) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 handed_over_at timestamptz,
 handed_over_by varchar(36),
 CONSTRAINT uq_influence_briefs_tenant_id UNIQUE (tenant_id, id),
 FOREIGN KEY (tenant_id, client_id) REFERENCES public.clients (tenant_id, id),
 FOREIGN KEY (tenant_id, client_id, brand_id) REFERENCES public.brands (tenant_id, client_id, id),
 CONSTRAINT uq_influence_briefs_request UNIQUE (tenant_id, author_id, request_key),
 CONSTRAINT influence_briefs_title CHECK (length(trim(title)) > 0),
 CONSTRAINT influence_briefs_digest CHECK (length(request_digest) = 64),
 CONSTRAINT influence_briefs_status CHECK (status IN ('draft','handed_over')),
 CONSTRAINT influence_briefs_handed CHECK (status <> 'handed_over' OR (handed_over_at IS NOT NULL AND handed_over_by IS NOT NULL)),
 CONSTRAINT influence_briefs_open CHECK (status = 'handed_over' OR (handed_over_at IS NULL AND handed_over_by IS NULL))
);
CREATE INDEX ix_influence_briefs_client ON public.influence_briefs (tenant_id, client_id, created_at);

ALTER TABLE public.influence_briefs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_briefs FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_briefs FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_briefs TO amc_runtime;
-- Everything but the handover is fixed once written; the handover is written once.
GRANT UPDATE (status, handed_over_at, handed_over_by) ON public.influence_briefs TO amc_runtime;
-- Staff of the tenant read every brief; a contact of a client reads those of the client named in their own membership.
-- The scope is looked up in the membership, never taken from the row: an unknown actor has no scope at all.
CREATE POLICY influence_brief_read ON public.influence_briefs FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND coalesce(current_setting('amc.worker_campaign',true),'')=''
 AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
      OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id = amc_acl.client_scope(tenant_id))));
-- Only staff write a brief, and it starts as a draft.
CREATE POLICY influence_brief_add ON public.influence_briefs FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND author_id=current_setting('amc.user_id',true)
 AND status='draft' AND handed_over_at IS NULL AND handed_over_by IS NULL
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));
CREATE POLICY influence_brief_change ON public.influence_briefs FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

-- The handover is written once, by its actor, while every item is approved at its current revision; the rest is fixed.
CREATE FUNCTION amc_acl.influence_brief_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.client_id IS DISTINCT FROM OLD.client_id
    OR NEW.brand_id IS DISTINCT FROM OLD.brand_id OR NEW.title IS DISTINCT FROM OLD.title OR NEW.author_id IS DISTINCT FROM OLD.author_id
    OR NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.request_digest IS DISTINCT FROM OLD.request_digest
    OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'A brief is fixed; only its handover is written' USING ERRCODE='55000';
 END IF;
 IF (NEW.status IS DISTINCT FROM OLD.status OR NEW.handed_over_at IS DISTINCT FROM OLD.handed_over_at OR NEW.handed_over_by IS DISTINCT FROM OLD.handed_over_by)
    AND NOT (OLD.status = 'draft' AND OLD.handed_over_at IS NULL AND OLD.handed_over_by IS NULL
             AND NEW.status = 'handed_over' AND NEW.handed_over_at IS NOT NULL AND NEW.handed_over_by = current_setting('amc.user_id',true)
             AND EXISTS (SELECT 1 FROM public.influence_items i WHERE (i.tenant_id,i.brief_id)=(NEW.tenant_id,NEW.id))
             AND NOT EXISTS (SELECT 1 FROM public.influence_items i WHERE (i.tenant_id,i.brief_id)=(NEW.tenant_id,NEW.id)
                             AND NOT EXISTS (SELECT 1 FROM public.influence_approvals a WHERE (a.tenant_id,a.item_id,a.revision)=(i.tenant_id,i.id,i.current_revision)))) THEN
   RAISE EXCEPTION 'A brief is handed over once, by its actor, when every item is approved at its current revision' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_brief_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_brief_step BEFORE UPDATE ON public.influence_briefs
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_brief_step();

CREATE TABLE public.influence_items (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 brief_id varchar(36) NOT NULL,
 kind varchar(16) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 current_revision integer NOT NULL,
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, brief_id) REFERENCES public.influence_briefs (tenant_id, id),
 CONSTRAINT uq_influence_items_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT influence_items_kind CHECK (kind IN ('image','claim','statement')),
 CONSTRAINT influence_items_revision CHECK (current_revision > 0)
);
CREATE INDEX ix_influence_items_brief ON public.influence_items (tenant_id, brief_id, kind);
ALTER TABLE public.influence_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_items FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_items FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_items TO amc_runtime;
-- Everything but the pointer to the current revision is fixed once written; a change is a new revision.
GRANT UPDATE (current_revision) ON public.influence_items TO amc_runtime;
CREATE POLICY influence_item_read ON public.influence_items FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_briefs b WHERE (b.tenant_id,b.id)=(influence_items.tenant_id,influence_items.brief_id)));
-- Only staff write an item, at its first revision, in a brief that is a draft.
CREATE POLICY influence_item_add ON public.influence_items FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND author_id=current_setting('amc.user_id',true) AND current_revision=1
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.influence_briefs b WHERE (b.tenant_id,b.id)=(influence_items.tenant_id,influence_items.brief_id) AND b.status='draft'));
CREATE POLICY influence_item_change ON public.influence_items FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

-- The pointer moves one step at a time, to a revision the actor wrote, while the brief is a draft.
CREATE FUNCTION amc_acl.influence_item_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.brief_id IS DISTINCT FROM OLD.brief_id
    OR NEW.kind IS DISTINCT FROM OLD.kind OR NEW.author_id IS DISTINCT FROM OLD.author_id OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'An item is fixed; a change is a new revision' USING ERRCODE='55000';
 END IF;
 IF NEW.current_revision IS DISTINCT FROM OLD.current_revision
    AND (NEW.current_revision <> OLD.current_revision + 1
         OR NOT EXISTS (SELECT 1 FROM public.influence_briefs b WHERE (b.tenant_id,b.id)=(NEW.tenant_id,NEW.brief_id) AND b.status='draft')
         OR NOT EXISTS (SELECT 1 FROM public.influence_item_revisions r WHERE (r.tenant_id,r.item_id,r.revision)=(NEW.tenant_id,NEW.id,NEW.current_revision)
                        AND r.author_id=current_setting('amc.user_id',true))) THEN
   RAISE EXCEPTION 'The current revision moves to the next revision, written by the actor, while the brief is a draft' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_item_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_item_step BEFORE UPDATE ON public.influence_items
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_item_step();

-- A revision is written by staff: the first one by the author of the item, each later one as the next number of a draft brief.
CREATE TABLE public.influence_item_revisions (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 item_id varchar(36) NOT NULL,
 revision integer NOT NULL,
 content text NOT NULL,
 digest varchar(64) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, item_id) REFERENCES public.influence_items (tenant_id, id),
 CONSTRAINT uq_influence_item_revisions_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_item_revisions UNIQUE (tenant_id, item_id, revision),
 CONSTRAINT influence_item_revisions_number CHECK (revision > 0),
 CONSTRAINT influence_item_revisions_content CHECK (length(trim(content)) > 0),
 CONSTRAINT influence_item_revisions_digest CHECK (length(digest) = 64)
);
CREATE INDEX ix_influence_item_revisions_item ON public.influence_item_revisions (tenant_id, item_id, revision);
ALTER TABLE public.influence_item_revisions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_item_revisions FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_item_revisions FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_item_revisions TO amc_runtime;
CREATE POLICY influence_revision_read ON public.influence_item_revisions FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_items i WHERE (i.tenant_id,i.id)=(influence_item_revisions.tenant_id,influence_item_revisions.item_id)));
CREATE POLICY influence_revision_add ON public.influence_item_revisions FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND author_id=current_setting('amc.user_id',true)
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.influence_items i JOIN public.influence_briefs b ON (b.tenant_id,b.id)=(i.tenant_id,i.brief_id)
             WHERE (i.tenant_id,i.id)=(influence_item_revisions.tenant_id,influence_item_revisions.item_id) AND b.status='draft'
               AND (influence_item_revisions.revision = i.current_revision + 1
                    OR (influence_item_revisions.revision = 1 AND i.current_revision = 1 AND i.author_id = influence_item_revisions.author_id))));

-- One approval per revision. The policy itself requires what the acceptance signal asks: the approver is a contact of the
-- client of this brief, and the approval names the current revision together with its digest, in a brief that is a draft.
CREATE TABLE public.influence_approvals (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 item_id varchar(36) NOT NULL,
 revision integer NOT NULL,
 digest varchar(64) NOT NULL,
 approver_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, item_id) REFERENCES public.influence_items (tenant_id, id),
 CONSTRAINT uq_influence_approvals_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_influence_approvals UNIQUE (tenant_id, item_id, revision),
 CONSTRAINT influence_approvals_number CHECK (revision > 0),
 CONSTRAINT influence_approvals_digest CHECK (length(digest) = 64)
);
CREATE INDEX ix_influence_approvals_item ON public.influence_approvals (tenant_id, item_id, revision);
ALTER TABLE public.influence_approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.influence_approvals FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.influence_approvals FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.influence_approvals TO amc_runtime;
CREATE POLICY influence_approval_read ON public.influence_approvals FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.influence_items i WHERE (i.tenant_id,i.id)=(influence_approvals.tenant_id,influence_approvals.item_id)));
CREATE POLICY influence_approval_add ON public.influence_approvals FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND approver_id=current_setting('amc.user_id',true)
 AND amc_acl.client_scope(tenant_id) IS NOT NULL
 AND EXISTS (SELECT 1 FROM public.influence_items i JOIN public.influence_briefs b ON (b.tenant_id,b.id)=(i.tenant_id,i.brief_id)
             WHERE (i.tenant_id,i.id)=(influence_approvals.tenant_id,influence_approvals.item_id)
               AND b.status='draft' AND b.client_id = amc_acl.client_scope(influence_approvals.tenant_id)
               AND influence_approvals.revision = i.current_revision
               AND influence_approvals.digest = (SELECT r.digest FROM public.influence_item_revisions r
                                                 WHERE (r.tenant_id,r.item_id,r.revision)=(i.tenant_id,i.id,i.current_revision))));

CREATE FUNCTION amc_acl.influence_history_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Revisions and approvals of a brief are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.influence_history_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER influence_revision_fixed BEFORE UPDATE OR DELETE ON public.influence_item_revisions
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_history_fixed();
CREATE TRIGGER influence_approval_fixed BEFORE UPDATE OR DELETE ON public.influence_approvals
 FOR EACH ROW EXECUTE FUNCTION amc_acl.influence_history_fixed();

INSERT INTO amc_acl.influence_versions VALUES (1);
