-- Support desk version 3 (AD-57, part two of SAA-09 beyond incidents): tenant-scoped sandbox feature flags with mandatory
-- change reason, optimistic versioning and append-only history. Shares amc_acl.support_versions -> [1, 2, 3]; core schema stays 27.

CREATE TABLE public.support_feature_flags (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL REFERENCES public.tenants(id),
 flag_key varchar(64) NOT NULL,
 description varchar(240) NOT NULL,
 enabled boolean NOT NULL,
 version integer NOT NULL,
 created_by varchar(36) NOT NULL REFERENCES public.users(id),
 updated_by varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL,
 CONSTRAINT uq_support_feature_flags_tenant_id UNIQUE (tenant_id, id),
 CONSTRAINT uq_support_feature_flags_key UNIQUE (tenant_id, flag_key),
 CONSTRAINT support_feature_flags_key CHECK (length(trim(flag_key)) > 0),
 CONSTRAINT support_feature_flags_desc CHECK (length(trim(description)) > 0),
 CONSTRAINT support_feature_flags_version CHECK (version > 0)
);
CREATE INDEX ix_support_feature_flags_tenant ON public.support_feature_flags (tenant_id, flag_key);
ALTER TABLE public.support_feature_flags ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.support_feature_flags FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.support_feature_flags FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.support_feature_flags TO amc_runtime;
GRANT UPDATE (description, enabled, version, updated_by, updated_at) ON public.support_feature_flags TO amc_runtime;

CREATE POLICY feature_flag_read ON public.support_feature_flags FOR SELECT TO amc_runtime USING (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND coalesce(current_setting('amc.worker_campaign',true),'')=''
 AND amc_acl.member_role(tenant_id) IN ('viewer','editor','admin','owner'));

CREATE POLICY feature_flag_add ON public.support_feature_flags FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND created_by=current_setting('amc.user_id',true) AND updated_by=current_setting('amc.user_id',true)
 AND version=1
 AND amc_acl.member_role(tenant_id) IN ('admin','owner'));

CREATE POLICY feature_flag_change ON public.support_feature_flags FOR UPDATE TO amc_runtime
 USING (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.member_role(tenant_id) IN ('admin','owner'))
 WITH CHECK (amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
        AND amc_acl.member_role(tenant_id) IN ('admin','owner'));

CREATE FUNCTION amc_acl.support_feature_flag_step() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id
    OR NEW.flag_key IS DISTINCT FROM OLD.flag_key OR NEW.created_by IS DISTINCT FROM OLD.created_by
    OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
   RAISE EXCEPTION 'A feature flag keeps its tenant, key and creator' USING ERRCODE='55000';
 END IF;
 IF amc_acl.member_role(NEW.tenant_id) NOT IN ('admin','owner')
    OR NEW.updated_by IS DISTINCT FROM current_setting('amc.user_id',true) THEN
   RAISE EXCEPTION 'Only an administrator updates a feature flag' USING ERRCODE='42501';
 END IF;
 IF NEW.version <> OLD.version + 1 THEN
   RAISE EXCEPTION 'Feature flag version must increment by one' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.support_feature_flag_step() FROM PUBLIC,amc_runtime;
CREATE TRIGGER support_feature_flag_step BEFORE UPDATE ON public.support_feature_flags
 FOR EACH ROW EXECUTE FUNCTION amc_acl.support_feature_flag_step();

CREATE TABLE public.support_feature_flag_events (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 flag_id varchar(36) NOT NULL,
 seq integer NOT NULL,
 enabled boolean NOT NULL,
 reason varchar(400) NOT NULL,
 actor_id varchar(36) NOT NULL REFERENCES public.users(id),
 created_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, flag_id) REFERENCES public.support_feature_flags (tenant_id, id),
 CONSTRAINT uq_support_feature_flag_events_seq UNIQUE (tenant_id, flag_id, seq),
 CONSTRAINT support_feature_flag_events_seq CHECK (seq > 0),
 CONSTRAINT support_feature_flag_events_reason CHECK (length(trim(reason)) > 0)
);
CREATE INDEX ix_support_feature_flag_events_flag ON public.support_feature_flag_events (tenant_id, flag_id, seq);
ALTER TABLE public.support_feature_flag_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.support_feature_flag_events FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.support_feature_flag_events FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.support_feature_flag_events TO amc_runtime;

CREATE POLICY feature_flag_event_read ON public.support_feature_flag_events FOR SELECT TO amc_runtime USING (
 EXISTS (SELECT 1 FROM public.support_feature_flags f
         WHERE (f.tenant_id, f.id)=(support_feature_flag_events.tenant_id, support_feature_flag_events.flag_id)));

CREATE POLICY feature_flag_event_add ON public.support_feature_flag_events FOR INSERT TO amc_runtime WITH CHECK (
 amc_acl.authenticated_actor() AND tenant_id=current_setting('amc.tenant_id',true)
 AND actor_id=current_setting('amc.user_id',true)
 AND amc_acl.member_role(tenant_id) IN ('admin','owner')
 AND EXISTS (SELECT 1 FROM public.support_feature_flags f
             WHERE (f.tenant_id, f.id)=(support_feature_flag_events.tenant_id, support_feature_flag_events.flag_id)
               AND f.version = support_feature_flag_events.seq));

CREATE FUNCTION amc_acl.support_feature_flag_event_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'Feature flag history is append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.support_feature_flag_event_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER support_feature_flag_event_fixed BEFORE UPDATE OR DELETE ON public.support_feature_flag_events
 FOR EACH ROW EXECUTE FUNCTION amc_acl.support_feature_flag_event_fixed();

INSERT INTO amc_acl.support_versions VALUES (3);
