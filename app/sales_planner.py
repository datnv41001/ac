"""A single, revocable Sales planner for one brand. No general access to the restricted journal."""
from types import SimpleNamespace
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import Field, StrictInt
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .business_knowledge import writer
from .claim_desk import no_cache
from .database import get_db
from .knowledge_contracts import Input, Key, Ref
from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import Store, canonical, conflict, digest, missing, parse_time, signed_document, stamp
from .models import Membership, new_id
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/quarter-strategies",
                   tags=["Sales planner"], dependencies=[Depends(no_cache)])
GRANT = "sales_planner_grant"
PROPOSAL = "sales_planner_proposal"
STAFF = ("viewer", "editor")


class Assignment(Input):
    key: Key
    expected_revision: Annotated[StrictInt, Field(ge=0)]
    subject: Ref | None  # An explicit null revokes. Omission is not an instruction to revoke.


def procedure(store, mode, **fields):
    request = dict(store.scope, actor=store.actor, mode=mode, **fields)
    signed = signed_document(store.db, store.actor, "sales_planning", request)
    return store.db.scalar(text("SELECT amc_acl.sales_planning(:doc,:proof)"), signed)


def epoch(store, subject):
    if store.postgres:
        return procedure(store, "epoch", subject=subject)
    tenant = store.scope["tenant_id"]
    role = store.db.scalar(select(Membership.role).filter_by(tenant_id=tenant, user_id=subject))
    if role not in STAFF:
        return None
    return store.db.scalar(text("SELECT epoch FROM campaign_member_epochs WHERE tenant_id=:tenant AND user_id=:member"),
                           dict(tenant=tenant, member=subject)) or 0


def appointments(store):
    return select(Record).filter_by(**store.scope, visibility="restricted", operation=GRANT).order_by(
        Record.result["revision"].as_integer().desc())


def active_grant(store):
    """Managers use this only for checking pending proposals. Other users can only check their own grant."""
    if store.postgres:
        return procedure(store, "access")
    latest = store.db.scalar(appointments(store).limit(1))
    if latest is None:
        return None
    row = latest.result
    subject = row["subject"]
    if subject and (store.approver or subject == store.actor):
        current = epoch(store, subject)
        if current is not None and current == row["membership_epoch"]:
            return row["id"]


def board_reader(tenant_id: str, client_id: str, brand_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    # A legacy sqlite3 SELECT does not begin a transaction. Read membership, grant and targets in the same snapshot.
    if db.get_bind().dialect.name == "sqlite" and not db.connection().connection.driver_connection.in_transaction:
        db.execute(text("BEGIN"))
    return Store(db, user, tenant_id, client_id, brand_id, write=False)


@router.get("/sales-planner")
def directory(store=Depends(board_reader)):
    if not store.approver:
        missing()
    active = active_grant(store)
    history = [dict(revision=r.result["revision"], subject=r.result["subject"], at=stamp(r.effective_at))
               for r in store.db.scalars(appointments(store))]
    members = store.db.execute(select(Membership.user_id, Membership.role).where(
        Membership.tenant_id == store.scope["tenant_id"], Membership.role.in_(STAFF)).order_by(Membership.user_id))
    return dict(revision=history[0]["revision"] if history else 0, subject=history[0]["subject"] if history else None,
                effective=active is not None, history=history, members=[dict(id=user, role=role) for user, role in members])


@router.post("/sales-planner", status_code=201)
def assign(body: Assignment, store=Depends(writer)):
    if not store.approver:
        missing()

    def change(at):
        latest = store.db.scalar(appointments(store).limit(1))
        head = latest.result if latest else {"revision": 0, "subject": None}
        if body.expected_revision != head["revision"]:
            conflict("Quyền lập kế hoạch vừa thay đổi. Hãy tải lại.")
        generation = epoch(store, body.subject) if body.subject else None
        if body.subject and type(generation) is not int:
            missing()
        if head["subject"] == body.subject and (not body.subject or active_grant(store)):
            conflict("Phân công hiện tại đã đúng yêu cầu.")
        return dict(id=new_id(), revision=body.expected_revision + 1, subject=body.subject,
                    membership_epoch=generation), "restricted", None

    result = store.command(GRANT, body, change)
    return dict(id=result["id"], revision=result["revision"])


def proposal_store(tenant_id: str, client_id: str, brand_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    # A viewer with an appointment can submit exactly one kind of command. Keep ordinary writer privileges unchanged.
    if db.get_bind().dialect.name == "sqlite" and not db.connection().connection.driver_connection.in_transaction:
        db.execute(text("BEGIN IMMEDIATE"))
    store = Store(db, user, tenant_id, client_id, brand_id, write=False)
    if store.approver:
        return Store(db, user, tenant_id, client_id, brand_id, write=True)
    return store


def delegated_records(store, strategy_id):
    rows = procedure(store, "records", strategy_id=strategy_id)
    if rows is None:
        missing()
    return [SimpleNamespace(result=r["result"], actor=r["actor"], effective_at=parse_time(r["effective_at"])) for r in rows]


def submit(store, strategy_id, body, save):
    """Only after validating the current grant, permit a replay or a new signed proposal."""
    current = active_grant(store)
    if not current:
        missing()
    if body.grant_id != current:
        conflict("Quyền lập kế hoạch đã thay đổi. Tải lại chiến lược quý.")
    payload = body.model_dump(mode="json")
    if body.capacity is None:
        payload.pop("capacity")  # Preserve fingerprints for delegated proposals issued before MS172.
    fingerprint = digest(canonical([PROPOSAL, strategy_id, payload]))
    params = dict(strategy_id=strategy_id, grant_id=current, key=body.key, request_digest=fingerprint)
    if store.postgres:
        old = procedure(store, "retry", **params)
        if old is False:
            conflict("Khóa lệnh đã dùng cho yêu cầu khác.")
        if old is not None:
            return old
    else:
        previous = store.db.scalar(select(Record).filter_by(**store.scope, actor=store.actor, key=body.key))
        if previous:
            if (previous.operation != PROPOSAL or previous.visibility != "restricted" or previous.request_digest != fingerprint
                    or previous.result.get("grant_id") != current or previous.result.get("strategy_id") != strategy_id):
                conflict("Khóa lệnh đã dùng cho yêu cầu khác.")
            return previous.result
    at = store.now()
    result, _, _ = save(at)
    if store.postgres:
        result = procedure(store, "propose", id=new_id(), result=result, **params)
        if not result:
            conflict("Quyền hoặc bản phân bổ đã thay đổi.")
    else:
        store.db.add(Record(**store.scope, id=new_id(), actor=store.actor, key=body.key, request_digest=fingerprint,
                            operation=PROPOSAL, visibility="restricted", result=result, effective_at=at))
    store.db.commit()
    return result
