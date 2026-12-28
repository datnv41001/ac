"""WF-11: review an internal JSON-LD correction, never publish it or certify a commercial offer."""
import json
import re
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field

from .business_knowledge import reader, writer
from .claim_desk import no_cache
from .input_rules import problem
from .knowledge_authority import invalid
from .knowledge_contracts import Input, Key
from .knowledge_models import KnowledgeCommand
from .knowledge_store import canonical, conflict, digest, missing, stamp
from .models import new_id
from .page_structured_data import PageCheck, clean, compare_page, router as checks
from .page_urls import address

router = APIRouter(prefix=checks.prefix + "/page-proposals", tags=["marketing catalog"], dependencies=[Depends(no_cache)])
PROPOSAL, REVIEW = "page_proposal", "page_review"
FIELDS = {"price": "price", "priceCurrency": "currency", "url": "url", "unitCode": "unit", "value": "unit"}


class Change(Input):
    sku: Annotated[str, Field(pattern=r"^[A-Z0-9][A-Z0-9._-]{0,39}$")]
    field: Literal["price", "priceCurrency", "url", "unitCode", "value"]
    value: Annotated[str, Field(min_length=1, max_length=2048)]


class Source(PageCheck):
    page_url: Annotated[str, Field(min_length=1, max_length=2048)]
    key: Key


class Proposal(Source):
    changes: Annotated[list[Change], Field(min_length=1, max_length=20)]


class Review(Source):
    expected_digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    decision: Literal["approve", "reject"]


def unambiguous(pairs):
    if len(dict(pairs)) != len(pairs):
        invalid("Duplicate JSON-LD property")
    return dict(pairs)


def corrected(blocks, changes):
    """Change only an existing scalar in one inline Offer. Never edit page text, dates or membership."""
    try:
        docs = [json.loads(block, object_pairs_hook=unambiguous, parse_int=str, parse_float=str) for block in blocks]
        if problem(docs):
            invalid("Use bounded JSON-LD with readable text")
    except (ValueError, RecursionError):
        invalid("Use readable JSON-LD")
    stack, products = list(docs), {}
    while stack:
        node = stack.pop()
        if isinstance(node, list):
            stack.extend(node)
        if not isinstance(node, dict):
            continue
        stack.extend(node.values())
        sku = clean(node.get("sku"))
        kind = node.get("@type")
        types = {clean(t).rsplit("/", 1)[-1] for t in (kind if isinstance(kind, list) else [kind])}
        if sku and types & {"Product", "ProductGroup", "IndividualProduct", "ProductModel"}:
            products[sku] = node if sku not in products else None

    for change in changes:
        sku, field, value = change.sku, change.field, change.value
        product = products.get(sku) or {}
        offer = product.get("offers") if product.get("@type") == "Product" and product.get("sku") == sku else None
        if not isinstance(offer, dict) or offer.get("@type") != "Offer" or offer.get("sku", sku) != sku or "@id" in offer or "offers" in offer:
            invalid("Choose a unique Product with a single inline Offer")
        if any(k in offer for k in ("validForMemberTier", "priceType", "lowPrice", "highPrice")):
            invalid("Only a direct selling price can be corrected")
        if field in ("price", "priceCurrency") and "priceSpecification" in offer:
            invalid("Only edit a direct price without competing price specifications")
        target = offer
        if field in ("value", "unitCode"):
            spec = offer.get("priceSpecification")
            if not isinstance(spec, dict) or spec.get("@type") != "UnitPriceSpecification" or any(k in spec for k in ("validForMemberTier", "priceType", "@id")):
                invalid("Choose a single selling UnitPriceSpecification")
            target = spec.get("referenceQuantity")
        if not isinstance(target, dict) or "@id" in target or not isinstance(target.get(field), str) or target[field] == value:
            invalid("Only replace an existing scalar value")
        if field == "url":
            if address(value) != value:
                invalid("Provide the absolute public URL visible for this SKU")
        elif not re.fullmatch({"price": r"[0-9]{1,15}(\.[0-9]{1,8})?", "priceCurrency": "[A-Z]{3}",
                               "value": r"[0-9]{1,9}(\.[0-9]{1,6})?", "unitCode": "[A-Z0-9]{1,12}"}[field], value):
            invalid("Unsupported price or unit")
        target[field] = value
    return [canonical(doc) for doc in docs]


def evidence(body, changes, s, at):
    pins = {}
    before = compare_page(body, s, at, pins=pins)
    issues = {(r["sku"], r["field"]) for r in before["mismatches"]}
    if {(c.sku, FIELDS[c.field]) for c in changes} != issues or len({(c.sku, c.field) for c in changes}) != len(changes):
        invalid("Correct exactly the fields flagged on this page")
    if any(r["problem"] != "differs" for r in before["mismatches"]):
        invalid("Resolve missing, ambiguous or expired data first")
    after = compare_page(body, s, at, revise=lambda blocks: corrected(blocks, changes))
    if after["verdict"] != "match" or after["families"] != before["families"]:
        invalid("The proposed JSON-LD must agree with the unchanged page")
    items = {i["sku"]: i for i in after["products"]}
    if not items or set(items) != set(pins) or any(v["visibility"] == "restricted" for v in pins.values()):
        invalid("Use approved public or internal catalog entries for every SKU")
    for sku, pin in pins.items():
        if pin["kind"] == "variant" and (not pin["product"] or pins.get(items[sku]["catalog"]["of"], {}).get("id") != pin["product"]):
            invalid("Show the approved parent of every variant")
    for change in changes:
        product = items[change.sku]
        if product["member_prices"] or product["reference_prices"]:
            invalid("Use a simple public selling price without conditional alternatives")
        if product["url_check"]["status"] != "match" or not {"sku", "price", "currency", FIELDS[change.field]}.issubset(product["compared"]):
            invalid("Show the SKU link and price with its currency and applicable unit")
    # Do not persist raw HTML, titles, user-defined price types or other free text.
    def snapshot(report):
        facts = []
        for item in report["products"]:
            if item["sku"] not in {c.sku for c in changes}:
                continue
            prices = {side: {k: item[side][k] for k in ("price", "currency", "unit")} for side in ("page", "structured_data")}
            for side in prices.values():
                if any(not re.fullmatch("[A-Z]{3}", c) for c in side["currency"]) or any(not re.fullmatch(r"[\w² .-]{1,32}", u) for u in side["unit"]):
                    invalid("Use simple currency and unit labels")
            facts.append(dict(sku=item["sku"], url_check=item["url_check"], **prices))
        return dict(products=facts, families=report["families"], verdict=report["verdict"], mismatches=report["mismatches"],
                    url_evidence_sha256=report["url_evidence_sha256"])

    result = dict(page_url=before["page_url"], page_sha256=before["page_sha256"], masters=pins,
                  changes=[c.model_dump() for c in changes], before=snapshot(before), after=snapshot(after))
    if problem(result) or len(canonical(result).encode()) > 128_000:
        invalid("Provide a smaller page with readable product data")
    return result


def lookup(s, operation, field, value):
    return s.db.scalar(s.query(KnowledgeCommand).filter_by(operation=operation).where(KnowledgeCommand.result[field].as_string() == value))


def proposal_for(s, proposal_id):
    proposal = lookup(s, PROPOSAL, "id", proposal_id)
    if proposal is None:
        missing()
    return proposal


@router.post("", status_code=201)
def propose(body: Proposal, s=Depends(writer)):
    def action(at):
        data = evidence(body, body.changes, s, at)
        receipt = dict(id=new_id(), author=s.actor, created_at=stamp(at), **data)
        receipt["digest"] = digest(canonical([s.scope, receipt]))
        return receipt, "internal", None

    return s.command(PROPOSAL, body, action)


@router.get("/{proposal_id}")
def detail(proposal_id: str, s=Depends(reader)):
    proposal = proposal_for(s, proposal_id)
    decision = lookup(s, REVIEW, "proposal_id", proposal_id)
    return {"proposal": proposal.result, "review": decision.result if decision else None}


@router.post("/{proposal_id}/review")
def decide(proposal_id: str, body: Review, s=Depends(writer)):
    proposal = proposal_for(s, proposal_id)
    if not s.approver or proposal.actor == s.actor:
        raise HTTPException(403, "An independent administrator must review this proposal")
    data = proposal.result

    def action(at):
        if lookup(s, REVIEW, "proposal_id", proposal_id):
            conflict("This proposal has already been decided")
        if body.expected_digest != data["digest"] or digest(body.html) != data["page_sha256"] or address(body.page_url) != data["page_url"]:
            conflict("Review the exact proposal, URL and HTML")
        if body.decision == "approve":
            try:
                current = evidence(body, [Change(**item) for item in data["changes"]], s, at)
            except HTTPException as exc:
                if exc.status_code != 422:
                    raise
                conflict("The catalog or page evidence no longer supports approval")
            if any(data[k] != v for k, v in current.items()):
                conflict("The catalog or page evidence changed")
        receipt = dict(proposal_id=proposal_id, reviewer=s.actor, reviewed_at=stamp(at), decision=body.decision, digest=data["digest"])
        return receipt, "internal", None

    return s.command(REVIEW, body, action, target=proposal_id)
