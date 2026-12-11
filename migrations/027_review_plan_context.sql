-- The customer's record names the approved campaign plan revision it was produced from.
-- The block is written once, at sharing: runtime cannot UPDATE or DELETE a snapshot.
-- It sits beside preview and digest, so it changes neither the QA decision nor the content digest.
-- Re-runnable: the lab that took the first draft of this file gets the corrected policy.
LOCK TABLE public.client_reviews IN ACCESS EXCLUSIVE MODE;
ALTER TABLE public.client_reviews ADD COLUMN IF NOT EXISTS plan jsonb;

-- Bind the block to the commission pinned on the producing run for SQL writers too, the way
-- review_share binds preview and title to the approved document. Inside the subquery every
-- reference to the block is qualified: workforce_runs has a plan column of its own.
-- "No block" reaches this policy two ways: as SQL NULL and as JSON null, which the ORM binds for
-- a None value of a JSON column. JSON null is a scalar, and the minus operator below would raise
-- on it, so it is told apart before the block is inspected.
DROP POLICY IF EXISTS review_plan_context ON public.client_reviews;
CREATE POLICY review_plan_context ON public.client_reviews AS RESTRICTIVE FOR INSERT TO amc_runtime WITH CHECK (
    client_reviews.plan IS NULL OR jsonb_typeof(client_reviews.plan) = 'null' OR (
        client_reviews.plan - ARRAY['id','revision','digest','objective','target_outcome','duration_days'] = '{}'::jsonb
        AND jsonb_typeof(client_reviews.plan->'id') = 'string' AND jsonb_typeof(client_reviews.plan->'digest') = 'string'
        AND jsonb_typeof(client_reviews.plan->'objective') = 'string' AND jsonb_typeof(client_reviews.plan->'target_outcome') = 'string'
        AND jsonb_typeof(client_reviews.plan->'revision') = 'number' AND jsonb_typeof(client_reviews.plan->'duration_days') = 'number'
        AND (SELECT count(*) FROM public.workforce_runs r
             WHERE r.tenant_id = client_reviews.tenant_id AND r.deliverable_id = client_reviews.deliverable_id
               AND (r.knowledge::jsonb)->'campaign_commission'->>'plan_id' = client_reviews.plan->>'id'
               AND (r.knowledge::jsonb)->'campaign_commission'->>'revision' = client_reviews.plan->>'revision'
               AND (r.knowledge::jsonb)->'campaign_commission'->>'plan_digest' = client_reviews.plan->>'digest'
               AND (r.knowledge::jsonb)->'campaign_commission'->>'target_outcome' = client_reviews.plan->>'target_outcome'
               AND (r.knowledge::jsonb)->'campaign_commission'->>'duration_days' = client_reviews.plan->>'duration_days') = 1
    )
);
INSERT INTO public.amc_schema_versions(version) VALUES (27) ON CONFLICT DO NOTHING;
