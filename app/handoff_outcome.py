"""What became of a document after it was shared (AD-39, AD-42): the state its run reached and the customer's decision, with who, when and which
revision. Everything is derived on read. The stored run state stays `awaiting_qa`: the worker, the database checks and the storyboards rely on it."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, case, func, literal, or_, select, text
from sqlalchemy.orm import Session

from . import campaign_planner, product_guide_runtime, product_guide_studio
from .database import get_db
from .delivery import PLAN_FIELDS, as_utc, not_found, status
from .delivery_models import ClientReview, PortalGrant, ReviewEntry
from .knowledge_models import KnowledgeCommand
from .knowledge_store import Store, stamp
from .models import AuditEvent, Client, Deliverable, User, utcnow
from .review_changes import DECIDED
from .revision_qa import content_digest
from .security import current_user, require_tenant
from .text_search import matches
from .workforce_models import WorkforceRun

router = APIRouter(prefix="/api/tenants/{tenant_id}", tags=["Client delivery"])
AFTER_SHARE = {"pending": "with_customer", "expired": "customer_deadline_passed", "approved": "customer_approved", "changes_requested": "returned_by_customer",
               "rejected": "returned_by_customer", "cancelled": "share_cancelled", "superseded": "share_cancelled"}
BEFORE_SHARE = {"draft": "editing", "rejected": "returned_by_qa"}
PAGE = 100


def state(doc, digest, review_digest, review_status):
    """A document counts as shared, or as approved by QA, only while its present text is the text that was shared or approved."""
    if doc.status == "shared" and review_digest == digest:
        return AFTER_SHARE[review_status]
    if doc.status == "approved" and (doc.qa_approved_revision, doc.qa_approved_digest) == (doc.qa_revision, digest):
        return "qa_approved"
    return BEFORE_SHARE.get(doc.status, "awaiting_qa")


def first_of_same(versions):
    """The number of the version whose content the last one repeats, or None when the last one brought its own content."""
    first = last = versions[-1]
    for row in reversed(versions):
        if row.digest != last.digest:
            break
        first = row
    return None if first is last else first.version


def outcomes(db, member, runs):
    """{run id: outcome} for the listed runs that wrote a document: the state, the last version sent with its deadline, and whether the
    document can only be used inside the agency. No text, note, address or digest of a customer."""
    r, e, d = ClientReview, ReviewEntry, Deliverable
    ids = [run.deliverable_id for run in runs if run.deliverable_id]
    if not ids:
        return {}
    newest = select(r.deliverable_id, func.max(r.version).label("version")).where(
        r.tenant_id == member.tenant_id, r.deliverable_id.in_(ids)).group_by(r.deliverable_id).subquery()
    last = {row.deliverable_id: row for row in db.execute(
        select(r.deliverable_id, r.version, r.digest, r.expires_at, e.kind).join(newest, and_(newest.c.deliverable_id == r.deliverable_id, newest.c.version == r.version))
        .outerjoin(e, and_(e.review_id == r.id, e.kind != "comment")).where(r.tenant_id == member.tenant_id))}
    now, found = utcnow(), {}
    for doc in db.scalars(select(d).where(d.tenant_id == member.tenant_id, d.id.in_(ids))):
        row = last.get(doc.id)
        reached = state(doc, content_digest(doc.title, doc.content.get("client_preview", "")), row and row.digest,
                        row and status(row, [row] if row.kind else [], now=now))
        found[doc.id] = {"state": reached, "version": row and row.version, "expires_at": row and stamp(as_utc(row.expires_at))}
    return {run.id: {**found[run.deliverable_id], "internal": product_guide_runtime.is_run(run)} for run in runs if run.deliverable_id in found}


def emails(db, member):
    """The addresses of the customers' readers: for approvers only, as on the screen that manages their rights."""
    if member.role not in ("admin", "owner"):
        return {}
    if db.get_bind().dialect.name == "postgresql":
        return dict(db.execute(text("SELECT uid,email FROM amc_acl.recipient_emails(:t)"), {"t": member.tenant_id}).all())
    return dict(db.execute(select(User.id, User.email).join(PortalGrant, PortalGrant.user_id == User.id).where(PortalGrant.tenant_id == member.tenant_id)).all())


def views(db, member, documents, *, now=None):
    """One row for each document, in the given order. A customer's decision on an earlier version stays readable, marked as not current."""
    now = now or utcnow()
    ids = [doc.id for doc in documents]
    r, e = ClientReview, ReviewEntry
    # Only one entry of a version can close it. The stored previews stay out of the query.
    rows = db.execute(select(r.id, r.deliverable_id, r.version, r.digest, r.created_at, r.expires_at, Client.name.label("client"),
                             e.kind, e.actor_id, e.note, e.created_at.label("decided_at"))
                      .join(Client, and_(Client.id == r.client_id, Client.tenant_id == r.tenant_id))
                      .outerjoin(e, and_(e.review_id == r.id, e.kind != "comment"))
                      .where(r.tenant_id == member.tenant_id, r.deliverable_id.in_(ids)).order_by(r.version)).all()
    runs = {run.deliverable_id: run for run in db.execute(select(WorkforceRun.id, WorkforceRun.state, WorkforceRun.deliverable_id).where(
        WorkforceRun.tenant_id == member.tenant_id, WorkforceRun.deliverable_id.in_(ids)))}
    revisions = {}
    if member.role in ("admin", "owner"):  # row security shows the audit log to approvers only
        events = db.execute(select(AuditEvent.subject_id, AuditEvent.details).where(
            AuditEvent.tenant_id == member.tenant_id, AuditEvent.event == "review.shared", AuditEvent.subject_id.in_([row.id for row in rows])))
        revisions = {subject: details.get("qa_revision") for subject, details in events}
    by_document = {}
    for row in rows:
        by_document.setdefault(row.deliverable_id, []).append(row)
    known = emails(db, member)
    result = []
    for doc in documents:
        digest = content_digest(doc.title, doc.content.get("client_preview", ""))
        versions = by_document.get(doc.id, [])
        last = versions[-1] if versions else None
        reached = state(doc, digest, last and last.digest, last and status(last, [last] if last.kind else [], now=now))
        shared = reached in AFTER_SHARE.values()

        def revision(row):
            # While a document is shared its revision is the shared one; an edit always opens a new revision.
            return doc.qa_revision if shared and row is last else revisions.get(row.id)

        sent = last and {"review_id": last.id, "version": last.version, "revision": revision(last), "digest": last.digest,
                         "at": stamp(last.created_at), "expires_at": stamp(as_utc(last.expires_at)), "same_as": first_of_same(versions)}
        answer = next((row for row in reversed(versions) if row.kind in DECIDED), None)
        decision = answer and {
            "kind": answer.kind, "note": answer.note, "at": stamp(answer.decided_at),
            "by": {"id": answer.actor_id, "email": known.get(answer.actor_id), "client": answer.client},
            "review_id": answer.id, "version": answer.version, "revision": revision(answer), "digest": answer.digest,
            "current": shared and answer is last}
        run = runs.get(doc.id)
        result.append({
            "state": reached, "document": {"id": doc.id, "title": doc.title, "campaign_id": doc.campaign_id, "status": doc.status,
                                           "revision": doc.qa_revision, "digest": digest},
            "run": run and {"id": run.id, "state": run.state}, "sent": sent, "decision": decision,
            "returned": {"reason": decision["note"], "last_editor_id": doc.last_editor_id or doc.created_by} if reached == "returned_by_customer" else None})
    return result


def links(db, user, run):
    """The approved plan and the dispatch receipt of a run. What this reader's role may not read has no approval, or is null."""
    if run is None or not run.knowledge.get("c3_manifest"):
        return {"plan": None, "dispatch": None}
    store = Store(db, user, run.tenant_id, run.client_id, run.brand_id, write=False)
    plan = None
    if terms := run.knowledge.get("campaign_commission"):
        plan = {"id": terms["plan_id"], "revision": terms["revision"], "digest": terms["plan_digest"], "approval": None}
        for row in campaign_planner.history(store, run.campaign_id):
            if row["approval"] and all(row[key] == plan[key] for key in ("id", "revision", "digest")):
                plan = {**{field: row[field] for field in PLAN_FIELDS}, "approval": row["approval"]}
    receipt = db.scalar(store.query(KnowledgeCommand).filter_by(operation="c3_queue", key="queue:" + run.id))
    dispatch = receipt and {"receipt_id": receipt.id, "actor": receipt.actor, "at": stamp(receipt.effective_at),
                            **{key: receipt.result.get(key) for key in ("manifest_digest", "release_digest", "campaign_plan_digest")}}
    return {"plan": plan, "dispatch": dispatch}


def content_links(db, user, view):
    """The same links for the internal handoff to Content: its recipient got the revision named in the signed commission."""
    run = db.scalar(select(WorkforceRun).filter_by(tenant_id=view["scope"]["tenant_id"], id=view["provenance"]["run_id"]))
    signed = view["decision"] if view["work_order"] else None
    return {**links(db, user, run), "recipient_version": signed and {
        "kind": "content_commission", "receipt_id": signed["receipt_id"], "at": signed["at"], "recipient_id": signed["recipient_id"],
        "revision": signed["expected_revision"], "digest": signed["expected_content_digest"]}}


def staff(db, user, tenant_id):
    member = require_tenant(db, user, tenant_id)
    if member.role == "client_viewer":
        raise not_found()
    return member


def detail(db, user, member, doc, run):
    row, = views(db, member, [doc])
    return {**row, "provenance": {**links(db, user, run), "recipient_version": row["sent"] and {"kind": "customer", **row["sent"]}}}


@router.get("/handoffs")
def handoffs(
    tenant_id: str,
    client_id: str | None = Query(None, min_length=1, max_length=36),
    response_state: Literal["returned_by_customer", "customer_deadline_passed", "with_customer"] | None = Query(None, alias="state"),
    q: str = Query("", max_length=160),
    cursor: str | None = Query(None, min_length=1, max_length=38),
    limit: int = Query(PAGE, ge=1, le=PAGE),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """One row per shared document. Waiting receipts use earliest deadline first. Other views keep returns first, then newest shares."""
    member = staff(db, user, tenant_id)
    d, r, e, run = Deliverable, ClientReview, ReviewEntry, WorkforceRun
    if any("\x00" in value for value in (client_id, cursor, q) if value):
        raise HTTPException(422, "Invalid handoff filter")
    latest = select(r.deliverable_id, func.max(r.version).label("version")).where(r.tenant_id == tenant_id)
    if client_id:
        latest = latest.where(r.client_id == client_id)
    newest = latest.group_by(r.deliverable_id).subquery()
    now = utcnow()
    # Match the same title and preview as state() without hashing every candidate in Python.
    current = and_(d.status == "shared", d.title == r.title, d.content["client_preview"].as_string() == r.preview)
    returned = and_(e.kind.in_(("rejected", "changes_requested")), current)
    # Reserve a separate cursor rank for the deadline order. The same receipt
    # can appear in the send history, but its neighbours there are different.
    waiting = response_state == "with_customer"
    priority = literal(2) if waiting else case((returned, 0), else_=1)
    sort_at = r.expires_at if waiting else r.created_at

    def ordering(rank, at, receipt):
        return (at.asc(), receipt) if waiting else (rank, at.desc(), receipt)

    # Internal guides have no customer publication path (delivery.share).
    # Check the actual producer, using ix_workforce_deliverable, before even the accent fallback probe.
    internal = select(run.id).where(
        run.tenant_id == d.tenant_id, run.campaign_id == d.campaign_id, run.deliverable_id == d.id,
        run.knowledge["registry"]["workflow"].as_string() == product_guide_runtime.RELEASE,
    ).exists()
    scope = (
        select(d.id, priority.label("priority"), sort_at.label("sort_at"), r.id.label("receipt"), e.kind.label("terminal")).select_from(d)
        .join(newest, newest.c.deliverable_id == d.id)
        .join(r, and_(r.tenant_id == d.tenant_id, r.deliverable_id == d.id, r.version == newest.c.version))
        .outerjoin(e, and_(e.tenant_id == r.tenant_id, e.review_id == r.id, e.kind != "comment"))
        .where(d.tenant_id == tenant_id, ~internal)
    )
    if response_state == "returned_by_customer":
        scope = scope.where(returned)
    elif response_state:
        # Only non-comment entries close a receipt. At the deadline it is already overdue.
        deadline = r.expires_at <= now if response_state == "customer_deadline_passed" else r.expires_at > now
        scope = scope.where(current, e.kind.is_(None), deadline)
    if q.strip():
        # Same decision as views(): the latest customer answer, even if a newer share is pending.
        # Apply the search to the selected note, never to the history before choosing the answer.
        note = (
            select(e.note).select_from(r).join(e, and_(e.tenant_id == r.tenant_id, e.review_id == r.id))
            .where(r.tenant_id == d.tenant_id, r.deliverable_id == d.id, e.kind.in_(DECIDED))
            .order_by(r.version.desc()).limit(1).correlate(d).scalar_subquery()
        )
        scope = scope.where(matches(db, scope, [d.title, note], q))
    if cursor:
        # A resend or a move to the returned group invalidates the old position.
        rank, _, receipt = cursor.partition(":")
        anchor = db.execute(scope.where(r.id == receipt, priority == int(rank))).one_or_none() if rank in ("0", "1", "2") and receipt else None
        if anchor is None:
            raise HTTPException(422, "Cursor unavailable; refresh the list")
        later = sort_at > anchor.sort_at if waiting else sort_at < anchor.sort_at
        scope = scope.where(or_(
            priority > anchor.priority,
            and_(priority == anchor.priority, later),
            and_(priority == anchor.priority, sort_at == anchor.sort_at, r.id > anchor.receipt),
        ))
    # Sort only keys. Load the working copies for the page and one more, not all matching versions.
    page = scope.order_by(*ordering(priority, sort_at, r.id)).limit(limit + 1).subquery()
    rows = db.execute(
        select(d, page.c.priority, page.c.receipt, page.c.terminal).join(page, page.c.id == d.id).where(d.tenant_id == tenant_id)
        .order_by(*ordering(page.c.priority, page.c.sort_at, page.c.receipt))
    ).all()
    documents = [row[0] for row in rows[:limit]]
    more = len(rows) > limit
    next_key = f"{rows[limit - 1].priority}:{rows[limit - 1].receipt}" if more else None
    items = views(db, member, documents, now=now) if documents else []
    # A resend or a decision can land between key selection and loading the history.
    for row, item in zip(rows[:limit], items, strict=True):
        decision = item["decision"]
        answered = bool(decision and decision["review_id"] == row.receipt)
        if (not item["sent"] or item["sent"]["review_id"] != row.receipt
                or (row.terminal in DECIDED) != answered
                or (row.priority == 0) != (item["state"] == "returned_by_customer")
                or (response_state and item["state"] != response_state)):
            raise HTTPException(409, "Handoff changed; refresh the list")
    return {"items": items, "more": more, "next": next_key}


@router.get("/deliverables/{did}/handoff")
def document_handoff(tenant_id: str, did: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member = staff(db, user, tenant_id)
    doc = db.scalar(select(Deliverable).filter_by(id=did, tenant_id=tenant_id))
    if doc is None:
        raise not_found()
    product_guide_studio.check_document(db, user, doc)
    return detail(db, user, member, doc, db.scalar(select(WorkforceRun).filter_by(tenant_id=tenant_id, deliverable_id=did)))


@router.get("/workforce/runs/{rid}/handoff")
def run_handoff(tenant_id: str, rid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    member = staff(db, user, tenant_id)
    run = db.scalar(select(WorkforceRun).filter_by(tenant_id=tenant_id, id=rid))
    if run is None:
        raise not_found()
    if product_guide_studio.guide.is_run(run):
        product_guide_studio.check_guide_access(db, user, run)
    doc = run.deliverable_id and db.scalar(select(Deliverable).filter_by(id=run.deliverable_id, tenant_id=tenant_id))
    if doc:
        return detail(db, user, member, doc, run)
    # Nothing was written yet: the run is where its worker left it.
    return {"state": run.state, "document": None, "run": {"id": run.id, "state": run.state}, "sent": None, "decision": None, "returned": None,
            "provenance": {**links(db, user, run), "recipient_version": None}}
