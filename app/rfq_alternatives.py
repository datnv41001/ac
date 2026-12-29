"""Read-only sibling variants for RFQs below the approved minimum. Never infer substitutes across products."""
from collections import defaultdict
from decimal import Decimal
from unicodedata import normalize

from fastapi import HTTPException

from . import knowledge_models as m
from .campaign_operations_crm import DISCRETE_UNITS
from .commercial_scope import same_placement
from .knowledge_authority import check_assertion, eligible
from .knowledge_store import parse_time
from .rfq_solution import safe_copy
from .text_hygiene import hidden

MAX_CLAIMS = 64


def same_family(original, candidate):
    variant = candidate.get("variant")
    return bool(variant and variant != original.get("variant") and same_placement(original | {"variant": variant}, candidate))


def minimum(price):
    return max(Decimal(price["moq"]), Decimal(price["tier_min"]))


def compatible_price(original, candidate, quantity):
    amount = Decimal(quantity)
    return (all(original[key] == candidate[key] for key in ("unit", "currency", "tax"))
            and Decimal(original["basis_quantity"]) == Decimal(candidate["basis_quantity"])
            and minimum(candidate) <= amount
            and (not candidate["tier_max"] or amount <= Decimal(candidate["tier_max"])))


def sku_key(sku):
    return normalize("NFKC", sku or "").strip().casefold()


def option(store, current, price, description, draft, now):
    terms = price.data["assertion"]
    fact = description.data["assertion"]
    quantity = draft["requested_quantity"]
    floor = minimum(terms["price"])
    if terms["price"]["unit"] in DISCRETE_UNITS and floor != floor.to_integral_value():
        return None
    # This graph is outside the landing snapshot. Recheck both complete chains with
    # the reader's own rights. Never reuse a partially traversed graph after failure.
    seen = {}
    for row in (price, description):
        eligible(store, row, now, seen)
    variant = seen[terms["placement"]["variant"]]
    offer = seen[terms["offer"]]
    if (variant.visibility != "public" or offer.visibility != "public" or variant.subject == current.subject
            or sku_key(variant.data["sku"]) == sku_key(current.data.get("sku"))
            or any(r.kind in {"source", "binding"} and r.visibility == "restricted" for r in seen.values())):
        return None
    check_assertion(store, terms, now)
    check_assertion(store, terms | {"quantity": quantity}, now)
    check_assertion(store, fact, now)
    conditions = list(dict.fromkeys([*terms["price"]["conditions"], *terms["qualifiers"]]))
    name, sku = variant.data["name"], variant.data["sku"]
    lines = [name, sku, fact["wording"], *fact["qualifiers"], *conditions]
    if not safe_copy(lines) or any(not line.strip() or hidden(line)["total"] for line in lines):
        return None
    ends = [r.data["valid_until"] for r in seen.values() if r.data.get("valid_until")]
    if not ends:
        return None
    return dict(name=name, sku=sku, quantity=quantity, minimum_quantity=format(floor, "f"),
                unit_label=draft["unit_label"], conditions=conditions, valid_until=min(ends, key=parse_time),
                price_claim_digest=price.digest,
                fact=dict(wording=fact["wording"], qualifiers=fact["qualifiers"], claim_digest=description.digest))


def alternatives(store, plan, draft):
    """Use the pinned price's exact placement. Ambiguous catalogs keep the ordinary draft."""
    rev, link = m.KnowledgeRevision, m.KnowledgeLink
    origin = store.db.scalar(store.query(rev).filter_by(kind="claim", visibility="public", digest=draft["price_claim_digest"])
                             .where(rev.id.in_(plan["claims"])))
    if not origin:
        return []
    original = origin.data["assertion"]
    place = original["placement"]
    current = store.db.scalar(store.query(rev).filter_by(visibility="public", id=place.get("variant") or place["product"]))
    if not current:
        return []
    rows = store.db.scalars(store.query(rev).filter_by(kind="claim", visibility="public")
                            .join(link, link.revision_id == rev.id)
                            .where(link.relation == "product", link.target_id == place["product"]).limit(MAX_CLAIMS + 1)).all()
    if len(rows) > MAX_CLAIMS:
        return []
    now = store.now()
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        statement = row.data["assertion"]
        category = statement["category"]
        if category not in ("description", "price") or not same_family(place, statement["placement"]):
            continue
        if category == "price" and not compatible_price(original["price"], statement["price"], draft["requested_quantity"]):
            continue
        if store.summary(row, now)["state"] == "approved":
            groups[statement["placement"]["variant"]][category].append(row)

    by_sku = defaultdict(list)
    for claims in groups.values():
        if len(claims["price"]) != 1 or len(claims["description"]) != 1:
            continue
        try:
            choice = option(store, current, claims["price"][0], claims["description"][0], draft, now)
        except HTTPException as exc:
            if exc.status_code not in (404, 409, 422):
                raise
            continue
        if choice:
            by_sku[sku_key(choice["sku"])].append(choice)
    return [items[0] for _, items in sorted(by_sku.items()) if len(items) == 1][:3]
