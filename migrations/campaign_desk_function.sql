CREATE OR REPLACE FUNCTION amc_acl.campaign_desk(doc text, proof text) RETURNS jsonb
LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE
 q jsonb := doc::jsonb; t text:=q->>'tenant_id'; c text:=q->>'client_id'; b text:=q->>'brand_id'; cid text:=q->>'campaign_id';
 u text:=current_setting('amc.user_id',true); r text:=q->>'role'; subject text:=q->>'subject'; op text:=q->>'mode';
 creates boolean:=coalesce(q->>'mode'='append' AND q#>>'{row,operation}'='campaign_sandbox_v2' AND q#>>'{row,result,kind}'='rfq',false);
 grant_id text; sources jsonb; items jsonb; notes jsonb; replay jsonb; v jsonb; prior jsonb; seq integer; eligible boolean; allowed boolean; event jsonb;
 open_plan text; running jsonb; said jsonb; moq jsonb; lacks jsonb;
BEGIN
 IF amc_acl.valid_knowledge_append('campaign_role_desk',doc,proof) IS NOT TRUE
 OR amc_acl.knowledge_read(t,'internal') IS NOT TRUE OR q->>'actor' IS DISTINCT FROM u
 OR r NOT IN ('marketing_operator','business_owner','service_assignee','sales_recipient','reviewer')
 -- A running pre-upgrade API cannot project the new private complaint fields.
 OR (op IN ('inspect','append') AND q->>'complaints' IS DISTINCT FROM '1')
 OR current_setting('transaction_isolation') <> 'read committed'
 OR NOT EXISTS(SELECT FROM public.campaigns p JOIN public.brands x ON x.id=p.brand_id AND x.tenant_id=t
   WHERE p.tenant_id=t AND p.id=cid AND x.id=b AND x.client_id=c)
 THEN RAISE insufficient_privilege; END IF;
 -- Same brand lock as existing plan, grant and sandbox writes. Recheck user membership after acquiring.
 PERFORM pg_advisory_xact_lock(hashtextextended('k22:'||t||':'||c||':'||b,22));
 PERFORM 1 FROM public.memberships WHERE tenant_id=t AND user_id=u AND role IN ('owner','admin','editor','viewer') FOR SHARE;
 IF NOT FOUND THEN RAISE insufficient_privilege; END IF;
 IF op IN ('eligible','grant_epoch','active_grant') THEN
   IF NOT EXISTS(SELECT FROM public.memberships WHERE tenant_id=t AND user_id=subject AND role IN ('owner','admin','editor','viewer') FOR SHARE)
     THEN RETURN 'false'::jsonb; END IF;
 ELSE subject:=u; END IF;
 IF op='grant_epoch' THEN
   IF amc_acl.knowledge_read(t,'restricted') IS NOT TRUE THEN RAISE insufficient_privilege; END IF;
   RETURN to_jsonb(coalesce((SELECT epoch FROM amc_acl.campaign_member_epochs WHERE tenant_id=t AND user_id=subject),0));
 END IF;
 SELECT (k.result->>'enabled')::boolean AND (k.result->>'membership_epoch')::bigint =
    coalesce((SELECT epoch FROM amc_acl.campaign_member_epochs WHERE tenant_id=t AND user_id=subject),0)
   , k.result->>'id' INTO eligible, grant_id FROM public.knowledge_commands k
 WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b) AND k.operation='campaign_role_grant' AND k.visibility='restricted'
 AND k.result->>'campaign_id'=cid AND k.result->>'subject'=subject AND k.result->>'role'=r
 ORDER BY (k.result->>'revision')::integer DESC LIMIT 1;
 IF op='eligible' THEN RETURN to_jsonb(coalesce(eligible,false)); END IF;
 IF eligible IS NOT TRUE THEN RETURN NULL; END IF;
 IF op='active_grant' THEN RETURN to_jsonb(grant_id); END IF;
 -- Outcome counts need the first close, even after a cancellation or support update.
 -- The desk receives only status, occurrence time and an allowlisted category. Never return free text.
 IF op='outcomes' THEN
   IF r NOT IN ('marketing_operator','business_owner') THEN RETURN NULL; END IF;
   WITH first_close AS (
     SELECT DISTINCT ON (k.result#>>'{value,opportunity,id}')
            k.result#>>'{value,opportunity,status}' AS disposition, k.result#>>'{value,last_event_at}' AS occurred,
            k.result#>>'{value,opportunity,outcome_factor}' AS factor
     FROM public.knowledge_commands k
     WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b) AND k.visibility='restricted'
       AND k.operation IN ('campaign_sandbox_v1','campaign_sandbox_v2') AND k.result->>'campaign_id'=cid
       AND k.result->>'entity'='leads' AND coalesce(k.result#>>'{value,opportunity,id}','')<>''
       AND k.result#>>'{value,opportunity,status}' IN ('won','lost')
     ORDER BY k.result#>>'{value,opportunity,id}',(k.result->>'sequence')::integer
   )
   SELECT coalesce(jsonb_agg(jsonb_build_object('status',disposition,'at',occurred,
       'factor',CASE WHEN factor IN ('price','timing','fit','supply','other') THEN factor END)),'[]'::jsonb) INTO items
   FROM first_close;
   RETURN items;
 END IF;
 WITH newest AS (
  SELECT DISTINCT ON (k.result->>'entity', k.result->>'entity_id') k.result::jsonb AS e FROM public.knowledge_commands k
  WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b) AND k.visibility='restricted'
    AND k.operation IN ('campaign_sandbox_v1','campaign_sandbox_v2') AND k.result->>'campaign_id'=cid
    AND k.result->>'entity' IN ('appointments','leads')
  ORDER BY k.result->>'entity',k.result->>'entity_id',(k.result->>'sequence')::integer DESC
 ), visible AS (
  SELECT e->>'entity' AS entity,e->>'entity_id' AS id,CASE WHEN r='reviewer' THEN jsonb_build_object(
    'id', e->'entity_id','plan_id', e->'plan_id','state',e->'value'->'state','revision',e->'value'->'revision')
    WHEN r IN ('marketing_operator','sales_recipient') AND q->>'aftercare' IS DISTINCT FROM '1'
      THEN (e->'value')-'support'-'support_grant'-'nurture_receipt'
    ELSE e->'value' END AS value FROM newest
  -- Older API processes lack the field projection for service tickets.
  WHERE (r='service_assignee' AND q->>'aftercare'='1' AND e->>'entity'='leads'
         AND e#>>'{value,support,assignee_id}'=u AND e#>>'{value,support_grant}'=grant_id)
     OR r IN ('marketing_operator','business_owner','reviewer') OR (e->'value'->>'assignee_id'=u AND
     (r='sales_recipient' AND e->>'entity'='leads' OR r='service_assignee' AND e->>'entity'='appointments'))
 ) SELECT coalesce(jsonb_agg(jsonb_build_object('entity',entity,'value',value) ORDER BY entity,id),'[]'::jsonb) INTO items FROM visible;
 SELECT coalesce(max((k.result->>'sequence')::int),0)+1 INTO seq FROM public.knowledge_commands k
 WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b) AND k.operation IN ('campaign_sandbox_v1','campaign_sandbox_v2') AND k.result->>'campaign_id'=cid;
 SELECT jsonb_build_object('digest',k.request_digest,'result',k.result) INTO replay FROM public.knowledge_commands k
 WHERE (k.tenant_id,k.client_id,k.brand_id,k.actor,k.key)=(t,c,b,u,q->>'key')
 AND k.operation IN ('campaign_sandbox_v2','campaign_desk_feedback') AND k.result->>'campaign_id'=cid;
 -- Issue only a scoped reference and public claim identifiers. The caller checks current
 -- consent independently and reruns the public offer selector before a commercial decision.
 -- `intake` asks the same of the plan in force before anybody records a new request (A11), and returns only what its form shows.
 -- The append of that request (`creates`) asks once more: the sources may have lapsed since, whatever the writer says.
 IF op IN ('advice','intake') OR creates THEN
  IF op<>'advice' THEN
   IF r NOT IN ('sales_recipient','marketing_operator') THEN
     IF creates THEN RAISE insufficient_privilege; END IF;
     RETURN NULL;
   END IF;
   SELECT a.result->>'id' INTO open_plan FROM public.knowledge_commands a
   WHERE (a.tenant_id,a.client_id,a.brand_id)=(t,c,b) AND a.operation='campaign_plan_approve'
     AND a.visibility='restricted' AND a.result->>'campaign_id'=cid
   ORDER BY (a.result->>'revision')::integer DESC LIMIT 1;
   IF open_plan IS NULL AND NOT creates THEN RETURN jsonb_build_object('state','no_plan'); END IF;
  ELSIF r NOT IN ('sales_recipient','business_owner') OR NOT EXISTS(
    SELECT FROM jsonb_array_elements(items) x WHERE x->>'entity'='leads'
      AND x#>>'{value,id}'=q->>'rfq_id'
      AND (x#>'{value,landing_source}' IS NOT NULL OR (
          NOT ((x->'value') ?| ARRAY['landing_source','landing_digest','intake'])
          AND coalesce(x#>>'{value,quote_source}','manual')='manual'
          AND x#>'{value,sales_accepted}'='true'::jsonb AND x#>>'{value,contact_purpose}'='quote_request'
          AND x#>>'{value,state}' IN ('accepted','quoted')))
      AND (x#>>'{value,assignee_id}'=u OR (r='business_owner' AND x#>>'{value,opportunity,status}'='draft'))
  ) THEN RETURN NULL;
  ELSE
   SELECT x#>>'{value,plan_id}' INTO open_plan FROM jsonb_array_elements(items) x
   WHERE x->>'entity'='leads' AND x#>>'{value,id}'=q->>'rfq_id';
  END IF;
  -- Profile writers lock the company before the brand. Never wait in reverse order.
  IF NOT pg_try_advisory_xact_lock_shared(hashtextextended('workspace-company:'||t||':'||c,1))
    THEN
    IF creates THEN RAISE insufficient_privilege; END IF;
    RETURN CASE WHEN op='intake' THEN jsonb_build_object('state','busy') END;
  END IF;
  PERFORM 1 FROM public.campaigns WHERE (tenant_id,brand_id,id)=(t,b,cid) FOR SHARE;
  -- Match company_objectives.lock_subject before reading the latest decision.
  PERFORM pg_advisory_xact_lock_shared(hashtextextended('objective:'||t||':'||c||':'||obj.subject,3))
  FROM public.business_company_objectives obj
  JOIN public.knowledge_snapshots snap ON snap.canonical::jsonb#>>'{pins,company_objective,0}'=obj.id
  WHERE (obj.tenant_id,obj.client_id,obj.sequence)=(t,c,0)
    AND (snap.tenant_id,snap.client_id,snap.brand_id,snap.campaign_id)=(t,c,b,cid)
    AND EXISTS (SELECT FROM public.knowledge_commands k CROSS JOIN LATERAL jsonb_each(k.result::jsonb->'manifests') ref
                WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b) AND k.operation='campaign_plan'
                  AND k.result->>'campaign_id'=cid AND ref.value->>'id'=snap.id
                  AND k.result->>'id'=open_plan);
  WITH head AS (
    -- Choose the most recently approved revision BEFORE comparing the RFQ or its sources.
    SELECT a.result::jsonb AS approval FROM public.knowledge_commands a
    WHERE (a.tenant_id,a.client_id,a.brand_id)=(t,c,b) AND a.operation='campaign_plan_approve'
      AND a.visibility='restricted' AND a.result->>'campaign_id'=cid
    ORDER BY (a.result->>'revision')::integer DESC LIMIT 1
  ), current_plan AS (
    SELECT k.result::jsonb AS plan FROM head JOIN public.knowledge_commands k
      ON k.result->>'id'=approval->>'id' AND k.result->>'digest'=approval->>'digest'
      AND k.result->>'revision'=approval->>'revision'
    WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b) AND k.operation='campaign_plan'
      AND k.visibility='restricted' AND k.result->>'campaign_id'=cid
      AND k.result::jsonb->'scope'=jsonb_build_object('tenant_id',t,'client_id',c,'brand_id',b,'campaign_id',cid)
  ), manifests AS (
    SELECT s.id, s.canonical::jsonb AS doc, s.brief_id
    FROM current_plan CROSS JOIN LATERAL jsonb_each(plan->'manifests') ref
    JOIN public.knowledge_snapshots s ON s.id=ref.value->>'id' AND s.digest=ref.value->>'digest'
      AND s.brief_id=ref.value->>'brief_id'
    WHERE (s.tenant_id,s.client_id,s.brand_id,s.campaign_id)=(t,c,b,cid)
      AND s.canonical::jsonb#>>'{options,workflow}'=ref.value->>'workflow'
      AND encode(sha256(convert_to(s.canonical,'UTF8')),'hex')=s.digest
  ), checked AS (
    SELECT m.id FROM manifests m
    WHERE m.doc->'scope'=jsonb_build_object('tenant_id',t,'client_id',c,'brand_id',b)
      AND m.doc#>>'{target,campaign_id}'=cid AND m.doc#>>'{target,brief_id}'=m.brief_id
      AND m.doc#>>'{target,submitted}'='true'
      AND EXISTS (
        SELECT FROM public.workforce_briefs wf
        JOIN public.memberships member ON (member.tenant_id,member.user_id)=(t,wf.recipient_id)
        WHERE (wf.tenant_id,wf.client_id,wf.brand_id,wf.campaign_id,wf.id)=(t,c,b,cid,m.brief_id)
          AND ((wf.origin='internal' AND member.role IN ('owner','admin','editor')
                AND EXISTS (SELECT FROM public.tenants org WHERE org.id=t AND org.mode='inhouse'))
            OR (wf.origin<>'internal' AND member.role='client_viewer' AND member.client_id=c
                AND EXISTS (SELECT FROM public.portal_grants g
                  WHERE (g.tenant_id,g.user_id,g.client_id)=(t,wf.recipient_id,c)
                    AND (g.brand_id IS NULL OR g.brand_id=b) AND (g.campaign_id IS NULL OR g.campaign_id=cid)
                  FOR SHARE)))
        FOR SHARE OF wf,member
      )
      AND amc_acl.knowledge_target_epoch(t,c,b,cid,m.brief_id)=ARRAY[
        (m.doc#>>'{target,campaign_generation}')::bigint,(m.doc#>>'{target,brief_generation}')::bigint]
      AND m.doc#>>'{pins,company,0}'=(SELECT w.id FROM public.business_workspace_records w
        WHERE (w.tenant_id,w.client_id,w.kind,w.scope)=(t,c,'company','company') ORDER BY w.revision DESC LIMIT 1)
      AND m.doc#>>'{pins,brand,0}'=(SELECT w.id FROM public.business_workspace_records w
        WHERE (w.tenant_id,w.client_id,w.kind,w.scope)=(t,c,'brand',b) ORDER BY w.revision DESC LIMIT 1)
      AND EXISTS (
        SELECT FROM public.business_company_objectives root
        WHERE (root.tenant_id,root.client_id,root.sequence)=(t,c,0)
          AND root.id=m.doc#>>'{pins,company_objective,0}' AND root.digest=m.doc#>>'{pins,company_objective,1}'
          AND (SELECT o.state FROM public.business_company_objectives o
               WHERE (o.tenant_id,o.client_id,o.revision_id)=(t,c,root.id)
               ORDER BY o.sequence DESC LIMIT 1)='approved'
          AND NOT EXISTS (SELECT FROM public.business_company_objectives newer
                          WHERE (newer.tenant_id,newer.client_id,newer.subject)=(t,c,root.subject)
                            AND newer.revision>root.revision AND newer.state='approved')
      )
      AND m.doc#>'{pins,dependencies}'=(
        -- Equality rejects missing, mismatched, expired and withdrawn pinned revisions.
        -- Dependency rows cover the restricted source, binding and reviewer qualification too.
        SELECT jsonb_object_agg(kr.id,kr.digest)
        FROM public.knowledge_dependencies d
        JOIN public.knowledge_revisions kr ON kr.id=d.revision_id
        WHERE (d.tenant_id,d.client_id,d.brand_id,d.snapshot_id)=(t,c,b,m.id)
          AND (kr.tenant_id,kr.client_id,kr.brand_id)=(t,c,b)
          AND (SELECT e.state FROM public.knowledge_events e
               WHERE (e.tenant_id,e.client_id,e.brand_id,e.revision_id)=(t,c,b,kr.id)
               ORDER BY e.sequence DESC LIMIT 1)='approved'
          AND coalesce((kr.data->>'valid_from')::timestamptz,'-infinity'::timestamptz)<=clock_timestamp()
          AND coalesce((kr.data->>'valid_until')::timestamptz,'infinity'::timestamptz)>clock_timestamp()
      )
  )
  SELECT CASE WHEN op<>'advice' THEN jsonb_build_object('state','ready',
    'plan',jsonb_strip_nulls(jsonb_build_object('id',plan->'id','product_id',plan->'product_id','product',plan->'product',
      'selling_unit',plan->'selling_unit','buyer_action',plan->'buyer_action','secondary_conversions',plan->'secondary_conversions',
      'intake_contract',CASE WHEN jsonb_typeof(plan->'intake_contract')='object' THEN jsonb_build_object(
        'action',plan#>'{intake_contract,action}','qualification',jsonb_build_object('minimum_order_quantities',
        coalesce(plan#>'{intake_contract,qualification,minimum_order_quantities}','[]'::jsonb))) END)),
    'taken',EXISTS(SELECT FROM public.knowledge_commands k WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b)
      AND k.operation IN ('campaign_sandbox_v1','campaign_sandbox_v2') AND k.result->>'campaign_id'=cid
      AND k.result->>'entity'='leads' AND k.result->>'entity_id'=q->>'rfq_id'))
   ELSE jsonb_build_object('plan_id',plan->>'id','plan_digest',plan->>'digest',
    'intake_contract_digest',plan#>>'{intake_contract,digest}',
    'product_id',plan->>'product_id','selling_unit',plan->>'selling_unit',
    'claims',(SELECT jsonb_agg(DISTINCT kr.id)
              FROM checked JOIN public.knowledge_dependencies d ON d.snapshot_id=checked.id
              JOIN public.knowledge_revisions kr ON kr.id=d.revision_id
              WHERE (d.tenant_id,d.client_id,d.brand_id)=(t,c,b) AND (kr.tenant_id,kr.client_id,kr.brand_id)=(t,c,b)
                AND kr.kind='claim' AND kr.visibility='public')) END
  INTO v FROM current_plan
  WHERE jsonb_typeof(plan->'manifests')='object' AND plan->'manifests'<>'{}'::jsonb
    AND (SELECT count(*) FROM checked)=(SELECT count(*) FROM jsonb_each(plan->'manifests'))
    AND (op<>'advice' OR EXISTS(SELECT FROM jsonb_array_elements(items) x WHERE x->>'entity'='leads' AND x#>>'{value,id}'=q->>'rfq_id'
      AND x#>>'{value,plan_id}'=plan->>'id'
      AND (x#>>'{value,landing_source,plan_digest}'=plan->>'digest' OR NOT ((x->'value') ? 'landing_source'))));
  IF op='intake' AND v IS NULL THEN RETURN jsonb_build_object('state','stale'); END IF;
  IF NOT creates THEN RETURN v; END IF;
  running:=v->'plan';
 END IF;
 IF op='inspect' THEN
   SELECT coalesce(jsonb_agg(k.result ORDER BY k.effective_at,k.id),'[]'::jsonb) INTO notes FROM public.knowledge_commands k
   WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b) AND k.operation='campaign_desk_feedback' AND k.result->>'campaign_id'=cid
   AND (r<>'service_assignee' OR k.result->>'entity'='appointments')
   AND EXISTS(SELECT FROM jsonb_array_elements(items) x WHERE x->>'entity'=k.result->>'entity'
              AND x->'value'->>'id'=k.result->>'entity_id');
   -- Internal lookup for quote permission, limited to RFQs already visible to this actor.
   -- Do not join or expose lead/contact records to the campaign role.
   IF r IN ('marketing_operator','business_owner','sales_recipient','service_assignee') THEN
     SELECT jsonb_object_agg(k.result->>'entity_id',k.id) INTO sources FROM public.knowledge_commands k
     WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b) AND k.visibility='restricted'
       AND k.operation='campaign_sandbox_v2' AND k.result->>'campaign_id'=cid AND k.result->>'kind'='rfq'
       AND k.result->>'origin'='landing' AND k.result->'value'->>'revision'='1'
       AND EXISTS(SELECT FROM jsonb_array_elements(items) x WHERE x->>'entity'='leads'
                  AND x->'value'->>'id'=k.result->>'entity_id');
   END IF;
   RETURN jsonb_build_object('items',items,'feedback',notes,'sequence',seq,'replay',replay,'sources',coalesce(sources,'{}'::jsonb));
 END IF;
 v=q->'row'; event=v->'result';
 -- A11. Sales and the coordinator record a request that did not exist: revision 1, nobody in charge, no money, no promise. Every fact
 -- the writer could bend is computed again here: the plan, the product, the unit, what is missing and the state that follows from it.
 -- `running` is the plan in force, and NULL when one of its sources no longer stands. Values have the shape app/rfq_intake.py gives them;
 -- one that cannot even be read is refused like the others.
 IF v->>'operation'='campaign_sandbox_v2' AND event->>'kind'='rfq' THEN
 DECLARE
   utc_shape CONSTANT text:='^[0-9]{4}-[0-9]{2}-[0-9]{2}T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]([.][0-9]{6})?[+]00:00$';
   -- lead_desk.NOT_A_PHONE: days, months, and amounts of money are no telephone number.
   month_shape CONSTANT text:='(?:0?[1-9]|1[0-2])';
   day_shape CONSTANT text:='(?:0?[1-9]|[12]\d|3[01])';
   date_shape CONSTANT text:='(?:'||day_shape||'/'||month_shape||'/(?:19|20)\d\d|'||day_shape||'\.'||month_shape||'\.(?:19|20)\d\d|'
     ||day_shape||'-'||month_shape||'-(?:19|20)\d\d)(?:,? \d{1,2}[h:]\d\d)?';
   sum_shape CONSTANT text:='[1-9]\d{0,2}(?:(?:\.\d{3})+|(?:,\d{3})+|(?: \d{3})+)';
   to_shape CONSTANT text:=' ?[\u2013-] ?';
   no_phone CONSTANT text:='(?<![\d/.,+-])(?:(?:'||date_shape||'(?:'||to_shape||date_shape||')?|'
     ||month_shape||'/20\d\d(?:'||to_shape||month_shape||'/20\d\d)?)(?![\d/.-]*\d)|'
     ||sum_shape||'(?:'||to_shape||sum_shape||')? ?(?:[\u0110\u0111][\u1ED2\u1ED3][nN][gG]|[vV][nN][\u0110\u0111dD]|[\u0110\u0111\u20AB])(?!\w))';
 BEGIN
   IF running IS NULL OR op IS DISTINCT FROM 'append' OR r NOT IN ('sales_recipient','marketing_operator') OR replay IS NOT NULL
   OR (q->>'prior_revision')::integer IS DISTINCT FROM 0
   OR (v->>'tenant_id',v->>'client_id',v->>'brand_id',v->>'actor',v->>'visibility',v->>'key') IS DISTINCT FROM (t,c,b,u,'restricted'::text,q->>'key')
   OR EXISTS(SELECT FROM public.knowledge_commands k WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b)
      AND k.operation IN ('campaign_sandbox_v1','campaign_sandbox_v2') AND k.result->>'campaign_id'=cid
      AND k.result->>'entity'='leads' AND k.result->>'entity_id'=event->>'entity_id')
   THEN RAISE insufficient_privilege; END IF;
   prior:=event->'value'; said:=prior->'manual_consent';
   moq:=CASE WHEN running#>>'{intake_contract,action}'='rfq'
     THEN coalesce(running#>'{intake_contract,qualification,minimum_order_quantities}','[]'::jsonb) END;
   IF (event-'value' = jsonb_build_object('id',v->'id','actor',u,'campaign_id',cid,'plan_id',running->'id','entity','leads',
         'entity_id',event->'entity_id','recorded_at',event->'recorded_at','kind','rfq','desk_role',r,'step','record','sequence',seq,
         'intake_writer','business-intake/1','origin','manual')
     AND event->>'entity_id' ~ '^yc-[0-9a-f]{12}$'
     AND event->>'recorded_at' ~ utc_shape AND (event->>'recorded_at')::timestamptz<=clock_timestamp()
     -- Equality, so that no other field comes in: no assignee, deal, landing page or ticket.
     AND prior-ARRAY['occurred_at','last_event_at','quantity','location','required_date','contact_purpose','channel','manual_consent',
         'place_id','source_id','place_reason','minimum_order_quantities','missing','state']
       = jsonb_build_object('id',event->'entity_id','revision',1,'plan_id',running->'id','session_id',NULL,
         'product_id',running->'product_id','unit',running->'selling_unit','assignee_id',NULL,'gross_vnd',0,'refunded_vnd',0,
         'sales_accepted',false,'quoted',false,'ordered',false,'confirmed',false,'feedback','[]'::jsonb)
     AND jsonb_typeof(running->'selling_unit')='string'
     AND prior->>'channel' IN ('phone','zalo','showroom','website','other','unknown')
     AND prior->>'occurred_at' ~ utc_shape AND (prior->>'occurred_at')::timestamptz<=(event->>'recorded_at')::timestamptz
     AND prior->'last_event_at'=prior->'occurred_at'
     AND prior->'minimum_order_quantities' IS NOT DISTINCT FROM moq
     AND prior ?& ARRAY['quantity','location','required_date']
     AND (prior->'quantity'='null'::jsonb OR jsonb_typeof(prior->'quantity')='string'
         AND prior->>'quantity' ~ '^(0|[1-9][0-9]{0,8})([.][0-9]{0,2}[1-9])?$' AND (prior->>'quantity')::numeric>0
         AND (running->>'selling_unit' ~ '^(m\u00B2|tonne|kg)$' OR prior->>'quantity' ~ '^[0-9]+$'))
     AND (prior->'required_date'='null'::jsonb OR jsonb_typeof(prior->'required_date')='string'
         AND prior->>'required_date' ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND (prior->>'required_date')::date IS NOT NULL)
     -- Without consent no free text about the customer is kept.
     AND (prior->'location'='null'::jsonb OR jsonb_typeof(prior->'location')='string' AND prior ? 'manual_consent'
         AND btrim(prior->>'location')<>'' AND char_length(prior->>'location')<=200 AND prior->>'location' !~ '[\u0001-\u001F\u007F]')
     AND NOT EXISTS(SELECT FROM unnest(ARRAY[prior->>'location',said->>'evidence']) AS typed(words)
         WHERE regexp_replace(regexp_replace(normalize(regexp_replace(typed.words,'[\u00AD\u034F\u180B-\u180E\u200B-\u200F\u202A-\u202E\u2060-\u2064\uFEFF]','','g'),NFKC),
             no_phone,'|','g'),'[\s()./\u2010-\u2015-]|(?<=\d)[,_\u00B7](?=\d)|(?<=\d{3}):(?=\d{3})','','g')
           ~ '(?<!\d)(?:[35789]\d{8}|0\d{9,16}|84\d{9,10}|\+\d{8,15})(?!\d)')
     AND prior->>'contact_purpose'=CASE WHEN prior ? 'manual_consent' THEN 'quote_request' ELSE 'none' END
     AND (NOT prior ? 'manual_consent' OR said=jsonb_build_object('channel',said->'channel','given_at',said->'given_at',
           'evidence',said->'evidence','version','v1','purpose','quote_request','granted',true)
         AND said->>'channel' IN ('phone','message','showroom')
         AND jsonb_typeof(said->'evidence')='string' AND btrim(said->>'evidence')<>'' AND char_length(said->>'evidence')<=480
         AND said->>'given_at' ~ utc_shape AND (said->>'given_at')::timestamptz<=(prior->>'occurred_at')::timestamptz)
     AND (NOT prior ?| ARRAY['place_id','source_id','place_reason']
         OR prior->'source_id'='null'::jsonb AND prior->'place_reason'='null'::jsonb
         AND EXISTS(SELECT FROM public.knowledge_commands k WHERE (k.tenant_id,k.client_id)=(t,c)
             AND k.operation='intake_place' AND k.result->>'id'=prior->>'place_id'
             AND to_char((prior->>'occurred_at')::timestamptz AT TIME ZONE 'Asia/Ho_Chi_Minh','YYYY-MM-DD')
               BETWEEN k.result->>'starts_on' AND coalesce(nullif(k.result->>'ends_on',''),'9999-12-31'))
         AND NOT EXISTS(SELECT FROM public.knowledge_commands k WHERE (k.tenant_id,k.client_id)=(t,c)
             AND k.operation='intake_place_end' AND k.result->>'id'=prior->>'place_id'))
   ) IS NOT TRUE THEN RAISE insufficient_privilege; END IF;
   lacks:=to_jsonb(array_remove(ARRAY[
     CASE WHEN prior->>'quantity' IS NULL THEN 'quantity' END,
     CASE WHEN coalesce(prior->>'location','')='' THEN 'location' END,
     CASE WHEN prior->>'required_date' IS NULL THEN 'required_date' END,
     CASE WHEN prior->>'contact_purpose'<>'quote_request' THEN 'permission_to_respond' END,
     CASE WHEN jsonb_array_length(coalesce(moq,'[]'::jsonb))>1
       OR jsonb_array_length(coalesce(moq,'[]'::jsonb))=1 AND (prior->>'quantity')::numeric<(moq->>0)::numeric
       THEN 'commercial_moq' END],NULL));
   IF prior->'missing' IS DISTINCT FROM lacks
   OR prior->>'state' IS DISTINCT FROM (CASE WHEN jsonb_array_length(lacks)=0 THEN 'qualified' ELSE 'received' END)
   THEN RAISE insufficient_privilege; END IF;
   INSERT INTO public.knowledge_commands SELECT * FROM jsonb_populate_record(NULL::public.knowledge_commands,v);
   RETURN event;
 EXCEPTION WHEN data_exception THEN RAISE insufficient_privilege;
 END;
 END IF;
 SELECT x->'value' INTO prior FROM jsonb_array_elements(items) x
 WHERE x->>'entity'=event->>'entity' AND x->'value'->>'id'=event->>'entity_id';
 allowed:=CASE WHEN v->>'operation'='campaign_desk_feedback' THEN r IN ('reviewer','business_owner')
   WHEN v->>'operation'='campaign_sandbox_v2' AND event->>'entity'='leads' AND event->>'kind'='sales'
     THEN event->>'step' NOT IN ('quote','order')
       AND NOT (event->>'step'='cancel' AND prior->>'state'='ordered'
                AND NOT (prior ? 'landing_source') AND coalesce(prior#>'{opportunity,versions}','[]'::jsonb)='[]'::jsonb)
       AND (r IN ('marketing_operator','business_owner') AND event->>'step' IN ('refer','assign','reassign','cancel')
        OR r='sales_recipient' AND event->>'step' IN ('accept','reject'))
   WHEN v->>'operation'='campaign_sandbox_v2' AND event->>'entity'='leads' AND event->>'kind'='aftercare'
     THEN q->>'aftercare'='1' AND prior ? 'landing_source'
       AND (r='marketing_operator' AND event->>'step'='nurture' AND prior->>'state'='rejected'
              AND NOT prior ? 'nurture_receipt' AND event#>>'{value,nurture_receipt}'=event->>'id'
         OR prior->>'state'='confirmed' AND prior#>>'{opportunity,status}'='won'
              AND event#>>'{value,support,order_id}'=prior#>>'{opportunity,order_id}'
              AND (r='business_owner' AND event->>'step'='open' AND NOT prior ? 'support'
                   AND event#>>'{value,support,id}'=event->>'id' AND event#>>'{value,support,status}'='open'
                   AND NOT (event#>'{value,support}') ? 'complaint'
                OR r='business_owner' AND event->>'step'='transfer' AND prior#>>'{support,status}'='open'
                   AND event#>'{value,complaint_reporter}' IS NOT DISTINCT FROM prior->'complaint_reporter'
                   AND event#>'{value,complaint_review_grant}' IS NOT DISTINCT FROM prior->'complaint_review_grant'
                   AND (event#>'{value,support}')-'assignee_id'=(prior->'support')-'assignee_id'
                -- An escalation changes only the ticket and records the original reporter.
                OR r='service_assignee' AND event->>'step'='complain'
                   AND prior#>>'{support,assignee_id}'=u AND prior->>'support_grant'=grant_id
                   AND prior#>>'{support,status}'='open' AND NOT (prior->'support') ? 'complaint'
                   AND event#>>'{value,support,complaint,category}' IN ('delivery','quality','billing','service')
                   AND event->'value'=prior||jsonb_build_object(
                       'revision',event#>'{value,revision}','last_event_at',event#>'{value,last_event_at}',
                       'complaint_reporter',u,'support',(prior->'support')||jsonb_build_object(
                         'complaint',jsonb_build_object('id',event->>'id','category',event#>>'{value,support,complaint,category}',
                         'reported_at',event->>'recorded_at','outcome',NULL,'reviewed_at',NULL)))
                OR r='business_owner' AND event->>'step'='review' AND prior#>>'{support,status}'='open'
                   AND prior->>'complaint_reporter'<>u AND prior#>>'{support,assignee_id}'<>u
                   AND prior#>>'{support,complaint,id}' IS NOT NULL
                   AND prior#>'{support,complaint,outcome}'='null'::jsonb
                   AND prior#>'{support,complaint,reviewed_at}'='null'::jsonb
                   AND event#>>'{value,support,complaint,outcome}' IN ('remedied','explained','not_upheld')
                   AND prior->>'support_grant'=(
                     SELECT CASE WHEN (k.result->>'enabled')::boolean AND (k.result->>'membership_epoch')::bigint =
                       coalesce((SELECT epoch FROM amc_acl.campaign_member_epochs WHERE tenant_id=t
                                 AND user_id=prior#>>'{support,assignee_id}'),0) THEN k.result->>'id' END
                     FROM public.knowledge_commands k
                     WHERE (k.tenant_id,k.client_id,k.brand_id)=(t,c,b) AND k.operation='campaign_role_grant'
                       AND k.visibility='restricted' AND k.result->>'campaign_id'=cid
                       AND k.result->>'role'='service_assignee' AND k.result->>'subject'=prior#>>'{support,assignee_id}'
                     ORDER BY (k.result->>'revision')::integer DESC LIMIT 1)
                   AND event->'value'=prior||jsonb_build_object(
                       'revision',event#>'{value,revision}','last_event_at',event#>'{value,last_event_at}',
                       'complaint_review_grant',grant_id,'support',(prior->'support')||jsonb_build_object(
                         'status','resolved','complaint',(prior#>'{support,complaint}')||jsonb_build_object(
                         'outcome',event#>>'{value,support,complaint,outcome}','reviewed_at',event->>'recorded_at')))
                OR r='service_assignee' AND event->>'step'='resolve' AND prior#>>'{support,assignee_id}'=u
                   AND NOT (prior->'support') ? 'complaint'
                   AND prior->>'support_grant'=grant_id
                   AND prior#>>'{support,status}'='open'
                   AND event#>'{value,support}'=(prior->'support'||'{"status":"resolved"}'::jsonb)))
   WHEN v->>'operation'='campaign_sandbox_v2' AND event->>'entity'='leads' AND event->>'kind'='quotation'
     THEN prior->>'state' IN ('accepted','quoted') AND (
       (prior ? 'landing_source' AND NOT ((event->'value') ? 'manual_consent'))
       OR (NOT (prior ?| ARRAY['landing_source','landing_digest','intake'])
           AND NOT ((event->'value') ?| ARRAY['landing_source','landing_digest','intake'])
           AND event#>>'{value,plan_id}'=prior->>'plan_id'
           AND prior->>'contact_purpose'='quote_request' AND prior->'sales_accepted'='true'::jsonb
           AND event#>>'{value,quote_source}'='manual'
           AND event#>>'{value,manual_consent,purpose}'='quote_request'
           AND event#>'{value,manual_consent,granted}'='true'::jsonb
           AND event#>>'{value,manual_consent,version}'='v1'
           AND event#>>'{value,manual_consent,channel}' IN ('phone','message','showroom')
           AND btrim(event#>>'{value,manual_consent,evidence}')<>''
           AND event#>>'{value,manual_consent,given_at}' IS NOT NULL
           AND ((event->>'step'='draft' AND NOT (prior ? 'manual_consent'))
             OR event#>'{value,manual_consent}'=prior->'manual_consent')))
       AND ((r='sales_recipient' AND prior->>'assignee_id'=u AND event->>'step' IN ('draft','win','lose'))
         OR (r='business_owner' AND prior->>'assignee_id'<>u AND event->>'step'='approve'
             AND prior#>>'{opportunity,status}'='draft'))
   WHEN v->>'operation'='campaign_sandbox_v2' AND event->>'entity'='leads' AND event->>'kind'='consultation'
     THEN r='sales_recipient' AND prior->>'assignee_id'=u AND prior->>'state'='consulting'
       AND prior->>'contact_purpose'='quote_request' AND event->>'step'='consultation'
       AND event->'value'->>'state' IN ('consulting','awaiting_assignment')
   WHEN v->>'operation'='campaign_sandbox_v2' AND event->>'entity'='appointments' AND event->>'kind'='appointment_decision'
     THEN (r IN ('marketing_operator','business_owner') AND event->>'step' IN ('assign','confirm','cancel','reschedule','reassign')
        OR r='service_assignee' AND event->>'step' IN ('complete','no_show','cancel')) ELSE false END;
 IF op IS DISTINCT FROM 'append' OR allowed IS NOT TRUE OR prior IS NULL OR replay IS NOT NULL
 OR prior->>'plan_id' IS DISTINCT FROM event->>'plan_id' OR (prior->>'revision')::integer IS DISTINCT FROM (q->>'prior_revision')::integer
 OR (v->>'tenant_id',v->>'client_id',v->>'brand_id',v->>'actor',v->>'visibility',v->>'key') IS DISTINCT FROM (t,c,b,u,'restricted'::text,q->>'key')
 OR (event->>'campaign_id',event->>'actor',event->>'id',event->>'desk_role') IS DISTINCT FROM (cid,u,v->>'id',r)
 OR (v->>'operation'='campaign_sandbox_v2' AND ((event->>'sequence')::integer IS DISTINCT FROM seq
    OR event->'value'->>'id' IS DISTINCT FROM prior->>'id' OR (event->'value'->>'revision')::integer IS DISTINCT FROM (prior->>'revision')::integer+1))
 THEN RAISE insufficient_privilege; END IF;
 INSERT INTO public.knowledge_commands SELECT * FROM jsonb_populate_record(NULL::public.knowledge_commands,v);
 RETURN event;
END $$;
REVOKE ALL ON FUNCTION amc_acl.campaign_desk(text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION amc_acl.campaign_desk(text,text) TO amc_runtime;
COMMENT ON FUNCTION amc_acl.campaign_desk(text,text) IS 'campaign-role-desk/11';
