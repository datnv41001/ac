"""Read-only A2 quotation sheet. Render only the fields returned here, never a desk receipt."""
from . import rfq_permission, rfq_quotes
from .knowledge_models import KnowledgeRevision
from .knowledge_store import aware, conflict, missing, parse_time
from .rfq_solution import safe_copy
from .text_hygiene import hidden


def _sheet(version, product_name, now):
    """Pure projection from the just-verified version. Preserve the basis of the public price."""
    terms = version["terms"]
    price, stock, payment = terms["price"], terms["stock"], terms["payment"]
    limits = [part["valid_until"] for part in (price, stock, payment) if part.get("valid_until")]
    expires = min(limits, key=parse_time, default=None)
    if expires and parse_time(expires) <= aware(now):
        conflict("Căn cứ báo giá đã hết hạn. Kiểm tra lại và lập bản mới.")
    lines = [product_name, *price["conditions"], *price["qualifiers"], *stock["qualifiers"],
             payment["wording"], *payment["qualifiers"]]
    if any(not isinstance(s, str) or not s.strip() or hidden(s)["total"] for s in lines) or not safe_copy(lines):
        conflict("Thông tin công khai chưa phù hợp để in. Kiểm tra và lập bản mới.")
    # The approver may authorize a different total. Do not invent a rounded unit price.
    return {
        "notice": "Bản thử, chưa gửi khách",
        "recipient": "",
        "version": version["number"],
        "code": version["digest"][:12],
        "approved_at": version["approval"]["at"],
        "product": product_name,
        "quantity": version["quantity"],
        "unit": version["unit"],
        "price_vnd": price["amount_minor"],
        "basis_quantity": price["basis_quantity"],
        "tax": price["tax"],
        "price_conditions": list(price["conditions"]),
        "price_qualifiers": list(price["qualifiers"]),
        "source_total_vnd": terms["amount_vnd"],
        "adjustment_vnd": version["amount_vnd"] - terms["amount_vnd"],
        "total_vnd": version["amount_vnd"],
        "payment": payment["wording"],
        "payment_qualifiers": list(payment["qualifiers"]),
        "payment_limits": {k: payment["applicability"][k] for k in ("unit", "minimum", "maximum")
                           if k in payment["applicability"]},
        "stock_qualifiers": list(stock["qualifiers"]),
        "valid_until": expires,
        "fulfilment": "Chưa giữ hàng, chưa hẹn ngày giao.",
    }


def read_quote_sheet(desk, user, rfq_id, quote_digest):
    """Call on every print request with a new campaign-scoped Sales desk and the full digest the user saw."""
    if desk.role != "sales_recipient" or desk.actor != user.id:
        missing()
    state = desk.inspect()
    value = next((item["value"] for item in state["items"]
                  if item["entity"] == "leads" and item["value"]["id"] == rfq_id), None)
    if not value or value.get("assignee_id") != user.id or not desk.eligible(user.id, "sales_recipient"):
        missing()
    deal = value.get("opportunity") or {}
    versions = deal.get("versions") or []
    if deal.get("status") != "approved" or value["state"] != "quoted" or not versions:
        conflict("Chỉ in bản mới nhất đã duyệt của cơ hội còn mở. Kiểm tra lại báo giá.")
    latest = versions[-1]
    if latest.get("digest") != quote_digest:
        conflict("Bản đang xem đã thay đổi. Mở lại báo giá mới nhất.")
    if value.get("landing_source"):
        receipt = state["sources"].get(rfq_id)
        # The original form may now belong to a different brand within the same client.
        if not receipt or rfq_id in rfq_permission.stopped(desk.store, user, desk.cid, {rfq_id: receipt}, lock=True):
            conflict("Phiếu không còn quyền báo giá. Kiểm tra lại sự đồng ý của khách.")
    elif not rfq_quotes.manual(value):
        conflict("Nguồn yêu cầu chưa hợp lệ. Kiểm tra lại phiếu trước khi lập bản mới.")
    review = rfq_quotes.review(desk, value)
    if not review["can_win"]:
        if review["reason"] == "authority_changed":
            conflict("Quyền lập hoặc duyệt đã thay đổi. Kiểm tra phân công và duyệt lại bản mới.")
        conflict("Báo giá chưa đủ căn cứ. Kiểm tra lại giá, tồn kho, thanh toán và lập bản mới.")
    product = desk.store.get(KnowledgeRevision, value["product_id"])
    now = desk.store.now()
    if (product.kind not in {"product", "variant"} or product.visibility != "public"
            or desk.store.summary(product, now)["state"] != "approved"):
        conflict("Mặt hàng chưa đủ căn cứ công khai. Kiểm tra danh mục và lập bản mới.")
    return _sheet(latest, product.data.get("name"), now)
