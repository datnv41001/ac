-- Support desk version 2 (AD-57, part one of SAA-09 beyond incidents): help center articles, support tickets with sequential
-- replies (hiding staff_only internal notes from client contacts in RLS) and idempotent escalation to AD-06 incidents.
-- Shares the independent support desk version table (amc_acl.support_versions -> [1, 2]); core schema stays at 27.

CREATE TABLE public.support_articles (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 slug varchar(80) NOT NULL,
 category varchar(40) NOT NULL,
 title varchar(160) NOT NULL,
 body text NOT NULL,
 audience varchar(16) NOT NULL,
 state varchar(16) NOT NULL,
 version integer NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 updated_by varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 published_at timestamptz,
 archived_at timestamptz,
 CONSTRAINT uq_support_articles_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_support_articles_slug UNIQUE (tenant_id, slug),
 CONSTRAINT support_articles_slug CHECK (length(trim(slug)) > 0),
 CONSTRAINT support_articles_category CHECK (length(trim(category)) > 0),
 CONSTRAINT support_articles_title CHECK (length(trim(title)) > 0),
 CONSTRAINT support_articles_body CHECK (length(trim(body)) > 0),
 CONSTRAINT support_articles_audience CHECK (audience IN ('staff_only','client_visible')),
 CONSTRAINT support_articles_state CHECK (state IN ('draft','published','archived')),
 CONSTRAINT support_articles_version CHECK (version > 0),
 CONSTRAINT support_articles_published CHECK (state <> 'published' OR published_at IS NOT NULL),
 CONSTRAINT support_articles_archived CHECK ((state = 'archived') = (archived_at IS NOT NULL))
);
CREATE INDEX ix_support_articles_tenant ON public.support_articles (tenant_id, state, category, slug);
ALTER TABLE public.support_articles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.support_articles FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.support_articles FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.support_articles TO amc_runtime;
GRANT UPDATE (category, title, body, audience, state, version, updated_by, updated_at, published_at, archived_at) ON public.support_articles TO amc_runtime;

CREATE POLICY article_read ON public.support_articles FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND coalesce(current_setting('amc.worker_campaign',true),'')=''
 AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
      OR (amc_acl.client_scope(tenant_id) IS NOT NULL
          AND state='published' AND audience='client_visible' AND published_at IS NOT NULL)));

CREATE POLICY article_add ON public.support_articles FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND author_id=current_setting('amc.user_id',true) AND updated_by=current_setting('amc.user_id',true)
 AND state='draft' AND version=1 AND published_at IS NULL AND archived_at IS NULL
 AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

CREATE POLICY article_change ON public.support_articles FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

CREATE FUNCTION amc_acl.support_article_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; wanted text;
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id
    OR NEW.slug IS DISTINCT FROM OLD.slug OR NEW.author_id IS DISTINCT FROM OLD.author_id
    OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'An article keeps its tenant, slug and author' USING ERRCODE='55000';
 END IF;
 staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
 IF NOT staff OR NEW.updated_by IS DISTINCT FROM current_setting('amc.user_id',true) THEN
   RAISE EXCEPTION 'Only staff update a help article' USING ERRCODE='42501';
 END IF;
 IF NEW.version <> OLD.version + 1 THEN
   RAISE EXCEPTION 'Article version must increment by one' USING ERRCODE='55000';
 END IF;
 IF NEW.state IS NOT DISTINCT FROM OLD.state THEN
   IF OLD.state = 'archived' THEN
     RAISE EXCEPTION 'An archived article is final' USING ERRCODE='55000';
   END IF;
   IF NEW.published_at IS DISTINCT FROM OLD.published_at OR NEW.archived_at IS DISTINCT FROM OLD.archived_at THEN
     RAISE EXCEPTION 'Publication timestamps change only on state transitions' USING ERRCODE='55000';
   END IF;
   RETURN NEW;
 END IF;
 wanted := CASE
   WHEN OLD.state = 'draft' AND NEW.state IN ('published','archived') THEN 'staff'
   WHEN OLD.state = 'published' AND NEW.state = 'archived' THEN 'staff'
   ELSE 'nobody' END;
 IF wanted = 'nobody' OR (wanted = 'staff' AND NOT staff) THEN
   RAISE EXCEPTION 'This article state change is not allowed' USING ERRCODE='42501';
 END IF;
 IF NEW.state = 'published' AND NEW.published_at IS NULL THEN
   RAISE EXCEPTION 'A published article names its publication time' USING ERRCODE='55000';
 END IF;
 IF NEW.state = 'archived' AND (NEW.archived_at IS NULL OR NEW.published_at IS DISTINCT FROM OLD.published_at) THEN
   RAISE EXCEPTION 'An archived article records archived_at without altering published_at' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.support_article_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER support_article_step BEFORE UPDATE ON public.support_articles
 FOR EACH ROW EXECUTE FUNCTION amc_acl.support_article_step();

CREATE TABLE public.support_tickets (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 client_id varchar(36),
 reporter_id varchar(36) NOT NULL REFERENCES public.users(id),
 assignee_id varchar(36) REFERENCES public.users(id),
 escalated_incident_id varchar(36),
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 priority varchar(8) NOT NULL,
 status varchar(16) NOT NULL,
 title varchar(160) NOT NULL,
 detail text NOT NULL,
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 resolved_at timestamptz,
 closed_at timestamptz,
 CONSTRAINT uq_support_tickets_tenant_id UNIQUE (tenant_id, id),
 FOREIGN KEY (tenant_id, client_id) REFERENCES public.clients (tenant_id, id),
 FOREIGN KEY (tenant_id, escalated_incident_id) REFERENCES public.support_incidents (tenant_id, id),
 CONSTRAINT uq_support_tickets_request UNIQUE (tenant_id, reporter_id, request_key),
 CONSTRAINT support_tickets_priority CHECK (priority IN ('low','normal','high')),
 CONSTRAINT support_tickets_status CHECK (status IN ('open','in_progress','resolved','closed')),
 CONSTRAINT support_tickets_title CHECK (length(trim(title)) > 0),
 CONSTRAINT support_tickets_detail CHECK (length(trim(detail)) > 0),
 CONSTRAINT support_tickets_digest CHECK (length(request_digest) = 64),
 CONSTRAINT support_tickets_resolved CHECK ((status IN ('resolved','closed')) = (resolved_at IS NOT NULL)),
 CONSTRAINT support_tickets_closed CHECK ((status = 'closed') = (closed_at IS NOT NULL))
);
CREATE INDEX ix_support_tickets_tenant ON public.support_tickets (tenant_id, status, created_at);
ALTER TABLE public.support_tickets ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.support_tickets FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.support_tickets FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.support_tickets TO amc_runtime;
GRANT UPDATE (assignee_id, status, escalated_incident_id, updated_at, resolved_at, closed_at) ON public.support_tickets TO amc_runtime;

CREATE POLICY ticket_read ON public.support_tickets FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND coalesce(current_setting('amc.worker_campaign',true),'')=''
 AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
      OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id))));

CREATE POLICY ticket_add ON public.support_tickets FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND reporter_id=current_setting('amc.user_id',true)
 AND status='open' AND assignee_id IS NULL AND escalated_incident_id IS NULL
 AND resolved_at IS NULL AND closed_at IS NULL
 AND (amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
      OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id))));

CREATE POLICY ticket_change_staff ON public.support_tickets FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.member_role(tenant_id) IN ('editor','admin','owner'));

CREATE POLICY ticket_reopen_client ON public.support_tickets FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id));

CREATE FUNCTION amc_acl.support_ticket_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE staff boolean; contact boolean; wanted text;
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id
    OR NEW.client_id IS DISTINCT FROM OLD.client_id OR NEW.reporter_id IS DISTINCT FROM OLD.reporter_id
    OR NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.request_digest IS DISTINCT FROM OLD.request_digest
    OR NEW.priority IS DISTINCT FROM OLD.priority OR NEW.title IS DISTINCT FROM OLD.title
    OR NEW.detail IS DISTINCT FROM OLD.detail OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'A support ticket keeps its identity, reporter and content' USING ERRCODE='55000';
 END IF;
 staff := amc_acl.member_role(NEW.tenant_id) IN ('editor','admin','owner');
 contact := amc_acl.client_scope(NEW.tenant_id) IS NOT NULL AND NEW.client_id IS NOT DISTINCT FROM amc_acl.client_scope(NEW.tenant_id);
 IF NEW.assignee_id IS DISTINCT FROM OLD.assignee_id AND NOT staff THEN
   RAISE EXCEPTION 'Only staff assign a support ticket' USING ERRCODE='42501';
 END IF;
 IF NEW.escalated_incident_id IS DISTINCT FROM OLD.escalated_incident_id THEN
   IF NOT staff THEN
     RAISE EXCEPTION 'Only staff escalate a support ticket' USING ERRCODE='42501';
   END IF;
   IF OLD.escalated_incident_id IS NOT NULL THEN
     RAISE EXCEPTION 'An escalated ticket keeps its incident link' USING ERRCODE='55000';
   END IF;
 END IF;
 IF NEW.status IS NOT DISTINCT FROM OLD.status THEN
   IF OLD.status = 'closed' THEN
     RAISE EXCEPTION 'A closed ticket is final' USING ERRCODE='55000';
   END IF;
   IF NOT staff THEN
     RAISE EXCEPTION 'Only staff update an open ticket in place' USING ERRCODE='42501';
   END IF;
   IF NEW.resolved_at IS DISTINCT FROM OLD.resolved_at OR NEW.closed_at IS DISTINCT FROM OLD.closed_at THEN
     RAISE EXCEPTION 'Resolution timestamps change only on status transitions' USING ERRCODE='55000';
   END IF;
   RETURN NEW;
 END IF;
 wanted := CASE
   WHEN OLD.status = 'open' AND NEW.status IN ('in_progress','resolved') THEN 'staff'
   WHEN OLD.status = 'in_progress' AND NEW.status = 'resolved' THEN 'staff'
   WHEN OLD.status = 'resolved' AND NEW.status = 'closed' THEN 'staff'
   WHEN OLD.status = 'resolved' AND NEW.status = 'in_progress' THEN 'staff_or_contact'
   ELSE 'nobody' END;
 IF wanted = 'nobody'
    OR (wanted = 'staff' AND NOT staff)
    OR (wanted = 'staff_or_contact' AND NOT (staff OR contact)) THEN
   RAISE EXCEPTION 'This ticket status transition is not allowed' USING ERRCODE='42501';
 END IF;
 IF NEW.status = 'resolved' AND (NEW.resolved_at IS NULL OR NEW.closed_at IS NOT NULL) THEN
   RAISE EXCEPTION 'A resolved ticket names resolved_at' USING ERRCODE='55000';
 END IF;
 IF NEW.status = 'in_progress' AND (NEW.resolved_at IS NOT NULL OR NEW.closed_at IS NOT NULL) THEN
   RAISE EXCEPTION 'An in-progress ticket has no resolution or close time' USING ERRCODE='55000';
 END IF;
 IF NEW.status = 'closed' AND (NEW.closed_at IS NULL OR NEW.resolved_at IS NULL) THEN
   RAISE EXCEPTION 'A closed ticket names resolved_at and closed_at' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.support_ticket_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER support_ticket_step BEFORE UPDATE ON public.support_tickets
 FOR EACH ROW EXECUTE FUNCTION amc_acl.support_ticket_step();

CREATE TABLE public.support_ticket_replies (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 ticket_id varchar(36) NOT NULL,
 seq integer NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 visibility varchar(16) NOT NULL,
 body text NOT NULL,
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, ticket_id) REFERENCES public.support_tickets (tenant_id, id),
 CONSTRAINT uq_support_ticket_replies_seq UNIQUE (tenant_id, ticket_id, seq),
 CONSTRAINT uq_support_ticket_replies_request UNIQUE (tenant_id, ticket_id, author_id, request_key),
 CONSTRAINT support_ticket_replies_seq CHECK (seq > 0),
 CONSTRAINT support_ticket_replies_visibility CHECK (visibility IN ('public','staff_only')),
 CONSTRAINT support_ticket_replies_body CHECK (length(trim(body)) > 0),
 CONSTRAINT support_ticket_replies_digest CHECK (length(request_digest) = 64)
);
CREATE INDEX ix_support_ticket_replies_ticket ON public.support_ticket_replies (tenant_id, ticket_id, seq);
ALTER TABLE public.support_ticket_replies ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.support_ticket_replies FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.support_ticket_replies FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.support_ticket_replies TO amc_runtime;

CREATE POLICY ticket_reply_read ON public.support_ticket_replies FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.support_tickets t
         WHERE (t.tenant_id, t.id)=(support_ticket_replies.tenant_id, support_ticket_replies.ticket_id))
 AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
      OR visibility = 'public'));

CREATE POLICY ticket_reply_add ON public.support_ticket_replies FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND author_id=current_setting('amc.user_id',true)
 AND EXISTS (SELECT 1 FROM public.support_tickets t
             WHERE (t.tenant_id, t.id)=(support_ticket_replies.tenant_id, support_ticket_replies.ticket_id)
               AND t.status <> 'closed')
 AND (amc_acl.member_role(tenant_id) IN ('editor','admin','owner')
      OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND visibility = 'public')));

CREATE FUNCTION amc_acl.support_reply_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Ticket replies are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.support_reply_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER support_ticket_reply_fixed BEFORE UPDATE OR DELETE ON public.support_ticket_replies
 FOR EACH ROW EXECUTE FUNCTION amc_acl.support_reply_fixed();

INSERT INTO amc_acl.support_versions VALUES (2);
