"""PR & Influence in the sandbox (module MKT-14): a communication brief with items of three kinds.
Staff write the brief and its items; each item carries numbered revisions. The contact of the client approves an item by
naming the revision number and its digest, and only the current revision can be approved, so a change makes every earlier
approval stop counting. A brief is handed over only when every item is approved at its current revision; afterwards it does
not change. Whether an item is approved, and whether the brief is ready, is computed when it is read, never stored."""

import hashlib
import json
from datetime import timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from .database import children, get_db
from .influence_models import KINDS
from .influence_models import InfluenceApproval as Approval
from .influence_models import InfluenceBrief as Brief
from .influence_models import InfluenceItem as Item
from .influence_models import InfluenceRevision as Revision
from .models import AuditEvent, Brand, Client, User, new_id, utcnow
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}/influence/briefs", tags=["PR & Influence"])
POLICY = "brief-item-approval/1"
WRITERS = ("editor", "admin", "owner")
HEX = r"^[0-9a-f]{64}$"


class Create(BaseModel):
    """A new brief of one client; the brand it is for is named when the brief is for one brand only."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    client_id: str = Field(min_length=36, max_length=36)
    brand_id: str | None = Field(default=None, min_length=36, max_length=36)
    title: str = Field(min_length=1, max_length=160)
    request_key: str = Field(min_length=8, max_length=96)


class Add(BaseModel):
    """A new item with its first revision."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    kind: Literal["image", "claim", "statement"]
    content: str = Field(min_length=1, max_length=1000)


class Revise(BaseModel):
    """A new revision, made from the revision the editor read."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    base_revision: int = Field(ge=1)
    content: str = Field(min_length=1, max_length=1000)


class Approve(BaseModel):
    """What the contact of the client confirms: the number of the revision they read and its digest."""
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(ge=1)
    digest: str = Field(pattern=HEX)


def clock(db):
    return db.scalar(text("SELECT clock_timestamp()")) if db.get_bind().dialect.name == "postgresql" else utcnow()


def stamp(value):
    if value is None:
        return None
    return (value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)).isoformat()


def digest_of(brief, kind, revision, content):
    """The same text gives the same digest on every run: the brief, the kind of item, the revision and what it says, in a fixed order."""
    return hashlib.sha256(json.dumps([POLICY, brief.tenant_id, brief.id, kind, revision, content], ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def visible(membership):
    """Every brief of the tenant for staff, those of the member's own client for a contact of a client."""
    stmt = select(Brief).where(Brief.tenant_id == membership.tenant_id)
    return stmt if membership.role != "client_viewer" else stmt.where(Brief.client_id == membership.client_id)


def fetch(db, membership, brief_id, lock=False):
    """One visible brief, or 404 as for an id that exists nowhere. A write that changes the brief holds the row until commit,
    so the brief is changed by one writer at a time. An approval locks nothing: on PostgreSQL a locked row has to pass the
    update policy too, which is for staff only, and an approval never changes the row; whether it counts is computed when the
    brief is read."""
    stmt = visible(membership).where(Brief.id == brief_id)
    brief = db.scalar(stmt.with_for_update() if lock and db.get_bind().dialect.name == "postgresql" else stmt)
    if not brief:
        raise HTTPException(404, "Resource not found")
    return brief


def item_of(db, brief, item_id):
    """One item of the brief, or 404 as for an id that exists nowhere."""
    item = db.scalar(select(Item).where(Item.tenant_id == brief.tenant_id, Item.brief_id == brief.id, Item.id == item_id))
    if not item:
        raise HTTPException(404, "Resource not found")
    return item


def revision_of(db, item, number):
    return db.scalar(select(Revision).where(Revision.tenant_id == item.tenant_id, Revision.item_id == item.id, Revision.revision == number))


def scope_of(db, tenant_id, body):
    """The client of a new brief and, when named, its brand. An id of another tenant or of another client reads as not found,
    whether it exists elsewhere or nowhere."""
    client = db.get(Client, body.client_id)
    if not client or client.tenant_id != tenant_id:
        raise HTTPException(404, "Resource not found")
    if body.brand_id is None:
        return client, None
    brand = db.get(Brand, body.brand_id)
    if not brand or (brand.tenant_id, brand.client_id) != (tenant_id, client.id):
        raise HTTPException(404, "Resource not found")
    return client, brand


def audit(db, membership, user, event, brief, **details):
    """Staff actions reach the audit trail; its insert policy takes staff roles only. An approval is the client's own record
    and stands in the table of approvals, with the approver, the time and the digest."""
    if membership.role in WRITERS:
        db.add(AuditEvent(tenant_id=brief.tenant_id, user_id=user.id, event=event, subject_id=brief.id, details=details))


def item_view(item, revisions, approvals):
    rows = []
    for revision in revisions:
        signed, current = approvals.get(revision.revision), revision.revision == item.current_revision
        rows.append({"revision": revision.revision, "content": revision.content, "digest": revision.digest, "author_id": revision.author_id,
                     "created_at": stamp(revision.created_at), "state": "current" if current else "superseded",
                     "approved_by": signed.approver_id if signed else None, "approved_at": stamp(signed.created_at) if signed else None})
    return {"id": item.id, "kind": item.kind, "current_revision": item.current_revision, "author_id": item.author_id, "created_at": stamp(item.created_at),
            "revisions": rows, "approved": item.current_revision in approvals}


def view(db, brief):
    return views(db, [brief])[0]


def views(db, briefs):
    held = children(db, Item.brief_id, briefs, Item.kind, Item.created_at, Item.id)
    items = [item for rows in held.values() for item in rows]
    revisions, approvals = children(db, Revision.item_id, items, Revision.revision), children(db, Approval.item_id, items)
    return [_view(brief, [item_view(item, revisions[item.id], {signed.revision: signed for signed in approvals[item.id]}) for item in held[brief.id]])
            for brief in briefs]


def _view(brief, rows):
    waiting = {kind: sum(1 for row in rows if row["kind"] == kind and not row["approved"]) for kind in KINDS}
    return {"id": brief.id, "tenant_id": brief.tenant_id, "client_id": brief.client_id, "brand_id": brief.brand_id, "title": brief.title, "policy": POLICY,
            "status": brief.status, "author_id": brief.author_id, "created_at": stamp(brief.created_at),
            "handed_over_at": stamp(brief.handed_over_at), "handed_over_by": brief.handed_over_by,
            "items": rows, "waiting": waiting, "ready": brief.status == "draft" and bool(rows) and not any(waiting.values())}


def draft_or_refused(brief, what):
    if brief.status != "draft":
        raise HTTPException(409, f"The brief was handed over; it takes no new {what}")


@router.get("")
def list_briefs(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return views(db, db.scalars(visible(membership).order_by(Brief.created_at.desc(), Brief.id)).all())


@router.post("", status_code=201)
def create_brief(tenant_id: str, body: Create, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    client, brand = scope_of(db, tenant_id, body)
    fingerprint = hashlib.sha256(json.dumps([body.client_id, body.brand_id, body.title], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(visible(membership).where(Brief.author_id == user.id, Brief.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for a different brief")
        return view(db, prior)
    brief = Brief(id=new_id(), tenant_id=tenant_id, client_id=client.id, brand_id=brand.id if brand else None, title=body.title, status="draft",
                  author_id=user.id, request_key=body.request_key, request_digest=fingerprint, created_at=clock(db))
    db.add(brief)
    try:
        db.flush()
    except IntegrityError:
        # The same key arrived twice at once; the first one is the brief.
        db.rollback()
        raise HTTPException(409, "The brief was already recorded") from None
    audit(db, membership, user, "influence.brief_created", brief, client_id=client.id, brand_id=brief.brand_id, title=brief.title)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, brief)
    db.commit()
    return result


@router.get("/{brief_id}")
def read_brief(tenant_id: str, brief_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return view(db, fetch(db, membership, brief_id))


@router.post("/{brief_id}/items", status_code=201)
def add_item(tenant_id: str, brief_id: str, body: Add, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id, lock=True)
    draft_or_refused(brief, "item or revision")
    item = Item(id=new_id(), tenant_id=tenant_id, brief_id=brief.id, kind=body.kind, author_id=user.id, current_revision=1, created_at=clock(db))
    db.add(item)
    db.flush()
    # The first revision stands behind the item; the database itself checks that it belongs to the item and to its author.
    db.add(Revision(id=new_id(), tenant_id=tenant_id, item_id=item.id, revision=1, content=body.content, digest=digest_of(brief, item.kind, 1, body.content),
                    author_id=user.id, created_at=clock(db)))
    db.flush()
    audit(db, membership, user, "influence.item_added", brief, item_id=item.id, kind=item.kind)
    result = view(db, brief)
    db.commit()
    return result


@router.post("/{brief_id}/items/{item_id}/revisions", status_code=201)
def revise_item(tenant_id: str, brief_id: str, item_id: str, body: Revise, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id, lock=True)
    draft_or_refused(brief, "item or revision")
    item = item_of(db, brief, item_id)
    if body.base_revision != item.current_revision:
        raise HTTPException(409, "The item changed since it was read")
    if body.content == revision_of(db, item, item.current_revision).content:
        raise HTTPException(422, "The revision changes nothing")
    number = item.current_revision + 1
    # The revision is written first; the pointer follows it, one step at a time, as the database checks.
    db.add(Revision(id=new_id(), tenant_id=tenant_id, item_id=item.id, revision=number, content=body.content, digest=digest_of(brief, item.kind, number, body.content),
                    author_id=user.id, created_at=clock(db)))
    try:
        db.flush()
    except IntegrityError:
        # Another editor added the same revision number first; this one has to read again.
        db.rollback()
        raise HTTPException(409, "The item was already changed") from None
    item.current_revision = number
    db.flush()
    audit(db, membership, user, "influence.item_revised", brief, item_id=item.id, kind=item.kind, revision=number, base_revision=body.base_revision)
    result = view(db, brief)
    db.commit()
    return result


@router.post("/{brief_id}/items/{item_id}/approvals", status_code=201)
def approve_item(tenant_id: str, brief_id: str, item_id: str, body: Approve, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    brief = fetch(db, membership, brief_id)
    if membership.role != "client_viewer":
        raise HTTPException(403, "Only a contact of the client approves an item")
    item = item_of(db, brief, item_id)
    # The acceptance signal: an approval is taken for the revision that is current, with the digest of that revision.
    if body.revision != item.current_revision:
        raise HTTPException(409, "The item changed; read it again and approve the current revision")
    if body.digest != revision_of(db, item, item.current_revision).digest:
        raise HTTPException(409, "The digest sent is not the one of the revision read; read it again and approve its digest")
    signed = db.scalar(select(Approval).where(Approval.tenant_id == tenant_id, Approval.item_id == item.id, Approval.revision == body.revision))
    if signed:
        if signed.approver_id != user.id:
            raise HTTPException(409, "Another contact of the client already approved this revision")
        # The same approval sent again gives the same record and writes nothing, after the handover too.
        return view(db, brief)
    draft_or_refused(brief, "approval")
    db.add(Approval(id=new_id(), tenant_id=tenant_id, item_id=item.id, revision=body.revision, digest=body.digest, approver_id=user.id, created_at=clock(db)))
    try:
        db.flush()
    except DBAPIError:
        # Another contact approved this revision first, or the item changed between the read and this write.
        db.rollback()
        raise HTTPException(409, "This revision was already approved, or the item changed; read it again") from None
    result = view(db, brief)
    db.commit()
    return result


@router.post("/{brief_id}/handover")
def hand_over(tenant_id: str, brief_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    brief = fetch(db, membership, brief_id, lock=True)
    if brief.status != "draft":
        raise HTTPException(409, "The brief was already handed over")
    result = view(db, brief)
    if not result["items"]:
        raise HTTPException(409, "The brief has nothing to hand over yet")
    if any(result["waiting"].values()):
        raise HTTPException(409, "Items of the brief still wait for approval by the client")
    brief.status, brief.handed_over_at, brief.handed_over_by = "handed_over", clock(db), user.id
    try:
        db.flush()
    except DBAPIError:
        # The database keeps the handover itself: an item changed between the read and this write.
        db.rollback()
        raise HTTPException(409, "The brief changed since it was read; read it again") from None
    audit(db, membership, user, "influence.handed_over", brief, items=len(result["items"]))
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, brief)
    db.commit()
    return result
