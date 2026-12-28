"""V2-W02: the original RFQ receipt identifies one form, even after a lead is moved."""
from sqlalchemy import text

from .knowledge_models import KnowledgeCommand as Record
from .knowledge_store import conflict
from .lead_desk import Desk, FORM, WITHDRAW


def originals(rows, ids):
    return {row.result["entity_id"]: row.id for row in rows
            if row.result.get("kind") == "rfq" and row.result.get("origin") == "landing"
            and row.result["entity_id"] in ids and row.result["value"]["revision"] == 1}


def stopped(store, user, campaign_id, receipts, *, lock=False):
    """Use only the internal consent ledger. Never project contact data into a campaign inbox."""
    if not receipts:
        return set()
    desk = Desk(store.db, user, **store.scope, write=False)
    if lock and store.postgres:
        # Campaign writes already hold the brand lock. Withdrawal may be on another
        # brand of this client, so take the same client lock as Lead Desk before reading.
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
    matched = {fid: (keys[key], grants) for fid, key, grants in store.db.execute(forms)}
    if not matched:
        return set()
    withdrawals = desk.query(Record).where(
        Record.operation == WITHDRAW, data["purpose"].as_string() == "quote_request", form_id.in_(matched)
    ).with_only_columns(form_id)
    withdrawn = set(store.db.scalars(withdrawals))
    return {rid for fid, (rid, grants) in matched.items()
            if fid in withdrawn or not any(g["purpose"] == "quote_request" for g in grants)}


def check(store, user, campaign_id, body, value, receipts):
    # A refusal, cancellation or settlement must still be possible after a withdrawal.
    if not value.get("landing_source") or getattr(body, "step", None) in {"reject", "cancel", "refund", "correct", "confirm"}:
        return
    source = receipts.get(body.rfq_id)
    if not source or stopped(store, user, campaign_id, {body.rfq_id: source}, lock=True):
        conflict("Phiếu không còn quyền xử lý báo giá. Đọc lại bàn giao trước khi tiếp tục.")
