"""Commercial (module AGY-03): statements of work with numbered revisions.
A change of price or scope adds a revision. The client contact signs by naming the revision number and its digest; only the
current revision can be signed, so a change makes every earlier sign-off superseded. Whether a statement of work is in force
is computed when it is read, never stored."""

import hashlib
import json
import re
from datetime import timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .commercial_models import SowDocument as Document
from .commercial_models import SowRevision as Revision
from .commercial_models import SowSignoff as Signoff
from .database import children, get_db
from .delivery_models import ClientReview, PortalGrant, ReviewEntry
from .models import AuditEvent, Client, User, new_id, utcnow
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}/commercial/sows", tags=["Commercial"])
POLICY = "sow-revision-signoff/1"
WRITERS = ("editor", "admin", "owner")
ROUND_KEY = "round:"  # the price of one revision round; the id of the customer's request follows
CURRENCY, HEX = r"^[A-Z]{3}$", r"^[0-9a-f]{64}$"
# The agreed number of revision rounds is one line of the scope, so the digest covers it and the customer signs it.
ROUNDS_LINE = "Số vòng sửa đã gồm trong giá: {} vòng cho mỗi tài liệu."
ROUNDS = re.compile(r"^Số vòng sửa đã gồm trong giá: (\d{1,2}) vòng cho mỗi tài liệu\.[ \t]*\r?$\n?", re.M)


def rounds_of(scope):
    """The number of revision rounds a scope states for each document, or None."""
    stated = ROUNDS.search(scope)
    return int(stated[1]) if stated else None


def scope_text(scope):
    return ROUNDS.sub("", scope).rstrip()


class Scoped(BaseModel):
    """With `revision_rounds` the line is written here and replaces one that was there; without it the scope stays as it was sent."""
    revision_rounds: int | None = Field(default=None, ge=0, le=99, strict=True)

    @model_validator(mode="after")
    def one_number(self):
        if self.revision_rounds is None and len(ROUNDS.findall(self.scope)) > 1:
            raise ValueError("The scope states the number of revision rounds more than once")
        if not scope_text(self.scope):
            raise ValueError("The scope says nothing but the number of revision rounds")
        return self

    def full_scope(self):
        if self.revision_rounds is None:
            return self.scope
        return scope_text(self.scope) + "\n" + ROUNDS_LINE.format(self.revision_rounds)


class Terms(Scoped):
    """The scope and the price of one revision; the price has at most two decimals."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    scope: str = Field(min_length=1, max_length=4000)
    price_amount: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    currency: str = Field(pattern=CURRENCY)


class Create(Terms):
    client_id: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=160)
    request_key: str = Field(min_length=8, max_length=96)


class Change(Scoped):
    """A new revision, made from the revision the editor read; a reason is part of every change."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    base_revision: int = Field(ge=1)
    scope: str = Field(min_length=1, max_length=4000)
    price_amount: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    currency: str = Field(pattern=CURRENCY)
    reason: str = Field(min_length=3, max_length=400)


class Sign(BaseModel):
    """What the client contact confirms: the number of the revision they read and its digest."""
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(ge=1)
    digest: str = Field(pattern=HEX)


def minor_units(amount):
    return int((amount * 100).to_integral_value())


def shown(minor):
    return f"{minor // 100}.{minor % 100:02d}"


def digest_of(document, revision, minor, currency, scope):
    """The same terms give the same digest on every run: the parties, the revision and what it says, in a fixed order."""
    return hashlib.sha256(json.dumps([POLICY, document.tenant_id, document.client_id, document.title, revision, minor, currency, scope],
                                     ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def clock(db):
    return db.scalar(text("SELECT clock_timestamp()")) if db.get_bind().dialect.name == "postgresql" else utcnow()


def stamp(value):
    if value is None:
        return None
    return (value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)).isoformat()


def visible(membership):
    """Every statement of work of the tenant for staff, those of the member's own client for a client contact. The price of a revision
    round quotes the document it is about, so a contact whose rights cover one brand or campaign reads it only inside them."""
    stmt = select(Document).where(Document.tenant_id == membership.tenant_id)
    if membership.role != "client_viewer":
        return stmt
    r, e, g = ClientReview, ReviewEntry, PortalGrant
    readable = (select(e.id).join(r, r.id == e.review_id).join(g, and_(g.tenant_id == r.tenant_id, g.client_id == r.client_id))
                .where(e.id == func.substr(Document.request_key, len(ROUND_KEY) + 1, 36), r.tenant_id == Document.tenant_id, g.user_id == membership.user_id,
                       or_(g.brand_id.is_(None), g.brand_id == r.brand_id), or_(g.campaign_id.is_(None), g.campaign_id == r.campaign_id)).exists())
    return stmt.where(Document.client_id == membership.client_id, or_(~Document.request_key.startswith(ROUND_KEY), readable))


def fetch(db, membership, sow_id, lock=False):
    """One visible statement of work, or 404 as for an id that exists nowhere. A write that moves the current revision holds
    the row until commit, so a statement of work is changed by one writer at a time. A sign-off locks nothing: on PostgreSQL
    a locked row has to pass the update policy too, which is for staff only, and a sign-off never changes the row; whether it
    counts is computed when the statement of work is read."""
    stmt = visible(membership).where(Document.id == sow_id)
    document = db.scalar(stmt.with_for_update() if lock and db.get_bind().dialect.name == "postgresql" else stmt)
    if not document:
        raise HTTPException(404, "Resource not found")
    return document


def revision_of(db, document, number):
    return db.scalar(select(Revision).where(Revision.tenant_id == document.tenant_id, Revision.sow_id == document.id, Revision.revision == number))


def audit(db, membership, user, event, document, **details):
    """Staff actions reach the audit trail; its insert policy takes staff roles only. A sign-off is the client's own record
    and stands in the table of sign-offs, with the signer, the time and the digest."""
    if membership.role in WRITERS:
        db.add(AuditEvent(tenant_id=document.tenant_id, user_id=user.id, event=event, subject_id=document.id, details=details))


def view(db, document):
    return views(db, [document])[0]


def views(db, documents):
    revisions, signoffs = children(db, Revision.sow_id, documents, Revision.revision), children(db, Signoff.sow_id, documents)
    return [_view(document, revisions[document.id], {signed.revision: signed for signed in signoffs[document.id]}) for document in documents]


def _view(document, revisions, signoffs):
    rows = []
    for revision in revisions:
        signed, current = signoffs.get(revision.revision), revision.revision == document.current_revision
        rows.append({"revision": revision.revision, "price_amount": shown(revision.price_minor), "price_minor": revision.price_minor, "currency": revision.currency,
                     "scope": revision.scope, "scope_text": scope_text(revision.scope), "revision_rounds": rounds_of(revision.scope), "reason": revision.reason, "digest": revision.digest, "author_id": revision.author_id, "created_at": stamp(revision.created_at),
                     "state": "current" if current else "superseded", "signed_by": signed.signer_id if signed else None,
                     "signed_at": stamp(signed.created_at) if signed else None, "valid": current and signed is not None})
    return {"id": document.id, "tenant_id": document.tenant_id, "client_id": document.client_id, "title": document.title, "policy": POLICY,
            "current_revision": document.current_revision, "author_id": document.author_id, "created_at": stamp(document.created_at),
            "effective": any(row["valid"] for row in rows), "revisions": rows}


def add_document(db, membership, user, client_id, title, request_key, fingerprint, minor, currency, scope):
    """A statement of work with its first revision, in the transaction of the caller, who commits."""
    document = Document(id=new_id(), tenant_id=membership.tenant_id, client_id=client_id, title=title, current_revision=1, author_id=user.id,
                        request_key=request_key, request_digest=fingerprint, created_at=clock(db))
    db.add(document)
    try:
        db.flush()
    except IntegrityError:
        # The same key arrived twice at once; the first one is the statement of work.
        db.rollback()
        raise HTTPException(409, "The statement of work was already recorded") from None
    # The revision row stands before the view is read: the database itself checks that revision 1 belongs to its document.
    db.add(Revision(id=new_id(), tenant_id=document.tenant_id, sow_id=document.id, revision=1, price_minor=minor, currency=currency, scope=scope,
                    reason=None, digest=digest_of(document, 1, minor, currency, scope), author_id=user.id, created_at=clock(db)))
    db.flush()
    audit(db, membership, user, "commercial.sow_created", document, revision=1)
    return document


def add_revision(db, membership, user, document, minor, currency, scope, reason):
    """The next revision of a locked statement of work, in the transaction of the caller, who commits."""
    base, number = document.current_revision, document.current_revision + 1
    # The revision is written first; the pointer follows it, one step at a time, as the database checks.
    db.add(Revision(id=new_id(), tenant_id=document.tenant_id, sow_id=document.id, revision=number, price_minor=minor, currency=currency, scope=scope,
                    reason=reason, digest=digest_of(document, number, minor, currency, scope), author_id=user.id, created_at=clock(db)))
    try:
        db.flush()
    except IntegrityError:
        # Another editor added the same revision number first; this one has to read again.
        db.rollback()
        raise HTTPException(409, "The statement of work was already changed") from None
    document.current_revision = number
    db.flush()
    audit(db, membership, user, "commercial.sow_revised", document, revision=number, base_revision=base)


@router.get("")
def list_sows(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return views(db, db.scalars(visible(membership).order_by(Document.created_at.desc(), Document.id)).all())


@router.post("", status_code=201)
def create_sow(tenant_id: str, body: Create, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    client = db.get(Client, body.client_id)
    # An id outside the caller's tenant reads as not found, whether it exists elsewhere or nowhere.
    if not client or client.tenant_id != tenant_id:
        raise HTTPException(404, "Resource not found")
    minor, scope = minor_units(body.price_amount), body.full_scope()
    fingerprint = hashlib.sha256(json.dumps([body.client_id, body.title, scope, minor, body.currency], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(visible(membership).where(Document.author_id == user.id, Document.request_key == body.request_key))
    if prior:
        if prior.request_digest != fingerprint:
            raise HTTPException(409, "The request key was already used for a different statement of work")
        return view(db, prior)
    document = add_document(db, membership, user, client.id, body.title, body.request_key, fingerprint, minor, body.currency, scope)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, document)
    db.commit()
    return result


@router.get("/{sow_id}")
def read_sow(tenant_id: str, sow_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return view(db, fetch(db, membership, sow_id))


@router.post("/{sow_id}/revisions", status_code=201)
def revise_sow(tenant_id: str, sow_id: str, body: Change, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    document = fetch(db, membership, sow_id, lock=True)
    if document.request_key.startswith(ROUND_KEY) and membership.role == "editor":
        raise HTTPException(403, "An approver changes the price of a revision round")
    if body.base_revision != document.current_revision:
        raise HTTPException(409, "The statement of work changed since it was read")
    current = revision_of(db, document, document.current_revision)
    minor, scope = minor_units(body.price_amount), body.full_scope()
    if (minor, body.currency, scope) == (current.price_minor, current.currency, current.scope):
        raise HTTPException(422, "The revision changes neither the price nor the scope")
    add_revision(db, membership, user, document, minor, body.currency, scope, body.reason)
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, document)
    db.commit()
    return result


@router.post("/{sow_id}/signoffs", status_code=201)
def sign_sow(tenant_id: str, sow_id: str, body: Sign, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    document = fetch(db, membership, sow_id)
    if membership.role != "client_viewer":
        raise HTTPException(403, "Only a contact of the client signs a statement of work")
    # The acceptance signal: a sign-off is taken for the revision that is current, with the digest of that revision.
    if body.revision != document.current_revision:
        raise HTTPException(409, "The statement of work changed; read it again and sign the current revision")
    if body.digest != revision_of(db, document, document.current_revision).digest:
        raise HTTPException(409, "The revision read is not the current one; read it again and sign its digest")
    signed = db.scalar(select(Signoff).where(Signoff.tenant_id == tenant_id, Signoff.sow_id == document.id, Signoff.revision == body.revision))
    if signed:
        if signed.signer_id != user.id:
            raise HTTPException(409, "Another contact of the client already signed this revision")
        # The same sign-off sent again gives the same record.
        return view(db, document)
    db.add(Signoff(id=new_id(), tenant_id=tenant_id, sow_id=document.id, revision=body.revision, digest=body.digest, signer_id=user.id, created_at=clock(db)))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This revision was already signed") from None
    # The view is read in the transaction that holds the actor's proof and the row; a fresh transaction would read without them.
    result = view(db, document)
    db.commit()
    return result
