"""V2-W02: the original RFQ receipt identifies one form, even after a lead is moved."""
from sqlalchemy import text

from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import conflict
from .lead_desk import Desk, FORM, WITHDRAW


def originals(rows, ids):
    return {row.result["entity_id"]: row.id for row in rows
            if row.result.get("kind") == "rfq" and row.result.get("origin") == "landing"
            and row.result["entity_id"] in ids and row.result["value"]["revision"] == 1}


def purposes(store, user, campaign_id, receipts, *, lock=False):
    """The grant belongs to the original form, not a lead, brand or phone number."""
    if not receipts:
        return {}
    desk = Desk(store.db, user, **store.scope, write=False)
    if lock and store.postgres:
        # Take the Lead Desk client lock after the campaign brand lock. A withdrawal
        # can have been written from another brand of this client.
        scope = store.scope
        store.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:held,145))"),
                         {"held": f"leads:{scope['tenant_id']}:{scope['client_id']}"})
    keys = {desk.keyed("request", desk.keyed("rfq-form", store.scope["brand_id"], campaign_id, source)): rid
            for rid, source in receipts.items()}
    data = Record.result
    form_id, request = data["form_id"].as_string(), data["request_key"].as_string()
    forms = desk.query(Record).where(
        Record.operation == FORM, Record.brand_id == store.scope["brand_id"], request.in_(keys)
    ).with_only_columns(form_id, request, data["consents"])
    matched = {fid: (keys[key], {g["purpose"] for g in grants}) for fid, key, grants in store.db.execute(forms)}
    if not matched:
        return {}
    withdrawals = desk.query(Record).where(
        Record.operation == WITHDRAW, form_id.in_(matched)
    ).with_only_columns(form_id, data["purpose"].as_string())
    for fid, purpose in store.db.execute(withdrawals):
        matched[fid][1].discard(purpose)
    return dict(matched.values())


def stopped(store, user, campaign_id, receipts, *, lock=False):
    # Only the original landing quote has its own grant without a linked form.
    matched = purposes(store, user, campaign_id, receipts, lock=lock)
    return {rid for rid, rights in matched.items() if "quote_request" not in rights}


def check(store, user, campaign_id, body, value, receipts):
    # A refusal, cancellation or settlement must still be possible after a withdrawal.
    if not value.get("landing_source") or getattr(body, "step", None) in {"reject", "cancel", "refund", "correct", "confirm"}:
        return
    source = receipts.get(body.rfq_id)
    if not source or stopped(store, user, campaign_id, {body.rfq_id: source}, lock=True):
        conflict("Phiếu không còn quyền xử lý báo giá. Đọc lại bàn giao trước khi tiếp tục.")
