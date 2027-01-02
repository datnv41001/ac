"""Read-only discovery drafts. Use public evidence from the approved landing plan only."""
from decimal import Decimal
import unicodedata

from fastapi import HTTPException

from . import knowledge_models as m
from .business_intake import words
from .campaign_operations_crm import DISCRETE_UNITS
from .commercial_scope import same_placement
from .knowledge_authority import check_assertion
from .redaction import mask


def safe_copy(lines):
    for line in lines:
        if any(unicodedata.category(c) in {"Cc", "Cf"} for c in line):
            return False
        if mask(line) != line or any(s in line.casefold() for s in ("://", "www.", "@")):
            return False
    return True


def evidence(store, plan, value, candidate):
    """Verify both the pinned assertion and the quantity the salesperson would discuss."""
    price, descriptions = None, []
    now = store.now()
    try:
        for rid in plan.get("claims") or ():
            row = store.get(m.KnowledgeRevision, rid)
            if row.kind != "claim" or row.visibility != "public" or store.summary(row, now)["state"] != "approved":
                return None
            assertion = row.data["assertion"]
            check_assertion(store, assertion, now)
            category = assertion["category"]
            if category == "price":
                placement = assertion["placement"]
                if (price is not None or assertion["price"]["unit"] != value["unit"]
                        or (placement.get("variant") or placement["product"]) != value["product_id"]):
                    return None
                if candidate and Decimal(candidate) != Decimal(assertion["price"]["moq"]):
                    return None
                quantity = candidate or value.get("quantity")
                if quantity:
                    check_assertion(store, {**assertion, "quantity": quantity}, now)
                price = row
            elif category == "description":
                descriptions.append(row)
    except HTTPException as exc:
        if exc.status_code not in (404, 409, 422):
            raise
        return None
    if not price:
        return None
    placement = price.data["assertion"]["placement"]
    matches = [r for r in descriptions if same_placement(placement, r.data["assertion"]["placement"])]
    fact = None
    if len(matches) == 1:
        statement = matches[0].data["assertion"]
        notes = statement["qualifiers"]
        # A qualifier is part of the claim. Suppress the whole description if any part is unsafe.
        if safe_copy([statement["wording"], *notes]):
            fact = dict(wording=statement["wording"], qualifiers=notes, claim_digest=matches[0].digest)
    return price.digest, fact


def estimate(store, plan, value, price_digest):
    # The quotation path uses the same verified plan and exact VND calculation.
    from .rfq_quotes import terms

    if value["state"] != "accepted" or not value["sales_accepted"] or value["missing"]:
        return None
    verified = terms(store, plan, value)
    price = verified["price"]
    if not price or price["claim_digest"] != price_digest:
        return None
    conditions = list(dict.fromkeys([*price["conditions"], *price["qualifiers"]]))
    if not safe_copy(conditions):
        return None
    stock = verified["stock"]
    basis = None
    if stock and safe_copy(stock["qualifiers"]):
        basis = {key: stock[key] for key in ("claim_digest", "observed_at", "valid_until", "qualifiers")}
    return dict(amount_vnd=verified["amount_vnd"], conditions=conditions, valid_until=price["valid_until"],
                stock_verified=basis is not None, stock_basis=basis)


def draft(store, plan, value, unit):
    quantity, missing = value["quantity"], value["missing"]
    minimum = value.get("minimum_order_quantities", [])
    if len(minimum) > 1 or not safe_copy([unit]):
        return None
    candidate = None
    if "commercial_moq" in missing:
        if len(minimum) != 1 or not quantity or Decimal(quantity) >= Decimal(minimum[0]):
            return None
        candidate = minimum[0]
        if value["unit"] in DISCRETE_UNITS and Decimal(candidate) != Decimal(candidate).to_integral_value():
            return None  # Never round the published minimum to invent a different offer.
    basis = evidence(store, plan, value, candidate)
    if not basis:
        return None
    price_digest, fact = basis
    reference = None
    if candidate:
        mode = "adjust_quantity"
        script = (f"Anh/chị đang cần {quantity} {unit}. Mức đặt tối thiểu là {candidate} {unit}. "
                  f"Anh/chị muốn giữ {quantity} {unit} để tôi kiểm tra phương án khác hay cân nhắc {candidate} {unit}?")
        checks = ["Giữ số lượng đã ghi cho đến khi khách xác nhận.", "Nếu khách đổi nhu cầu, kiểm tra lại bậc giá."]
    elif missing:
        mode = "clarify"
        script = "Để kiểm tra phương án phù hợp, anh/chị có thể xác nhận thêm thông tin còn thiếu không?"
        checks = ["Ghi riêng từng thông tin khách đã xác nhận.", "Chuyển lại điều phối khi đủ dữ liệu."]
    elif value["state"] == "quoted" or (value.get("opportunity") or {}).get("versions"):
        mode = "check_quote"
        script = f"Anh/chị còn cần {quantity} {unit} theo yêu cầu trước hay muốn điều chỉnh phương án?"
        checks = ["Đối chiếu bản báo giá mới nhất, điều kiện bán và người duyệt.",
                  "Nếu nhu cầu hoặc nguồn thay đổi, lập bản mới để duyệt lại."]
    else:
        mode = "review_terms"
        script = (f"Anh/chị xác nhận giúp tôi nhu cầu {quantity} {unit}, {words(value["unit"], value.get("details"))["confirm"]}. "
                  "Tôi sẽ kiểm tra điều kiện cung ứng trước khi trình phương án.")
        reference = estimate(store, plan, value, price_digest)
        checks = [words(value["unit"], value.get("details"))["check"]]
        if value["state"] == "assigned":
            checks.append("Tiếp nhận phiếu trước khi lập báo giá.")
        elif not reference:
            checks.append("Chưa đủ căn cứ để tính tổng tiền tham khảo.")
        elif not reference["stock_verified"]:
            checks.append("Chưa xác minh tồn kho. Chỉ lập nháp cho đến khi có căn cứ.")
        else:
            checks.append("Kiểm tra lại tồn kho và trình người khác duyệt báo giá.")
    return dict(mode=mode, requested_quantity=quantity, candidate_quantity=candidate, unit_label=unit,
                script=script, checks=checks, price_claim_digest=price_digest, estimate=reference, fact=fact)
