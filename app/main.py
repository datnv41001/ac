"""AMC bootstrap API: real persistence + tenant authorization, NOT production GA."""
import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.inspection import inspect
from sqlalchemy.orm import Session

from .identity_quota import admit
from . import edge_guard
from .input_rules import gate, refusal
from .business_knowledge import router as knowledge_router
from . import brand_kit, c3_boundaries, http_limits, redaction
from . import api_reference, safe_errors
from .knowledge_watch import router as knowledge_watch_router
from .figure_snapshots import router as figure_snapshots_router
from .store_orders import router as store_orders_router
from .c3_evidence_review import router as content_evidence_router
from .c3_studio_routes import router as studio_router
from . import product_guide_studio
from .c3_projection import router as marketing_projection_router
from .claim_desk import router as claim_desk_router
from .campaign_lab import replay as replay_campaign_lab
from .campaign_planner import router as campaign_planner_router
from .change_sets import router as change_sets_router
from .campaign_operations import router as campaign_operations_router
from .campaign_gtm import router as campaign_gtm_router
from .rival_prices import router as rival_prices_router
from .claim_sheets import router as claim_sheets_router
from .community_desk import router as community_desk_router
from .brand_memory import router as brand_memory_router
from .request_reading import router as request_reading_router
from .reply_drafts import router as reply_drafts_router
from .ad_accounts import router as ad_accounts_router
from .contact_sequences import router as contact_sequences_router
from .intake_place_desk import router as intake_place_desk_router
from .lead_desk import router as lead_desk_router
from .rfq_links import router as rfq_links_router
from .localization import router as localization_router
from .service_finance import router as service_finance_router
from .review_changes import router as review_changes_router
from .revision_rounds import router as revision_rounds_router
from .change_points import require_answers, router as change_points_router
from .market_observations import router as market_observations_router
from .research_desk import router as research_desk_router
from .icp_profile import router as icp_profile_router
from .quarter_strategy import router as quarter_strategy_router
from .sales_planner import router as sales_planner_router
from .sales_targets import router as sales_targets_router
from .owner_overview import router as owner_overview_router
from .manual_post import router as manual_post_router
from .my_work import router as my_work_router
from .period_report import router as period_report_router
from .revops import router as revops_router
from .weekly_handover import router as weekly_handover_router
from .post_board import router as post_board_router
from .meeting_tasks import router as meeting_tasks_router
from .post_check import router as post_check_router
from .posted_log import router as posted_log_router
from .weekly_report import check_approval as check_weekly_report, router as weekly_report_router
from .optimization_questions import router as optimization_questions_router
from .account_owner import router as account_owner_router
from .staff_directory import router as staff_directory_router
from .discovery_brief import router as discovery_router
from .task_stop import router as task_stop_router
from .evaluation_desk import router as evaluation_desk_router
from .case_split import router as case_split_router
from .skill_packages import router as skill_packages_router
from .tool_broker import router as tool_broker_router
from .campaign_role_desk import router as campaign_role_router
from .commercial import router as commercial_router
from .quotes import router as quotes_router
from .contracts import router as contracts_router
from .billing import router as billing_router
from .billing_invoicing import router as billing_invoicing_router
from .billing_balance import router as billing_balance_router
from .billing_payments import router as billing_payments_router
from .billing_callbacks import router as billing_callbacks_router
from .influence import router as influence_router
from .influence_execution import router as influence_execution_router
from .handoff_outcome import router as handoff_outcome_router
from .run_again import router as run_again_router
from .landing_mobile import router as landing_mobile_router
from .production_studios import router as production_studios_router
from .storyboard_distribution import router as storyboard_distribution_router
from .business_workspace import router as workspace_router
from .marketing_catalog import router as catalog_router
from .page_structured_data import router as page_structured_data_router
from .page_proposals import router as page_proposals_router
from .company_objectives import router as objective_router
from .support_desk import router as support_router
from .support_flags import router as support_flags_router
from .support_ops import router as support_ops_router
from .webhooks import manage as webhook_manage_router
from .webhooks import receiver as webhook_receive_router
from .identity import MailboxConfigurationError, issue, router as identity_router, verify_email
from .revision_qa import content_digest, evaluate
from .workforce_evidence import RULESET
from .delivery import router as delivery_router, working_copy
from .system_guards import audit_entry
from .audit_seals import listed, router as audit_seals_router
from .operations import router as operations_router
from .registry import router as registry_router
from .workforce import router as workforce_router
from .model_routing import router as model_routing_router
from .c3_tasks import router as marketing_task_router
from .recipients import router as recipients_router, lock_recipient, revoke_pending, preview_link, accept_link
from .delivery_models import PortalGrant
from .access import set_context, visible
from .database import APP_ENV, engine, get_db, prepare_database
from .models import IdentityChallenge, User, Tenant, Membership, Client, Brand, Campaign, WorkTask, Deliverable, ActionRequest, AuditEvent, new_id
from .schemas import RegisterIn, LoginIn, ClientIn, BrandIn, CampaignIn, AddMemberIn, DeliverableIn, DeliverableReviewIn, ReviewIn, ActionIn, ClientScopeIn
from .security import DUMMY_HASH, sign_actor, hash_password, check_password, make_token, current_user, require_tenant
from .device_api import login_cookies, reauthenticate, router as devices_router
from .session_state import issue as issue_device
from .services.marketing import WORKFLOW_STEPS

ROOT = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if APP_ENV == "production":
        # Migration tool and security audit are required before enabling production.
        raise RuntimeError("Production bootstrap disabled: run migrations, RLS audits and deployment hardening first.")
    prepare_database(engine)
    yield


app = FastAPI(title="AI Marketing Company - Engineering Bootstrap", version="0.1.0", lifespan=lifespan,
              docs_url=None, redoc_url=None, openapi_url=None,  # app/api_reference.py has the page of the operator
              max_body_size=http_limits.MAX_BODY, dependencies=[Depends(http_limits.declared_size), Depends(gate)])
redaction.install(app)
safe_errors.install(app)
app.include_router(identity_router)
app.include_router(devices_router)
app.include_router(delivery_router)
app.include_router(recipients_router)
app.include_router(workforce_router, dependencies=[Depends(edge_guard.start_limit)])
app.include_router(model_routing_router)
app.include_router(marketing_task_router)
app.include_router(registry_router)
app.include_router(operations_router)
app.include_router(knowledge_router)
app.include_router(knowledge_watch_router)
app.include_router(figure_snapshots_router)
app.include_router(store_orders_router)
app.include_router(marketing_projection_router)
app.include_router(content_evidence_router)
app.include_router(studio_router, dependencies=[Depends(edge_guard.start_limit)])
app.include_router(product_guide_studio.router)
app.include_router(claim_desk_router)
app.include_router(workspace_router)
app.include_router(catalog_router)
app.include_router(page_structured_data_router)
app.include_router(page_proposals_router)
app.include_router(objective_router)
app.include_router(campaign_planner_router, dependencies=[Depends(edge_guard.start_limit)])
app.include_router(campaign_operations_router)
app.include_router(service_finance_router)
app.include_router(review_changes_router)
app.include_router(revision_rounds_router)
app.include_router(change_points_router)
app.include_router(handoff_outcome_router)
app.include_router(run_again_router)
app.include_router(period_report_router)
app.include_router(revops_router)
app.include_router(owner_overview_router)
app.include_router(my_work_router)
app.include_router(weekly_handover_router)
app.include_router(post_board_router)
app.include_router(meeting_tasks_router)
app.include_router(post_check_router)
app.include_router(posted_log_router)
app.include_router(manual_post_router)
app.include_router(change_sets_router)
app.include_router(weekly_report_router)
app.include_router(optimization_questions_router)
app.include_router(account_owner_router)
app.include_router(staff_directory_router)
app.include_router(discovery_router)
app.include_router(task_stop_router)
app.include_router(evaluation_desk_router)
app.include_router(market_observations_router)
app.include_router(research_desk_router)
app.include_router(icp_profile_router)
app.include_router(quarter_strategy_router)
app.include_router(sales_planner_router)
app.include_router(sales_targets_router)
app.include_router(case_split_router)
app.include_router(skill_packages_router)
app.include_router(tool_broker_router)
app.include_router(campaign_gtm_router)
app.include_router(rival_prices_router)
app.include_router(claim_sheets_router)
app.include_router(community_desk_router)
app.include_router(brand_memory_router)
app.include_router(reply_drafts_router)
app.include_router(contact_sequences_router)
app.include_router(lead_desk_router)
app.include_router(intake_place_desk_router)
app.include_router(rfq_links_router)
app.include_router(request_reading_router)
app.include_router(ad_accounts_router)
app.include_router(localization_router)
app.include_router(campaign_role_router)
app.include_router(production_studios_router)
app.include_router(landing_mobile_router)
app.include_router(storyboard_distribution_router)
app.include_router(support_router)
app.include_router(support_ops_router)
app.include_router(support_flags_router)
app.include_router(commercial_router)
app.include_router(quotes_router)
app.include_router(contracts_router)
app.include_router(billing_router)
app.include_router(billing_invoicing_router)
app.include_router(billing_balance_router)
app.include_router(billing_payments_router)
app.include_router(billing_callbacks_router)
app.include_router(influence_router)
app.include_router(influence_execution_router)
app.include_router(webhook_manage_router)
app.include_router(audit_seals_router)
app.include_router(webhook_receive_router, max_body_size=http_limits.MAX_WEBHOOK, dependencies=[Depends(edge_guard.delivery_limit)])
edge_guard.install(app)
api_reference.install(app)
screen_files = http_limits.FreshFiles(directory=ROOT / "static")
app.mount("/static", screen_files, name="static")


def data(record: Any) -> dict:
    return {p.key: getattr(record, p.key) for p in inspect(record).mapper.column_attrs}


def audit(db: Session, tenant_id: str, user_id: str, event: str, subject_id: str, details: dict | None = None) -> None:
    db.add(AuditEvent(tenant_id=tenant_id, user_id=user_id, event=event, subject_id=subject_id, details=details or {}))


def member(db: Session, user: User, tenant_id: str, role: str = "viewer") -> Membership:
    return require_tenant(db, user, tenant_id, role)


def target(db: Session, typ: type, tenant_id: str, object_id: str):
    item = db.get(typ, object_id)
    if item is None or item.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Resource not found")
    return item


def campaign_of(db: Session, tenant_id: str, campaign_id: str) -> Campaign:
    return target(db, Campaign, tenant_id, campaign_id)


def visible_campaign(db: Session, membership: Membership, campaign_id: str):
    record = db.scalar(visible(Campaign, membership).where(Campaign.id == campaign_id))
    if record is None:
        raise HTTPException(404, "Resource not found")
    return record


def done(db: Session, item):
    db.commit()
    db.refresh(item)
    return data(item)


def workspaces(db: Session, user: User):
    rows = db.execute(select(Membership, Tenant.name, Tenant.mode)
                      .join(Tenant, Tenant.id == Membership.tenant_id)
                      .where(Membership.user_id == user.id)
                      .order_by(Tenant.name, Tenant.id))
    return [{**data(m), "organization_name": name, "mode": mode} for m, name, mode in rows]


@app.get("/")
async def homepage(request: Request):
    return await screen_files.get_response("index.html", request.scope)


@app.get("/api/health")
def health():
    return {"status": "ok", "stage": "engineering_bootstrap", "environment": APP_ENV, "production_ready": False}


@app.post("/api/auth/register", status_code=202)
def register(payload: RegisterIn, request: Request, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    admit(db, request, "register", address=email)
    password_hash = hash_password(payload.password)
    acknowledgement = {"status": "accepted"}
    set_context(db, email=email)
    if db.scalar(select(User).where(User.email == email)):
        return acknowledgement
    user = User(id=new_id(), email=email, password_hash=password_hash)
    tenant_id = new_id() if payload.organization_name else None
    set_context(db, actor=user.id, tenant=tenant_id or "")
    sign_actor(db, user.id)
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        set_context(db, email=email)
        if db.scalar(select(User.id).where(User.email == email)):
            return acknowledgement
        raise
    reservation = {"workspace_id": tenant_id, "organization_name": payload.organization_name, "mode": payload.mode} if tenant_id else {}
    try:
        issue(db, user, **reservation)
    except (OSError, MailboxConfigurationError):
        db.rollback()
        logging.getLogger("amc.identity_limits").error("identity_delivery_unavailable action=register")
        return acknowledgement
    db.commit()
    return acknowledgement


@app.post("/api/auth/login")
def login(payload: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    email = str(payload.email).lower().strip()
    admit(db, request, "login", address=email)
    set_context(db, email=email)
    user = db.scalar(select(User).where(User.email == email))
    password_ok = check_password(payload.password, user.password_hash if user else DUMMY_HASH)
    if not password_ok or user is None:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    set_context(db, actor=user.id)
    sign_actor(db, user.id)
    device, secret, csrf = issue_device(db,user,user.password_hash,request.headers.get("user-agent",""))
    pending = db.get(IdentityChallenge, user.id) if user.verified_at is None else None
    result = {
        "access_token": make_token(device),
        "token_type": "bearer",
        "user_id": user.id,
        "pending_workspace_id": pending.workspace_id if pending else None,
        "email_verified": user.verified_at is not None,
        "tenants": workspaces(db, user),
    }
    result["browser_context"] = login_cookies(request,response,device,secret,csrf)
    db.commit()
    return result


@app.get("/api/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"id": user.id, "email": user.email, "email_verified": user.verified_at is not None, "tenants": workspaces(db, user)}


@app.post("/api/tenants/{tenant_id}/members", status_code=201)
def add_member(tenant_id: str, body: AddMemberIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "admin")
    raise HTTPException(410, "Create a workspace invitation and have the recipient accept it")


@app.put("/api/tenants/{tenant_id}/members/{member_id}/client-scope")
def change_client_scope(tenant_id: str, member_id: str, body: ClientScopeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "admin")
    target(db, Client, tenant_id, body.client_id)
    record = db.get(Membership, (tenant_id, member_id), with_for_update=True)
    if record is None or record.role not in ("viewer", "client_viewer"):
        raise HTTPException(404, "Eligible membership not found")
    old_scope = record.client_id
    if record.role == "client_viewer" and old_scope == body.client_id:
        return data(record)
    grant = db.get(PortalGrant, (tenant_id, member_id))
    if grant:
        db.delete(grant)
        db.flush()
    record.role, record.client_id = "client_viewer", body.client_id
    db.flush()
    if db.get_bind().dialect.name != "postgresql":
        db.add(PortalGrant(tenant_id=tenant_id,user_id=member_id,client_id=body.client_id))
    audit(db, tenant_id, user.id, "member.client_scope_changed", member_id,
          {"previous_client_id": old_scope, "client_id": body.client_id})
    return done(db, record)


@app.delete("/api/tenants/{tenant_id}/members/{member_id}/client-scope", status_code=204)
def revoke_client_scope(tenant_id: str, member_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "admin")
    if db.get_bind().dialect.name == "postgresql":
        removed = db.scalar(text("SELECT amc_acl.revoke_client_member(:t,:u)"), {"t":tenant_id,"u":member_id})
        if not removed:
            raise HTTPException(404, "Client membership not found")
    else:
        lock_recipient(db, tenant_id, member_id)
        record = db.get(Membership, (tenant_id, member_id), populate_existing=True)
        if record is None or record.role != "client_viewer":
            raise HTTPException(404, "Client membership not found")
        audit(db, tenant_id, user.id, "member.client_scope_revoked", member_id, {"client_id": record.client_id})
        revoke_pending(db, tenant_id, member_id, db.get(User, member_id).email)
        db.delete(record)
    db.commit()


@app.get("/api/tenants/{tenant_id}/clients")
def list_clients(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = member(db, user, tenant_id)
    return [data(i) for i in db.scalars(visible(Client, membership))]


@app.post("/api/tenants/{tenant_id}/clients", status_code=201)
def create_client(tenant_id: str, body: ClientIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "editor")
    item = Client(tenant_id=tenant_id, **body.model_dump())
    db.add(item)
    db.flush()
    audit(db, tenant_id, user.id, "client.created", item.id)
    return done(db, item)


@app.get("/api/tenants/{tenant_id}/brands")
def list_brands(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = member(db, user, tenant_id)
    return [data(i) for i in db.scalars(visible(Brand, membership))]


@app.post("/api/tenants/{tenant_id}/brands", status_code=201)
def create_brand(tenant_id: str, body: BrandIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "editor")
    target(db, Client, tenant_id, body.client_id)
    item = Brand(tenant_id=tenant_id, **body.model_dump())
    db.add(item)
    db.flush()
    audit(db, tenant_id, user.id, "brand.created", item.id)
    return done(db, item)


@app.get("/api/tenants/{tenant_id}/campaigns")
def list_campaigns(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = member(db, user, tenant_id)
    return [data(i) for i in db.scalars(visible(Campaign, membership))]


@app.post("/api/tenants/{tenant_id}/campaigns", status_code=201)
def create_campaign(tenant_id: str, body: CampaignIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "editor")
    target(db, Brand, tenant_id, body.brand_id)
    item = Campaign(tenant_id=tenant_id, **body.model_dump())
    db.add(item)
    db.flush()
    audit(db, tenant_id, user.id, "campaign.created", item.id)
    return done(db, item)


@app.get("/api/tenants/{tenant_id}/campaigns/{campaign_id}")
def get_campaign(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = member(db, user, tenant_id)
    return data(visible_campaign(db, membership, campaign_id))


@app.post("/api/tenants/{tenant_id}/campaigns/{campaign_id}/plan")
def build_campaign_plan(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "editor")
    campaign = campaign_of(db, tenant_id, campaign_id)
    existing = {i.workflow_key: i for i in db.scalars(select(WorkTask).where(WorkTask.tenant_id == tenant_id, WorkTask.campaign_id == campaign_id)).all()}
    created = []
    for key, title, role, output in WORKFLOW_STEPS:
        if key not in existing:
            item = WorkTask(tenant_id=tenant_id, campaign_id=campaign_id, workflow_key=key, title=title, role_slug=role, expected_output=output)
            db.add(item)
            created.append(item)
    campaign.status = "planned"
    db.flush()
    audit(db, tenant_id, user.id, "campaign.plan_scaffolded", campaign_id, {"new_tasks": len(created), "llm_called": False})
    db.commit()
    tasks = db.scalars(select(WorkTask).where(WorkTask.tenant_id == tenant_id, WorkTask.campaign_id == campaign_id)).all()
    return {"campaign_id": campaign_id, "llm_called": False, "created_count": len(created), "tasks": [data(i) for i in tasks]}


@app.post("/api/tenants/{tenant_id}/campaigns/{campaign_id}/execution-lab/replay")
def run_campaign_lab(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = member(db, user, tenant_id, "editor")
    visible_campaign(db, membership, campaign_id)
    # The selected campaign scopes entry. Only the versioned synthetic file supplies inputs.
    return {"campaign_id": campaign_id, **replay_campaign_lab()}


@app.get("/api/tenants/{tenant_id}/campaigns/{campaign_id}/tasks")
def list_tasks(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = member(db, user, tenant_id)
    visible_campaign(db, membership, campaign_id)
    return [data(i) for i in db.scalars(select(WorkTask).where(WorkTask.tenant_id == tenant_id, WorkTask.campaign_id == campaign_id)).all()]


@app.get("/api/tenants/{tenant_id}/deliverables")
def list_deliverables(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = member(db, user, tenant_id)
    rows = db.scalars(visible(Deliverable, membership))
    return [data(i) for i in product_guide_studio.readable(db, user, tenant_id, rows)]


@app.get("/api/tenants/{tenant_id}/deliverables/{deliverable_id}")
def get_working_deliverable(tenant_id: str, deliverable_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = member(db, user, tenant_id)
    item = db.scalar(visible(Deliverable, membership).where(Deliverable.id == deliverable_id))
    if item is None:
        raise HTTPException(404, "Resource not found")
    product_guide_studio.check_document(db, user, item)
    return data(item)


@app.post("/api/tenants/{tenant_id}/deliverables", status_code=201)
def create_deliverable(tenant_id: str, body: DeliverableIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "editor")
    campaign_of(db, tenant_id, body.campaign_id)
    reserved = {'studio', 'model_route', 'product_guide', 'qa_claims', 'qa_evidence', 'workforce_run_id', 'source_ids', 'qa_approved_digest', 'qa_revision', 'qa_approved_revision'}
    content = {key: value for key, value in body.content.items() if key not in reserved}
    item = Deliverable(tenant_id=tenant_id, campaign_id=body.campaign_id, title=body.title, content=content, created_by=user.id)
    db.add(item)
    db.flush()
    evaluate(db, item, user.id)
    audit(db, tenant_id, user.id, "deliverable.created", item.id)
    return done(db, item)


@app.post("/api/tenants/{tenant_id}/deliverables/{deliverable_id}/submit")
def submit_deliverable(tenant_id: str, deliverable_id: str, body: dict | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "editor")
    item = working_copy(db, tenant_id, deliverable_id)
    if product_guide_studio.check_document(db, user, item, edit=True):
        from pydantic import ValidationError
        try:
            version = product_guide_studio.GuideRevision.model_validate(body)
        except ValidationError:
            raise HTTPException(422, "Guide submission requires the inspected revision and content digest") from None
        version.check(item)
    if item.status != "draft":
        raise HTTPException(409, "Only draft deliverables may be submitted")
    brand_kit.check_document(db, user, item)
    require_answers(db, item)
    if (item.qa_evidence or {}).get("qa_revision") != item.qa_revision:
        evaluate(db, item, user.id)
    item.status = "submitted"
    audit(db, tenant_id, user.id, "deliverable.submitted", item.id)
    return done(db, item)


@app.post("/api/tenants/{tenant_id}/deliverables/{deliverable_id}/assessment")
def assess_working_copy(tenant_id: str, deliverable_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "editor")
    item = working_copy(db, tenant_id, deliverable_id)
    product_guide_studio.check_document(db, user, item)
    previous = item.qa_evidence or {}
    report = evaluate(db, item, user.id)
    if any(previous.get(k) != report.get(k) for k in ("qa_revision", "content_digest", "ruleset_version", "state", "findings", "content_evidence", "hidden_characters")):
        item.qa_approved_revision = None
        item.qa_approved_digest = None
    return done(db, item)


@app.post("/api/tenants/{tenant_id}/deliverables/{deliverable_id}/review")
def review_deliverable(tenant_id: str, deliverable_id: str, body: DeliverableReviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "admin")
    item = working_copy(db, tenant_id, deliverable_id)
    guide_run = product_guide_studio.check_document(db, user, item, review=True)
    report = item.qa_evidence or {}
    digest = content_digest(item.title, item.content.get("client_preview", ""))
    if (
        body.expected_qa_revision != item.qa_revision
        or report.get("qa_revision") != item.qa_revision
        or digest != body.expected_content_digest
        or report.get("content_digest") != digest
        or report.get("ruleset_version") != RULESET
        or report.get("state") not in {"current", "source_unavailable"}
    ):
        raise HTTPException(412, "Content changed or assessment is stale. Reload and reassess before deciding.")
    legacy_approval = item.status == "approved" and item.qa_approved_revision is None
    if body.decision == "approved" and item.status == "approved" and item.qa_approved_revision == item.qa_revision and item.qa_approved_digest == digest and item.reviewed_by == user.id and item.review_note == body.note and c3_boundaries.run_for(db, item):
        if guide_run:
            product_guide_studio.proof(db, user, item, guide_run, digest, "replay_qa", assessment=body.guide_review)
        else:
            c3_boundaries.boundary(db, user, item, digest, "replay_qa")
        return data(item)
    if guide_run and body.decision == item.status == "rejected" and item.reviewed_by == user.id and item.review_note == body.note:
        product_guide_studio.proof(db, user, item, guide_run, digest, "replay_return", assessment=body.guide_review)
        return data(item)
    if item.status != "submitted" and not legacy_approval:
        raise HTTPException(409, "Deliverable is not awaiting review")
    if user.id in (item.created_by, item.last_editor_id):
        raise HTTPException(403, "Self-approval is forbidden")
    if body.decision == "approved":
        check_weekly_report(db, user, item)
        gate = (product_guide_studio.proof(db, user, item, guide_run, digest, "qa", assessment=body.guide_review)
                if guide_run else c3_boundaries.boundary(db, user, item, digest, "qa"))
        if gate:
            c3_boundaries.record_approval(*gate)
    elif guide_run:
        product_guide_studio.record_return(db, user, item, guide_run, digest, body.guide_review)
    item.status, item.reviewed_by, item.review_note = body.decision, user.id, body.note
    item.qa_approved_revision = item.qa_revision if body.decision == "approved" else None
    item.qa_approved_digest = digest if body.decision == "approved" else None
    audit(
        db,
        tenant_id,
        user.id,
        "deliverable.reviewed",
        item.id,
        {"decision": body.decision, "qa_revision": item.qa_revision, "content_digest": digest, "ruleset_version": report["ruleset_version"]},
    )
    return done(db, item)


@app.post("/api/tenants/{tenant_id}/campaigns/{campaign_id}/strategy", deprecated=True)
def ai_strategy(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "editor")
    campaign_of(db, tenant_id, campaign_id)
    raise HTTPException(410, "Use the budgeted Workforce brief and run workflow.")



@app.get("/api/tenants/{tenant_id}/actions")
def list_actions(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = member(db, user, tenant_id)
    return [data(i) for i in db.scalars(visible(ActionRequest, membership))]


@app.post("/api/tenants/{tenant_id}/actions", status_code=201)
def propose_action(tenant_id: str, body: ActionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "editor")
    campaign_of(db, tenant_id, body.campaign_id)
    item = ActionRequest(tenant_id=tenant_id, campaign_id=body.campaign_id, action_kind=body.action_kind, payload=body.payload, proposed_by=user.id)
    db.add(item)
    db.flush()
    audit(db, tenant_id, user.id, "external_action.proposed", item.id, {"kind": body.action_kind})
    return done(db, item)


@app.post("/api/tenants/{tenant_id}/actions/{action_id}/review")
def review_action(tenant_id: str, action_id: str, body: ReviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "admin")
    item = target(db, ActionRequest, tenant_id, action_id)
    if item.state != "proposed":
        raise HTTPException(409, "Action request already resolved")
    if item.proposed_by == user.id:
        raise HTTPException(403, "Self-approval is forbidden")
    item.state, item.reviewed_by, item.review_note = body.decision, user.id, body.note
    audit(db, tenant_id, user.id, "external_action.reviewed", item.id, {"decision": body.decision})
    return done(db, item)


@app.post("/api/tenants/{tenant_id}/actions/{action_id}/execute", status_code=501)
def execute_action_disabled(tenant_id: str, action_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "admin")
    target(db, ActionRequest, tenant_id, action_id)
    raise HTTPException(501, "External side effects are disabled until official connectors, policy engine, idempotency and receipt checks pass")


@app.get("/api/tenants/{tenant_id}/audit")
def audit_events(tenant_id: str, subject_id: str | None = None, offset: int = Query(0, ge=0, le=2**63 - 1),
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    member(db, user, tenant_id, "admin")
    query = select(AuditEvent).where(AuditEvent.tenant_id == tenant_id)
    if subject_id:
        query = query.where(AuditEvent.subject_id == subject_id)
    rows = db.scalars(query.order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc()).offset(offset).limit(100))
    return [listed(audit_entry(i)) for i in product_guide_studio.readable(db, user, tenant_id, rows, key="subject_id")]


@app.get("/api/catalog/roles")
def role_catalog(user: User = Depends(current_user)):
    _ = user
    return json.loads((ROOT.parent / "catalog" / "agent_roles.json").read_text(encoding="utf-8"))


@app.get("/api/catalog/company")
def company_catalog(user: User = Depends(current_user)):
    """Read the operating design. Entries do not register tools, jobs or grants."""
    folder = ROOT.parent / "catalog"
    extension = json.loads((folder / "company" / "sales_revops.json").read_text(encoding="utf-8"))
    baseline = {
        "modules": extension.pop("baseline_modules"),
        "roles": role_catalog(user),
        "workflows": json.loads((folder / "workflows.json").read_text(encoding="utf-8")),
    }
    # Source paths and test node IDs belong in the engineering copy only.
    for module in extension["modules"]:
        module.pop("app")
        module.pop("tests")
    return {
        "status": extension["status"],
        "baseline": baseline,
        "extension": extension,
        "totals": {key: len(items) + len(extension[key]) for key, items in baseline.items()},
    }


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    if request.scope.get("endpoint") not in (register, login, verify_email, preview_link, accept_link, reauthenticate):
        return refusal(exc)
    # Validation inputs can contain a password or the entire submitted body.
    errors = [
        {"loc": ["body"], "type": error["type"], "msg": "Invalid authentication input"}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})
