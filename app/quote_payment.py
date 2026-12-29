"""Payment terms of an RFQ come from the exact policy linked by its priced offer."""
from fractions import Fraction

from fastapi import HTTPException

from . import knowledge_models as m
from .commercial_scope import CONDITION_BY_LABEL, commercial_basis, same_placement
from .knowledge_authority import check_assertion
from .knowledge_store import parse_time
from .rfq_solution import safe_copy
from .text_hygiene import hidden


def covers(basis, unit, quantity):
    # An RFQ identifies a selling unit and amount, not credit, a buyer class or a service level.
    return (set(basis) <= {"unit", "minimum", "maximum"}
            and basis.get("unit", unit) == unit
            and ("minimum" not in basis or Fraction(quantity) >= Fraction(basis["minimum"]))
            and ("maximum" not in basis or Fraction(quantity) <= Fraction(basis["maximum"])))


def safe_clause(wording, qualifiers, conditions):
    lines = [wording, *qualifiers, *conditions]
    if any(not s or not s.strip() or s.strip().casefold() == "unknown" or hidden(s)["total"] for s in lines):
        return False
    # Match only the catalog's explicit payment methods, not arbitrary prose.
    labels = {" ".join(s.split()).casefold() for s in lines}
    methods = {method for label, method in CONDITION_BY_LABEL.items() if label.casefold() in labels}
    return safe_copy(lines) and not {"prepaid", "cash_on_delivery"} <= methods


def resolve(store, offer, price, rows, quantity, now):
    """Use a public policy, preserving any explicit payment assertion pinned in the landing plan."""
    claims = [r for r in rows if r.data["assertion"]["category"] == "payment"]
    if len(claims) > 1:
        return None
    claim = claims[0] if claims else None
    try:
        policy = store.get(m.KnowledgeRevision, offer.data["policy"])
        if (policy.kind != "policy" or policy.visibility != "public"
                or store.summary(policy, now)["state"] != "approved"
                or not same_placement(policy.data["placement"], offer.data["placement"])):
            return None
        wording = policy.data.get("payment")
        basis = commercial_basis(policy.data.get("applicability"))
        if not covers(basis, price["unit"], quantity):
            return None
        # The same selector checks conflicts with overlapping policies, including
        # restricted ones. A policy-only quote has no published payment claim.
        reference = dict(category="payment", policy=policy.id, placement=offer.data["placement"],
                         wording=wording, applicability=policy.data.get("applicability"), qualifiers=[])
        if claim:
            reference = claim.data["assertion"]
            if (claim.visibility != "public" or reference["policy"] != policy.id
                    or store.summary(claim, now)["state"] != "approved"):
                return None
        notes = reference["qualifiers"]
        if not safe_clause(wording, notes, [*price["conditions"], *price["qualifiers"]]):
            return None
        check_assertion(store, reference, now)
    except HTTPException as exc:
        if exc.status_code not in (404, 409, 422):
            raise
        return None
    ends = [price["valid_until"], policy.data.get("valid_until")]
    if claim:
        ends.append(claim.data.get("valid_until"))
    return dict(wording=wording, qualifiers=notes, applicability=basis,
                policy_digest=policy.digest, claim_digest=claim.digest if claim else None,
                valid_until=min(filter(None, ends), key=parse_time, default=None))
