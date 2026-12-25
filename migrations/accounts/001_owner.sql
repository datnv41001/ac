-- Customer accounts (AD-11; charter AGY-06), an independent product-module line like the webhook receiver: the core sequence
-- stays at 27. One row is one decision about who owns the account of a customer; the row with the highest revision is the
-- current one. The history takes inserts only. Re-run only through the migration publisher.
CREATE TABLE amc_acl.account_versions (version integer PRIMARY KEY);
REVOKE ALL ON amc_acl.account_versions FROM PUBLIC,amc_runtime;
GRANT SELECT ON amc_acl.account_versions TO amc_runtime;

CREATE TABLE public.client_account_owners (
 id varchar(36) PRIMARY KEY,
 tenant_id varchar(36) NOT NULL,
 client_id varchar(36) NOT NULL,
 revision integer NOT NULL,
 owner_id varchar(36) NOT NULL REFERENCES public.users(id),
 membership_epoch bigint NOT NULL,
 note varchar(480) NOT NULL,
 request_key varchar(96) NOT NULL,
 assigned_by varchar(36) NOT NULL REFERENCES public.users(id),
 assigned_at timestamptz NOT NULL,
 FOREIGN KEY (tenant_id, client_id) REFERENCES public.clients (tenant_id, id),
 CONSTRAINT uq_client_account_owners_revision UNIQUE (tenant_id, client_id, revision),
 CONSTRAINT uq_client_account_owners_request UNIQUE (tenant_id, client_id, assigned_by, request_key),
 CONSTRAINT account_owner_revision CHECK (revision > 0),
 CONSTRAINT account_owner_note CHECK (length(btrim(note)) > 0)
);
ALTER TABLE public.client_account_owners ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.client_account_owners FORCE ROW LEVEL SECURITY;
REVOKE ALL ON public.client_account_owners FROM PUBLIC,amc_runtime;
GRANT SELECT, INSERT ON public.client_account_owners TO amc_runtime;
-- The approvers of the tenant read the history and write the next decision, as themselves.
CREATE POLICY account_owner_read ON public.client_account_owners FOR SELECT TO amc_runtime
 USING (amc_acl.knowledge_read(tenant_id,'restricted'));
CREATE POLICY account_owner_assign ON public.client_account_owners FOR INSERT TO amc_runtime
 WITH CHECK (amc_acl.knowledge_read(tenant_id,'restricted') AND assigned_by=current_setting('amc.user_id',true));

-- The membership of somebody else and its epoch are read with the rights of the migration owner. The epoch and the clock are
-- written here, so a caller cannot choose them, and one account takes one decision at a time.
CREATE FUNCTION amc_acl.account_owner_decision() RETURNS trigger
LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE head integer;
BEGIN
 IF amc_acl.knowledge_read(NEW.tenant_id,'restricted') IS NOT TRUE THEN RAISE insufficient_privilege; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('account:'||NEW.tenant_id||':'||NEW.client_id,42));
 PERFORM 1 FROM public.memberships WHERE tenant_id=NEW.tenant_id AND user_id=NEW.owner_id
   AND role IN ('viewer','editor','admin','owner') FOR SHARE;
 IF NOT FOUND THEN
   RAISE EXCEPTION 'The owner of an account is a staff member of the tenant' USING ERRCODE='42501';
 END IF;
 SELECT coalesce(max(revision),0) INTO head FROM public.client_account_owners WHERE tenant_id=NEW.tenant_id AND client_id=NEW.client_id;
 IF NEW.revision IS DISTINCT FROM head+1 THEN
   RAISE EXCEPTION 'The owner of the account changed' USING ERRCODE='55000';
 END IF;
 NEW.membership_epoch := coalesce((SELECT epoch FROM amc_acl.campaign_member_epochs WHERE tenant_id=NEW.tenant_id AND user_id=NEW.owner_id),0);
 NEW.assigned_at := clock_timestamp();
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION amc_acl.account_owner_decision() FROM PUBLIC,amc_runtime;
CREATE TRIGGER account_owner_decision BEFORE INSERT ON public.client_account_owners
 FOR EACH ROW EXECUTE FUNCTION amc_acl.account_owner_decision();

CREATE FUNCTION amc_acl.account_history_fixed() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'The history of account owners is append-only' USING ERRCODE='55000'; END $$;
REVOKE ALL ON FUNCTION amc_acl.account_history_fixed() FROM PUBLIC,amc_runtime;
CREATE TRIGGER account_history_fixed BEFORE UPDATE OR DELETE ON public.client_account_owners
 FOR EACH ROW EXECUTE FUNCTION amc_acl.account_history_fixed();

-- The one door of the account owner into the restricted journal: the newest state of every appointment and lead of this
-- customer, for the current owner while the membership is the one the decision was made about, and for the approvers. NULL
-- for everybody else, whatever the reason.
CREATE FUNCTION amc_acl.account_desk(t text, c text) RETURNS jsonb
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE u text:=current_setting('amc.user_id',true); head public.client_account_owners%ROWTYPE; effective boolean; items jsonb;
BEGIN
 IF amc_acl.knowledge_read(t,'internal') IS NOT TRUE
 OR NOT EXISTS(SELECT FROM public.clients x WHERE x.tenant_id=t AND x.id=c) THEN RETURN NULL; END IF;
 SELECT * INTO head FROM public.client_account_owners o WHERE o.tenant_id=t AND o.client_id=c ORDER BY o.revision DESC LIMIT 1;
 effective := head.id IS NOT NULL
   AND EXISTS(SELECT FROM public.memberships m WHERE m.tenant_id=t AND m.user_id=head.owner_id AND m.role IN ('viewer','editor','admin','owner'))
   AND head.membership_epoch=coalesce((SELECT e.epoch FROM amc_acl.campaign_member_epochs e WHERE e.tenant_id=t AND e.user_id=head.owner_id),0);
 IF amc_acl.knowledge_read(t,'restricted') IS NOT TRUE AND (effective AND head.owner_id=u) IS NOT TRUE THEN RETURN NULL; END IF;
 WITH newest AS (
  SELECT DISTINCT ON (k.result->>'campaign_id',k.result->>'entity',k.result->>'entity_id') k.result::jsonb AS e
  FROM public.knowledge_commands k
  WHERE k.tenant_id=t AND k.client_id=c AND k.visibility='restricted'
    AND k.operation IN ('campaign_sandbox_v1','campaign_sandbox_v2') AND k.result->>'entity' IN ('appointments','leads')
  ORDER BY k.result->>'campaign_id',k.result->>'entity',k.result->>'entity_id',(k.result->>'sequence')::integer DESC
 ) SELECT coalesce(jsonb_agg(jsonb_build_object('campaign_id',e->'campaign_id','entity',e->'entity','recorded_at',e->'recorded_at',
     'sequence',e->'sequence','value',e->'value')),'[]'::jsonb) INTO items FROM newest;
 RETURN jsonb_build_object('effective',effective,'items',items,'owner',CASE WHEN head.id IS NULL THEN NULL ELSE to_jsonb(head) END);
END $$;
REVOKE ALL ON FUNCTION amc_acl.account_desk(text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.account_desk(text,text) TO amc_runtime;

INSERT INTO amc_acl.account_versions VALUES (1);
