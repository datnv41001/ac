"""Competitor quotes beside our own approved price on a battlecard, compared in one unit (WF-05).

A quote carries its source, date, unit, currency and tax note. It is compared only after conversion to the unit, basis quantity and
tax of our price, by a factor written as two quantities («4 pieces are 1.44 m²»), so a third needs no rounding. Units that differ by
definition have a fixed factor; every other pair needs one that a second approver approved for this quote, and so do two boxes or two
service packages, because each may hold another amount. A comparison pins the
revision of every quote and its factor, and the approval of the battlecard pins the comparison. Nothing is switched off by a write:
each read compares the pins with the quotes and factors of today, so a changed unit or factor ends both until the quotes are
normalised and approved again. The day of a quote only flags it. An exchange rate is never assumed."""
import json
from datetime import date
from fractions import Fraction
from math import floor
from typing import Annotated, Literal, NamedTuple

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, StrictInt, model_validator
from sqlalchemy.orm import Session

from .c3_projection import numbered_claims
from .campaign_gtm import CARD, SHA256
from .campaign_planner import campaign_store, selection
from .database import get_db
from .input_rules import Day, Stored
from .knowledge_authority import eligible
from .knowledge_contracts import Amount, Currency, Input, Key, Name, Ref, Unit
from .knowledge_models import KnowledgeCommand, KnowledgeRevision, KnowledgeSnapshot
from .knowledge_store import canonical, conflict, digest, missing
from .models import User, new_id
from .price_terms import ZONE
from .security import current_user

router = APIRouter(prefix="/api/tenants/{tenant_id}/campaigns/{campaign_id}/engine/gtm", tags=["Competitor prices"])
QUOTE, FACTOR, FACTOR_OK, COMPARE, CARD_OK = "gtm_rival_quote", "gtm_unit_factor", "gtm_factor_approve", "gtm_price_compare", "gtm_card_approve"
FIXED = {("subscription_year", "subscription_month"): ("1", "12"), ("subscription_month", "subscription_year"): ("12", "1"),
         ("tonne", "kg"): ("1", "1000"), ("kg", "tonne"): ("1000", "1")}
PACKS = {"box", "service"}


class QuoteIn(Input):
    key: Key
    competitor: Name
    product: Name
    source: Annotated[str, Field(min_length=1, max_length=600), Stored]
    observed_on: Day
    amount_minor: Annotated[StrictInt, Field(ge=1, le=9_000_000_000_000_000)]
    currency: Currency
    unit: Unit
    basis_quantity: Amount
    tax: Literal["included", "excluded", "unknown"]
    tax_percent: Annotated[str, Field(pattern=r"^(100|\d{1,2}(\.\d{1,2})?)$")] | None = None
    conditions: Name | None = None

    @model_validator(mode="after")
    def rate_of_a_known_tax(self):
        if self.tax == "unknown" and self.tax_percent is not None:
            raise ValueError("A tax rate needs a price that is stated with or without that tax")
        return self


class QuoteRevision(QuoteIn):
    expected_digest: SHA256


class FactorIn(Input):
    """`quote_quantity` units of the quote are the same amount of goods as `our_quantity` units of our price."""

    key: Key
    expected_digest: SHA256
    to_unit: Unit
    quote_quantity: Amount
    our_quantity: Amount
    basis: Name


class Approval(Input):
    key: Key
    expected_digest: SHA256


class QuoteRef(Input):
    quote: Ref
    digest: SHA256


class PricesIn(Input):
    key: Key
    card_digest: SHA256
    quotes: Annotated[list[QuoteRef], Field(min_length=1, max_length=12)]
    max_age_days: Annotated[StrictInt, Field(ge=1, le=730)]
    fact: Annotated[str, Field(pattern=r"^F\d{1,3}$")] | None = None  # needed only when the approved brief holds several prices


class CardApproval(Input):
    key: Key
    card_digest: SHA256
    comparison: Ref
    comparison_digest: SHA256


class Journal(NamedTuple):
    cards: dict
    quotes: dict  # id -> revisions, oldest first
    factors: dict  # quote id -> factors with their approval, oldest first
    comparisons: dict  # card id -> comparisons, oldest first
    approvals: dict  # comparison id -> who approved it and when


def journal(store, campaign_id):
    rows = list(store.db.scalars(store.query(KnowledgeCommand).where(
        KnowledgeCommand.operation.in_((CARD, QUOTE, FACTOR, FACTOR_OK, COMPARE, CARD_OK)), KnowledgeCommand.result["campaign_id"].as_string() == campaign_id)
        .order_by(KnowledgeCommand.effective_at, KnowledgeCommand.id)))
    of = {name: [row for row in rows if row.operation == name] for name in (CARD, QUOTE, FACTOR, FACTOR_OK, COMPARE, CARD_OK)}

    def grouped(name, key):
        found = {}
        for value in sorted((row.result for row in of[name]), key=lambda value: value["revision"]):
            found.setdefault(key(value), []).append(value)
        return found

    accepted = {row.result["id"]: row.actor for row in of[FACTOR_OK]}
    factors = {quote: [{**f, "approved_by": accepted.get(f["id"])} for f in made] for quote, made in grouped(FACTOR, lambda v: v["quote"]).items()}
    return Journal({row.result["id"]: row.result for row in of[CARD]}, grouped(QUOTE, lambda v: v["id"]), factors, grouped(COMPARE, lambda v: v["card"]["id"]),
                   {row.result["comparison"]: {"actor": row.actor, "at": row.effective_at.isoformat()} for row in of[CARD_OK]})


def fixed_factor(unit, to_unit):
    if unit == to_unit and unit not in PACKS:
        return {"kind": "same_unit", "quote_quantity": "1", "our_quantity": "1"}
    if (unit, to_unit) in FIXED:
        return {"kind": "definition", **dict(zip(("quote_quantity", "our_quantity"), FIXED[unit, to_unit], strict=True))}
    return None


def factor_for(state, quote, to_unit):
    """The factor that holds now for this quote, or None. A factor belongs to one stretch of a quote with the same unit, product and seller."""
    if fixed := fixed_factor(quote["unit"], to_unit):
        return fixed
    held = [f for f in state.factors.get(quote["id"], []) if f["approved_by"] and (f["unit_since"], f["to_unit"]) == (quote["unit_since"], to_unit)]
    return {"kind": "approved", **{k: held[-1][k] for k in ("id", "digest", "quote_quantity", "our_quantity", "basis", "approved_by")}} if held else None


def normalise(quote, ours, factor):
    """What the quote asks for the basis quantity of our price, in our unit and with our tax: exact, in minor units of the currency."""
    who = quote["competitor"]
    if quote["currency"] != ours["currency"]:
        conflict(f"Another currency: the quote of {who} is in {quote['currency']} and our price in {ours['currency']}")
    price = Fraction(quote["amount_minor"]) / Fraction(quote["basis_quantity"]) * Fraction(factor["quote_quantity"]) / Fraction(factor["our_quantity"])
    if quote["tax"] == "unknown" or quote["tax"] != ours["tax"] and quote["tax_percent"] is None:
        conflict(f"State the tax of the quote of {who}, with its rate when it differs from our price")
    if quote["tax"] != ours["tax"]:
        if ours["tax"] == "unknown":
            conflict(f"Open tax: our approved price does not say whether it includes tax, and the quote of {who} does")
        rate = 1 + Fraction(quote["tax_percent"]) / 100
        price = price * rate if ours["tax"] == "included" else price / rate
    return price * Fraction(ours["basis_quantity"])


def rounded(value):
    return floor(value + Fraction(1, 2))


def compared(state, quote, ours):
    factor = factor_for(state, quote, ours["price"]["unit"])
    if factor is None:
        conflict(f"No approved factor from {quote['unit']} to {ours['price']['unit']} for the quote of {quote['competitor']}")
    price, own = normalise(quote, ours["price"], factor), ours["price"]["amount_minor"]
    tenths = rounded((price - own) / own * 1000) if own else None
    return {"quote": quote, "factor": factor, "normalised_minor": rounded(price), "exact": str(price), "difference_minor": rounded(price) - own,
            "percent": None if tenths is None else f"{'-' if tenths < 0 else ''}{abs(tenths) // 10}.{abs(tenths) % 10}",
            "verdict": "lower" if price < own else "higher" if price > own else "equal"}


def our_prices(store, card):
    """The approved prices in the manifest the card was issued from, each with its claim revision."""
    try:
        data = json.loads(store.get(KnowledgeSnapshot, card["manifest"]["id"]).canonical)
    except HTTPException:  # a reader without a right to the manifest
        return []
    return [{"fact": f["id"], "claim": claim, **{k: f[k] for k in ("wording", "qualifiers", "quantity", "price")}}
            for f, claim in zip(data["projection"]["facts"], numbered_claims(data), strict=True) if f.get("price")]


def own_price_state(store, claim, at):
    """Withdrawn as soon as the claim or anything behind it no longer holds. A reader without a right to the sources cannot tell."""
    try:
        eligible(store, store.get(KnowledgeRevision, claim), at, {})
    except HTTPException as exc:
        return "withdrawn" if exc.status_code == 409 else "unchecked"
    return "current"


def view(store, state, card, at):
    """The newest comparison of a card and whether it and its approval hold now."""
    made = state.comparisons.get(card["id"])
    if not made:
        return {"status": "none", "comparison": None, "reasons": [], "our_price": None, "approval": None}
    newest, today, reasons, lines = made[-1], at.astimezone(ZONE).date(), [], []
    for line in newest["lines"]:
        pinned = line["quote"]
        now = state.quotes[pinned["id"]][-1]
        reason = "quote_changed" if now["digest"] != pinned["digest"] else "factor_changed" if factor_for(state, now, newest["ours"]["price"]["unit"]) != line["factor"] else None
        if reason:
            reasons.append({"quote": pinned["id"], "competitor": now["competitor"], "reason": reason})
        age = (today - date.fromisoformat(pinned["observed_on"])).days
        lines.append({**line, "age_days": age, "aged": age > newest["max_age_days"]})
    own = own_price_state(store, newest["ours"]["claim"], at)
    holds, approval = not reasons and own != "withdrawn", state.approvals.get(newest["id"])
    return {"status": "outdated" if not holds else "approved" if approval else "awaiting_approval", "comparison": {**newest, "lines": lines},
            "reasons": reasons, "our_price": own, "approval": {**approval, "valid": holds} if approval else None}


def with_prices(store, campaign_id, cards):
    """Every battlecard with its price comparison as it stands now. `prices` stays outside the digest of the card."""
    state, at = journal(store, campaign_id), store.now()
    return [{**card, "prices": view(store, state, card, at)} for card in cards]


def opened(db, user, tenant_id, campaign_id):
    store = campaign_store(db, user, tenant_id, campaign_id, write=True)
    if not store.approver:
        missing()
    return store


def sealed(value):
    return {**value, "digest": digest(canonical(value))}


def current_quote(state, quote_id, expected):
    if quote_id not in state.quotes:
        missing()
    quote = state.quotes[quote_id][-1]
    if quote["digest"] != expected:
        conflict("The quote has changed; reload it")
    return quote


def current_card(state, card_id, expected):
    card = state.cards.get(card_id)
    if card is None:
        missing()
    if card["digest"] != expected:
        conflict("The battlecard differs from the one you read; reload it")
    return card


def quoted(store, campaign_id, body, at, before=None):
    values = body.model_dump(mode="json", exclude={"key", "expected_digest"})
    if body.observed_on > at.astimezone(ZONE).date():
        conflict("The quote is dated in the future")
    revision = before["revision"] + 1 if before else 1
    kept = before and all(before[k] == values[k] for k in ("unit", "product", "competitor"))
    return sealed({"id": before["id"] if before else new_id(), "campaign_id": campaign_id, "revision": revision, "unit_since": before["unit_since"] if kept else revision,
                   **values, "author": store.actor}), "internal", None


@router.get("/rival-prices")
def price_desk(tenant_id: str, campaign_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = campaign_store(db, user, tenant_id, campaign_id, write=False)
    state, at = journal(store, campaign_id), store.now()
    return {"can_decide": store.approver, "quotes": [{**made[-1], "factors": [f for f in state.factors.get(key, []) if f["unit_since"] == made[-1]["unit_since"]]} for key, made in state.quotes.items()],
            "cards": [{**{k: card[k] for k in ("id", "digest", "product", "audience", "chosen_text", "author")}, "our_prices": our_prices(store, card), "prices": view(store, state, card, at)}
                      for card in state.cards.values()]}


@router.post("/rival-quotes", status_code=201)
def record_quote(tenant_id: str, campaign_id: str, body: QuoteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = opened(db, user, tenant_id, campaign_id)
    return store.command(QUOTE, body, lambda at: quoted(store, campaign_id, body, at), target=campaign_id)


@router.post("/rival-quotes/{quote_id}/revisions", status_code=201)
def revise_quote(tenant_id: str, campaign_id: str, quote_id: str, body: QuoteRevision, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = opened(db, user, tenant_id, campaign_id)
    return store.command(QUOTE, body, lambda at: quoted(store, campaign_id, body, at, current_quote(journal(store, campaign_id), quote_id, body.expected_digest)),
                         target=[campaign_id, quote_id])


@router.post("/rival-quotes/{quote_id}/factors", status_code=201)
def propose_factor(tenant_id: str, campaign_id: str, quote_id: str, body: FactorIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = opened(db, user, tenant_id, campaign_id)

    def make(_):
        state = journal(store, campaign_id)
        quote = current_quote(state, quote_id, body.expected_digest)
        if fixed_factor(quote["unit"], body.to_unit):
            conflict("This conversion is fixed by definition and needs no factor")
        return sealed({"id": new_id(), "campaign_id": campaign_id, "quote": quote_id, "revision": len(state.factors.get(quote_id, [])) + 1, "unit_since": quote["unit_since"],
                       "from_unit": quote["unit"], **body.model_dump(mode="json", exclude={"key", "expected_digest"}), "author": store.actor}), "internal", None

    return store.command(FACTOR, body, make, target=[campaign_id, quote_id])


@router.post("/rival-factors/{factor_id}/approve")
def approve_factor(tenant_id: str, campaign_id: str, factor_id: str, body: Approval, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = opened(db, user, tenant_id, campaign_id)

    def accept(_):
        state = journal(store, campaign_id)
        factor = next((f for made in state.factors.values() for f in made if f["id"] == factor_id), None)
        if factor is None:
            missing()
        same = [f for f in state.factors[factor["quote"]] if (f["unit_since"], f["to_unit"]) == (factor["unit_since"], factor["to_unit"])]
        if factor["digest"] != body.expected_digest or factor["unit_since"] != state.quotes[factor["quote"]][-1]["unit_since"] or factor["approved_by"] or same[-1]["id"] != factor_id:
            conflict("Approve the newest open factor of the current unit; reload it")
        if factor["author"] == store.actor:
            conflict("Another approver must approve this factor")
        return {"id": factor_id, "campaign_id": campaign_id, "digest": factor["digest"]}, "internal", None

    return store.command(FACTOR_OK, body, accept, target=[campaign_id, factor_id])


@router.post("/battlecards/{card_id}/prices", status_code=201)
def compare_prices(tenant_id: str, campaign_id: str, card_id: str, body: PricesIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = opened(db, user, tenant_id, campaign_id)

    def make(_):
        state = journal(store, campaign_id)
        card = current_card(state, card_id, body.card_digest)
        if len({ref.quote for ref in body.quotes}) != len(body.quotes):
            conflict("Name each quote once")
        quotes = [current_quote(state, ref.quote, ref.digest) for ref in body.quotes]
        snap, _, _ = selection(store, campaign_id, card["manifest"]["id"], stage="operate")
        if snap.digest != card["manifest"]["digest"]:
            conflict("The approved brief of this battlecard has changed; issue a new battlecard")
        prices = [p for p in our_prices(store, card) if body.fact in (None, p["fact"])]
        if len(prices) != 1:
            conflict("Choose one approved price of ours" if prices else "The approved brief holds no such price of ours")
        return sealed({"id": new_id(), "campaign_id": campaign_id, "card": {"id": card_id, "digest": card["digest"]}, "revision": len(state.comparisons.get(card_id, [])) + 1,
                       "ours": prices[0], "max_age_days": body.max_age_days, "lines": [compared(state, quote, prices[0]) for quote in quotes],
                       "author": store.actor, "method": "price-comparison/1"}), "internal", None

    return store.command(COMPARE, body, make, target=[campaign_id, card_id])


@router.post("/battlecards/{card_id}/approve")
def approve_card(tenant_id: str, campaign_id: str, card_id: str, body: CardApproval, user: User = Depends(current_user), db: Session = Depends(get_db)):
    store = opened(db, user, tenant_id, campaign_id)

    def accept(at):
        state = journal(store, campaign_id)
        card = current_card(state, card_id, body.card_digest)
        now = view(store, state, card, at)
        newest = now["comparison"]
        if not newest or (newest["id"], newest["digest"]) != (body.comparison, body.comparison_digest) or now["status"] == "approved":
            conflict("Approve the newest open price comparison of this battlecard; reload it")
        if now["status"] != "awaiting_approval" or now["our_price"] != "current":
            conflict("The price comparison no longer holds: normalise the quotes again")
        if store.actor in (newest["author"], card["author"]):
            conflict("Another approver must approve: not the one who issued the battlecard or compared the prices")
        return {"id": card_id, "campaign_id": campaign_id, "card_digest": card["digest"], "comparison": newest["id"], "comparison_digest": newest["digest"]}, "internal", None

    return store.command(CARD_OK, body, accept, target=[campaign_id, card_id])
