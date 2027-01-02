"""Internal quotations for accepted landing and manual RFQs. No delivery, reservation or billing."""
from fractions import Fraction
from typing import Literal

from fastapi import HTTPException
from pydantic import Field, ValidationError, field_validator

from . import knowledge_models as m, quote_lines, quote_payment, rfq_advice
from .commercial_scope import commercial_basis, same_placement
from .knowledge_authority import check_assertion
from .campaign_operations_contracts import AdviceDigest, Id, Money, Note, Observation, OutcomeFactor, Positive
from .input_rules import Moment
from .knowledge_contracts import Input
from .knowledge_store import aware, canonical, conflict, digest, parse_time, stamp
from .redaction import mask
from .models import new_id
from .text_hygiene import comparable


class ManualConsent(Input):
    channel: Literal["phone", "message", "showroom"]
    given_at: Moment
    evidence: Note
    version: Literal["v1"]

    @field_validator("evidence")
    @classmethod
    def safe_summary(cls, text):
        if not comparable(text).strip() or mask(text) != text:
            raise ValueError("Tóm tắt lời đồng ý, bỏ thông tin liên hệ và dữ liệu nhạy cảm.")
        return text


class RecordedConsent(ManualConsent):
    purpose: Literal["quote_request"]
    granted: Literal[True]


class Quotation(Observation):
    kind: Literal["quotation"]
    rfq_id: Id
    expected_revision: Positive
    step: Literal["draft", "approve", "win", "lose"]
    amount_vnd: Money | None = None
    quote_digest: AdviceDigest | None = None
    reason: Note | None = None
    outcome_factor: OutcomeFactor | None = None
    manual_consent: ManualConsent | None = None
    lines: list[quote_lines.Line] | None = Field(default=None, min_length=1, max_length=50)


def open_opportunity():
    return {"id": new_id(), "status": "open", "versions": [], "reason": None}


def seller_grant(desk, seller):
    grant = desk.active_grant(seller, "sales_recipient")
    if grant:
        return digest(canonical(["rfq-seller/1", desk.store.scope, desk.cid, seller, grant]))


def signature(desk, value, proposal):
    return digest(canonical(["rfq-quote/2", desk.store.scope, desk.cid, value["id"], value["opportunity"]["id"], proposal]))


def manual(value):
    # A damaged landing receipt must never be reclassified as a request typed by Sales.
    return (value.get("quote_source", "manual") == "manual"
            and not any(k in value for k in ("landing_source", "landing_digest", "intake")))


def consented(value):
    if value.get("sales_accepted") is not True or value.get("contact_purpose") != "quote_request":
        return False
    if manual(value):
        try:
            consent = RecordedConsent.model_validate(value.get("manual_consent"))
            return (value.get("quote_source") == "manual" and value["manual_consent"]["granted"] is True
                    and consent.given_at <= parse_time(value["last_event_at"]))
        except (ValidationError, ValueError, KeyError, AttributeError, TypeError):
            return False
    consent = (value.get("intake") or {}).get("consent")
    return (bool(value.get("landing_source")) and value.get("quote_source") != "manual" and "manual_consent" not in value
            and consent == {"purpose": "quote_request", "granted": True} and consent["granted"] is True)


def review(desk, value):
    """Read-only capabilities. Also run under the write lock before approval and win."""
    def result(reason, *, approve=False, win=False):
        return dict(can_approve=approve, can_win=win, reason=reason)

    deal = value.get("opportunity") or {}
    versions = deal.get("versions") or []
    seller = value.get("assignee_id")
    draft = deal.get("status") == "draft"
    if (not versions or not seller or value.get("ordered") or value.get("missing")
            or value.get("state") != ("accepted" if draft else "quoted") or deal.get("status") not in {"draft", "approved"}
            or not consented(value)):
        return result("redraft")
    latest = versions[-1]
    # A pre-upgrade version remains readable, but cannot acquire today's policy or grant retroactively.
    proposal = {k: v for k, v in latest.items() if k not in {"digest", "approval"}}
    if (not latest.get("seller_grant_digest") or latest.get("digest") != signature(desk, value, proposal)
            or latest["quantity"] != value["quantity"] or latest["unit"] != value["unit"]):
        return result("redraft")
    if manual(value):
        if (latest.get("plan_id") != value["plan_id"]
                or latest.get("manual_consent_digest") != digest(canonical(value["manual_consent"]))):
            return result("redraft")
    elif (latest["package_digest"] != value["landing_digest"]
          or latest["plan_digest"] != value["landing_source"]["plan_digest"]):
        return result("redraft")
    if latest["author_id"] != seller or seller_grant(desk, seller) != latest["seller_grant_digest"]:
        return result("authority_changed")
    approval = latest.get("approval")
    if draft:
        if approval:
            return result("redraft")
    elif (not approval or approval["actor"] == seller or not approval.get("grant")
          or desk.active_grant(approval["actor"], "business_owner") != approval["grant"]):
        return result("authority_changed")
    if not latest["terms"]["ready"] or not latest["amount_vnd"]:
        return result("missing_terms")
    # The signed PG selector permits a manager to inspect a draft only.
    # After approval only the assigned Sales user can act on the result.
    if not draft and desk.role == "business_owner":
        return result("ready")
    plan = rfq_advice.bound_plan(desk, value)
    if not plan or plan["plan_digest"] != latest["plan_digest"]:
        return result("redraft")
    if "lines" in latest:
        if not quote_lines.current(desk.store, plan, value, latest):
            return result("redraft")
    else:
        current = terms(desk.store, plan, value)
        if not current["ready"] or current != latest["terms"]:
            return result("redraft")
    if draft:
        if desk.actor == seller or desk.role != "business_owner":
            return result("independent_review")
        return result("ready", approve=True)
    return result("ready", win=desk.role == "sales_recipient" and desk.actor == seller)


def decide(desk, body, prior, event):
    """Called inside the same transaction as the original consent and revision check."""
    seller = prior.get("assignee_id")
    step = body.step
    if prior["missing"] or prior["ordered"] or prior["state"] not in {"accepted", "quoted"}:
        conflict("Cần phiếu đầy đủ đã được Sales nhận và chưa đặt hàng.")
    if body.occurred_at < parse_time(prior["last_event_at"]) or body.occurred_at > aware(desk.store.now()):
        conflict("Thời điểm xử lý cơ hội không hợp lệ.")
    if step == "approve":
        if seller == desk.actor or not desk.eligible(seller, "sales_recipient"):
            conflict("Cần người duyệt độc lập và nhân viên Sales còn quyền.")
    elif seller != desk.actor:
        conflict("Chỉ Sales đang phụ trách mới được xử lý cơ hội.")
    if body.manual_consent is not None:
        if (not manual(prior) or step != "draft" or "manual_consent" in prior
                or (prior.get("opportunity") or {}).get("versions")):
            conflict("Chỉ ghi đồng ý ở bản nháp đầu tiên của phiếu nhập tay.")
        grant = body.manual_consent
        if grant.given_at > body.occurred_at:
            conflict("Thời điểm đồng ý phải trước hoặc đúng lúc lập báo giá.")
        proof = dict(channel=grant.channel, given_at=stamp(grant.given_at), evidence=grant.evidence, version=grant.version,
                     purpose="quote_request", granted=True)
        prior = dict(prior, manual_consent=proof, quote_source="manual", last_event_at=stamp(body.occurred_at))
    if not consented(prior):
        conflict("Cần phiếu đã được Sales nhận và có sự đồng ý nhận báo giá.")
    if body.amount_vnd is not None and (step != "draft" or not body.amount_vnd):
        conflict("Chỉ đề xuất tổng tiền dương khi lập bản báo giá.")
    if body.lines is not None and (step != "draft" or body.amount_vnd is not None):
        conflict("Chỉ đề xuất giá theo từng dòng khi lập bản nháp. Hệ thống tự cộng tổng.")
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
    if step == "draft":
        pin = seller_grant(desk, seller)
        if not pin:
            conflict("Quyền lập báo giá đã thay đổi.")
        plan = rfq_advice.bound_plan(desk, prior)
        proposal = {
            "number": len(versions) + 1, "author_id": desk.actor, "seller_grant_digest": pin, "created_at": event["recorded_at"],
            "quantity": prior["quantity"], "unit": prior["unit"],
        }
        if body.lines is not None:
            proposal.update(quote_lines.build(desk.store, plan, prior, body.lines))
            proposal["previous_quantity"] = prior["quantity"]
            state["quantity"] = proposal["quantity"] = proposal["lines"][0]["quantity"]
        else:
            if latest and "lines" in latest:
                conflict("Gửi đầy đủ các dòng của bản báo giá mới.")
            current = terms(desk.store, plan, prior)
            proposal.update(terms=current, amount_vnd=body.amount_vnd if body.amount_vnd is not None else current["amount_vnd"])
        if manual(prior):
            proposal.update(plan_id=prior["plan_id"], plan_digest=plan["plan_digest"] if plan else None,
                            manual_consent_digest=digest(canonical(prior["manual_consent"])))
        else:
            proposal.update(plan_digest=prior["landing_source"]["plan_digest"], package_digest=prior["landing_digest"])
        version = {**proposal, "digest": signature(desk, state, proposal), "approval": None}
        opportunity.update(status="draft", versions=[*versions, version])
        state["state"] = "accepted"  # Keep the historical quoted flag for funnel reporting.
        return state

    if step != "lose":
        if not latest or body.quote_digest != latest["digest"]:
            conflict("Chọn đúng bản báo giá mới nhất.")
        if not review(desk, prior)["can_" + step]:
            conflict("Kiểm tra lại quyền, giá, tồn kho và điều kiện thanh toán. Cần bản hợp lệ được duyệt độc lập.")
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
    empty = dict(ready=False, missing=["price", "stock", "payment"], amount_vnd=None, price=None, stock=None, payment=None)
    src = value.get("landing_source") or {}
    if (not plan or not plan.get("claims") or not value.get("quantity") or value.get("missing")
            or (plan["plan_id"], plan["product_id"], plan["selling_unit"]) != (value["plan_id"], value["product_id"], value["unit"])
            or not plan["plan_digest"]):
        return empty
    if manual(value):
        if not consented(value):
            return empty
    elif (src.get("plan_digest") != plan["plan_digest"] or not plan["intake_contract_digest"]
          or src.get("intake_contract_digest") != plan["intake_contract_digest"]):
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
    return declared_terms(store, rows, value, quantity)


def declared_terms(store, rows, value, quantity):
    """Resolve the exact commercial declarations after verifying their placement and authority."""
    revision = m.KnowledgeRevision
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

    price = amount_vnd = stock = payment = None
    offer = resolve("price", "offer")
    if offer:
        source, meta = offer
        p = source.data["price"]
        if p["unit"] == value["unit"] and p["currency"] == "VND" and p["tax"] == "included":
            # Exact rational arithmetic. No rounding or inferred tax and no implicit per-unit basis.
            total = quantity * p["amount_minor"] / Fraction(p["basis_quantity"])
            if total.denominator == 1 and 0 < total <= 9_000_000_000_000:
                price, amount_vnd = {**p, **meta}, int(total)

    if price:
        payment = quote_payment.resolve(store, offer[0], price, rows, quantity, now)
    observed = resolve("availability", "availability")
    if observed:
        source, meta = observed
        data = source.data
        basis = commercial_basis(data.get("applicability"))
        linked = offer[0].data.get("availability") if offer else None
        # RFQs do not establish buyer class, payment terms or service level.
        if (data["status"] == "available" and parse_time(data["observed_at"]) <= now
                and linked in (None, source.id) and quote_payment.covers(basis, value["unit"], quantity)):
            stock = dict(**meta, status=data["status"], observed_at=data["observed_at"], applicability=basis)
    missing = [name for name, item in (("price", price), ("stock", stock), ("payment", payment)) if item is None]
    return dict(ready=not missing, missing=missing, amount_vnd=amount_vnd, price=price, stock=stock, payment=payment)
