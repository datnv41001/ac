"""Run an action again and send a document again: both only by the decision of a person with the right, both without inventing anything new.

An action has LIMIT attempts. A repeated run never adds one. A new target or a repeated authorization closes the used budget into
`earlier_attempts`, and the authorization of an entitled other approver opens the next one. Every step raises the `revision` of the action,
so a decision that names the revision it read cannot land on top of the decision of a colleague.

A sent document whose deadline passed, or that was refused or withdrawn, goes out again as the same document revision with the same digest
and QA. The customer's record is append-only, so each sending is a row of its own that names the version whose content it repeats."""
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AfterValidator, Field
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from . import action_outlook, delivery
from .campaign_operations_contracts import DecideAction, Execute, Schedule
from .database import get_db
from .delivery_models import ClientReview
from .handoff_outcome import first_of_same
from .input_rules import Moment
from .knowledge_store import canonical, conflict, digest, stamp
from .models import AuditEvent, User
from .revision_qa import content_digest
from .security import current_user, require_tenant
from .text_hygiene import comparable

LIMIT = 3
router = APIRouter(prefix="/api/tenants/{tenant_id}/reviews/{rid}", tags=["Client delivery"])


def used_up(row):
    """An `authorized` action without attempts was authorized before budgets could be renewed; it is as stuck as a failed one."""
    return row["state"] in ("failed", "authorized") and row["attempts"] >= LIMIT


def require_read(cmd, row, actor, *, inspect=None):
    """The decision names the revision of the action that was read. It must, where nothing else would tell two decisions apart."""
    named = getattr(cmd, "expected_revision", None)
    if named is not None and named != row.get("revision", 0):
        conflict("The action changed after you read it; reload it")
    if named is not None or inspect:
        return
    if cmd.kind == "authorize":
        needed = used_up(row)
    else:  # a second move is told apart by the target it names, unless attempts were used or it names none
        ran = row["attempts"] or row.get("earlier_attempts")
        needed = cmd.kind == "retarget_action" and (ran or cmd.target_digest is None and row.get("retargeted_by") not in (None, actor))
    if needed:
        conflict("Name the revision of the action you read")


def settle(cmd, old, value, store):
    """The stored row of an action step: its revision, and the budget that the step closed or opened."""
    if not isinstance(cmd, (Schedule, DecideAction, Execute)):
        return value
    old = old or {}
    row = {**value, "revision": old.get("revision", 0) + 1}
    if cmd.kind not in ("authorize", "retarget_action"):
        return row
    earlier, at = old.get("earlier_attempts", []), stamp(store.now())
    if old["attempts"]:
        opened, target = old.get("attempt_budget") or {}, old.get("target") or {}
        # The earlier release kept the used attempts through a move, so such a row does not know under which target and right they ran.
        ran = old.get("attempt_budget") or not old.get("retargeted_by")
        earlier = [*earlier, {"number": len(earlier) + 1, "used": old["attempts"], "limit": LIMIT, "opened_at": opened.get("opened_at"),
                              "destination": target.get("destination") if ran else None, "authorized_by": old["authorized_by"] if ran else None,
                              "authorization": old.get("authorization") if ran else None, "closed_by": store.actor, "closed_at": at, "closed_with": cmd.kind}]
    row.update(attempts=0, earlier_attempts=earlier, attempt_budget=None)
    if cmd.kind == "authorize":
        row["attempt_budget"] = {"number": len(earlier) + 1, "limit": LIMIT, "opened_by": store.actor, "opened_at": at}
    return row


def budgets(store, user, campaign_id, state):
    """{action id: what a person reads before deciding on more attempts}, with the refusal their authorization would get now."""
    stuck = [row for row in state["actions"].values() if used_up(row)]
    ask = action_outlook.outlook(store, user, campaign_id, state) if stuck else None
    return {row["id"]: {"number": len(row.get("earlier_attempts", [])) + 1, "used": row["attempts"], "limit": LIMIT,
                        "refusal": ask("authorize", row)} for row in stuck}


def named(state):
    """The people of closed budgets, for the names on the screen."""
    return {old[field] for row in state["actions"].values() for old in row.get("earlier_attempts", []) for field in ("authorized_by", "closed_by")}


def _told(text):
    if len(comparable(text).strip()) < 5:
        raise ValueError("Write at least 5 visible characters")
    return text.strip()


class Resend(delivery.Input):
    expected_revision: int = Field(ge=1, strict=True)
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    expires_at: Moment
    message: Annotated[str, Field(max_length=1000), AfterValidator(_told)]  # the customer reads it
    request_key: str = Field(min_length=8, max_length=80)


def refuse(code, reason):
    raise HTTPException(code, reason)


@router.post("/resend", status_code=201)
def resend(tenant_id: str, rid: str, body: Resend, user: Annotated[User, Depends(current_user)], db: Annotated[Session, Depends(get_db)]):
    actor, did = user.id, delivery.find_review(db, require_tenant(db, user, tenant_id, "admin"), rid).deliverable_id
    delivery.lock_document(db, did)
    db.expire_all()  # the right and the document as they are now that nobody else can change them
    member = require_tenant(db, user, tenant_id, "admin")
    doc = delivery.working_copy(db, tenant_id, did)
    sendings = db.scalars(select(ClientReview).filter_by(tenant_id=tenant_id, deliverable_id=did).order_by(ClientReview.version)).all()
    request = digest(canonical([rid, body.model_dump(mode="json")]))
    for past in db.scalars(select(AuditEvent).where(AuditEvent.tenant_id == tenant_id, AuditEvent.event == "review.resent", AuditEvent.user_id == actor,
                                                    AuditEvent.subject_id.in_([row.id for row in sendings]))):
        if past.details["request_key"] == body.request_key:
            if past.details["request"] != request:
                refuse(409, "Request key already used for another sending")
            return delivery.render(db, member, delivery.find_review(db, member, past.subject_id))
    last = sendings[-1]
    if last.id != rid:
        refuse(409, "This document was already sent again; reload the list")
    reached = delivery.status(last, delivery.event_list(db, last))
    if reached not in ("expired", "rejected", "changes_requested", "cancelled"):
        refuse(409, "The customer approved this version" if reached == "approved" else "The customer can still answer this version")
    if doc.status != "shared":
        refuse(409, "The document was edited after it was sent; it needs QA and an ordinary share")
    if (body.expected_revision, body.digest, last.digest) != (doc.qa_revision, last.digest, content_digest(doc.title, doc.content.get("client_preview", ""))):
        refuse(412, "The document is not the one you read; reload the list")
    # The receipt of a share is keyed by revision, digest and deadline: the same deadline again would be the receipt of the earlier one.
    expires, taken = body.expires_at, {delivery.as_utc(row.expires_at) for row in sendings}
    while delivery.as_utc(expires) in taken:
        expires -= timedelta(microseconds=1)  # earlier: after the last date there is nothing

    def tell(session):
        """In the transaction of the share: the customer reads what this is, and a lost answer can be repeated."""
        sent = session.scalar(select(ClientReview).filter_by(tenant_id=tenant_id, deliverable_id=did).order_by(ClientReview.version.desc()).limit(1))
        same = first_of_same([*sendings, sent])
        delivery.append(session, sent, actor, "comment", f"Gửi lại đúng nội dung của phiên bản {same}, không có thay đổi. {body.message}", body.request_key)
        session.add(AuditEvent(tenant_id=tenant_id, user_id=actor, event="review.resent", subject_id=sent.id, details={
            "request_key": body.request_key, "request": request, "previous": rid, "reached": reached, "qa_revision": doc.qa_revision, "digest": last.digest}))

    doc.status = "approved"  # its QA still stands; the share below checks that again with every other rule of a first share
    db.flush()
    event.listen(db, "before_commit", tell)
    try:
        shared = delivery.share(tenant_id, did, delivery.Share(expires_at=expires, expected_qa_revision=body.expected_revision,
                                                               expected_content_digest=body.digest), user, db)
    finally:
        event.remove(db, "before_commit", tell)
    return shared
