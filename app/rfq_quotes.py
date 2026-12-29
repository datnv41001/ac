"""Internal quotations for accepted landing RFQs. No delivery, reservation or billing."""
from fractions import Fraction
from typing import Literal

from fastapi import HTTPException

from . import knowledge_models as m, rfq_advice
from .commercial_scope import commercial_basis, same_placement
from .knowledge_authority import check_assertion
from .campaign_operations_contracts import AdviceDigest, Id, Money, Note, Observation, OutcomeFactor, Positive
from .knowledge_store import aware, canonical, conflict, digest, parse_time, stamp
from .redaction import mask
from .models import new_id


class Quotation(Observation):
    kind: Literal["quotation"]
    rfq_id: Id
    expected_revision: Positive
    step: Literal["draft", "approve", "win", "lose"]
    amount_vnd: Money | None = None
    quote_digest: AdviceDigest | None = None
    reason: Note | None = None
    outcome_factor: OutcomeFactor | None = None


def open_opportunity():
    return {"id": new_id(), "status": "open", "versions": [], "reason": None}


def decide(desk, body, prior, event):
    """Called inside the same transaction as the original consent and revision check."""
    seller = prior.get("assignee_id")
    step = body.step
    if (not prior.get("landing_source") or not prior.get("sales_accepted") or prior["missing"] or prior["ordered"]
            or prior["state"] not in {"accepted", "quoted"} or prior["contact_purpose"] != "quote_request"
            or prior.get("intake", {}).get("consent") != {"purpose": "quote_request", "granted": True}):
        conflict("Cần phiếu trang đích đã được Sales nhận và còn quyền báo giá.")
    if body.occurred_at < parse_time(prior["last_event_at"]) or body.occurred_at > aware(desk.store.now()):
        conflict("Thời điểm xử lý cơ hội không hợp lệ.")
    if step == "approve":
        if seller == desk.actor or not desk.eligible(seller, "sales_recipient"):
            conflict("Cần người duyệt độc lập và nhân viên Sales còn quyền.")
    elif seller != desk.actor:
        conflict("Chỉ Sales đang phụ trách mới được xử lý cơ hội.")
    if body.amount_vnd is not None and (step != "draft" or not body.amount_vnd):
        conflict("Chỉ đề xuất tổng tiền dương khi lập bản báo giá.")
    if (step in {"approve", "win"}) != (body.quote_digest is not None):
        conflict("Chỉ dùng mã bản báo giá khi duyệt hoặc ghi thắng.")
    if step in {"win", "lose"}:
        if not body.reason or not body.reason.strip() or mask(body.reason) != body.reason:
            raise HTTPException(422, "Ghi lý do thắng hoặc thua, bỏ thông tin liên hệ.")
    elif body.reason is not None or body.outcome_factor is not None:
        conflict("Chỉ ghi lý do kết quả khi đóng cơ hội.")

    # Pre-upgrade accepted RFQs acquire their identifier on the first new event.
    opportunity = dict(prior.get("opportunity") or open_opportunity())
    versions = opportunity["versions"]
    latest = versions[-1] if versions else None
    state = dict(prior, opportunity=opportunity, revision=prior["revision"] + 1, last_event_at=stamp(body.occurred_at))
    if step != "lose":
        current = terms(desk.store, rfq_advice.bound_plan(desk, prior), prior)
    if step == "draft":
        proposal = {
            "number": len(versions) + 1, "author_id": desk.actor, "created_at": event["recorded_at"],
            "quantity": prior["quantity"], "unit": prior["unit"], "terms": current,
            "amount_vnd": body.amount_vnd if body.amount_vnd is not None else current["amount_vnd"],
            "plan_digest": prior["landing_source"]["plan_digest"], "package_digest": prior["landing_digest"],
        }
        signature = digest(canonical(["rfq-quote/1", desk.store.scope, desk.cid, prior["id"], opportunity["id"], proposal]))
        version = {**proposal, "digest": signature, "approval": None}
        opportunity.update(status="draft", versions=[*versions, version])
        state["state"] = "accepted"  # Keep the historical quoted flag for funnel reporting.
        return state

    if step != "lose":
        if not latest or body.quote_digest != latest["digest"]:
            conflict("Chọn đúng bản báo giá mới nhất.")
        if not current["ready"] or current != latest["terms"] or not latest["amount_vnd"]:
            conflict("Giá hoặc tồn chưa xác minh hoặc đã đổi. Lập bản mới và duyệt lại.")
    if step == "approve":
        if opportunity["status"] != "draft" or latest["approval"] or latest["author_id"] == desk.actor:
            conflict("Cần bản nháp mới nhất và người duyệt độc lập.")
        grant = desk.active_grant(desk.actor, "business_owner")
        if not grant:
            conflict("Quyền duyệt đã thay đổi.")
        approval = {"actor": desk.actor, "grant": grant, "at": event["recorded_at"], "receipt": event["id"]}
        opportunity.update(status="approved", versions=[*versions[:-1], {**latest, "approval": approval}])
        state.update(state="quoted", quoted=True)
        return state

    if step == "win":
        if (opportunity["status"] != "approved" or prior["state"] != "quoted" or not latest["approval"]
                or desk.active_grant(latest["approval"]["actor"], "business_owner") != latest["approval"]["grant"]):
            conflict("Cần phê duyệt hiện hành trên đúng phiên bản trước khi ghi đơn.")
        opportunity.update(status="won", order_id=event["id"], order_amount_vnd=latest["amount_vnd"])
        state.update(state="ordered", ordered=True)
    else:
        opportunity.update(status="lost")
        state.update(state="rejected")
    if body.outcome_factor is not None:
        opportunity["outcome_factor"] = body.outcome_factor
    opportunity.update(reason=body.reason.strip(), closed_by=desk.actor, closed_at=event["recorded_at"])
    return state


def terms(store, plan, value):
    """Use a freshly verified advice plan after assignment, scope and consent checks.
    Availability describes the approved declaration now. It never reserves units or promises delivery.
    """
    empty = dict(ready=False, missing=["price", "stock"], amount_vnd=None, price=None, stock=None)
    src = value.get("landing_source") or {}
    if (not plan or not plan.get("claims") or not value.get("quantity") or value.get("missing")
            or (plan["plan_id"], plan["product_id"], plan["selling_unit"]) != (value["plan_id"], value["product_id"], value["unit"])
            or not plan["plan_digest"] or src.get("plan_digest") != plan["plan_digest"]
            or not plan["intake_contract_digest"] or src.get("intake_contract_digest") != plan["intake_contract_digest"]):
        return empty
    quantity = Fraction(value["quantity"])
    if quantity <= 0:
        return empty
    revision = m.KnowledgeRevision
    rows = store.db.scalars(store.query(revision).filter_by(kind="claim", visibility="public").where(
        revision.id.in_(plan["claims"]))).all()
    if len(rows) != len(plan["claims"]):
        return empty
    place = rows[0].data["assertion"]["placement"]
    if ((place.get("variant") or place["product"]) != value["product_id"]
            or any(not same_placement(place, row.data["assertion"]["placement"]) for row in rows)):
        return empty
    now = store.now()

    def resolve(category, key):
        candidates = [r for r in rows if r.data["assertion"]["category"] == category]
        if len(candidates) != 1:
            return None
        claim, = candidates
        assertion = claim.data["assertion"]
        try:
            basis = store.get(revision, assertion[key])
            if (basis.kind != key or basis.visibility != "public"
                    or any(store.summary(row, now)["state"] != "approved" for row in (claim, basis))):
                return None
            check_assertion(store, assertion, now)
            if category == "price" and assertion["quantity"] != value["quantity"]:
                check_assertion(store, {**assertion, "quantity": value["quantity"]}, now)
        except HTTPException as exc:
            if exc.status_code not in (404, 409, 422):
                raise
            return None
        notes = assertion["qualifiers"]
        if any(mask(s) != s for s in [*notes, *(assertion.get("price") or {}).get("conditions", [])]):
            return None
        ends = [r.data["valid_until"] for r in (claim, basis) if r.data.get("valid_until")]
        return basis, dict(claim_digest=claim.digest, qualifiers=notes, valid_until=min(ends, key=parse_time, default=None))

    price = amount_vnd = stock = None
    offer = resolve("price", "offer")
    if offer:
        source, meta = offer
        p = source.data["price"]
        if p["unit"] == value["unit"] and p["currency"] == "VND" and p["tax"] == "included":
            # Exact rational arithmetic. No rounding or inferred tax and no implicit per-unit basis.
            total = quantity * p["amount_minor"] / Fraction(p["basis_quantity"])
            if total.denominator == 1 and 0 < total <= 9_000_000_000_000:
                price, amount_vnd = {**p, **meta}, int(total)

    observed = resolve("availability", "availability")
    if observed:
        source, meta = observed
        data = source.data
        basis = commercial_basis(data.get("applicability"))
        linked = offer[0].data.get("availability") if offer else None
        # RFQs do not establish buyer class, payment terms or service level.
        if (data["status"] == "available" and parse_time(data["observed_at"]) <= now
                and linked in (None, source.id) and set(basis) <= {"unit", "minimum", "maximum"}
                and basis.get("unit", value["unit"]) == value["unit"]
                and ("minimum" not in basis or quantity >= Fraction(basis["minimum"]))
                and ("maximum" not in basis or quantity <= Fraction(basis["maximum"]))):
            stock = dict(**meta, status=data["status"], observed_at=data["observed_at"], applicability=basis)
    missing = [name for name, item in (("price", price), ("stock", stock)) if item is None]
    return dict(ready=not missing, missing=missing, amount_vnd=amount_vnd, price=price, stock=stock)
