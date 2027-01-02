"""A2. A print request must recheck the current approved quotation before returning public fields."""
from datetime import datetime, timedelta, timezone

from app.knowledge_store import Store, parse_time
from knowledge_fixtures import accepted
from test_claim_desk import reader
from test_period_report import approved
from test_quote_payment import Quotes
from test_rfq_consultation import CASE, ROUTE, SALES, stocked_facts
from test_rfq_quotes import OWNER, accept_manual, withdraw_stock
from test_sales_journey_reliability import grant, instant


def test_quote_sheet_rechecks_the_exact_version_owner_and_evidence(api, agency, monkeypatch):
    _exercise_sheet(api, agency, monkeypatch)


def check_quote_sheet_access(api, agency):
    """The tenant sweep interleaves two sessions and must not change the shared clock."""
    _exercise_sheet(api, agency, None)


def _exercise_sheet(api, agency, monkeypatch):
    owner, base, ((buyer, scope), _) = agency
    facts = stocked_facts()
    expires = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=7)
    facts[1]["offer_valid_until"] = expires.isoformat()
    root, plan = approved(api, owner, buyer, scope, CASE, fact_list=facts)
    q = Quotes(api, base, plan)
    operator, sales, alternate = (reader(api, owner, "viewer") for _ in range(3))
    for actor, role in ((owner, OWNER), (operator, ROUTE), (sales, SALES), (alternate, SALES)):
        grant(api, q.desk, owner, actor, role)

    def sheet(rid, digest, actor=sales, role=SALES):
        path = f"{q.desk}/{role}/rfqs/{rid}/quote-sheet"
        return api.get(path, headers=actor["headers"], params={"quote_digest": digest})

    def open_draft(rid):
        accept_manual(api, root, plan, owner, operator, sales, rid)
        consent = dict(channel="showroom", given_at=instant(), version="v1", evidence="Khách đồng ý nhận giá tại quầy.")
        receipt = accepted(q.post(sales, rid, "draft", 3, manual_consent=consent))
        return receipt["value"]["opportunity"]["versions"][0]["digest"]

    def sign(rid, rev, digest):
        receipt = accepted(q.post(owner, rid, "approve", rev, quote_digest=digest))
        return receipt["value"]["opportunity"]["versions"][-1]

    rid = "internal-print-case"
    first = open_draft(rid)
    assert sheet(rid, first).status_code == 409
    sign(rid, 4, first)
    assert sheet(rid, first, owner).status_code == 404
    assert sheet(rid, first, owner, OWNER).status_code == 404
    assert sheet(rid, first, alternate).status_code == 404
    assert sheet("absent-rfq", first).status_code == 404
    assert sheet(rid, first[:12]).status_code == 422
    assert accepted(sheet(rid, first))["total_vnd"] == 2_150_000

    # Replacing the draft immediately invalidates the first sheet, including after reapproval.
    draft = accepted(q.post(sales, rid, "draft", 5, amount_vnd=2_100_000))["value"]
    digest = draft["opportunity"]["versions"][-1]["digest"]
    assert sheet(rid, first).status_code == sheet(rid, digest).status_code == 409
    version = sign(rid, 6, digest)
    assert sheet(rid, first).status_code == 409
    response = sheet(rid, digest)
    assert "no-store" in response.headers["cache-control"]
    issued = accepted(response)
    terms = version["terms"]
    # Exact allow-list: never return identities, consent evidence, private documents or full digests.
    assert issued == {
        "notice": "Bản thử, chưa gửi khách", "recipient": "", "version": 2,
        "code": digest[:12], "approved_at": version["approval"]["at"], "product": CASE["product"],
        "quantity": "5", "unit": "box", "price_vnd": 430_000, "basis_quantity": "1", "tax": "included",
        "price_conditions": terms["price"]["conditions"], "price_qualifiers": terms["price"]["qualifiers"],
        "source_total_vnd": 2_150_000, "adjustment_vnd": -50_000, "total_vnd": 2_100_000,
        "payment": "Payment on confirmation", "payment_qualifiers": [], "payment_limits": {},
        "stock_qualifiers": [], "valid_until": terms["price"]["valid_until"],
        "fulfilment": "Chưa giữ hàng, chưa hẹn ngày giao.",
    }
    assert parse_time(issued["valid_until"]) == expires < parse_time(terms["stock"]["valid_until"])
    for private in (rid, owner["id"], sales["id"], digest, draft["manual_consent"]["evidence"], "PRIVATE_SYNTHETIC", "private locator"):
        assert private not in response.text

    # Simulate the exact expiry boundary after the seller has already opened the card.
    if monkeypatch is not None:
        with monkeypatch.context() as clock:
            clock.setattr(Store, "now", lambda self: expires)
            assert sheet(rid, digest).status_code == 409
    assert accepted(sheet(rid, digest)) == issued
    accepted(q.post(sales, rid, "lose", 7, reason="Khách dừng mua."))
    assert sheet(rid, digest).status_code == 409

    other = "withdraw-before-print"
    current = open_draft(other)
    sign(other, 4, current)
    assert sheet(other, digest).status_code == 409
    assert accepted(sheet(other, current))["code"] == current[:12]
    campaign, = [c for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == plan["campaign_id"]]
    withdraw_stock(api, owner, base, next(iter(scope["clients"])), campaign["brand_id"])
    stale = sheet(other, current)
    assert stale.status_code == 409 and "lập bản mới" in stale.json()["detail"]
