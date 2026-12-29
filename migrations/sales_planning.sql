-- Only the appointed planner may read allocation history and write proposals.
-- Grants and approvals remain on the existing restricted owner/admin path.
CREATE OR REPLACE FUNCTION amc_acl.sales_planning(doc text, proof text) RETURNS jsonb
LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path=pg_catalog, pg_temp AS $$
DECLARE
 q jsonb := doc::jsonb;
 t text := q->>'tenant_id'; c text := q->>'client_id'; b text := q->>'brand_id';
 u text := current_setting('amc.user_id', true); op text := q->>'mode';
 sid text := q->>'strategy_id'; proposal jsonb := q->'result';
 member_role text; planner text; head jsonb; epoch_now bigint; history jsonb;
 previous public.knowledge_commands%ROWTYPE; strategy jsonb; next_revision bigint;
BEGIN
 IF amc_acl.valid_knowledge_append('sales_planning',doc,proof) IS NOT TRUE
    OR amc_acl.knowledge_read(t,'internal') IS NOT TRUE
    OR u IS NULL OR q->>'actor' IS DISTINCT FROM u
    OR current_setting('transaction_isolation') <> 'read committed'
    OR NOT EXISTS (SELECT FROM public.brands x WHERE (x.tenant_id,x.client_id,x.id)=(t,c,b))
 THEN RAISE insufficient_privilege; END IF;

 -- Serialize with source withdrawals, grant changes and administrative proposals.
 PERFORM pg_advisory_xact_lock(hashtextextended('k22:'||t||':'||c||':'||b,22));
 SELECT m.role INTO member_role FROM public.memberships m
 WHERE (m.tenant_id,m.user_id)=(t,u) AND m.role IN ('viewer','editor','owner','admin') FOR SHARE;
 IF NOT FOUND THEN RETURN NULL; END IF;

 IF op='epoch' THEN
   IF member_role NOT IN ('owner','admin') THEN RETURN NULL; END IF;
   planner := q->>'subject';
 ELSE
   -- Select the latest appointment before checking its recipient. An earlier
   -- grant cannot come back to life on revocation, transfer or membership churn.
   SELECT k.result::jsonb INTO head FROM public.knowledge_commands k
   WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b)
     AND k.operation='sales_planner_grant' AND k.visibility='restricted'
   ORDER BY (k.result->>'revision')::bigint DESC LIMIT 1;
   planner := head->>'subject';
   IF planner IS NULL OR nullif(head->>'id','') IS NULL
      OR (planner<>u AND (member_role NOT IN ('owner','admin') OR op IS DISTINCT FROM 'access'))
   THEN RETURN NULL; END IF;
 END IF;
 PERFORM 1 FROM public.memberships m
 WHERE (m.tenant_id,m.user_id)=(t,planner) AND m.role IN ('viewer','editor') FOR SHARE;
 IF NOT FOUND THEN RETURN NULL; END IF;
 SELECT coalesce((SELECT e.epoch FROM amc_acl.campaign_member_epochs e
                  WHERE (e.tenant_id,e.user_id)=(t,planner)),0) INTO epoch_now;
 IF op='epoch' THEN RETURN to_jsonb(epoch_now); END IF;
 IF head->'membership_epoch' IS DISTINCT FROM to_jsonb(epoch_now) THEN RETURN NULL; END IF;
 IF op='access' THEN RETURN to_jsonb(head->>'id'); END IF;
 IF planner IS DISTINCT FROM u OR op IS NULL OR op NOT IN ('records','retry','propose') THEN RETURN NULL; END IF;

 SELECT k.result::jsonb INTO strategy FROM public.knowledge_commands k
 WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b)
   AND k.operation='quarter_strategy' AND k.visibility='internal' AND k.result->>'id'=sid;
 IF NOT FOUND THEN RETURN NULL; END IF;
 IF op='records' THEN
   SELECT coalesce(jsonb_agg(jsonb_build_object('result',k.result,'actor',k.actor,'effective_at',k.effective_at)
                             ORDER BY (k.result->>'revision')::bigint DESC,k.id),'[]'::jsonb)
   INTO history FROM public.knowledge_commands k
   WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b) AND k.visibility='restricted'
     AND k.operation IN ('sales_targets','sales_targets_approval','sales_planner_proposal')
     AND k.result->>'strategy_id'=sid;
   RETURN history;
 END IF;

 IF q->>'grant_id' IS DISTINCT FROM head->>'id' OR nullif(q->>'key','') IS NULL
    OR (q->>'request_digest' ~ '^[a-f0-9]{64}$') IS NOT TRUE THEN RETURN NULL; END IF;
 SELECT k.* INTO previous FROM public.knowledge_commands k
 WHERE (k.tenant_id,k.client_id,k.brand_id,k.actor,k.key)=(t,c,b,u,q->>'key');
 IF FOUND THEN
   IF previous.operation='sales_planner_proposal' AND previous.visibility='restricted'
      AND previous.request_digest=q->>'request_digest' AND previous.result->>'strategy_id'=sid
      AND previous.result->>'grant_id'=head->>'id'
   THEN RETURN previous.result::jsonb; END IF;
   RETURN 'false'::jsonb;
 END IF;
 IF op='retry' THEN RETURN NULL; END IF;

 -- The signed payload carries the application's validated ICP and allocation.
 -- A newer approved strategy supersedes the old one, even if a draft follows.
 IF proposal->>'strategy_id' IS DISTINCT FROM sid OR proposal->>'grant_id' IS DISTINCT FROM head->>'id'
    OR proposal->>'strategy_digest' IS DISTINCT FROM strategy->>'digest'
    OR (proposal->>'digest' ~ '^[a-f0-9]{64}$') IS NOT TRUE OR nullif(q->>'id','') IS NULL
    OR (SELECT k.result->>'id' FROM public.knowledge_commands k
        WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b)
          AND k.operation='quarter_approval' AND k.visibility='internal'
          AND k.result->>'quarter'=strategy->>'quarter'
        ORDER BY (k.result->>'revision')::bigint DESC LIMIT 1) IS DISTINCT FROM sid
 THEN RETURN NULL; END IF;
 SELECT coalesce(max((k.result->>'revision')::bigint),0)+1 INTO next_revision
 FROM public.knowledge_commands k
 WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b) AND k.visibility='restricted'
   AND k.operation IN ('sales_targets','sales_planner_proposal') AND k.result->>'strategy_id'=sid;
 IF proposal->'revision' IS DISTINCT FROM to_jsonb(next_revision) THEN RETURN NULL; END IF;
 INSERT INTO public.knowledge_commands
   (tenant_id,client_id,brand_id,id,actor,operation,key,request_digest,result,visibility,effective_at)
 VALUES (t,c,b,q->>'id',u,'sales_planner_proposal',q->>'key',q->>'request_digest',proposal::json,
         'restricted',clock_timestamp());
 RETURN proposal;
END $$;
REVOKE ALL ON FUNCTION amc_acl.sales_planning(text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.sales_planning(text,text) TO amc_runtime;
COMMENT ON FUNCTION amc_acl.sales_planning(text,text) IS 'sales-planning/1';
