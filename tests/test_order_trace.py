"""MS182. Scope a lifetime order balance to one receipt from a closed forecast trace."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from agency_fixtures import create
from app.knowledge_store import Store
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_claim_desk import reader
from test_forecast_trace import approve, trace
from test_owner_overview import Walk
from test_revops import LOCAL, advance_month, report
from test_sales_journey_reliability import grant

PATH = "/revops/forecast/trace/order"


def move(walk, revision, step, at, **fields):
    return walk.send("sales", walk.owner, rfq_id="prior", expected_revision=revision, step=step,
                     reason="Lý do riêng của đơn.", occurred_at=at.isoformat(), **fields)


def start(api, agency, monkeypatch, *, sibling=False):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    initial = report(api, walk.root, walk.owner)
    at = datetime.fromisoformat(initial["as_of"])
    monkeypatch.setattr(Store, "now", lambda self: at)
    walk.request("prior", at.isoformat())
    walk.serve("prior", at.isoformat(), 350_000)
    if sibling:
        walk.request("other", at.isoformat())
    month = approve(api, walk.root, walk.owner, walk.approver, 120_000)["month"]
    opened = advance_month(monkeypatch, at)
    assert opened.strftime("%Y-%m") == month
    refund = move(walk, 6, "refund", opened, amount_vnd=50_000, key="order-refund-once")
    assert move(walk, 6, "refund", opened, amount_vnd=50_000, key="order-refund-once") == refund
    return walk, initial["month"], opened, refund["id"]


def anchor(walk, opened, receipt_id):
    month = opened.strftime("%Y-%m")
    parent = trace(walk.api, walk.root, walk.owner, month)
    assert receipt_id in {e["receipt_id"] for e in parent["entries"]}
    return dict(month=month, receipt_id=receipt_id, snapshot=parent["snapshot"])


def order(walk, actor, query):
    response = walk.api.get(walk.root + PATH, headers=actor["headers"], params=query)
    assert "no-store" in response.headers["cache-control"]
    data = accepted(response)
    assert set(data) == {"campaign_id", "month", "snapshot", "receipt_id", "rfq_id", "sale_month",
                         "current_month", "net_vnd", "entry_count", "late_count", "months"}
    assert all(data[key] == value for key, value in query.items()) and data["campaign_id"] == walk.cid
    for field in ("net_vnd", "entry_count", "late_count"):
        assert data[field] == sum(row[field] for row in data["months"])
    assert data["months"][-1]["running_net_vnd"] == data["net_vnd"]
    return data


def test_order_trace_requires_finance_and_campaign_scope(api, agency, monkeypatch):
    walk, sale, opened, receipt = start(api, agency, monkeypatch)
    current = advance_month(monkeypatch, opened)
    query = anchor(walk, opened, receipt)
    root, owner = walk.root, walk.owner
    editor = reader(api, owner, "editor")
    viewers = []
    for role in ("marketing_operator", "sales_recipient", "business_owner"):
        viewer = reader(api, owner, "viewer")
        grant(api, root + "/business-desk", owner, viewer, role)
        viewers.append(viewer)
    assert api.get(root + PATH, params=query).status_code == 401
    for actor in (editor, *viewers, walk.customer, walk.stranger):
        denied = api.get(root + PATH, headers=actor["headers"], params=query)
        assert denied.status_code in (403, 404)
        assert all(key not in denied.text for key in (receipt, "prior", "350000", "net_vnd", query["snapshot"]))
    wrong = root.replace(owner["tenant"], editor["tenant"])
    assert api.get(wrong + PATH, headers=editor["headers"], params=query).status_code == 404
    campaigns = walk.base + "/campaigns"
    sibling = create(api, campaigns, owner, dict(brand_id=walk.brand, name="Other campaign",
                     brief="Separate order book", objective="Verify campaign isolation"))
    for cid in (walk.scope["campaigns"] | walk.other["campaigns"] | {sibling["id"]}) - {walk.cid}:
        denied = api.get(campaigns + "/" + cid + PATH, headers=owner["headers"], params=query)
        assert denied.status_code == 409 and receipt not in denied.text and "months" not in denied.json()

    def status(**updates):
        return api.get(root + PATH, headers=owner["headers"], params=query | updates).status_code

    for key in query:
        missing = {k: v for k, v in query.items() if k != key}
        assert api.get(root + PATH, headers=owner["headers"], params=missing).status_code == 422
    assert status(receipt_id="prior") == status(receipt_id="ABCDEF01-1234-4000-8000-000000000000") == 422
    assert status(month="2027-13") == status(month=current.strftime("%Y-%m")) == 422
    assert status(snapshot="a" * 63) == status(snapshot="A" * 64) == 422
    assert status(month=sale) == 409  # a real sale with no approved forecast
    assert status(receipt_id=str(uuid4())) == 404
    assert order(walk, owner, query) == order(walk, walk.approver, query)


def test_order_trace_rolls_signed_movements_across_vietnam_months(api, agency, monkeypatch):
    walk, sale, opened, receipt = start(api, agency, monkeypatch, sibling=True)
    walk.serve("other", opened.isoformat(), 999_999)
    second = advance_month(monkeypatch, opened).replace(day=1).astimezone(timezone.utc)
    monkeypatch.setattr(Store, "now", lambda self: second)
    # Same recorded instant. One belongs to the previous month and exactly cancels its refund.
    correction = move(walk, 7, "correct", second - timedelta(microseconds=1), amount_vnd=400_000)
    move(walk, 8, "correct", second, amount_vnd=360_000)
    query = anchor(walk, opened, receipt)
    before = order(walk, walk.owner, query)
    assert before["current_month"] == second.astimezone(LOCAL).strftime("%Y-%m")
    assert before["net_vnd"] == 310_000 and before["entry_count"] == 4
    assert before["late_count"] == 1 and before["rfq_id"] == "prior" and before["sale_month"] == sale
    assert order(walk, walk.approver, dict(query, receipt_id=correction["id"])) == dict(before, receipt_id=correction["id"])
    assert all(marker not in str(before) for marker in ("other", "Lý do riêng", "order-refund-once", walk.owner["id"]))

    # The order can outlive the history window. Only months with movements are shown.
    later = second
    for _ in range(7):
        later = advance_month(monkeypatch, later)
    move(walk, 9, "cancel", later)
    final = order(walk, walk.approver, query)
    assert final["current_month"] == later.strftime("%Y-%m")
    assert (final["net_vnd"], final["entry_count"], final["late_count"]) == (0, 5, 1)
    periods = accepted(api.get(walk.root + "/period-report", headers=walk.owner["headers"],
                               params=dict(from_month=sale, to_month=final["current_month"])))["periods"]
    assert [p["month"] for p in periods if p["entries"]] == [sale, query["month"], periods[2]["month"], final["current_month"]]
    assert periods[1]["figures"]["net_vnd"] == 999_999  # campaign total includes another order
    assert periods[0]["figures"]["net_vnd"] == 350_000  # cancellation never rewrites sale month
    assert final["months"] == [
        dict(month=sale, sales_vnd=350_000, corrections_vnd=0, refunds_vnd=0, cancellations_vnd=0,
             net_vnd=350_000, running_net_vnd=350_000, entry_count=1, late_count=0),
        dict(month=query["month"], sales_vnd=0, corrections_vnd=50_000, refunds_vnd=50_000, cancellations_vnd=0,
             net_vnd=0, running_net_vnd=350_000, entry_count=2, late_count=1),
        dict(month=periods[2]["month"], sales_vnd=0, corrections_vnd=-40_000, refunds_vnd=0, cancellations_vnd=0,
             net_vnd=-40_000, running_net_vnd=310_000, entry_count=1, late_count=0),
        dict(month=final["current_month"], sales_vnd=0, corrections_vnd=0, refunds_vnd=0, cancellations_vnd=310_000,
             net_vnd=-310_000, running_net_vnd=0, entry_count=1, late_count=0),
    ]


def test_order_trace_rejects_wrong_month_and_stale_anchor_even_at_equal_net(api, agency, monkeypatch):
    walk, sale, opened, receipt = start(api, agency, monkeypatch)
    advance_month(monkeypatch, opened)
    query = anchor(walk, opened, receipt)
    before = order(walk, walk.owner, query)
    period, = accepted(api.get(walk.root + "/period-report", headers=walk.owner["headers"],
                               params=dict(from_month=sale, to_month=sale)))["periods"]
    # Even the same order's genuine sale cannot be substituted for a receipt in the parent month.
    other = dict(query, receipt_id=period["entries"][0]["receipt_id"])
    denied = api.get(walk.root + PATH, headers=walk.owner["headers"], params=other)
    assert denied.status_code == 404 and "months" not in denied.json()
    move(walk, 7, "correct", opened, amount_vnd=370_000)
    move(walk, 8, "refund", opened, amount_vnd=20_000)
    stale = api.get(walk.root + PATH, headers=walk.approver["headers"], params=query)
    assert stale.status_code == 409 and "months" not in stale.json()
    updated = anchor(walk, opened, receipt)
    assert updated["snapshot"] != query["snapshot"]
    after = order(walk, walk.approver, updated)
    assert after["net_vnd"] == before["net_vnd"] == 300_000
    assert after["entry_count"] == 4 and after["late_count"] == 2
