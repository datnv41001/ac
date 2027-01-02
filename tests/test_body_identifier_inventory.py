"""Row 3 of the negative test matrix is defined by an inventory: every mutating route whose request body carries identifier fields.

A field counts when its name ends with `id` or `_ids`, or when its type says identifier whatever its name (a 36-character reference,
or the `Id` pattern); nested body models are walked. Routes and their identifier fields are pinned here, so a new one cannot appear
unnoticed: a new entry needs a sweep or a written reason, a removed one needs an update of this table.
"""

from route_inventory import api_routes, inventory  # noqa: F401  api_routes: other tests read it from here

PINNED = {
    "POST /api/me/workspaces": (
        "request_id",
    ),
    "POST /api/tenants/{tenant_id}/actions": (
        "campaign_id",
    ),
    "POST /api/tenants/{tenant_id}/billing/callbacks/settle": (
        "event_ids",
    ),
    "POST /api/tenants/{tenant_id}/billing/credits": (
        "credit_id",
        "invoice_id",
    ),
    "POST /api/tenants/{tenant_id}/brands": (
        "client_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns": (
        "brand_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/ai-tools/{role}/decisions": (
        "key",
        "proposal_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/ai-tools/{role}/invocations": (
        "key",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/ai-tools/{role}/proposals": (
        "key",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/business-desk/grants": (
        "key",
        "subject",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/business-desk/{role}/decisions": (
        "appointment_id",
        "assignee_id",
        # Matched only against this ticket. See test_rfq_complaints.check_scope for sibling and absent IDs.
        "complaint_id",
        "entity_id",
        "lines.product_id",
        "order_id",
        "place_id",
        "plan_id",
        "request_id",
        "rfq_id",
        "ticket_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/claim-sheets": (
        "deliverable_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/engine/gtm/battlecards": (
        "left",
        "right",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/engine/gtm/battlecards/{card_id}/approve": (
        "comparison",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/engine/gtm/battlecards/{card_id}/prices": (
        "quotes.quote",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/engine/gtm/positionings": (
        "manifest_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/change-sets": (
        "items.target_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/engine/plans": (
        "intake_fields.id",
        "manifest_ids",
        "quarter_strategy.id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/optimization-questions": (
        "action_a",
        "action_b",
        "plan_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/optimization-questions/estimate": (
        "action_a",
        "action_b",
        "plan_id",
    ),
    # tests/test_rfq_lead_links.py checks cross-client, brand, inquiry and unrecognised references.
    # Cross-campaign and stale proposal checks in test_revops_forecast.
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/revops/forecast": (
        "key",
        "proposal_id",
    ),
    # Cross-order and stale reference checks in test_revops_service_costs.
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/revops/service-costs": (
        "key",
        "order_id",
        "proposal_id",
        "ticket_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/rfq-links/{rfq_id}/decisions": (
        "proposal_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/rfq-links/{rfq_id}/proposals": (
        "form_id",
        "lead_id",
        "source_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/sandbox/commands": (
        "action_id",
        "actor_key",
        "ad_account.account_id",
        "appointment_id",
        "assignee_id",
        "deliverable_id",
        "details.schema_id",
        "lines.allocation_id",
        "owner_id",
        "package_id",
        "place_id",
        "plan_id",
        "preview_id",
        "product_id",
        "proposal_id",
        "request_id",
        "review_id",
        "rfq_id",
        "session_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/sandbox/dispatch": (
        "action_id",
        "plan_id",
        "preview_id",
        "request_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/skill-packages/{package}/approvals": (
        "key",
        "proposal_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/skill-packages/{package}/proposals": (
        "key",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/skill-packages/{package}/rollbacks": (
        "key",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/weekly-handovers": (
        "lines.package_id",
        "lines.receiver_id",
    ),
    "POST /api/tenants/{tenant_id}/campaigns/{campaign_id}/weekly-reports": (
        "actions.owner_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/account-owner": (
        "owner_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/business-workspace/briefs": (
        "selections",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/business-workspace/marketing/clarifications/approve": (
        "proposal",
        "qualification_revision",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/business-workspace/marketing/clarifications/propose": (
        "claim",
        "claims",
        "guidelines",
        "kpi",
        "market",
        "target.brief_id",
        "target.campaign_id",
        "workspace_brief_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/business-workspace/marketing/manifests": (
        "claims",
        "guidelines",
        "kpi",
        "market",
        "target.brief_id",
        "target.campaign_id",
        "workspace_brief_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/business-workspace/marketing/readiness": (
        "claims",
        "guidelines",
        "kpi",
        "market",
        "target.brief_id",
        "target.campaign_id",
        "workspace_brief_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/case-splits": (
        "lines.case",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/catalog/items": (
        "subject",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/community/comments": (
        "permission_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/community/complaints/{comment_id}/owner": (
        "owner_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/community/replies/{comment_id}": (
        "claims",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/posted-log": (
        "entries.card_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/posted-log/{entry_id}/card": (
        "card_id",
        "expected_card_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/meeting-tasks": (
        "person_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/meeting-tasks/{task_id}": (
        "person_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/post-board": (
        "person_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/post-board/{card_id}": (
        "person_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/evaluations": (
        "campaign_id",
        "red_cases.breaks",
        "rubric.id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/evaluations/{evaluation_id}/returns": (
        "case",
        "marks.criterion",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/store-orders": (
        "replaces",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/store-orders/check": (
        "replaces",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/store-orders/matches": (
        "campaign_id",
        "rfq_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/figures": (
        "corrects.id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/figures/check": (
        "corrects.id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/icp": (
        "parts.explanations.observations",
        "product",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/knowledge/authorize": (
        "previous_receipt",
        "snapshot_id",
        "target.brief_id",
        "target.campaign_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/knowledge/claim-desk/drafts": (
        "assertion.availability",
        "assertion.offer",
        "assertion.placement.market",
        "assertion.placement.product",
        "assertion.placement.variant",
        "assertion.policy",
        "source_revision",
        "subject",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/knowledge/previews": (
        "claims",
        "target.brief_id",
        "target.campaign_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/knowledge/revisions": (
        "subject",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/knowledge/revisions/{revision_id}/events": (
        "preferred_revision",
        "qualification_revision",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/market/conclusions": (
        "observations",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/market/observations": (
        "source_revision",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/memory": (
        "learned_in",
        "source.revision_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/memory/{item_id}/corrections": (
        "learned_in",
        "source.revision_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/quarter-strategies": (
        "audience",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/quarter-strategies/sales-planner": (
        "subject",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/quarter-strategies/{strategy_id}/sales-targets": (
        "allocations.observation_id",
        "grant_id",
        "profile_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/company-objectives": (
        "subject",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/intake-places/corrections": (
        "campaign_id",
        "expected_place_id",
        "place_id",
        "target_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/intake-places/sources": (
        "place_id",
        "post.brand_id",
        "post.card_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/leads/forms": (
        "brand_id",
        "place_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/leads/{lead_id}/contact": (
        "block_id",
        "call_id",
        "form_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/leads/{lead_id}/erasures": (
        "form_ids",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/leads/{lead_id}/onboarding": (
        "brand_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/leads/{lead_id}/placements": (
        "form_id",
        "to_lead",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/leads/{lead_id}/scope": (
        "sow_id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/leads/{lead_id}/withdrawals": (
        "form_id",
    ),
    "POST /api/tenants/{tenant_id}/commercial/contracts": (
        "sow_id",
    ),
    "POST /api/tenants/{tenant_id}/commercial/quotes": (
        "client_id",
        "lines.service_item_id",
    ),
    "POST /api/tenants/{tenant_id}/commercial/sows": (
        "client_id",
    ),
    "POST /api/tenants/{tenant_id}/deliverables": (
        "campaign_id",
    ),
    "POST /api/tenants/{tenant_id}/deliverables/{did}/content-evidence/research-instructions": (
        "qualification_revision",
        "statement_id",
    ),
    "POST /api/tenants/{tenant_id}/deliverables/{did}/content-evidence/resolutions": (
        "qualification_revision",
        "statement_id",
    ),
    "POST /api/tenants/{tenant_id}/deliverables/{did}/localizations": (
        "manifest_id",
    ),
    "POST /api/tenants/{tenant_id}/deliverables/{did}/studio/content-handoff": (
        "qualification_revision",
        "recipient_id",
    ),
    "POST /api/tenants/{tenant_id}/deliverables/{did}/studio/content-handoff/product-guide": (
        "receipt_id",
    ),
    "POST /api/tenants/{tenant_id}/deliverables/{did}/studio/production/{pid}/storyboard-distributions": (
        "expected_run_id",
        "request_id",
        "storyboard_document_id",
    ),
    "POST /api/tenants/{tenant_id}/deliverables/{did}/studio/production/{pid}/storyboard-distributions/{ident}/submissions": (
        "request_id",
        "visit_id",
    ),
    "POST /api/tenants/{tenant_id}/deliverables/{did}/studio/production/{pid}/storyboard-distributions/{ident}/visits": (
        "request_id",
    ),
    "POST /api/tenants/{tenant_id}/deliverables/{did}/studio/production/{pid}/submissions": (
        "request_id",
        "visit_id",
    ),
    "POST /api/tenants/{tenant_id}/deliverables/{did}/studio/production/{pid}/visits": (
        "request_id",
    ),
    "POST /api/tenants/{tenant_id}/influence/briefs": (
        "brand_id",
        "client_id",
    ),
    "POST /api/tenants/{tenant_id}/influence/briefs/{brief_id}/agreements": (
        "prospect_id",
    ),
    "POST /api/tenants/{tenant_id}/influence/briefs/{brief_id}/outcomes": (
        "draft_id",
        "prospect_id",
    ),
    "POST /api/tenants/{tenant_id}/influence/briefs/{brief_id}/tasks": (
        "assignee_id",
    ),
    "POST /api/tenants/{tenant_id}/invitations": (
        "brand_id",
        "campaign_id",
        "client_id",
    ),
    "POST /api/tenants/{tenant_id}/members": (
        "client_id",
    ),
    "POST /api/tenants/{tenant_id}/revision-rounds/{request_id}/reason": (
        "sow_id",
    ),
    "POST /api/tenants/{tenant_id}/support/incidents": (
        "brand_id",
        "client_id",
    ),
    "POST /api/tenants/{tenant_id}/support/incidents/{incident_id}/owner": (
        "owner_id",
    ),
    "POST /api/tenants/{tenant_id}/support/tickets": (
        "client_id",
    ),
    "POST /api/tenants/{tenant_id}/support/tickets/{ticket_id}/assign": (
        "assignee_id",
    ),
    "POST /api/tenants/{tenant_id}/workforce/briefs": (
        "campaign_id",
        "recipient_id",
    ),
    "POST /api/tenants/{tenant_id}/workforce/briefs/{bid}/run": (
        "knowledge_manifest.id",
    ),
    "POST /api/tenants/{tenant_id}/workforce/internal-tasks": (
        "campaign_id",
    ),
    "POST /api/tenants/{tenant_id}/workforce/runs/{rid}/storyboard-edition": (
        "distribution.distribution_id",
        "distribution.landing_did",
        "distribution.landing_pid",
    ),
    "PUT /api/tenants/{tenant_id}/commercial/quotes/{quote_id}": (
        "lines.service_item_id",
    ),
    "PUT /api/tenants/{tenant_id}/influence/briefs/{brief_id}/tasks/{task_id}/assignee": (
        "assignee_id",
    ),
    "PUT /api/tenants/{tenant_id}/members/{member_id}/client-scope": (
        "client_id",
    ),
    "PUT /api/tenants/{tenant_id}/members/{uid}/review-rights": (
        "brand_id",
        "campaign_id",
    ),
}


def test_every_identifier_field_of_every_mutating_route_is_on_the_pinned_list():
    found = inventory()
    added = sorted(set(found) - set(PINNED))
    gone = sorted(set(PINNED) - set(found))
    changed = {name: sorted(set(found[name]) ^ set(PINNED[name])) for name in sorted(set(found) & set(PINNED)) if found[name] != PINNED[name]}
    assert not added and not gone and not changed, {
        "new routes with identifier fields in the body: sweep them for matrix row 3 or record why not": added,
        "routes no longer present: update this table": gone,
        "routes whose identifier fields changed: sweep the new field or record why not": changed,
    }
