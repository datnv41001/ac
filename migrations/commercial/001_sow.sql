-- Commercial (module AGY-03), an independent product-module line like the support desk: the core sequence stays at 27.
-- A statement of work carries numbered revisions. A change of price or scope adds a revision; a sign-off names one revision
-- and its digest and is accepted for the current revision only, so a change makes every earlier sign-off superseded.
-- Revisions and sign-offs take inserts only. Re-run only through the migration publisher.
CREATE TABLE amc_acl.commercial_versions (version integer PRIMARY KEY);
REVOKE ALL ON amc_acl.commercial_versions FROM PUBLIC,amc_runtime;
GRANT SELECT ON amc_acl.commercial_versions TO amc_runtime;

CREATE TABLE public.sow_documents (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 client_id varchar(36) NOT NULL,
 title varchar(160) NOT NULL,
 current_revision integer NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 CONSTRAINT uq_sow_documents_tenant_id UNIQUE (tenant_id, id),
 FOREIGN KEY (tenant_id, client_id) REFERENCES public.clients (tenant_id, id),
 CONSTRAINT uq_sow_documents_request UNIQUE (tenant_id, author_id, request_key),
 CONSTRAINT sow_documents_title CHECK (length(trim(title)) > 0),
 CONSTRAINT sow_documents_revision CHECK (current_revision > 0)
);
CREATE INDEX ix_sow_documents_client ON public.sow_documents (tenant_id, client_id, created_at);

ALTER TABLE public.sow_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.sow_documents FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.sow_documents FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.sow_documents TO amc_runtime;
-- Everything but the pointer to the current revision is fixed once written; a change is a new revision.
GRANT UPDATE (current_revision) ON public.sow_documents TO amc_runtime;
-- Staff of the tenant read every statement of work; a client contact reads those of the client named in their own membership.
-- The scope is looked up in the membership, never taken from the row: an unknown actor has no scope at all.
CREATE POLICY sow_read ON public.sow_documents FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND coalesce(current_setting('amc.worker_campaign',true),'')=''
 AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
      OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id))));
-- Only staff write a statement of work, and its first revision is revision 1.
CREATE POLICY sow_add ON public.sow_documents FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND author_id=current_setting('amc.user_id',true) AND current_revision=1
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));
CREATE POLICY sow_point ON public.sow_documents FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

-- The pointer moves one step at a time, to a revision the actor wrote: the revision row exists before the pointer follows.
CREATE FUNCTION amc_acl.sow_pointer() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.client_id IS DISTINCT FROM OLD.client_id
    OR NEW.title IS DISTINCT FROM OLD.title OR NEW.author_id IS DISTINCT FROM OLD.author_id
    OR NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.request_digest IS DISTINCT FROM OLD.request_digest
    OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'A statement of work is fixed; a change is a new revision' USING ERRCODE='55000';
 END IF;
 IF NEW.current_revision IS DISTINCT FROM OLD.current_revision
    AND (NEW.current_revision <> OLD.current_revision + 1
         OR NOT EXISTS (SELECT 1 FROM public.sow_revisions r WHERE (r.tenant_id,r.sow_id,r.revision)=(NEW.tenant_id,NEW.id,NEW.current_revision)
                        AND r.author_id=current_setting('amc.user_id',true))) THEN
   RAISE EXCEPTION 'The current revision moves to the next revision, written by the actor' USING ERRCODE='42501';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER sow_pointer BEFORE UPDATE ON public.sow_documents
 FOR EACH ROW EXECUTE FUNCTION amc_acl.sow_pointer();

-- A revision is written by staff: the first one by the author of the statement of work, each later one as the next number.
CREATE TABLE public.sow_revisions (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 sow_id varchar(36) NOT NULL,
 revision integer NOT NULL,
 price_minor bigint NOT NULL,
 currency varchar(3) NOT NULL,
 scope text NOT NULL,
 reason varchar(400),
 digest varchar(64) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, sow_id) REFERENCES public.sow_documents (tenant_id, id),
 CONSTRAINT uq_sow_revisions UNIQUE (tenant_id, sow_id, revision),
 CONSTRAINT sow_revisions_price CHECK (price_minor >= 0),
 CONSTRAINT sow_revisions_currency CHECK (length(currency) = 3),
 CONSTRAINT sow_revisions_scope CHECK (length(trim(scope)) > 0),
 CONSTRAINT sow_revisions_digest CHECK (length(digest) = 64),
 CONSTRAINT sow_revisions_reason CHECK (revision = 1 OR reason IS NOT NULL)
);
CREATE INDEX ix_sow_revisions_sow ON public.sow_revisions (tenant_id, sow_id);
ALTER TABLE public.sow_revisions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.sow_revisions FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.sow_revisions FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.sow_revisions TO amc_runtime;
CREATE POLICY sow_revision_read ON public.sow_revisions FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.sow_documents d
         WHERE (d.tenant_id,d.id)=(sow_revisions.tenant_id,sow_revisions.sow_id)));
CREATE POLICY sow_revision_add ON public.sow_revisions FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND author_id=current_setting('amc.user_id',true)
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
 AND EXISTS (SELECT 1 FROM public.sow_documents d
             WHERE (d.tenant_id,d.id)=(sow_revisions.tenant_id,sow_revisions.sow_id)
               AND (sow_revisions.revision = d.current_revision + 1
                    OR (sow_revisions.revision = 1 AND d.current_revision = 1 AND d.author_id = sow_revisions.author_id))));

-- One sign-off per revision. The policy itself requires what the acceptance signal asks: the signer is a contact of the
-- client of this statement of work, and the sign-off names the current revision together with its digest.
CREATE TABLE public.sow_signoffs (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 sow_id varchar(36) NOT NULL,
 revision integer NOT NULL,
 digest varchar(64) NOT NULL,
 signer_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, sow_id) REFERENCES public.sow_documents (tenant_id, id),
 CONSTRAINT uq_sow_signoffs UNIQUE (tenant_id, sow_id, revision)
);
CREATE INDEX ix_sow_signoffs_sow ON public.sow_signoffs (tenant_id, sow_id);
ALTER TABLE public.sow_signoffs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.sow_signoffs FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.sow_signoffs FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.sow_signoffs TO amc_runtime;
CREATE POLICY sow_signoff_read ON public.sow_signoffs FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.sow_documents d
         WHERE (d.tenant_id,d.id)=(sow_signoffs.tenant_id,sow_signoffs.sow_id)));
CREATE POLICY sow_signoff_add ON public.sow_signoffs FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND signer_id=current_setting('amc.user_id',true)
 AND amc_acl.client_scope(tenant_id) IS NOT NULL
 AND EXISTS (SELECT 1 FROM public.sow_documents d
             WHERE (d.tenant_id,d.id)=(sow_signoffs.tenant_id,sow_signoffs.sow_id)
               AND d.client_id = amc_acl.client_scope(sow_signoffs.tenant_id)
               AND sow_signoffs.revision = d.current_revision
               AND sow_signoffs.digest = (SELECT r.digest FROM public.sow_revisions r
                                          WHERE (r.tenant_id,r.sow_id,r.revision)=(d.tenant_id,d.id,d.current_revision))));

CREATE FUNCTION amc_acl.sow_history_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Revisions and sign-offs of a statement of work are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.sow_history_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER sow_revision_fixed BEFORE UPDATE OR DELETE ON public.sow_revisions
 FOR EACH ROW EXECUTE FUNCTION amc_acl.sow_history_fixed();
CREATE TRIGGER sow_signoff_fixed BEFORE UPDATE OR DELETE ON public.sow_signoffs
 FOR EACH ROW EXECUTE FUNCTION amc_acl.sow_history_fixed();

INSERT INTO amc_acl.commercial_versions VALUES (1);
