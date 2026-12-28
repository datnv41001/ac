"""A rendered page against its own schema.org JSON-LD, per SKU (MKT-11): name, price, currency, unit and availability, every mismatch
with both values. Variants of a product (hasVariant, isVariantOf) and components of a set (includesObject) stay two lists, and the
approved masters of the brand's catalog say which is which. Staff paste the HTML; nothing is fetched, stored or sent."""
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from decimal import Decimal
from html.parser import HTMLParser
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import ConfigDict, Field

from . import price_terms
from .business_knowledge import reader
from .catalog_identity import master_subject
from .knowledge_authority import invalid
from .knowledge_contracts import Input
from .knowledge_models import KnowledgeRevision as Row
from .page_urls import PageURLs

router = APIRouter(prefix="/api/tenants/{tenant_id}/clients/{client_id}/brands/{brand_id}/catalog", tags=["marketing catalog"])
FIELDS = ("name", "price", "currency", "unit", "availability")
VOID = set("area base br col embed hr img input link meta source track wbr".split())
UNSEEN = set("head title script style template noscript s del strike".split())
CLOSES = {"li": "li p", "tr": "td th tr p", "td": "td th p", "th": "td th p", "dt": "dt dd p", "dd": "dt dd p", "option": "option",
          **dict.fromkeys("p div section article table ul ol dl h1 h2 h3 h4 h5 h6".split(), "p")}
DOLLARS = {"USD", "AUD", "CAD", "SGD"}  # a bare $ on a page names none of them
SYMBOLS = {"₫": "VND", "đ": "VND", "đồng": "VND", "vnđ": "VND", "€": "EUR", "£": "GBP", "¥": "JPY", "฿": "THB", "us$": "USD", "a$": "AUD", "c$": "CAD", "s$": "SGD"}
MONEY = r"(?:US\$|A\$|C\$|S\$|[$₫€£¥฿]|(?:VNĐ|VND|USD|EUR|JPY|GBP|AUD|CAD|SGD|THB|đồng|đ)(?!\w))"
NUMBER = r"(?:\d{1,3}(?:[.,\u00a0\u202f]\d{3})+|\d{1,15})(?:[.,]\d{1,2})?(?!\d)"
PRICE = re.compile(rf"(?:(?<!\w)({MONEY})\s*({NUMBER})|(?<![\w.,])({NUMBER})\s*({MONEY}))(?:\s*(?:/|per\b|mỗi\b)\s*(\d+(?:[.,]\d+)?)?\s*([^\W\d_]{{1,12}}[23]?))?", re.I)
UNITS = {word: unit for unit, words in {
    "m²": "m² m2 mtk", "piece": "piece pieces pc pcs cái chiếc viên c62 h87 ea", "box": "box hộp bx", "set": "set bộ", "kg": "kg kgm", "g": "g grm gram",
    "tonne": "tonne tấn tne", "l": "l lít ltr", "m": "m mét mtr", "month": "month tháng mon", "year": "year năm ann"}.items() for word in words.split()}
STOCK = {phrase: state for state, phrases in {
    "unavailable": "không còn hàng|hết hàng|chưa có hàng|không có sẵn|cháy hàng|out of stock|not in stock|sold out|back in stock soon",
    "available": "sắp hết hàng|còn hàng|có sẵn|sẵn hàng|in stock|low stock", "preorder": "đặt trước|pre-order|preorder",
    "backorder": "backorder|back order", "discontinued": "ngừng kinh doanh|ngừng sản xuất|discontinued"}.items() for phrase in phrases.split("|")}
STOCKED = re.compile(r"(?<!\w)(?:" + "|".join(sorted(STOCK, key=len, reverse=True)) + r")(?!\w)", re.I)
STATES = {"instock": "available", "limitedavailability": "available", "onlineonly": "available", "instoreonly": "available", "outofstock": "unavailable",
          "soldout": "unavailable", "preorder": "preorder", "presale": "preorder", "backorder": "backorder", "discontinued": "discontinued"}


class PageCheck(Input):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    html: Annotated[str, Field(min_length=1, max_length=600_000)]
    page_url: Annotated[str, Field(min_length=1, max_length=2048)] | None = None


def clean(value):
    text = value[:2000] if isinstance(value, str) else ""  # one long value can be read through thousands of references
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", text)).encode("utf-8", "replace").decode().strip()[:300]


def number(value):
    return format(Decimal(value).normalize(), "f")


def measure(quantity, word):
    """A price per 1 m² reads `m²`, a price per 250 g reads `250 g`; an unknown word is compared as it is written."""
    unit = UNITS.get(word.casefold(), word.casefold())
    return unit if not unit or number(quantity) == "1" else number(quantity) + " " + unit


class Element:
    def __init__(self, parent, tag, attrs, first):
        self.parent, self.tag, self.first, self.last, self.near = parent, tag, first, first, {}
        self.depth = parent.depth + 1 if parent else 0
        style = re.sub(r"\s", "", attrs.get("style") or "").lower()
        self.hidden = bool(parent and parent.hidden) or tag in UNSEEN or "hidden" in attrs or "display:none" in style or "visibility:hidden" in style
        self.boxed = bool(parent and parent.boxed) or tag in ("article", "section", "main")
        self.sku = clean(attrs.get("data-sku"))


class Page(HTMLParser):
    """The text a visitor sees, chunk by chunk, with the element that holds it, and the raw JSON-LD blocks."""

    def __init__(self, html, urls=None):
        self.urls = urls
        super().__init__()
        self.chunks, self.blocks = [], []
        self.elements = [Element(None, "", {}, 0)]
        self.current = self.elements[0]
        try:
            self.feed(html)
            self.close()
        except AssertionError:
            invalid("The page is not readable HTML")
        while self.current:
            self.leave()

    def leave(self):
        self.current.last, self.current = len(self.chunks), self.current.parent

    def handle_starttag(self, tag, attrs):
        while self.current.tag and self.current.tag in CLOSES.get(tag, "").split():
            self.leave()
        if self.urls and tag == "base":
            for name, value in attrs:
                if name == "href":
                    self.urls.set_base(value)
        if tag in VOID:
            return
        if self.urls and tag == "a":
            names = [name for name, _ in attrs]
            if any(names.count(key) > 1 for key in ("href", "data-sku", "style")):
                invalid("A product link must have unambiguous attributes")
        attrs = dict(attrs)
        self.current = Element(self.current, tag, attrs, len(self.chunks))
        self.elements.append(self.current)
        if self.urls and tag == "a" and not self.current.hidden and "href" in attrs:
            self.urls.links.append((self.current, attrs["href"]))
        if self.current.depth > 250:
            invalid("The page is nested too deeply to compare")
        self.linked = tag == "script" and (attrs.get("type") or "").strip().lower().startswith("application/ld+json")
        if self.linked:
            self.blocks.append("")

    def handle_endtag(self, tag):
        node = self.current
        while node and node.tag != tag:
            node = node.parent
        while node and self.current is not node.parent:
            self.leave()

    def handle_data(self, data):
        if self.current.tag == "script":
            if self.linked:
                self.blocks[-1] += data
        elif not self.current.hidden and data.strip():
            self.chunks.append((unicodedata.normalize("NFC", re.sub(r"[ \t\r\n\f]+", " ", data)).strip(" "), self.current))

    def text(self, element):
        return clean(" ".join(chunk[:300] for chunk, _ in self.chunks[element.first:element.last]))


def structured(blocks, moment, urls=None):
    """Facts and relations per SKU of the JSON-LD blocks at a given moment, and what cannot be compared at all."""
    facts, relations, problems, nodes, ids, alias = {}, defaultdict(set), [], [], {}, {}
    stack, steps = [], 0

    def many(value):
        nonlocal steps
        items = value if isinstance(value, list) else [] if value is None else [value]
        steps += len(items)
        if steps > 50_000:  # references can multiply a small text into hours of work
            invalid("The structured data is too large to compare")
        return items

    for block in blocks:
        try:
            stack.append(json.loads(block, parse_float=str, parse_int=str))
        except (ValueError, RecursionError):
            problems.append(row(None, "structured_data", "invalid_json"))
    while stack:
        value = stack.pop()
        if isinstance(value, dict) and isinstance(value.get("@id"), str):
            # One node may be written in several places; where they disagree every value is kept.
            node = ids.setdefault(value["@id"], {})
            for name, new in value.items():
                old = node.get(name, new)
                node[name] = new if old == new else many(old) + many(new)
        elif isinstance(value, dict):
            nodes.append(value)
        stack.extend(value.values() if isinstance(value, dict) else value if isinstance(value, list) else [])
    nodes.extend(ids.values())

    def full(value):
        return [ids.get(v["@id"], v) if isinstance(v.get("@id"), str) else v for v in many(value) if isinstance(v, dict)]

    def key(node):
        group = clean(node.get("productGroupID"))
        return clean(node.get("sku")) or alias.get(group, group)

    def fact_of(sku):
        return facts.setdefault(sku, {"named": False, "names": set(), "offers": [], "stock": set(), "unreadable": set()})

    for node in nodes:
        if clean(node.get("sku")) and clean(node.get("productGroupID")):
            alias[clean(node["productGroupID"])] = clean(node["sku"])
    for node in nodes:
        kinds = {clean(kind).rsplit("/", 1)[-1] for kind in many(node.get("@type"))}
        if not kinds & {"Product", "ProductGroup", "IndividualProduct", "ProductModel"}:
            continue
        sku = key(node)
        if not sku:
            problems.append(row(None, "sku", "missing", [], [clean(node.get("name"))]))
            continue
        fact_of(sku)["named"] |= bool(clean(node.get("sku")))
        fact_of(sku)["names"] |= set(map(clean, many(node.get("name")))) - {""}
        if urls:
            urls.declare(sku, node, many)
        offers = full(node.get("offers"))
        for offer, around in [(o, []) for o in offers] + [(inner, [o]) for o in offers for inner in full(o.get("offers"))]:
            own = clean(offer.get("sku")) or sku  # many shops give each offer the SKU of a variant
            fact = fact_of(own)
            if urls:
                urls.declare(own, offer, many)
            if own != sku:
                fact["named"] = True
                fact["names"] |= {clean(offer.get("name"))} - {""}
            states = [clean(state).rsplit("/", 1)[-1] for state in many(offer.get("availability"))]
            fact["stock"] |= {STATES.get(state.lower(), state) for state in states} - {""}
            for good in full(offer.get("includesObject")):
                for part in full(good.get("typeOfGood")) or [{}]:
                    relations[key(part)].add(("component", own))
            offered = []
            for source in [offer, *full(offer.get("priceSpecification"))]:
                whole = source is offer
                terms = price_terms.read(source, around if whole else [*around, offer], moment, many, whole)
                bases = full(source.get("referenceQuantity"))
                basis = bases[0] if bases else {}
                size = clean(basis.get("value", "1"))
                word = clean(basis.get("unitCode")) or clean(basis.get("unitText"))
                raw_basis = source.get("referenceQuantity")
                single = len(bases) == 1 and (not isinstance(raw_basis, list) or len(raw_basis) == 1)
                valid = ("referenceQuantity" not in source or single and word) and re.fullmatch(r"[0-9]{1,9}(\.[0-9]{1,6})?", size) and Decimal(size) > 0
                unit = measure(size, word) if valid else ""
                for raw in (raw for name in ("price", "lowPrice", "highPrice") for raw in many(source.get(name))):
                    many([*terms.dates])  # every price repeats the dates of its offer in the answer
                    if not valid:
                        if terms.kind != "ignored":
                            offered.append((terms, None))
                            fact["unreadable"].add("referenceQuantity: " + (size if len(bases) == 1 and size else "?"))
                    elif re.fullmatch(r"[0-9]{1,15}(\.[0-9]{1,8})?", clean(raw)) and not re.fullmatch(r"[1-9][0-9]{0,2}\.[0-9]{3}", clean(raw)):
                        offered.append((terms, (number(clean(raw)), (clean(source.get("priceCurrency")) or clean(offer.get("priceCurrency"))).upper(), unit)))
                    elif terms.kind != "ignored":
                        offered.append((terms, None))
                        fact["unreadable"].add(price_terms.written(raw) if isinstance(raw, (dict, list)) else clean(raw) or clean(str(raw)))
            if offered:
                fact["offers"].append(offered)
        for link, child in [(sku, part) for part in map(key, full(node.get("hasVariant")))] + [
                (parent, sku) for parent in [*map(key, full(node.get("isVariantOf"))), *(alias.get(g, g) for g in map(clean, many(node.get("inProductGroupWithID"))))]]:
            relations[child].add(("variant", link))
    problems += [row(None, "relation", "component_without_sku", [], ["component of " + parent])
                 for kind, parent in sorted(relations.pop("", ())) if kind == "component"]
    for fact in facts.values():
        fact.update(price_terms.settle(fact.pop("offers")))
    return facts, {child: {pair for pair in pairs if pair[1]} for child, pairs in relations.items()}, problems


def row(sku, field, problem, page=(), declared=(), **more):
    return {"sku": sku, "field": field, "problem": problem, "page": list(page), "structured_data": list(declared), **more}


def spelled(skus):
    """SKUs are read exactly as spelled; TILE is not found inside TILE-W."""
    return re.compile(r"(?<![\w.-])(?:" + "|".join(map(re.escape, sorted(skus, key=len, reverse=True))) + r")(?![\w-]|\.\w)")


def territories(page, skus, relations):
    """The SKU every element speaks for: the only SKU in the nearest element that shows one; between several, the product the others
    belong to, else the one shown nearest to the top. A text shared by equals (a footer, a heading above a list) speaks for nobody."""
    spots, owners = {(e.sku, e) for e in page.elements if e.sku and not e.hidden}, {}
    if skus:
        pattern = spelled(skus)
        spots |= {(sku, element) for chunk, element in page.chunks for sku in pattern.findall(chunk)}
    for sku, element in spots:
        depth = element.depth
        while element and element.near.get(sku, depth + 1) > depth:
            element.near[sku] = depth
            element = element.parent
    shown = page.elements[0].near.keys()
    for element in page.elements:
        near = element.near
        if not near:
            shared = element.tag in ("nav", "footer") and not element.boxed  # a delivery fee there is not a price of the product
            owners[element] = None if shared else owners[element.parent] if element.parent else next(iter(skus)) if len(skus) == 1 else None
            continue
        families = [p for p in skus if (p in near or p not in shown) and all(p in relations.get(k, ()) for k in near if k != p)] if len(near) > 1 else []
        top = [sku for sku, depth in near.items() if depth == min(near.values())]
        owners[element] = families[0] if len(families) == 1 else top[0] if len(top) == 1 else None
    return owners, set(shown)


def visible(page, texts, elements, sku):
    """What the page shows for one SKU: the facts and every text that can be its name (its main heading if it has one)."""
    text = " ".join(texts)
    prices = set()
    for before, first, second, after, size, unit in PRICE.findall(text):
        whole, cents = re.fullmatch(r"(\d{1,3}(?:[.,\u00a0\u202f]\d{3})+|\d+)(?:[.,](\d{1,2}))?", first or second).groups()
        symbol = (before or after).casefold()
        prices.add((number(re.sub(r"\D", "", whole) + "." + (cents or "0")), SYMBOLS.get(symbol, symbol.upper()), measure((size or "1").replace(",", "."), unit)))
    mine = [e for e in elements if not e.hidden and 0 < e.last - e.first <= 40]
    heads = sorted((e for e in mine if re.fullmatch("h[1-6]", e.tag)), key=lambda e: e.tag)[:1]
    label = re.compile(r"(?:\b(?:sku|code|mã(?: sản phẩm| hàng)?)\s*[:#]?\s*)?" + spelled([sku]).pattern, re.I)
    names = set()
    for whole in map(page.text, heads or mine):
        bare = re.sub(r"^\s*\d+\s*[x×]\s", "", STOCKED.sub(" ", PRICE.sub(" ", label.sub(" ", whole))))
        names |= {whole, clean(bare).strip(" ()[]-–—:|,;·")}
    return {"names": names - {""}, "headed": bool(heads), "prices": prices, "stock": {STOCK[w.casefold()] for w in STOCKED.findall(text)}}


def compare(sku, seen, fact, *, infer_dollars=True):
    """One row per field: the values of both sides, and a mismatch unless both sides say the same."""
    shown, declared = {}, {}
    folded = {name.casefold() for name in seen["names"]}
    matched = {name for name in fact["names"] if name.casefold() in folded}
    shown["name"] = matched or (sorted(seen["names"], key=lambda name: (len(name), name))[:1] if seen["headed"] else [])
    declared["name"] = fact["names"]
    shown["availability"], declared["availability"] = seen["stock"], fact["stock"]
    # A URL-bound check must not infer currency from the very Offer being corrected.
    dollars = [p for p in fact["prices"] if p[1] in DOLLARS] if infer_dollars else []
    prices = {(amount, name, unit) for amount, currency, unit in price_terms.apart(seen["prices"], fact["prices"], fact["beside"], DOLLARS)
              for name in currency == "$" and ({p[1] for p in dollars if p[0] == amount} or {p[1] for p in dollars}) or {currency}}
    shown["price"], declared["price"] = ({p[0] for p in side} for side in (prices, fact["prices"]))
    both = shown["price"] & declared["price"]
    for place, field in ((1, "currency"), (2, "unit")):
        # A currency or a unit belongs to its amount: two prices that swapped their units do not match.
        pairs = [{(p[0] if both else "", p[place]) for p in side if p[place] and (p[0] in both or field == "currency" and not both)}
                 if prices and fact["prices"] else set() for side in (prices, fact["prices"])]
        swapped = pairs[0] != pairs[1] and {v for _, v in pairs[0]} == {v for _, v in pairs[1]}
        shown[field], declared[field] = ({f"{v} ({amount})" if swapped else v for amount, v in side} for side in pairs)
    # Equal amounts in several currencies can exchange units without changing either set above.
    # A bare Offer.price may also repeat the richer UnitPriceSpecification for the same price.
    if all(shown[k] == declared[k] for k in ("price", "currency", "unit")):
        groups = [{(a, c, u) for a, c, u in side if u} for side in (prices, fact["prices"])]
        if groups[0] != groups[1]:
            shown["unit"], declared["unit"] = ({f"{u} ({a} {c})" for a, c, u in side} for side in groups)
    shown, declared = ({f: sorted(side[f], key=Decimal if f == "price" else None) for f in FIELDS} for side in (shown, declared))
    problems = [row(sku, "price", "unreadable", [], sorted(fact["unreadable"]))] if fact["unreadable"] else []
    for field in FIELDS:
        if shown[field] != declared[field] or field == "name" and not declared[field]:
            problem = "not_in_structured_data" if not declared[field] else "differs" if shown[field] else "not_on_page"
            problems.append(row(sku, field, problem, shown[field], declared[field]))
    return shown, declared, problems


def masters(s, skus, pins=None, at=None):
    """The kind of each SKU in its newest approved catalog revision and, for a variant, the code of its product."""
    subjects, found = {master_subject("product", sku): sku for sku in skus if re.fullmatch(r"[A-Z0-9][A-Z0-9._-]{0,39}", sku)}, {}
    for entry in s.db.scalars(s.query(Row).where(Row.subject.in_(subjects)).order_by(Row.revision.desc())).all():
        if subjects[entry.subject] not in found and s.summary(entry, at)["state"] == "approved":
            product = s.db.scalar(s.query(Row).where(Row.id == entry.data["product"])) if entry.kind == "variant" else None
            if pins is not None:
                pins[subjects[entry.subject]] = s.summary(entry, at) | {"product": product.id if product else None}
            found[subjects[entry.subject]] = {"kind": entry.kind, "of": product.data.get("catalog_code") if product else None}
    return found


def related(sku, pairs, master, facts):
    """The declared relations of one SKU that the catalog contradicts or cannot confirm, by pair."""
    problems = {}
    for kind, parent in sorted(pairs):
        if master is None or master["kind"] == "variant" and master["of"] is None:
            problems[kind, parent] = "not_in_catalog"
        elif kind == "variant" and master["kind"] != "variant":
            problems[kind, parent] = "product_listed_as_variant"
        elif kind == "variant" and master["of"] != parent:
            problems[kind, parent] = "variant_of_another_product"
        elif kind == "component" and master["of"] == parent:
            problems[kind, parent] = "variant_listed_as_component"
    rows = [row(sku, "relation", problem, [], [f"{kind} of {parent}"]) for (kind, parent), problem in problems.items()]
    if master and master["of"] in facts and ("variant", master["of"]) not in pairs:
        rows.append(row(sku, "relation", "variant_not_linked", catalog=[f"variant of {master['of']}"]))
    return problems, rows


@router.post("/page-check")
def page_check(body: PageCheck, s=Depends(reader)):
    return compare_page(body, s, s.now())


def compare_page(body, s, moment, *, pins=None, revise=None):
    urls = PageURLs(body.page_url) if body.page_url is not None else None
    page = Page(body.html, urls)
    blocks = revise(page.blocks) if revise else page.blocks
    facts, relations, mismatches = structured(blocks, moment, urls)
    # A registered SKU shown on the page counts even when the structured data forgets it.
    codes = {c for chunk, _ in page.chunks for c in re.findall(r"(?<![\w.-])[A-Z0-9](?:[A-Z0-9._-]{0,38}[A-Z0-9_])?(?![\w-]|\.\w)", chunk)}
    subjects = s.db.scalars(s.query(Row).with_only_columns(Row.subject).where(Row.subject.like("cm-sku-%")).distinct())
    named = set(facts) | {e.sku for e in page.elements if e.sku and not e.hidden}
    known = named | {subject.removeprefix("cm-sku-") for subject in subjects} & codes
    if len(known) > 200:
        invalid("Compare at most 200 SKUs at a time")
    catalog = masters(s, known, pins, moment)
    known = named | set(catalog)
    parents = {sku: {p for _, p in relations.get(sku, ())} | {catalog.get(sku, {}).get("of")} - {None} for sku in known}
    owners, shown = territories(page, known, parents)
    texts, elements = defaultdict(list), defaultdict(list)
    for chunk, element in page.chunks:
        texts[owners[element]].append(chunk)
    for element, sku in owners.items():
        elements[sku].append(element)

    def remarks(sku, side):
        return [row(sku, "price", problem, [], [text], prices=amounts, checked_at=moment.isoformat()) for problem, text, amounts in facts[sku][side]]

    products, advice, families = [], [], defaultdict(lambda: {"variants": [], "components": [], "unresolved": []})
    for sku in sorted(known):
        item = {"sku": sku, "catalog": catalog.get(sku), "compared": [], "page": {}, "structured_data": {}, "reference_prices": [], "member_prices": []}
        products.append(item)
        fact = facts.get(sku)
        if not fact:
            mismatches.append(row(sku, "sku", "not_in_structured_data", [sku]))
            continue
        item.update({side: fact[side] for side in ("reference_prices", "member_prices")})
        mismatches += remarks(sku, "mismatches")
        advice += remarks(sku, "advice")
        if sku in shown or len(known) == 1 or not fact["named"] and sku in elements:
            item["page"], item["structured_data"], problems = compare(sku, visible(page, texts[sku], elements[sku], sku), fact, infer_dollars=urls is None)
            item["compared"] = ["sku"] * (sku in shown) + [f for f in FIELDS if item["page"][f] and item["structured_data"][f]]
            mismatches += problems
        if sku not in shown and (fact["named"] or any(fact.values()) and not item["compared"]):
            mismatches.append(row(sku, "sku", "not_on_page", [], [sku]))
        problems, rows = related(sku, relations.get(sku, set()), catalog.get(sku), facts)
        mismatches += rows
        for kind, parent in sorted(relations.get(sku, ())):
            families[parent]["unresolved" if (kind, parent) in problems else kind + "s"].append(sku)
    page_sha256 = hashlib.sha256(body.html.encode()).hexdigest()
    evidence = urls.report(products, mismatches, advice, row, page_sha256, page.chunks) if urls else {}
    return {**evidence, "page_sha256": page_sha256, "products": products, "mismatches": mismatches,
            "advice": advice, "price_dates": price_terms.DATE_RULE,
            "verdict": "mismatch" if mismatches else "match" if any(item["compared"] for item in products) else "nothing_to_compare",
            "families": [{"sku": sku, **families[sku]} for sku in sorted(families)]}
