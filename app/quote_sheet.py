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


def assigned_request(desk, user, rfq_id):
    """Resolve the current assignee and permissions before showing any quote information."""
    if desk.role != "sales_recipient" or desk.actor != user.id:
        missing()
    state = desk.inspect()
    value = next((item["value"] for item in state["items"]
                  if item["entity"] == "leads" and item["value"]["id"] == rfq_id), None)
    if not value or value.get("assignee_id") != user.id or not desk.eligible(user.id, "sales_recipient"):
        missing()
    if value.get("landing_source"):
        receipt = state["sources"].get(rfq_id)
        # The original form may now belong to a different brand within the same client.
        if (not receipt or not rfq_quotes.consented(value)
                or rfq_id in rfq_permission.stopped(desk.store, user, desk.cid, {rfq_id: receipt}, lock=True)):
            conflict("Phiếu không còn quyền báo giá. Kiểm tra lại sự đồng ý của khách.")
    elif not rfq_quotes.manual(value):
        conflict("Nguồn yêu cầu chưa hợp lệ. Kiểm tra lại phiếu trước khi lập bản mới.")
    return value


def read_quote_sheet(desk, user, rfq_id, quote_digest):
    """Call on every print request with a new campaign-scoped Sales desk and the full digest the user saw."""
    value = assigned_request(desk, user, rfq_id)
    deal = value.get("opportunity") or {}
    versions = deal.get("versions") or []
    if deal.get("status") != "approved" or value["state"] != "quoted" or not versions:
        conflict("Chỉ in bản mới nhất đã duyệt của cơ hội còn mở. Kiểm tra lại báo giá.")
    latest = versions[-1]
    if latest.get("digest") != quote_digest:
        conflict("Bản đang xem đã thay đổi. Mở lại báo giá mới nhất.")
    review = rfq_quotes.review(desk, value)
    if not review["can_win"]:
        if review["reason"] == "authority_changed":
            conflict("Quyền lập hoặc duyệt đã thay đổi. Kiểm tra phân công và duyệt lại bản mới.")
        conflict("Báo giá chưa đủ căn cứ. Kiểm tra lại giá, tồn kho, thanh toán và lập bản mới.")
    now = desk.store.now()
    if "lines" in latest:
        # Use the same field allow-list as single-item sheets. Never expose the signed proposal itself.
        lines = [_sheet({**latest, **line}, line["product"], now) for line in latest["lines"]]
        total = sum(line["total_vnd"] for line in lines)
        source = sum(line["source_total_vnd"] for line in lines)
        if not lines or total != latest["amount_vnd"] or source != latest["terms"]["amount_vnd"]:
            conflict("Tổng các dòng không khớp bản đã duyệt. Kiểm tra và lập bản mới.")
        metadata = {k: lines[0][k] for k in ("notice", "recipient", "version", "code", "approved_at", "fulfilment")}
        limits = [line["valid_until"] for line in lines if line["valid_until"]]
        return dict(**metadata, lines=lines, total_vnd=total, source_total_vnd=source, adjustment_vnd=total - source,
                    valid_until=min(limits, key=parse_time, default=None))
    product = desk.store.get(KnowledgeRevision, value["product_id"])
    if (product.kind not in {"product", "service", "variant"} or product.visibility != "public"
            or desk.store.summary(product, now)["state"] != "approved"):
        conflict("Mặt hàng chưa đủ căn cứ công khai. Kiểm tra danh mục và lập bản mới.")
    return _sheet(latest, product.data.get("name"), now)
