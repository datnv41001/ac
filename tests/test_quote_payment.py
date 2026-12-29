"""V2-M04. Pin payment and authority to the exact quotation under live campaign grants."""
import re
from uuid import uuid4

import pytest

from app import c3_assets
from c3_fixtures import withdraw
from knowledge_fixtures import accepted, revision
from test_channel_editions import commission, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG, pool as pool_fixture
from test_rfq_consultation import ROUTE, SALES, stocked_facts
from test_rfq_quotes import OWNER, quote_journey, sqlite_quotes
from test_sales_journey_reliability import grant, transition
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture


def payment_policy(api, owner, base, inquiry):
    """Read the policy via the pinned price offer, never by a loose product or market match."""
    src = inquiry["value"]["landing_source"]
    path = base + "/clients/" + src["client_id"] + "/brands/" + src["brand_id"] + "/knowledge"

    def get(suffix):
        return accepted(api.get(path + "/revisions" + suffix, headers=owner["headers"]))

    price, = [row for row in get("?kind=claim") if row["subject"] == "fact-1"]
    offer = get("/" + get("/" + price["id"])["data"]["assertion"]["offer"])
    policy = get("/" + offer["data"]["policy"])
    assert policy["subject"] == "terms-1" and policy["state"] == "approved"
    return {"path": path, "policy": policy}


def conflict_policy(api, owner, base, inquiry, region=None):
    selected = payment_policy(api, owner, base, inquiry)
    placement = selected["policy"]["data"]["placement"].copy()
    if region:
        placement["region"] = region
    row = revision(api, owner, selected["path"], "other-payment-" + uuid4().hex, "policy",
                   {"placement": placement, "payment": "Trả trước"}, visibility="restricted")
    return {"path": selected["path"], "policy": row}


class Quotes:
    def __init__(self, api, base, plan):
        self.api, self.plan = api, plan
        self.desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"

    def post(self, actor, rid, step, rev, **fields):
        data = transition(self.plan["id"], rid, step, rev, kind="quotation", **fields)
        role = OWNER if step == "approve" else SALES
        return self.api.post(f"{self.desk}/{role}/decisions", headers=actor["headers"], json=data)

    def draft(self, sales, rid, rev):
        recorded = accepted(self.post(sales, rid, "draft", rev))
        assert "quote_review" not in recorded and "quote_review" not in recorded["value"]
        return recorded["value"]["opportunity"]["versions"][-1]

    def items(self, actor, role):
        response = self.api.get(f"{self.desk}/{role}/inbox", headers=actor["headers"])
        assert "no-store" in response.headers["cache-control"]
        return {i["value"]["id"]: i for i in accepted(response)["items"] if i["entity"] == "leads"}

    def check(self, actor, role, rid, reason, approve=False, win=False):
        assert self.items(actor, role)[rid]["quote_review"] == {
            "can_approve": approve, "can_win": win, "reason": reason}

    def toggle(self, owner, subject, role, rev, enabled):
        return accepted(self.api.post(self.desk + "/grants", headers=owner["headers"], json={
            "key": uuid4().hex, "role": role, "subject": subject["id"], "expected_revision": rev, "enabled": enabled}))


def check_payment(api, owner, operator, sales, alternate, base, plan, first, second):
    q = Quotes(api, base, plan)
    a, b = first["entity_id"], second["entity_id"]
    pinned = payment_policy(api, owner, base, first)
    # An unrelated region is neither a source nor a conflict for these quotations.
    conflict_policy(api, owner, base, first, "HCM")
    assert q.post(sales, a, "draft", 3, payment="Trả trước").status_code == 422
    assert "quote_review" not in q.items(sales, SALES)[a]
    v1, pending = q.draft(sales, a, 3), q.draft(sales, b, 3)
    assert re.fullmatch("[0-9a-f]{64}", v1["seller_grant_digest"])
    assert v1["terms"]["payment"] == pending["terms"]["payment"] == {
        "wording": "Payment on confirmation", "policy_digest": pinned["policy"]["digest"],
        "claim_digest": None, "qualifiers": [], "applicability": {}, "valid_until": None}
    assert v1["terms"]["ready"] and v1["amount_vnd"] == 2_150_000
    q.check(owner, OWNER, a, "ready", approve=True)
    q.check(sales, SALES, a, "independent_review")
    assert not q.items(alternate, SALES)
    marketing = q.items(operator, ROUTE)
    assert all("quote_review" not in row and "opportunity" not in row["value"] for row in marketing.values())
    assert "Payment on confirmation" not in str(marketing)
    grant(api, q.desk, owner, sales, OWNER)
    assert not q.items(sales, OWNER)[a]["quote_review"]["can_approve"]
    assert q.post(sales, a, "approve", 4, quote_digest=v1["digest"]).status_code == 409
    assert q.post(owner, a, "approve", 4, quote_digest=pending["digest"]).status_code == 409
    accepted(q.post(owner, a, "approve", 4, quote_digest=v1["digest"]))
    q.check(sales, SALES, a, "ready", win=True)
    q.check(owner, OWNER, a, "ready")

    def win():
        return q.post(sales, a, "win", 5, quote_digest=v1["digest"], reason="Khách xác nhận đơn.")

    # The conflict is restricted. It must block both a pending approval and a previously approved win.
    other = conflict_policy(api, owner, base, second)
    q.check(sales, SALES, a, "redraft")
    q.check(owner, OWNER, b, "redraft")
    assert win().status_code == 409
    assert q.post(owner, b, "approve", 4, quote_digest=pending["digest"]).status_code == 409
    blocked = q.draft(sales, b, 4)
    assert blocked["terms"]["payment"] is None and blocked["terms"]["missing"] == ["payment"]
    assert not blocked["terms"]["ready"] and blocked["terms"]["amount_vnd"] == 2_150_000
    q.check(owner, OWNER, b, "missing_terms")
    assert q.post(owner, b, "approve", 5, quote_digest=blocked["digest"]).status_code == 409
    visible = q.items(sales, SALES)
    assert "Trả trước" not in str(visible) and other["policy"]["id"] not in str(visible)
    assert visible[b]["value"]["opportunity"]["versions"] == [pending, blocked]
    accepted(withdraw(api, owner, other, other["policy"]))
    fresh = q.draft(sales, b, 5)
    assert fresh["terms"]["payment"] == v1["terms"]["payment"]
    q.check(owner, OWNER, b, "ready", approve=True)
    accepted(withdraw(api, owner, pinned, pinned["policy"]))
    assert win().status_code == 409
    assert q.post(owner, b, "approve", 6, quote_digest=fresh["digest"]).status_code == 409
    assert not q.items(sales, SALES)[a]["quote_review"]["can_win"]
    assert not q.items(owner, OWNER)[b]["quote_review"]["can_approve"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_quotation_uses_only_live_payment_from_the_priced_offer_sqlite(api, workforce, monkeypatch):
    sqlite_quotes(api, workforce, monkeypatch, check_payment)


@PG
def test_quotation_uses_only_live_payment_from_the_priced_offer_postgres(pool):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snap, *_: plan.update(commission(api, base, owner, campaign, snap)))
    quote_journey(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), check_payment)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_seller_and_reviewer_grants_cannot_be_reused_after_reappointment(api, workforce, monkeypatch):
    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        q = Quotes(api, base, plan)
        a, b = first["entity_id"], second["entity_id"]
        approved, pending = q.draft(sales, a, 3), q.draft(sales, b, 3)
        accepted(q.post(owner, a, "approve", 4, quote_digest=approved["digest"]))
        q.toggle(owner, sales, SALES, 1, False)
        q.check(owner, OWNER, b, "authority_changed")
        q.toggle(owner, sales, SALES, 2, True)
        q.check(owner, OWNER, b, "authority_changed")
        q.check(sales, SALES, a, "authority_changed")
        assert q.post(owner, b, "approve", 4, quote_digest=pending["digest"]).status_code == 409
        assert q.post(sales, a, "win", 5, quote_digest=approved["digest"], reason="Đã xác nhận.").status_code == 409
        fresh = q.draft(sales, a, 5)
        assert fresh["seller_grant_digest"] != approved["seller_grant_digest"]
        accepted(q.post(owner, a, "approve", 6, quote_digest=fresh["digest"]))
        q.check(sales, SALES, a, "ready", win=True)
        for rev, enabled in ((1, False), (2, True)):
            q.toggle(owner, owner, OWNER, rev, enabled)
            q.check(sales, SALES, a, "authority_changed")
            assert q.post(sales, a, "win", 7, quote_digest=fresh["digest"], reason="Khách đồng ý.").status_code == 409
        final = q.draft(sales, a, 7)
        accepted(q.post(owner, a, "approve", 8, quote_digest=final["digest"]))
        won = accepted(q.post(sales, a, "win", 9, quote_digest=final["digest"], reason="Khách đồng ý."))
        assert won["value"]["ordered"] and "quote_review" not in q.items(sales, SALES)[a]

    sqlite_quotes(api, workforce, monkeypatch, inspect)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("change", [
    {"payment": None, "warranty": "12 tháng"},
    {"payment": "Liên hệ 0900 000 681"},
    {"applicability": {"unit": "box", "minimum": "6"}},
])
def test_unsupported_payment_keeps_price_and_stock_as_draft_only(api, workforce, monkeypatch, change):
    def seed(client, actor, path, subject, kind, data, **kwargs):
        # Change only the input declaration. Use the real approval, manifest and rendering APIs.
        if subject == "terms-1":
            data = {**data, **change}
        return revision(client, actor, path, subject, kind, data, **kwargs)

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        q = Quotes(api, base, plan)
        rid = first["entity_id"]
        version = q.draft(sales, rid, 3)
        terms = version["terms"]
        assert terms["price"] and terms["stock"] and terms["payment"] is None
        assert not terms["ready"] and terms["missing"] == ["payment"]
        assert "0900 000 681" not in str(version)
        q.check(owner, OWNER, rid, "missing_terms")
        assert q.post(owner, rid, "approve", 4, quote_digest=version["digest"]).status_code == 409

    monkeypatch.setattr("c3_fixtures.revision", seed)
    sqlite_quotes(api, workforce, monkeypatch, inspect)
