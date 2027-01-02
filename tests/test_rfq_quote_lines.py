"""A3a. Every product on a quotation needs its own current commercial evidence."""
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.knowledge_contracts import price_wording
from app.rfq_quotes import Quotation
from c3_fixtures import withdraw
from knowledge_fixtures import accepted, revision
from test_claim_desk import reader
from test_period_report import approved
from test_quote_payment import Quotes
from test_rfq_consultation import CASE, ROUTE, SALES, stocked_facts
from test_rfq_quotes import OWNER, accept_manual
from test_sales_journey_reliability import grant, instant, transition


def add_product(api, owner, base, plan, *, sku, name, price, variant=False, unit="box"):
    """Create a separately approved public price, policy and availability in the same market."""
    scope = plan["scope"]
    path = f"{base}/clients/{scope['client_id']}/brands/{scope['brand_id']}/knowledge"
    claims = accepted(api.get(path + "/revisions?kind=claim", headers=owner["headers"]))
    primary, = [r for r in claims if r["subject"] == "fact-1"]
    fact = accepted(api.get(path + "/revisions/" + primary["id"], headers=owner["headers"]))
    placement = fact["data"]["assertion"]["placement"].copy()
    assert placement["product"] == plan["product_id"]

    def make(kind, data, suffix=""):
        return revision(api, owner, path, f"line-{sku}-{kind}{suffix}", kind, data)

    item = make("variant", dict(product=plan["product_id"], name=name, sku=sku)) if variant else make("product", dict(name=name, sku=sku))
    placement["variant" if variant else "product"] = item["id"]
    policy = make("policy", dict(placement=placement, payment="Trả trước"))
    pricing = dict(amount_minor=price, currency="VND", unit=unit, basis_quantity="1", tax="included",
                   moq="1", tier_min="1", conditions=["Trả trước"])
    offer = make("offer", dict(placement=placement, policy=policy["id"], price=pricing, valid_until="2095-01-01T00:00:00Z"))
    stock = make("availability", dict(placement=placement, status="available", observed_at="2020-01-01T00:00:00Z",
                                      valid_until="2097-01-01T00:00:00Z"))

    def support(category, wording, qualifiers, **fields):
        statement = dict(placement=placement, category=category, wording=wording, qualifiers=qualifiers, **fields)
        source = make("source", dict(publisher="Synthetic supplier", document="Internal source", valid_until="2099-01-01T00:00:00Z",
                                     entries=[dict(locator="source locator", excerpt="internal excerpt", assertion=statement)]), category)
        binding = make("binding", dict(source=source["id"], locator="source locator", assertion=statement), category)
        make("claim", dict(binding=binding["id"], assertion=statement), category)
        return source

    source = support("price", price_wording(pricing), ["Trả trước"], offer=offer["id"], price=pricing, quantity="1")
    support("availability", "available", [], availability=stock["id"])
    return dict(product_id=item["id"], product=name, unit=unit, source=source, path=path)


def test_quote_line_limits():
    cmd = transition("plan", "rfq", "draft", 3, kind="quotation")
    rows = [dict(product_id=uuid4().hex, unit="kg", quantity="1.125") for _ in range(51)]
    for n in (1, 50):
        assert len(Quotation.model_validate(cmd | {"lines": rows[:n]}).lines) == n
    for invalid in ([], rows, [rows[0] | {"quantity": "1.2345"}], [rows[0] | {"unit": "box"}],
                    [rows[0] | {"quantity": "0"}], [rows[0] | {"amount_vnd": 0}]):
        with pytest.raises(ValidationError):
            Quotation.model_validate(cmd | {"lines": invalid})


def test_three_line_quote_requires_current_scoped_evidence(api, agency):
    owner, base, ((buyer, scope), _) = agency
    root, plan = approved(api, owner, buyer, scope, CASE, fact_list=stocked_facts())
    q = Quotes(api, base, plan)
    operator, sales, alternate = (reader(api, owner, "viewer") for _ in range(3))
    for actor, role in ((owner, OWNER), (operator, ROUTE), (sales, SALES), (alternate, SALES)):
        grant(api, q.desk, owner, actor, role)
    a, b = "three-items", "expired-line"
    for rid in (a, b):
        accept_manual(api, root, plan, owner, operator, sales, rid)

    def items(actor, rid=a):
        return api.get(f"{q.desk}/{SALES}/rfqs/{rid}/quote-items", headers=actor["headers"])

    def sheet(rid, digest):
        return api.get(f"{q.desk}/{SALES}/rfqs/{rid}/quote-sheet", headers=sales["headers"], params={"quote_digest": digest})

    def sign(rid, rev, digest):
        return q.post(owner, rid, "approve", rev, quote_digest=digest)

    def win(rid, rev, digest):
        return q.post(sales, rid, "win", rev, quote_digest=digest, reason="Khách nhận đủ ba dòng.")

    extra = add_product(api, owner, base, plan, sku="EXTRA", name="Keo dán", price=100_000)
    variant = add_product(api, owner, base, plan, sku="VAR", name="Tấm nhỏ", price=150_000, variant=True)
    sibling, = scope["brands"] - {plan["scope"]["brand_id"]}
    foreign_path = f"{base}/clients/{plan['scope']['client_id']}/brands/{sibling}/knowledge"
    foreign = revision(api, owner, foreign_path, "other-item", "product", {"name": "Hàng nhãn khác", "sku": "OTHER"})
    assert items(owner).status_code == items(alternate).status_code == items(sales, "unknown-rfq").status_code == 404
    picker = items(sales)
    assert "no-store" in picker.headers["cache-control"]
    choices = accepted(picker)["items"]
    assert choices[0] == dict(product_id=plan["product_id"], product=CASE["product"], unit="box")
    assert len(choices) == 3 and all(set(i) == {"product_id", "product", "unit"} for i in choices)
    assert {i["product_id"] for i in choices[1:]} == {extra["product_id"], variant["product_id"]}

    consent = dict(channel="phone", given_at=instant(), version="v1", evidence="Đồng ý nhận giá theo danh sách.")
    old = accepted(q.post(sales, a, "draft", 3, manual_consent=consent))["value"]["opportunity"]["versions"][0]
    assert "lines" not in old and old["quantity"] == "5"
    previous = accepted(sign(a, 4, old["digest"]))["value"]["opportunity"]["versions"][0]
    assert previous["digest"] == old["digest"]
    assert "lines" not in accepted(sheet(a, old["digest"]))

    first = dict(product_id=plan["product_id"], unit="box", quantity="6")
    second = dict(product_id=extra["product_id"], unit="box", quantity="2")
    third = dict(product_id=variant["product_id"], unit="box", quantity="3", amount_vnd=425_000)
    rows = [first, second, third]
    for invalid in ([first, first], [second, first], [first | {"quantity": "4"}]):
        assert q.post(sales, a, "draft", 5, lines=invalid).status_code == 409
    assert q.post(sales, a, "draft", 5, lines=[first, second | {"product_id": foreign["id"]}]).status_code == 404
    assert q.post(sales, a, "draft", 5, lines=rows, amount_vnd=1).status_code == 409
    assert q.post(sales, a, "draft", 5, lines=[first] * 51).status_code == 422

    one = accepted(q.post(sales, a, "draft", 5, lines=[first]))["value"]
    historic, single = one["opportunity"]["versions"]
    assert historic == previous and len(single["lines"]) == 1
    assert (single["previous_quantity"], single["quantity"], one["quantity"]) == ("5", "6", "6")
    assert single["amount_vnd"] == 2_580_000
    assert sheet(a, previous["digest"]).status_code == 409
    draft = accepted(q.post(sales, a, "draft", 6, lines=rows))["value"]
    version = draft["opportunity"]["versions"][-1]
    assert version["terms"]["ready"] and version["terms"]["amount_vnd"] == 3_230_000
    assert version["amount_vnd"] == 3_205_000
    assert [r["amount_vnd"] for r in version["lines"]] == [2_580_000, 200_000, 425_000]
    for part, field in (("price", "claim_digest"), ("stock", "claim_digest"), ("payment", "policy_digest")):
        assert len({r["terms"][part][field] for r in version["lines"]}) == 3
    accepted(sign(a, 7, version["digest"]))
    printable = accepted(sheet(a, version["digest"]))
    assert printable["total_vnd"] == 3_205_000 and printable["adjustment_vnd"] == -25_000
    assert [(r["product"], r["quantity"], r["total_vnd"]) for r in printable["lines"]] == [
        (CASE["product"], "6", 2_580_000), ("Keo dán", "2", 200_000), ("Tấm nhỏ", "3", 425_000)]

    changed = [first, second, third | {"amount_vnd": 400_000}]
    current = accepted(q.post(sales, a, "draft", 8, lines=changed))["value"]["opportunity"]["versions"]
    assert current[0] == previous and current[-1]["digest"] != version["digest"]
    assert win(a, 9, version["digest"]).status_code == 409
    assert sign(a, 9, version["digest"]).status_code == 409
    accepted(sign(a, 9, current[-1]["digest"]))
    won = accepted(win(a, 10, current[-1]["digest"]))["value"]
    assert won["ordered"] and won["opportunity"]["order_amount_vnd"] == 3_180_000
    confirm = transition(plan["id"], a, "confirm", 11, amount_vnd=3_180_000)
    accepted(api.post(root + "/sandbox/commands", headers=owner["headers"], json=confirm))

    # Only the second price is withdrawn. The whole approved version becomes unusable.
    pending = accepted(q.post(sales, b, "draft", 3, manual_consent=consent, lines=rows))["value"]
    pinned = pending["opportunity"]["versions"][0]["digest"]
    accepted(sign(b, 4, pinned))
    assert sheet(b, pinned).status_code == 200
    accepted(withdraw(api, owner, extra, extra["source"]))
    assert win(b, 5, pinned).status_code == sheet(b, pinned).status_code == 409
    blocked = accepted(q.post(sales, b, "draft", 5, lines=rows))["value"]["opportunity"]["versions"][-1]
    assert [r["terms"]["ready"] for r in blocked["lines"]] == [True, False, True]
    assert "price" in blocked["lines"][1]["terms"]["missing"] and not blocked["terms"]["ready"]
    assert sign(b, 6, blocked["digest"]).status_code == 409
    report = accepted(api.get(root + "/sandbox", headers=owner["headers"]))["report"]
    assert (report["orders"], report["confirmed_revenue_vnd"]) == (1, 3_180_000)
