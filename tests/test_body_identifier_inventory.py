"""Row 3 of the negative test matrix is defined by an inventory: every mutating route whose request body carries identifier fields.

A field counts when its name ends with `id` or `_ids`, or when its type says identifier whatever its name (a 36-character reference,
or the `Id` pattern); nested body models are walked. Routes and their identifier fields are pinned here, so a new one cannot appear
unnoticed: a new entry needs a sweep or a written reason, a removed one needs an update of this table.
"""

import types
import typing

import fastapi.routing
from fastapi.routing import APIRoute, Mount
from pydantic import BaseModel

from app.main import app

ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"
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
        "order_id",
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
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/evaluations": (
        "campaign_id",
        "red_cases.breaks",
        "rubric.id",
    ),
    "POST /api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/evaluations/{evaluation_id}/returns": (
        "case",
        "marks.criterion",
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
    "POST /api/tenants/{tenant_id}/clients/{client_id}/leads/forms": (
        "brand_id",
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


def leaves(annotation):
    """Every (type, constraints) leaf of an annotation: unions, optional, annotated, lists, tuples, sets, dictionary values."""
    origin = typing.get_origin(annotation)
    if origin is typing.Annotated:
        base, *extra = typing.get_args(annotation)
        for kind, constraints in leaves(base):
            yield kind, constraints + list(extra)
    elif origin is typing.Union or isinstance(annotation, types.UnionType):
        for argument in typing.get_args(annotation):
            yield from leaves(argument)
    elif origin in (list, set, frozenset, tuple):
        for argument in typing.get_args(annotation):
            yield from leaves(argument)
    elif origin is dict:
        for argument in typing.get_args(annotation)[1:]:
            yield from leaves(argument)
    else:
        yield annotation, []


def models_in(annotation):
    """Every pydantic model the annotation may carry (unions and annotated types are unwrapped)."""
    for kind, _ in leaves(annotation):
        if isinstance(kind, type) and issubclass(kind, BaseModel):
            yield kind


def identifier_rules(annotation, field):
    """The type rules that make a field an identifier."""
    rules = set()
    for kind, extra in leaves(annotation):
        if kind is not str:
            continue
        constraints = [*field.metadata, *extra]
        for item in extra:
            constraints += list(getattr(item, "metadata", []))
        lengths = {type(item).__name__: getattr(item, "min_length", None) or getattr(item, "max_length", None)
                   for item in constraints if type(item).__name__ in ("MinLen", "MaxLen")}
        if lengths.get("MinLen") == 36 and lengths.get("MaxLen") == 36:
            rules.add("ref36")
        if any(getattr(item, "pattern", None) == ID_PATTERN for item in constraints):
            rules.add("idpattern")
    return rules


def identifier_fields(model, prefix="", seen=()):
    """Path of every identifier field of a model and of the models nested in it."""
    for name, field in model.model_fields.items():
        rules = identifier_rules(field.annotation, field)
        if name.endswith("id") or name.endswith("_ids"):
            rules.add("name")
        if rules:
            yield prefix + name
        if model not in seen:
            for nested in models_in(field.annotation):
                yield from identifier_fields(nested, prefix + name + ".", (*seen, model))


def api_routes(rows, prefix=""):
    """Every API route with its full path; included routers are kept as groups in FastAPI 0.165, so the app's own helper is used."""
    iterate = getattr(fastapi.routing, "_iter_routes_with_context", None) or (lambda items: ((route, None) for route in items))
    for route, context in iterate(rows):
        if isinstance(route, Mount) and hasattr(route.app, "routes"):
            yield from api_routes(route.app.routes, prefix + route.path)
        elif isinstance(route, APIRoute):
            path = (getattr(context, "path", None) or route.path) if context is not None else route.path
            yield route, prefix + path, context.dependant if context is not None else route.dependant


def inventory():
    """{method and path: sorted identifier fields} of every POST, PUT or PATCH route whose body carries any."""
    found = {}
    for route, path, dependant in api_routes(app.routes):
        fields = set()
        for parameter in dependant.body_params:
            annotation = getattr(parameter, "annotation", None) or getattr(getattr(parameter, "field_info", None), "annotation", None)
            for model in models_in(annotation):
                fields.update(identifier_fields(model))
        for method in sorted(route.methods & {"POST", "PUT", "PATCH"}):
            if fields:
                found[f"{method} {path}"] = tuple(sorted(fields))
    return found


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
