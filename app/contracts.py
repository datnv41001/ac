"""Commercial contracts and annexes (AD-58, part two of AGY-03): a contract snapshots an effective (signed) statement of work
with general terms and effective dates; once signed by the client contact it becomes active and accepts numbered annexes that
adjust scope and price and merge into the deterministic printable document."""

import hashlib
import json
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from .commercial import clock, shown, stamp
from .commercial_models import SowDocument, SowRevision, SowSignoff
from .contract_models import CommercialAnnex as Annex
from .contract_models import CommercialContract as Contract
from .database import children, get_db
from .models import AuditEvent, User, new_id
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}/commercial", tags=["Commercial contracts"])
POLICY = "commercial-contract-annex/1"
CURRENCY, HEX, ISO_DATE = r"^[A-Z]{3}$", r"^[0-9a-f]{64}$", r"^\d{4}-\d{2}-\d{2}$"
LIMIT_DELTA = 10**14 - 1
NOT_FOUND = "Resource not found"


def _valid_dates(start: str, end: str | None):
    d_start = date.fromisoformat(start)
    if end is not None:
        d_end = date.fromisoformat(end)
        if d_end < d_start:
            raise ValueError("effective_until must be on or after effective_from")


class ContractTerms(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=160)
    terms_body: str = Field(min_length=1, max_length=8000)
    effective_from: str = Field(pattern=ISO_DATE)
    effective_until: str | None = Field(default=None, pattern=ISO_DATE)

    @model_validator(mode="after")
    def check_dates(self):
        _valid_dates(self.effective_from, self.effective_until)
        return self


class NewContract(ContractTerms):
    sow_id: str = Field(min_length=1)
    request_key: str = Field(min_length=8, max_length=96)


class ChangeContract(ContractTerms):
    base_digest: str = Field(pattern=HEX)


class SignIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    digest: str = Field(pattern=HEX)


class NewAnnex(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=160)
    change_summary: str = Field(min_length=1, max_length=4000)
    price_delta_minor: int = Field(ge=-LIMIT_DELTA, le=LIMIT_DELTA)
    currency: str = Field(pattern=CURRENCY)
    request_key: str = Field(min_length=8, max_length=96)


def _field(subject, key):
    return subject[key] if isinstance(subject, dict) else getattr(subject, key)


def contract_digest(contract):
    material = [POLICY, "contract", _field(contract, "tenant_id"), _field(contract, "client_id"), _field(contract, "sow_id"),
                _field(contract, "sow_revision"), _field(contract, "sow_digest"), _field(contract, "title"), _field(contract, "terms_body"),
                _field(contract, "base_price_minor"), _field(contract, "currency"), _field(contract, "base_scope"),
                _field(contract, "effective_from"), _field(contract, "effective_until")]
    return hashlib.sha256(json.dumps(material, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def annex_digest(annex):
    material = [POLICY, "annex", _field(annex, "tenant_id"), _field(annex, "contract_id"), _field(annex, "annex_number"),
                _field(annex, "title"), _field(annex, "change_summary"), _field(annex, "price_delta_minor"), _field(annex, "currency")]
    return hashlib.sha256(json.dumps(material, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def printable_text(contract, annexes):
    currency = _field(contract, "currency")
    signed = [a for a in annexes if _field(a, "state") == "signed"]
    total = _field(contract, "base_price_minor") + sum(_field(a, "price_delta_minor") for a in signed)
    lines = [
        f"CONTRACT: {_field(contract, 'title')}",
        f"Effective: {_field(contract, 'effective_from')} to {_field(contract, 'effective_until') or 'open-ended'}",
        f"Base SOW: {_field(contract, 'sow_id')} rev {_field(contract, 'sow_revision')} ({_field(contract, 'sow_digest')})",
        f"Base Price: {shown(_field(contract, 'base_price_minor'))} {currency}",
        "Base Scope:",
        _field(contract, "base_scope"),
        "Terms:",
        _field(contract, "terms_body"),
    ]
    for a in signed:
        delta = _field(a, "price_delta_minor")
        sign = "+" if delta >= 0 else "-"
        lines.extend([
            f"Annex {_field(a, 'annex_number')}: {_field(a, 'title')} ({sign}{shown(abs(delta))} {currency})",
            _field(a, "change_summary"),
            f"Annex Digest: {_field(a, 'digest')}",
        ])
    lines.append(f"Effective Total: {shown(total)} {currency}")
    return "\n".join(lines)


def audit(db, user, event, subject, **details):
    db.add(AuditEvent(tenant_id=subject.tenant_id, user_id=user.id, event=event, subject_id=subject.id, details=details))


def visible(membership):
    stmt = select(Contract).where(Contract.tenant_id == membership.tenant_id)
    return stmt if membership.role != "client_viewer" else stmt.where(
        Contract.client_id == membership.client_id, Contract.state != "draft", Contract.sent_at.is_not(None))


def fetch_contract(db, membership, contract_id, lock=False):
    stmt = visible(membership).where(Contract.id == contract_id)
    contract = db.scalar(stmt.with_for_update() if lock and db.get_bind().dialect.name == "postgresql" else stmt)
    if not contract:
        raise HTTPException(404, NOT_FOUND)
    return contract


def annexes_of(db, contract):
    return children(db, Annex.contract_id, [contract], Annex.annex_number)[contract.id]


def annex_view(a):
    return {"id": a.id, "tenant_id": a.tenant_id, "contract_id": a.contract_id, "annex_number": a.annex_number, "title": a.title,
            "change_summary": a.change_summary, "price_delta_minor": a.price_delta_minor, "currency": a.currency, "state": a.state,
            "digest": a.digest, "author_id": a.author_id, "created_at": stamp(a.created_at), "updated_at": stamp(a.updated_at),
            "signed_by": a.signed_by, "signed_at": stamp(a.signed_at), "closed_at": stamp(a.closed_at)}


def contract_view(db, c):
    return _view(c, annexes_of(db, c))


def _view(c, items):
    effective_total = c.base_price_minor + sum(a.price_delta_minor for a in items if a.state == "signed")
    return {"id": c.id, "tenant_id": c.tenant_id, "client_id": c.client_id, "sow_id": c.sow_id, "sow_revision": c.sow_revision,
            "sow_digest": c.sow_digest, "title": c.title, "terms_body": c.terms_body, "base_price_minor": c.base_price_minor,
            "base_price_amount": shown(c.base_price_minor), "effective_total_minor": effective_total,
            "effective_total_amount": shown(effective_total), "currency": c.currency, "base_scope": c.base_scope,
            "effective_from": c.effective_from, "effective_until": c.effective_until, "state": c.state, "digest": c.digest,
            "policy": POLICY, "author_id": c.author_id, "created_at": stamp(c.created_at), "updated_at": stamp(c.updated_at),
            "sent_at": stamp(c.sent_at), "signed_by": c.signed_by, "signed_at": stamp(c.signed_at),
            "terminated_at": stamp(c.terminated_at), "annexes": [annex_view(a) for a in items]}


@router.get("/contracts")
def list_contracts(tenant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    held = db.scalars(visible(membership).order_by(Contract.created_at.desc(), Contract.id)).all()
    annexes = children(db, Annex.contract_id, held, Annex.annex_number)
    return [_view(c, annexes[c.id]) for c in held]


@router.post("/contracts", status_code=201)
def create_contract(tenant_id: str, body: NewContract, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_tenant(db, user, tenant_id, "editor")
    sow = db.scalar(select(SowDocument).where(SowDocument.tenant_id == tenant_id, SowDocument.id == body.sow_id))
    if not sow:
        raise HTTPException(404, NOT_FOUND)
    rev = db.scalar(select(SowRevision).where(SowRevision.tenant_id == tenant_id, SowRevision.sow_id == sow.id,
                                              SowRevision.revision == sow.current_revision))
    signoff = db.scalar(select(SowSignoff).where(SowSignoff.tenant_id == tenant_id, SowSignoff.sow_id == sow.id,
                                                 SowSignoff.revision == sow.current_revision))
    if not rev or not signoff:
        raise HTTPException(409, "Only a signed effective statement of work can generate a contract")
    fp = hashlib.sha256(json.dumps([body.sow_id, sow.current_revision, body.title, body.terms_body, body.effective_from, body.effective_until],
                                   ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(select(Contract).where(Contract.tenant_id == tenant_id, Contract.author_id == user.id, Contract.request_key == body.request_key))
    if prior:
        if prior.request_digest != fp:
            raise HTTPException(409, "The request key was already used for a different contract")
        result = contract_view(db, prior)
        db.commit()
        return result
    now = clock(db)
    c = Contract(id=new_id(), tenant_id=tenant_id, client_id=sow.client_id, sow_id=sow.id, sow_revision=rev.revision, sow_digest=rev.digest,
                 title=body.title, terms_body=body.terms_body, base_price_minor=rev.price_minor, currency=rev.currency, base_scope=rev.scope,
                 effective_from=body.effective_from, effective_until=body.effective_until, state="draft", digest="", author_id=user.id,
                 request_key=body.request_key, request_digest=fp, created_at=now, updated_at=now)
    c.digest = contract_digest(c)
    try:
        db.add(c)
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "The contract was already recorded") from None
    audit(db, user, "commercial.contract_created", c, sow_id=sow.id, sow_revision=rev.revision)
    result = contract_view(db, c)
    db.commit()
    return result


@router.get("/contracts/{contract_id}")
def read_contract(tenant_id: str, contract_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    return contract_view(db, fetch_contract(db, membership, contract_id))


@router.get("/contracts/{contract_id}/printable")
def read_printable(tenant_id: str, contract_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    c = fetch_contract(db, membership, contract_id)
    items = annexes_of(db, c)
    signed = [a for a in items if a.state == "signed"]
    total = c.base_price_minor + sum(a.price_delta_minor for a in signed)
    return {"contract_id": c.id, "digest": c.digest, "state": c.state, "effective_total_minor": total,
            "effective_total_amount": shown(total), "currency": c.currency, "signed_annex_count": len(signed),
            "document_text": printable_text(c, items)}


@router.put("/contracts/{contract_id}")
def change_contract(tenant_id: str, contract_id: str, body: ChangeContract, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    c = fetch_contract(db, membership, contract_id, lock=True)
    if c.state != "draft":
        raise HTTPException(409, "Only a draft contract changes")
    if body.base_digest != c.digest:
        raise HTTPException(409, "The contract changed since it was read; read it again and change it by its digest")
    c.title, c.terms_body, c.effective_from, c.effective_until = body.title, body.terms_body, body.effective_from, body.effective_until
    c.digest = contract_digest(c)
    c.updated_at = clock(db)
    db.flush()
    audit(db, user, "commercial.contract_changed", c, base_digest=body.base_digest)
    result = contract_view(db, c)
    db.commit()
    return result


@router.post("/contracts/{contract_id}/send")
def send_contract(tenant_id: str, contract_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    c = fetch_contract(db, membership, contract_id, lock=True)
    if c.state != "draft":
        raise HTTPException(409, "Only a draft contract is sent")
    now = clock(db)
    c.state, c.sent_at, c.updated_at = "sent", now, now
    db.flush()
    audit(db, user, "commercial.contract_sent", c, digest=c.digest)
    result = contract_view(db, c)
    db.commit()
    return result


@router.post("/contracts/{contract_id}/sign")
def sign_contract(tenant_id: str, contract_id: str, body: SignIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    if membership.role != "client_viewer":
        raise HTTPException(403, "Only a contact of the client signs a contract")
    c = fetch_contract(db, membership, contract_id)
    if c.state == "active":
        if c.signed_by == user.id and body.digest == c.digest:
            result = contract_view(db, c)
            db.commit()
            return result
        raise HTTPException(409, "This contract was already signed")
    if c.state != "sent":
        raise HTTPException(409, "Only a sent contract can be signed")
    if body.digest != c.digest:
        raise HTTPException(409, "The contract digest does not match; read it again")
    now = clock(db)
    c.state, c.signed_by, c.signed_at, c.updated_at = "active", user.id, now, now
    try:
        db.flush()
    except DBAPIError:
        db.rollback()
        raise HTTPException(409, "The contract changed; read it again") from None
    result = contract_view(db, c)
    db.commit()
    return result


@router.post("/contracts/{contract_id}/terminate")
def terminate_contract(tenant_id: str, contract_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    c = fetch_contract(db, membership, contract_id, lock=True)
    if c.state == "terminated":
        raise HTTPException(409, "The contract is already terminated")
    now = clock(db)
    c.state, c.terminated_at, c.updated_at = "terminated", now, now
    db.flush()
    audit(db, user, "commercial.contract_terminated", c, digest=c.digest)
    result = contract_view(db, c)
    db.commit()
    return result


@router.post("/contracts/{contract_id}/annexes", status_code=201)
def create_annex(tenant_id: str, contract_id: str, body: NewAnnex, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    c = fetch_contract(db, membership, contract_id)
    if c.state != "active":
        raise HTTPException(409, "Annexes attach only to an active contract")
    if body.currency != c.currency:
        raise HTTPException(422, "The annex currency must match the contract currency")
    fp = hashlib.sha256(json.dumps([contract_id, body.title, body.change_summary, body.price_delta_minor, body.currency], ensure_ascii=False).encode()).hexdigest()
    prior = db.scalar(select(Annex).where(Annex.tenant_id == tenant_id, Annex.author_id == user.id, Annex.request_key == body.request_key))
    if prior:
        if prior.request_digest != fp:
            raise HTTPException(409, "The request key was already used for a different annex")
        result = annex_view(prior)
        db.commit()
        return result
    signed_sum = sum(a.price_delta_minor for a in annexes_of(db, c) if a.state == "signed")
    if c.base_price_minor + signed_sum + body.price_delta_minor < 0:
        raise HTTPException(422, "The price adjustment would make the effective total negative")
    next_num = (db.scalar(select(func.max(Annex.annex_number)).where(Annex.tenant_id == tenant_id, Annex.contract_id == c.id)) or 0) + 1
    now = clock(db)
    a = Annex(id=new_id(), tenant_id=tenant_id, contract_id=c.id, annex_number=next_num, title=body.title, change_summary=body.change_summary,
              price_delta_minor=body.price_delta_minor, currency=body.currency, state="sent", digest="", author_id=user.id,
              request_key=body.request_key, request_digest=fp, created_at=now, updated_at=now)
    a.digest = annex_digest(a)
    try:
        db.add(a)
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "The annex was already recorded") from None
    audit(db, user, "commercial.annex_created", a, contract_id=c.id, annex_number=next_num)
    result = annex_view(a)
    db.commit()
    return result


@router.post("/contracts/{contract_id}/annexes/{annex_id}/sign")
def sign_annex(tenant_id: str, contract_id: str, annex_id: str, body: SignIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id)
    if membership.role != "client_viewer":
        raise HTTPException(403, "Only a contact of the client signs an annex")
    c = fetch_contract(db, membership, contract_id)
    a = db.scalar(select(Annex).where(Annex.tenant_id == tenant_id, Annex.contract_id == c.id, Annex.id == annex_id))
    if not a:
        raise HTTPException(404, NOT_FOUND)
    if a.state == "signed":
        if a.signed_by == user.id and body.digest == a.digest:
            result = annex_view(a)
            db.commit()
            return result
        raise HTTPException(409, "This annex was already signed")
    if c.state != "active" or a.state != "sent":
        raise HTTPException(409, "Only a sent annex of an active contract can be signed")
    if body.digest != a.digest:
        raise HTTPException(409, "The annex digest does not match; read it again")
    now = clock(db)
    a.state, a.signed_by, a.signed_at, a.closed_at, a.updated_at = "signed", user.id, now, now, now
    try:
        db.flush()
    except DBAPIError:
        db.rollback()
        raise HTTPException(409, "The annex changed; read it again") from None
    result = annex_view(a)
    db.commit()
    return result


@router.post("/contracts/{contract_id}/annexes/{annex_id}/withdraw")
def withdraw_annex(tenant_id: str, contract_id: str, annex_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    membership = require_tenant(db, user, tenant_id, "editor")
    c = fetch_contract(db, membership, contract_id, lock=True)
    a = db.scalar(select(Annex).where(Annex.tenant_id == tenant_id, Annex.contract_id == c.id, Annex.id == annex_id))
    if not a:
        raise HTTPException(404, NOT_FOUND)
    if a.state != "sent":
        raise HTTPException(409, "Only a sent annex can be withdrawn")
    now = clock(db)
    a.state, a.closed_at, a.updated_at = "withdrawn", now, now
    db.flush()
    audit(db, user, "commercial.annex_withdrawn", a, contract_id=c.id, annex_number=a.annex_number)
    result = annex_view(a)
    db.commit()
    return result
