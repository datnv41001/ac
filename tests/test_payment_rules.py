"""V2-M04. Check applicability and payment clauses without a database or buyer data."""
from datetime import datetime, timezone
from types import SimpleNamespace

from fastapi import HTTPException
import pytest

from app import quote_payment
from app.commercial_scope import commercial_basis
from app.quote_payment import covers, safe_clause


def test_payment_coverage_uses_inclusive_exact_quantity_and_only_known_rfq_dimensions():
    band = {"unit": "kg", "minimum": "2.125", "maximum": "2.127"}
    assert covers(commercial_basis(None), "box", "1")
    assert covers({"unit": "kg"}, "kg", "0.001")
    for amount in ("2.125", "2.126", "2.127"):
        assert covers(band, "kg", amount)
    for amount in ("2.124", "2.128"):
        assert not covers(band, "kg", amount)
    assert not covers(band, "tonne", "2.126")
    assert covers({"unit": "kg", "minimum": "0.1"}, "kg", "0.100")
    assert covers({"unit": "kg", "maximum": "0.3"}, "kg", "0.300")
    for constraint in ({"buyer": "retail"}, {"payment_type": "prepaid"}, {"service_level": "standard"},
                       {"option": "credit"}, {"unknown_axis": "other"}):
        assert not covers(commercial_basis(band | constraint), "kg", "2.126")


def test_payment_conditions_check_the_clause_and_all_qualifiers_in_both_languages():
    assert safe_clause("Payment on confirmation", [], ["Xác nhận số lượng trước khi đặt."])
    assert safe_clause("Trả trước", ["Prepaid"], ["Trả trước", "Giao hàng"])
    assert safe_clause("Cash on delivery", ["Thanh toán khi nhận hàng"], ["Delivery"])
    assert not safe_clause("TRẢ TRƯỚC", [], ["Cash on   delivery"])
    for prepaid in ("Trả trước", "Prepaid"):
        for cod in ("Thanh toán khi nhận hàng", "Cash on delivery"):
            assert not safe_clause(prepaid, [cod], [])
            assert not safe_clause(cod, [], [prepaid])
            assert not safe_clause("Payment on confirmation", [prepaid], [cod])
            assert not safe_clause("Payment on confirmation", [cod, prepaid], [])
            assert not safe_clause("Payment on confirmation", [], [prepaid, cod])


def test_payment_suppresses_the_entire_clause_when_any_line_is_unknown_or_unsafe():
    for unsafe in ("", "   ", "unknown", "UNKNOWN", "UnKnOwN", "Trả\u200b trước",
                   "Chuyển\u2060 khoản", "Trả\ufe0f trước", "Gọi 0900 000 681",
                   "test@example.invalid", "https://example.invalid/payment"):
        assert not safe_clause(unsafe, [], [])
        assert not safe_clause("Trả trước", [unsafe], [])
        assert not safe_clause("Trả trước", [], [unsafe])


@pytest.fixture
def payment(monkeypatch):
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    place = dict(product="p", variant=None, region="HN", market="m", channel="web", locale="vi-VN")
    band = dict(unit="kg", minimum="2.125", maximum="3")
    policy = SimpleNamespace(id="linked", kind="policy", state="approved", visibility="public", digest="a"*64,
                             data=dict(payment="Trả trước", applicability=band, placement=place,
                                       valid_until="2026-04-01T00:00:00Z"))
    offer = SimpleNamespace(data=dict(policy=policy.id, placement=dict(place, region="Hà Nội")))
    price = dict(unit="kg", conditions=["Prepaid"], qualifiers=[], valid_until="2026-05-01T00:00:00Z")
    reference = dict(category="payment", policy=policy.id, placement=place, wording="Trả trước",
                     applicability=band, qualifiers=["Xác nhận số lượng trước khi đặt."])
    claim = SimpleNamespace(digest="b"*64, state="approved", visibility="public",
                            data=dict(assertion=reference, valid_until="2026-04-01T01:00:00+07:00"))
    checks = []

    class Store:
        def get(self, model, key):
            assert model is quote_payment.m.KnowledgeRevision
            if key != policy.id:
                raise HTTPException(404)
            return policy

        def summary(self, row, at):
            assert at == now
            return {"state": row.state}

    store = Store()

    def check(actual, assertion, at):
        assert actual is store and at == now
        checks.append(assertion)

    monkeypatch.setattr(quote_payment, "check_assertion", check)

    def read(*rows, quantity="2.125"):
        return quote_payment.resolve(store, offer, price, rows, quantity, now)

    return SimpleNamespace(read=read, checks=checks, policy=policy, price=price, offer=offer, claim=claim)


def test_resolve_payment_keeps_exact_claim_and_earliest_expiration(payment):
    p = payment
    ref = p.claim.data["assertion"]
    assert p.read(p.claim) == dict(wording="Trả trước", qualifiers=ref["qualifiers"],
                                   applicability=ref["applicability"], policy_digest=p.policy.digest,
                                   claim_digest=p.claim.digest, valid_until=p.claim.data["valid_until"])
    assert p.checks == [ref]
    # Without a payment claim, only the linked, approved policy may supply wording.
    direct = p.read()
    assert direct["claim_digest"] is None and direct["qualifiers"] == []
    assert direct["valid_until"] == p.policy.data["valid_until"]
    assert p.checks[-1]["policy"] == p.policy.id and p.checks[-1]["category"] == "payment"
    p.price["valid_until"] = "2026-02-01T00:00:00Z"
    assert p.read(p.claim)["valid_until"] == p.price["valid_until"]


def test_resolve_payment_never_falls_back_from_ineligible_claim_or_missing_policy(payment):
    p = payment
    assert p.read(p.claim, p.claim) is None
    assert p.read(p.claim, quantity="2.124") is None
    p.claim.state = "withdrawn"
    assert p.read(p.claim) is None
    p.claim.state = "approved"
    p.claim.data["assertion"]["policy"] = "different"
    assert p.read(p.claim) is None
    p.offer.data["policy"] = "different"
    assert p.read(p.claim) is None and p.read() is None
    assert p.checks == []


def test_resolve_payment_requires_live_public_same_scope_and_safe_wording(payment):
    p = payment
    p.claim.visibility = "internal"
    assert p.read(p.claim) is None
    p.claim.visibility = "public"
    p.policy.visibility = "restricted"
    assert p.read() is None and p.read(p.claim) is None
    p.policy.visibility = "public"
    p.policy.state = "expired"
    assert p.read() is None
    p.policy.state = "approved"
    p.claim.data["assertion"]["qualifiers"] = ["Gọi 0900 000 681"]
    assert p.read(p.claim) is None
    p.price["qualifiers"] = ["Cash on delivery"]
    assert p.read() is None
    p.price["qualifiers"] = []
    p.offer.data["placement"]["region"] = "HCM"
    assert p.read() is None
    p.offer.data["placement"]["region"] = "HN"
    for text in (None, "UNKNOWN", "test@example.invalid"):
        p.policy.data["payment"] = text
        assert p.read() is None
    assert p.checks == []


@pytest.mark.parametrize("status", [404, 409, 422, 503])
def test_resolve_payment_handles_only_authority_failures(payment, monkeypatch, status):
    def disputed(store, assertion, at):
        raise HTTPException(status)

    monkeypatch.setattr(quote_payment, "check_assertion", disputed)
    if status == 503:
        with pytest.raises(HTTPException) as caught:
            payment.read(payment.claim)
        assert caught.value.status_code == status
    else:
        assert payment.read(payment.claim) is None and payment.read() is None



def test_legacy_truthy_values_are_not_consent_or_sales_acceptance():
    from app.rfq_quotes import consented

    consent = dict(purpose="quote_request", granted=True)
    value = dict(sales_accepted=True, contact_purpose="quote_request", intake=dict(consent=consent),
                 landing_source={"plan_digest": "a" * 64})
    assert consented(value)
    assert not consented({k: v for k, v in value.items() if k != "landing_source"})  # a consent without the form it came from
    for malformed in (1, "true", None, False):
        assert not consented(value | {"sales_accepted": malformed})
        assert not consented(value | {"intake": {"consent": consent | {"granted": malformed}}})
    assert not consented(value | {"intake": {}})
    assert not consented(value | {"contact_purpose": "marketing"})
