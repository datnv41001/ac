"""What a schema.org price is for, and when it holds (MKT-11): the selling price, a reference price (former, list, maximum, advertised,
invoice ...), a price for members, or one that Google ignores. Pure: no clock, no database, nothing fetched.

Rules, from Google's merchant listing guide and schema.org PriceTypeEnumeration (30.1), read 2026-12-25: a price with neither priceType nor
validForMemberTier is the active one; one specification with both is ignored; a reference price needs a selling price beside it. SalePrice is
read as a selling price. Any other type, a free text included, is a reference price: only an untyped price or SalePrice claims to sell."""
import re
import unicodedata
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import NamedTuple

TYPES = {name.casefold(): name for name in ("InvoicePrice", "ListPrice", "MSRP", "MaximumRetailPrice", "MinimumAdvertisedPrice",
                                            "RegularPrice", "SRP", "SalePrice", "StrikethroughPrice")}
# Neither standard names a default zone, so the product's own business zone is used and the answer says so.
ZONE = timezone(timedelta(hours=7))
DATE_RULE = {"time_zone": "+07:00", "rule": "A date or time without a time zone is read as Viet Nam time (+07:00). A date without a time covers "
                                            "that whole day. A date not written like 2026-12-31 or 2026-12-31T23:59+07:00 is reported, never guessed."}
DATE = re.compile(r"(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2}(?::\d{2}(?:\.\d{1,9})?)?) ?(Z|[+-]\d{2}(?::?\d{2})?)?)?", re.ASCII | re.I)


class Terms(NamedTuple):
    kind: str  # selling, reference, member or ignored
    type: str
    dates: frozenset  # of (problem, the date as written)
    base: bool  # a reference price may stand beside this one

    @property
    def current(self):
        return all(problem == "date_unreadable" for problem, _ in self.dates)


def written(value):
    if isinstance(value, dict):
        value = value.get("@id") or value.get("@value") or value.get("name")
    if not isinstance(value, str):
        return "(not a text)"
    # Cut first: one long value can be read through thousands of references.
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", value[:300])).encode("utf-8", "replace").decode().strip()


def price_type(value):
    text = written(value)
    return TYPES.get(re.split(r"[/#:]", text.rstrip("/"))[-1].casefold(), text)


def covers(text):
    """The first and the last moment of a date as written; None when it cannot be read."""
    parts = DATE.fullmatch(text)
    try:
        start = datetime.fromisoformat(f"{parts[1]}T{parts[2] or '00:00'}{(parts[3] or '').upper()}") if parts else None
    except ValueError:
        return None
    if start is None:
        return None
    start = start if start.tzinfo else start.replace(tzinfo=ZONE)
    return start, start if parts[2] else start.replace(hour=23, minute=59, second=59, microsecond=999999)


def read(source, around, moment, many, whole=False):
    """The terms of one Offer (whole) or price specification. The dates and the member tier of the offers around it hold for it too.
    Every value goes through `many`, the caller's counter, because references can multiply them."""
    dates = set()
    for node in (*around, source):
        for name in ("validFrom", "validThrough", "priceValidUntil"):
            for text in map(written, many(node.get(name))):
                span = covers(text)
                if span is None:
                    dates.add(("date_unreadable", text))
                elif name == "validFrom" and moment < span[0]:
                    dates.add(("price_not_yet_valid", text))
                elif name != "validFrom" and moment > span[1]:
                    dates.add(("price_expired", text))
    types = {price_type(value) for value in many(source.get("priceType"))} - {""}
    own = any(many(source.get("validForMemberTier")))
    inherited = any([any(many(node.get("validForMemberTier"))) for node in around])
    other = types - {"SalePrice"}
    kind = "ignored" if types and own else "reference" if other else "member" if own or inherited else "selling"
    return Terms(kind, min(other or types, default=""), frozenset(dates), kind == "selling" or kind == "member" and (whole or inherited))


def settle(offers):
    """The prices of one SKU by their use. `offers` holds, per offer, pairs of terms and (amount, currency, unit), or None for an amount
    nobody can read. Remarks are (problem, value as written): amounts; what does not make the page wrong is advice."""
    current, outside, reference, member, beside, stale = set(), set(), set(), set(), set(), set()
    mismatches, advice = defaultdict(set), defaultdict(set)
    for prices in offers:
        sells = any(terms.kind == "selling" and terms.current and price for terms, price in prices)
        based = any(terms.base for terms, _ in prices)
        for terms, price in prices:
            amount = {price[0]} if price else set()
            if terms.kind == "ignored":
                advice["type_and_member_tier_ignored", terms.type] |= amount
                continue
            for problem, text in terms.dates:
                # A planned or ended sale beside the price of today is no fault of the page.
                (advice if sells and problem != "date_unreadable" else mismatches)[problem, text].update(amount)
            if terms.kind == "reference" and not based:
                mismatches["reference_price_without_selling_price", terms.type] |= amount
            if terms.kind == "selling" and terms.type:
                advice["sale_price_needs_no_type", terms.type] |= amount
            if price and terms.kind == "selling":
                (current if terms.current else outside).add(price)
            elif price:
                (reference if terms.kind == "reference" else member).add((terms.type or "member", *price[:2]))
                (beside if terms.current else stale).add(price)
    lists = ([dict(zip(("type", "amount", "currency"), entry)) for entry in sorted(side, key=lambda e: (e[0], Decimal(e[1]), e[2]))] for side in (reference, member))
    # When no price holds today the ones outside their dates are compared, so the answer is about the dates and not about a missing price.
    return {"prices": current or outside, "beside": beside if current else beside | stale, "reference_prices": next(lists), "member_prices": next(lists),
            "mismatches": remarks(mismatches), "advice": remarks(advice)}


def remarks(found):
    return [(problem, text, sorted(amounts, key=Decimal)) for (problem, text), amounts in sorted(found.items())]


def apart(shown, selling, beside, dollars):
    """The prices of the page without the reference and member prices it also shows. A page that shows nothing else keeps them: then one
    of them stands where the selling price should be."""
    # An unwritten currency or unit fits any; looked up, because both sides can be long. None stands for a page that names no unit.
    known = beside | {(amount, currency, None) for amount, currency, _ in beside}

    def listed(amount, currency, unit):
        return any((amount, c, u) in known for c in ("", currency, *(dollars if currency == "$" else ())) for u in ((unit, "") if unit else (None,)))

    amounts = {price[0] for price in selling}
    return {p for p in shown if p[0] in amounts or not listed(*p)} or shown
