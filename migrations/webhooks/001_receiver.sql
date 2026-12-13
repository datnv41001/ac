-- Webhook receiver (AD-56; charter AIO-11 with AIO-05), an independent product-module line like the support desk: the core
-- sequence stays at 27. An endpoint belongs to one tenant and one provider and carries the secret its deliveries are signed
-- with. A received event and its one effect take inserts only. Re-run only through the migration publisher.
CREATE TABLE amc_acl.webhook_versions (version integer PRIMARY KEY);
REVOKE ALL ON amc_acl.webhook_versions FROM PUBLIC,amc_runtime;
GRANT SELECT ON amc_acl.webhook_versions TO amc_runtime;

CREATE TABLE public.webhook_endpoints (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 provider varchar(40) NOT NULL,
 secret varchar(64) NOT NULL,
 created_by varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 revoked_at timestamptz,
 revoked_by varchar(36) REFERENCES public.users(id),
 CONSTRAINT uq_webhook_endpoints_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT webhook_provider CHECK (provider ~ '^[a-z0-9][a-z0-9_-]{1,39}$'),
 CONSTRAINT webhook_secret CHECK (length(secret)=64),
 CONSTRAINT webhook_revoked CHECK ((revoked_at IS NULL)=(revoked_by IS NULL))
);
CREATE INDEX ix_webhook_endpoints_tenant ON public.webhook_endpoints (tenant_id, created_at);
ALTER TABLE public.webhook_endpoints ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.webhook_endpoints FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.webhook_endpoints FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.webhook_endpoints TO amc_runtime;
-- Only the revocation changes an endpoint; everything else is fixed once it is created.
GRANT UPDATE (revoked_at, revoked_by) ON public.webhook_endpoints TO amc_runtime;
-- Staff of the tenant read the endpoints. The receiver is a system actor that names one endpoint in its transaction and has
-- no tenant before that read: the tenant context may then be empty, and must otherwise equal the tenant of the row.
CREATE POLICY endpoint_read ON public.webhook_endpoints FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
CREATE POLICY endpoint_receiver_read ON public.webhook_endpoints FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND current_setting('amc.user_id',true)='webhook-receiver'
 AND id=current_setting('amc.webhook_endpoint',true)
 AND tenant_id=coalesce(nullif(current_setting('amc.tenant_id',true),''),tenant_id));
-- Only the owner of the tenant creates and revokes an endpoint, as themselves.
CREATE POLICY endpoint_add ON public.webhook_endpoints FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND created_by=current_setting('amc.user_id',true) AND amc_acl.member_role(tenant_id)='owner');
CREATE POLICY endpoint_revoke ON public.webhook_endpoints FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id)='owner')
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true) AND amc_acl.member_role(tenant_id)='owner');
-- The clock is read here, so the revocation time cannot be written by the caller, and an endpoint is revoked once.
CREATE FUNCTION amc_acl.webhook_endpoint_transition() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.provider IS DISTINCT FROM OLD.provider OR NEW.secret IS DISTINCT FROM OLD.secret
    OR NEW.created_by IS DISTINCT FROM OLD.created_by OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'An endpoint is fixed once created; revoke it and create another' USING ERRCODE='55000';
 END IF;
 IF OLD.revoked_at IS NOT NULL THEN
   RAISE EXCEPTION 'The endpoint is already revoked' USING ERRCODE='42501';
 END IF;
 IF NEW.revoked_at IS NULL OR NEW.revoked_by IS NULL THEN
   RAISE EXCEPTION 'Only a revocation changes an endpoint' USING ERRCODE='42501';
 END IF;
 IF NEW.revoked_by IS DISTINCT FROM current_setting('amc.user_id',true) THEN
   RAISE EXCEPTION 'Revoke an endpoint as yourself' USING ERRCODE='42501';
 END IF;
 NEW.revoked_at := clock_timestamp();
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.webhook_endpoint_transition() FROM PUBLIC,amc_runtime;
CREATE TRIGGER webhook_endpoint_transition BEFORE UPDATE ON public.webhook_endpoints
 FOR EACH ROW EXECUTE FUNCTION amc_acl.webhook_endpoint_transition();

CREATE TABLE public.webhook_events (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 endpoint_id varchar(36) NOT NULL,
 provider varchar(40) NOT NULL,
 provider_event_id varchar(200) NOT NULL,
 kind varchar(16) NOT NULL,
 body_digest varchar(64) NOT NULL,
 first_result jsonb NOT NULL,
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, endpoint_id) REFERENCES public.webhook_endpoints (tenant_id, id),
 CONSTRAINT uq_webhook_events_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_webhook_events_provider_event UNIQUE (endpoint_id, provider_event_id),
 CONSTRAINT webhook_event_kind CHECK (kind IN ('spend','post','mail','invoice')),
 CONSTRAINT webhook_event_external CHECK (provider_event_id <> '')
);
CREATE INDEX ix_webhook_events_endpoint ON public.webhook_events (tenant_id, endpoint_id, created_at);
ALTER TABLE public.webhook_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.webhook_events FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.webhook_events FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.webhook_events TO amc_runtime;
CREATE POLICY event_read ON public.webhook_events FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
-- The receiver reads and writes the events of the one endpoint it names, in the tenant of that endpoint, while the endpoint
-- is not revoked and the delivery comes from its provider. Its proof is signed with the key of the API, so a SQL writer that
-- holds only the database login, or a member, records nothing here.
CREATE POLICY event_receiver_read ON public.webhook_events FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND current_setting('amc.user_id',true)='webhook-receiver'
 AND endpoint_id=current_setting('amc.webhook_endpoint',true) AND tenant_id=current_setting('amc.tenant_id',true));
CREATE POLICY event_receive ON public.webhook_events FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND current_setting('amc.user_id',true)='webhook-receiver'
 AND endpoint_id=current_setting('amc.webhook_endpoint',true) AND tenant_id=current_setting('amc.tenant_id',true)
 AND EXISTS (SELECT 1 FROM public.webhook_endpoints e WHERE (e.tenant_id,e.id)=(webhook_events.tenant_id,webhook_events.endpoint_id)
             AND e.provider=webhook_events.provider AND e.revoked_at IS NULL));

CREATE TABLE public.webhook_effects (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 endpoint_id varchar(36) NOT NULL,
 event_id varchar(36) NOT NULL,
 kind varchar(16) NOT NULL,
 subject varchar(200) NOT NULL,
 amount bigint,
 currency varchar(3),
 detail jsonb NOT NULL,
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, event_id) REFERENCES public.webhook_events (tenant_id, id),
 CONSTRAINT uq_webhook_effects_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_webhook_effects_event UNIQUE (event_id),
 CONSTRAINT webhook_effect_kind CHECK (kind IN ('spend','post','mail','invoice')),
 CONSTRAINT webhook_effect_amount CHECK (amount IS NULL OR amount > 0),
 CONSTRAINT webhook_effect_currency CHECK (currency IS NULL OR (currency=upper(currency) AND length(currency)=3))
);
ALTER TABLE public.webhook_effects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.webhook_effects FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.webhook_effects FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.webhook_effects TO amc_runtime;
CREATE POLICY effect_read ON public.webhook_effects FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));
-- The effect of an event is written by the receiver only, once, with the kind of its event.
CREATE POLICY effect_record ON public.webhook_effects FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND current_setting('amc.user_id',true)='webhook-receiver'
 AND endpoint_id=current_setting('amc.webhook_endpoint',true) AND tenant_id=current_setting('amc.tenant_id',true)
 AND EXISTS (SELECT 1 FROM public.webhook_events v WHERE (v.tenant_id,v.id)=(webhook_effects.tenant_id,webhook_effects.event_id)
             AND v.endpoint_id=webhook_effects.endpoint_id AND v.kind=webhook_effects.kind));

CREATE FUNCTION amc_acl.webhook_history_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'A received event and its effect are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.webhook_history_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER webhook_event_fixed BEFORE UPDATE OR DELETE ON public.webhook_events
 FOR EACH ROW EXECUTE FUNCTION amc_acl.webhook_history_fixed();
CREATE TRIGGER webhook_effect_fixed BEFORE UPDATE OR DELETE ON public.webhook_effects
 FOR EACH ROW EXECUTE FUNCTION amc_acl.webhook_history_fixed();

INSERT INTO amc_acl.webhook_versions VALUES (1);
