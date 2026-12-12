-- Support desk (module SAA-09), an independent product-module line like the business workspace: the core sequence stays at 27.
-- An incident is reported once, gets an owner, carries the limits agreed when it was reported and is resolved only after every
-- recovery condition has been confirmed. History tables take inserts only. Re-run only through the migration publisher.
CREATE TABLE amc_acl.support_versions (version integer PRIMARY KEY);
REVOKE ALL ON amc_acl.support_versions FROM PUBLIC,amc_runtime;
GRANT SELECT ON amc_acl.support_versions TO amc_runtime;

CREATE TABLE public.support_incidents (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 client_id varchar(36),
 brand_id varchar(36),
 reporter_id varchar(36) NOT NULL REFERENCES public.users(id),
 owner_id varchar(36) REFERENCES public.users(id),
 request_key varchar(96) NOT NULL,
 request_digest varchar(64) NOT NULL,
 kind varchar(16) NOT NULL,
 severity varchar(2) NOT NULL,
 status varchar(16) NOT NULL,
 title varchar(160) NOT NULL,
 detail text NOT NULL,
 sla jsonb NOT NULL,
 created_at timestamptz NOT NULL,
 acknowledged_at timestamptz,
 resolved_at timestamptz,
 CONSTRAINT uq_support_incidents_tenant_id UNIQUE (tenant_id, id),
 FOREIGN KEY (tenant_id, client_id) REFERENCES public.clients (tenant_id, id),
 FOREIGN KEY (tenant_id, client_id, brand_id) REFERENCES public.brands (tenant_id, client_id, id),
 CONSTRAINT uq_support_incidents_request UNIQUE (tenant_id, reporter_id, request_key),
 CONSTRAINT support_severity CHECK (severity IN ('p1','p2','p3')),
 CONSTRAINT support_kind CHECK (kind IN ('outage','security','data_loss','access','quality','billing','other')),
 CONSTRAINT support_acknowledged CHECK ((status='open')=(acknowledged_at IS NULL)),
 CONSTRAINT support_resolved CHECK ((status='resolved')=(resolved_at IS NOT NULL)),
 CONSTRAINT support_owner CHECK (status='open' OR owner_id IS NOT NULL)
);
CREATE INDEX ix_support_incidents_open ON public.support_incidents (tenant_id, status, created_at);

ALTER TABLE public.support_incidents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.support_incidents FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.support_incidents FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.support_incidents TO amc_runtime;
-- Everything but the owner and the state is fixed once reported; a resolved incident takes no change at all.
GRANT UPDATE (owner_id, status, acknowledged_at, resolved_at) ON public.support_incidents TO amc_runtime;
-- Staff of the tenant read every incident; a client contact reads the incidents of the client named in their own membership.
-- The scope is looked up in the membership, never taken from the row: an unknown actor has no scope at all.
CREATE POLICY incident_read ON public.support_incidents FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND coalesce(current_setting('amc.worker_campaign',true),'')=''
 AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
      OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id))));
CREATE POLICY incident_report ON public.support_incidents FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND reporter_id=current_setting('amc.user_id',true)
 AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
      OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id))));
CREATE POLICY incident_update ON public.support_incidents FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
             OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id))))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND (amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner')
             OR (amc_acl.client_scope(tenant_id) IS NOT NULL AND client_id IS NOT DISTINCT FROM amc_acl.client_scope(tenant_id))));

-- The state moves forward only: an administrator names the owner, the owner acknowledges an open incident, and the owner
-- resolves an acknowledged incident once every condition has a confirmation in the history. The clock is read here, so the
-- acknowledgement and resolution times cannot be written by the caller.
CREATE FUNCTION amc_acl.support_incident_transition() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE actor text := current_setting('amc.user_id',true);
BEGIN
 IF OLD.status='resolved' AND (NEW.status<>'resolved' OR NEW.resolved_at IS DISTINCT FROM OLD.resolved_at
    OR NEW.acknowledged_at IS DISTINCT FROM OLD.acknowledged_at OR NEW.owner_id IS DISTINCT FROM OLD.owner_id) THEN
   RAISE EXCEPTION 'A resolved incident is final' USING ERRCODE='55000';
 END IF;
 IF NEW.owner_id IS DISTINCT FROM OLD.owner_id AND amc_acl.member_role(NEW.tenant_id) NOT IN ('admin','owner') THEN
   RAISE EXCEPTION 'Only an administrator of the tenant names the owner' USING ERRCODE='42501';
 END IF;
 IF NEW.status='resolved' THEN
   IF NEW.owner_id IS DISTINCT FROM actor OR OLD.status<>'acknowledged' OR NEW.acknowledged_at IS DISTINCT FROM OLD.acknowledged_at
      OR NOT EXISTS (SELECT 1 FROM public.support_recovery_conditions c WHERE (c.tenant_id,c.incident_id)=(NEW.tenant_id,NEW.id))
      OR EXISTS (SELECT 1 FROM public.support_recovery_conditions c WHERE (c.tenant_id,c.incident_id)=(NEW.tenant_id,NEW.id)
                 AND NOT EXISTS (SELECT 1 FROM public.support_incident_events e WHERE (e.tenant_id,e.incident_id)=(c.tenant_id,c.incident_id)
                                 AND e.kind='condition_confirmed' AND e.ref=c.id)) THEN
     RAISE EXCEPTION 'Resolve only as the owner, after the acknowledgement and once every recovery condition is confirmed' USING ERRCODE='42501';
   END IF;
   NEW.resolved_at := clock_timestamp();
 ELSIF NEW.status='acknowledged' THEN
   IF OLD.status<>'open' OR NEW.owner_id IS DISTINCT FROM actor OR NEW.resolved_at IS NOT NULL THEN
     RAISE EXCEPTION 'Only the owner acknowledges an open incident' USING ERRCODE='42501';
   END IF;
   NEW.acknowledged_at := clock_timestamp();
 ELSE
   NEW.status := OLD.status;
   NEW.acknowledged_at := OLD.acknowledged_at;
   NEW.resolved_at := OLD.resolved_at;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER support_incident_transition BEFORE UPDATE ON public.support_incidents
 FOR EACH ROW EXECUTE FUNCTION amc_acl.support_incident_transition();

CREATE TABLE public.support_recovery_conditions (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 incident_id varchar(36) NOT NULL,
 seq integer NOT NULL,
 requirement varchar(400) NOT NULL,
 author_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, incident_id) REFERENCES public.support_incidents (tenant_id, id),
 CONSTRAINT uq_support_conditions_seq UNIQUE (tenant_id, incident_id, seq),
 CONSTRAINT support_condition_seq CHECK (seq > 0)
);
ALTER TABLE public.support_recovery_conditions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.support_recovery_conditions FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.support_recovery_conditions FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.support_recovery_conditions TO amc_runtime;
CREATE POLICY condition_read ON public.support_recovery_conditions FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.support_incidents i
         WHERE (i.tenant_id,i.id)=(support_recovery_conditions.tenant_id,support_recovery_conditions.incident_id)));
-- A condition is stated by the owner of the incident or by an administrator, and not for a resolved incident.
CREATE POLICY condition_add ON public.support_recovery_conditions FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND author_id=current_setting('amc.user_id',true)
 AND EXISTS (SELECT 1 FROM public.support_incidents i
             WHERE (i.tenant_id,i.id)=(support_recovery_conditions.tenant_id,support_recovery_conditions.incident_id)
               AND i.status<>'resolved'
               AND (amc_acl.member_role(i.tenant_id) IN ('admin','owner') OR i.owner_id=current_setting('amc.user_id',true))));

CREATE TABLE public.support_incident_events (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 incident_id varchar(36) NOT NULL,
 seq integer NOT NULL,
 actor_id varchar(36) NOT NULL REFERENCES public.users(id),
 kind varchar(24) NOT NULL,
 note text,
 ref varchar(36),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, incident_id) REFERENCES public.support_incidents (tenant_id, id),
 CONSTRAINT uq_support_events_seq UNIQUE (tenant_id, incident_id, seq),
 CONSTRAINT support_event_kind CHECK (kind IN ('reported','owner_assigned','acknowledged','condition_added','condition_confirmed','resolved')),
 CONSTRAINT support_event_confirmation CHECK (kind<>'condition_confirmed' OR (ref IS NOT NULL AND note IS NOT NULL))
);
CREATE INDEX ix_support_incident_events_incident ON public.support_incident_events (tenant_id, incident_id);
CREATE UNIQUE INDEX uq_support_confirmation ON public.support_incident_events (tenant_id, incident_id, ref) WHERE kind='condition_confirmed';
ALTER TABLE public.support_incident_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.support_incident_events FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.support_incident_events FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.support_incident_events TO amc_runtime;
CREATE POLICY event_read ON public.support_incident_events FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.support_incidents i
         WHERE (i.tenant_id,i.id)=(support_incident_events.tenant_id,support_incident_events.incident_id)));
-- Each kind of entry is written by the person the workflow names for it, for an incident that person can see.
CREATE POLICY event_add ON public.support_incident_events FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND actor_id=current_setting('amc.user_id',true)
 AND EXISTS (SELECT 1 FROM public.support_incidents i
             WHERE (i.tenant_id,i.id)=(support_incident_events.tenant_id,support_incident_events.incident_id)
               AND (CASE support_incident_events.kind
                     WHEN 'reported' THEN i.reporter_id=support_incident_events.actor_id
                     WHEN 'owner_assigned' THEN amc_acl.member_role(i.tenant_id) IN ('admin','owner')
                     WHEN 'acknowledged' THEN i.owner_id=support_incident_events.actor_id
                     WHEN 'resolved' THEN i.owner_id=support_incident_events.actor_id AND i.status='resolved'
                     WHEN 'condition_added' THEN amc_acl.member_role(i.tenant_id) IN ('admin','owner') OR i.owner_id=support_incident_events.actor_id
                     WHEN 'condition_confirmed' THEN i.status<>'resolved'
                          AND (amc_acl.member_role(i.tenant_id) IN ('admin','owner') OR i.reporter_id=support_incident_events.actor_id)
                          AND EXISTS (SELECT 1 FROM public.support_recovery_conditions c
                                      WHERE (c.tenant_id,c.incident_id,c.id)=(i.tenant_id,i.id,support_incident_events.ref))
                   END)));

CREATE FUNCTION amc_acl.support_history_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'The condition and the history of an incident are append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.support_history_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER support_condition_fixed BEFORE UPDATE OR DELETE ON public.support_recovery_conditions
 FOR EACH ROW EXECUTE FUNCTION amc_acl.support_history_fixed();
CREATE TRIGGER support_event_fixed BEFORE UPDATE OR DELETE ON public.support_incident_events
 FOR EACH ROW EXECUTE FUNCTION amc_acl.support_history_fixed();

INSERT INTO amc_acl.support_versions VALUES (1);
