"""Account operations (AGY-06): who owns the account of a customer, and what the owner reads.

An approver of the tenant records the owner, a staff member, with a reason; every decision stays in an append-only history. The
ownership is no campaign role: it opens one read-only view of one customer, with the latest appointment and the open appointments
and leads of all campaigns. A change closes the view for the previous owner at once, and an ownership ends when the owner's
membership changes. On PostgreSQL the journal stays restricted to the approvers; the owner reads through `amc_acl.account_desk`."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from .account_owner_models import ClientAccountOwner as Owner
from .campaign_operations import OP
from .campaign_operations_contracts import Id, Note
from .database import get_db
from .knowledge_contracts import Input, Key
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import conflict, missing, parse_time, stamp
from .models import AuditEvent, Client, Membership, User, utcnow
from .security import current_user, require_tenant

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}", tags=["Customer accounts"])
STAFF = ("viewer", "editor", "admin", "owner")
APPROVERS = ("admin", "owner")
CLOSED = {"appointments": {"completed", "cancelled", "no_show"}, "leads": {"rejected", "confirmed", "cancelled"}}
CHANGED = "The owner of the account changed; reload the account"


class Assignment(Input):
    key: Key
    owner_id: Id
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    note: Note


def _postgres(db):
    return db.get_bind().dialect.name == "postgresql"


def _approver(db, user, tenant_id, client_id):
    if require_tenant(db, user, tenant_id, "viewer").role not in APPROVERS:
        missing()
    if not db.scalar(select(Client.id).filter_by(tenant_id=tenant_id, id=client_id)):
        missing()


def _rows(db, tenant_id, client_id):
    return db.scalars(select(Owner).filter_by(tenant_id=tenant_id, client_id=client_id).order_by(Owner.revision)).all()


def _epoch(db, tenant_id, user_id):
    return db.scalar(text("SELECT epoch FROM campaign_member_epochs WHERE tenant_id=:t AND user_id=:u"), {"t": tenant_id, "u": user_id}) or 0


def _public(row, effective):
    """One decision as the API shows it; `effective` tells whether this owner reads the account now."""
    return {"revision": row.revision, "owner_id": row.owner_id, "assigned_by": row.assigned_by, "assigned_at": stamp(row.assigned_at),
            "note": row.note, "effective": effective}


def _desk(db, user, tenant_id, client_id):
    """The current decision, whether it is effective, and the newest state of every appointment and lead of the customer; None for
    a reader who is neither the effective owner nor an approver. SQLite repeats the rule of the PostgreSQL function."""
    if _postgres(db):
        found = db.scalar(text("SELECT amc_acl.account_desk(:t,:c)"), {"t": tenant_id, "c": client_id})
        if found is None:
            return None
        owner = found["owner"]
        if owner:
            owner = {**{name: owner[name] for name in ("revision", "owner_id", "assigned_by", "note")},
                     "assigned_at": stamp(parse_time(owner["assigned_at"])), "effective": found["effective"]}
        return owner, found["items"]
    if not db.scalar(select(Client.id).filter_by(tenant_id=tenant_id, id=client_id)):
        return None
    rows = _rows(db, tenant_id, client_id)
    head = rows[-1] if rows else None
    held = db.get(Membership, {"tenant_id": tenant_id, "user_id": head.owner_id}) if head else None
    effective = bool(held and held.role in STAFF and head.membership_epoch == _epoch(db, tenant_id, head.owner_id))
    reader = db.get(Membership, {"tenant_id": tenant_id, "user_id": user.id})
    if reader.role not in APPROVERS and not (effective and head.owner_id == user.id):
        return None
    journal = db.scalars(select(Record).filter_by(tenant_id=tenant_id, client_id=client_id, visibility="restricted")
                         .where(Record.operation.in_(("campaign_sandbox_v1", OP))))
    newest = {}
    for entry in sorted((r.result for r in journal), key=lambda e: e["sequence"]):
        if entry["entity"] in CLOSED:
            newest[entry["campaign_id"], entry["entity"], entry["entity_id"]] = entry
    return _public(head, effective) if head else None, list(newest.values())


def _current(db, user, tenant_id, client_id):
    owner, _ = _desk(db, user, tenant_id, client_id)
    return owner


@router.post("/account-owner")
def assign_owner(tenant_id: str, client_id: str, body: Assignment, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    if not _postgres(db) and not db.connection().connection.driver_connection.in_transaction:
        db.execute(text("BEGIN IMMEDIATE"))
    _approver(db, user, tenant_id, client_id)
    rows = _rows(db, tenant_id, client_id)
    current = _current(db, user, tenant_id, client_id)
    if replay := next((r for r in rows if r.assigned_by == user.id and r.request_key == body.key), None):
        if (replay.owner_id, replay.revision, replay.note) != (body.owner_id, body.expected_revision + 1, body.note):
            conflict("Request key already used for another account decision")
        return _public(replay, replay is rows[-1] and current["effective"])
    named = db.get(Membership, {"tenant_id": tenant_id, "user_id": body.owner_id})
    if not named or named.role not in STAFF:
        missing()
    if body.expected_revision != len(rows):
        conflict(CHANGED)
    if current and current["effective"] and current["owner_id"] == body.owner_id:
        conflict("This staff member already owns the account")
    # PostgreSQL writes the epoch and the clock itself and repeats every rule above for a writer that bypasses the API.
    epoch = 0 if _postgres(db) else _epoch(db, tenant_id, body.owner_id)
    db.add(Owner(tenant_id=tenant_id, client_id=client_id, revision=len(rows) + 1, owner_id=body.owner_id, membership_epoch=epoch,
                 note=body.note, request_key=body.key, assigned_by=user.id, assigned_at=utcnow()))
    db.add(AuditEvent(tenant_id=tenant_id, user_id=user.id, event="account_owner_assigned", subject_id=client_id,
                      details={"revision": len(rows) + 1, "owner_id": body.owner_id}))
    try:
        db.flush()
    except DBAPIError as refusal:
        db.rollback()
        # Another approver decided in between, or the named member left the tenant in between.
        state = getattr(refusal.orig, "sqlstate", None)
        if state in ("55000", "23505") or isinstance(refusal, IntegrityError):
            conflict(CHANGED)
        if state == "42501":
            missing()
        raise
    assigned = _current(db, user, tenant_id, client_id)
    db.commit()
    return assigned


@router.get("/account-owner")
def owner_history(tenant_id: str, client_id: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    _approver(db, user, tenant_id, client_id)
    rows, current = _rows(db, tenant_id, client_id), _current(db, user, tenant_id, client_id)
    return [_public(row, row is rows[-1] and current["effective"]) for row in rows]


def _newest_first(items):
    """The order of the event times the business reports, then of the records that hold them: the clock of a record may tie."""
    return sorted(items, key=lambda i: (parse_time(i["value"]["last_event_at"]), parse_time(i["recorded_at"]), i["sequence"], i["campaign_id"]), reverse=True)


@router.get("/account")
def account(tenant_id: str, client_id: str, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    require_tenant(db, user, tenant_id, "viewer")
    desk = _desk(db, user, tenant_id, client_id)
    if desk is None:
        missing()
    owner, items = desk
    ordered = [(i["entity"], {"campaign_id": i["campaign_id"], "value": i["value"]}) for i in _newest_first(items)]
    return {"synthetic": True, "tenant_id": tenant_id, "client_id": client_id, "owner": owner,
            "latest_appointment": next((item for entity, item in ordered if entity == "appointments"), None),
            "open": {name: [item for entity, item in ordered if entity == name and item["value"]["state"] not in CLOSED[name]] for name in CLOSED}}
