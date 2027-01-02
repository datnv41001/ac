"""Public, brand-scoped quotation lines. The RFQ and its approved plan anchor the first line."""
from fractions import Fraction

from fastapi import HTTPException
from pydantic import ValidationError, model_validator

from .campaign_operations_contracts import Id, Money
from .campaign_operations_crm import DISCRETE_UNITS, missing_fields
from .claim_desk import display
from .commercial_scope import same_placement
from .knowledge_contracts import Amount, Input, Unit
from .knowledge_models import KnowledgeRevision as Revision
from .knowledge_store import conflict, missing
from .rfq_solution import safe_copy
from .text_hygiene import hidden


class Line(Input):
    product_id: Id
    unit: Unit
    quantity: Amount
    amount_vnd: Money | None = None

    @model_validator(mode="after")
    def valid_line(self):
        if self.unit in DISCRETE_UNITS and self.quantity != self.quantity.to_integral_value():
            raise ValueError("Đơn vị này cần số lượng nguyên.")
        if self.amount_vnd == 0:
            raise ValueError("Giá đề xuất theo dòng phải lớn hơn 0.")
        return self


def _item(store, key):
    item = store.db.scalar(store.query(Revision).filter_by(id=key, visibility="public"))
    if not item or item.kind not in {"product", "service", "variant"} or store.summary(item)["state"] != "approved":
        return None
    if item.kind == "variant":
        parent = store.db.scalar(store.query(Revision).filter_by(id=item.data["product"], kind="product", visibility="public"))
        if not parent or store.summary(parent)["state"] != "approved":
            return None
    name = item.data["name"]
    return name if safe_copy([name]) and not hidden(name)["total"] else None


def _placement(store, plan, value):
    if (not plan or not plan.get("claims") or not plan.get("plan_digest")
            or (plan["plan_id"], plan["product_id"], plan["selling_unit"]) != (value["plan_id"], value["product_id"], value["unit"])):
        return None
    rows = store.db.scalars(store.query(Revision).filter_by(kind="claim", visibility="public").where(
        Revision.id.in_(plan["claims"]))).all()
    if not rows or len(rows) != len(plan["claims"]):
        return None
    place = rows[0].data["assertion"]["placement"]
    if ((place.get("variant") or place["product"]) != value["product_id"]
            or any(not same_placement(place, row.data["assertion"]["placement"]) for row in rows)):
        return None
    return place


def _candidates(store, origin, products=None):
    """Filter public commercial claims by the RFQ context. Private sources stay behind the yes/no selector."""
    assertion = Revision.data["assertion"]
    place = assertion["placement"]
    categories = ("price", "availability", "payment") if products is not None else ("price",)
    query = store.query(Revision).filter_by(kind="claim", visibility="public").where(
        assertion["category"].as_string().in_(categories),
        *(place[key].as_string() == origin[key] for key in ("market", "locale", "channel")))
    if products is not None:
        query = query.where(place["product"].as_string().in_(products) | place["variant"].as_string().in_(products))
    # Do not resolve an ambiguous set using a truncated selection.
    rows = store.db.scalars(query.order_by(Revision.id).limit(513)).all()
    if len(rows) > 512:
        conflict("Quá nhiều căn cứ thương mại. Cần rà soát danh mục trước khi lập báo giá.")
    result = {}
    for row in rows:
        fact = row.data["assertion"]
        here = fact["placement"]
        key = here.get("variant") or here["product"]
        if products is not None and key not in products:
            continue
        expected = dict(origin, product=here["product"], variant=here.get("variant"))
        if not same_placement(here, expected):
            continue
        # Includes current authority over the exact restricted source, binding and reviewer on both databases.
        if display(store, row) is not None:
            result.setdefault(key, []).append(row)
    return result


def options(store, plan, value):
    origin = _placement(store, plan, value)
    key = value["product_id"]
    first = _item(store, key) if origin else None
    if not first:
        return []
    items = [dict(product_id=key, product=first, unit=value["unit"])]
    for item_id, rows in _candidates(store, origin).items():
        if item_id == key:
            continue
        name = _item(store, item_id)
        if not name:
            continue
        units = {r.data["assertion"]["price"]["unit"] for r in rows
                 if r.data["assertion"]["price"]["currency"] == "VND" and r.data["assertion"]["price"]["tax"] == "included"}
        items.extend(dict(product_id=item_id, product=name, unit=unit) for unit in sorted(units))
    return items[:1] + sorted(items[1:], key=lambda x: (x["product"], x["unit"], x["product_id"]))


def _applies(claim, line):
    fact = claim.data["assertion"]
    if fact["category"] == "price":
        p = fact["price"]
        return (p["unit"] == line.unit and p["currency"] == "VND" and p["tax"] == "included"
                and line.quantity >= max(Fraction(p["moq"]), Fraction(p["tier_min"]))
                and (p["tier_max"] is None or line.quantity <= Fraction(p["tier_max"])))
    limits = fact.get("applicability") or {}
    return limits.get("unit", line.unit) == line.unit


def _sum(values):
    if None in values:
        return None
    total = sum(values)
    if total > 9_000_000_000_000:
        conflict("Tổng báo giá vượt giới hạn ghi nhận của đơn hàng.")
    return total


def build(store, plan, value, requests):
    from . import rfq_quotes

    first = requests[0]
    if (first.product_id, first.unit) != (value["product_id"], value["unit"]):
        conflict("Dòng đầu phải giữ đúng mặt hàng và đơn vị của yêu cầu.")
    if len({(r.product_id, r.unit) for r in requests}) != len(requests):
        conflict("Không lặp lại cùng mặt hàng và đơn vị trong một báo giá.")
    if missing_fields(dict(value, quantity=str(first.quantity))):
        conflict("Kiểm tra lại số lượng tối thiểu của yêu cầu.")
    names = {key: _item(store, key) for key in {r.product_id for r in requests}}
    if None in names.values():
        missing()
    origin = _placement(store, plan, value) if len(requests) > 1 else None
    products = {r.product_id for r in requests[1:]}
    candidates = _candidates(store, origin, products) if origin else {}
    lines = []
    for index, line in enumerate(requests):
        quantity = format(line.quantity.normalize(), "f")
        details = dict(product_id=line.product_id, product=names[line.product_id], unit=line.unit, quantity=quantity)
        if index == 0:
            terms = rfq_quotes.terms(store, plan, dict(value, quantity=quantity))
        else:
            rows = [r for r in candidates.get(line.product_id, ()) if _applies(r, line)]
            terms = rfq_quotes.declared_terms(store, rows, details, Fraction(quantity))
        lines.append(dict(**details, amount_vnd=line.amount_vnd or terms["amount_vnd"], terms=terms))
    gaps = list(dict.fromkeys(code for line in lines for code in line["terms"]["missing"]))
    source = _sum([line["terms"]["amount_vnd"] for line in lines])
    total = _sum([line["amount_vnd"] for line in lines])
    aggregate = dict(lines[0]["terms"], ready=not gaps, missing=gaps, amount_vnd=source)
    return dict(lines=lines, terms=aggregate, amount_vnd=total)


def current(store, plan, value, latest):
    """Revalidate every line at approval, print and win. A changed or withdrawn line invalidates the version."""
    try:
        rows = latest["lines"]
        if not 1 <= len(rows) <= 50 or rows[0]["quantity"] != value["quantity"]:
            return False
        requests = [Line(**{k: row[k] for k in ("product_id", "quantity", "unit", "amount_vnd")}) for row in rows]
        fresh = build(store, plan, value, requests)
    except HTTPException as exc:
        if exc.status_code in (404, 409, 422):
            return False
        raise
    except (ValidationError, KeyError, TypeError):
        return False
    return fresh["terms"]["ready"] and all(latest[k] == fresh[k] for k in fresh)
