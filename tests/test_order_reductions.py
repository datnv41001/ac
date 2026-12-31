"""Closed-month reductions aggregate every signed movement of each order in one campaign."""
from datetime import datetime

from agency_fixtures import create
from app.knowledge_store import Store
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_claim_desk import reader
from test_forecast_trace import PATH, approve, check_adjustments, trace
from test_order_trace import move, order, start
from test_owner_overview import Walk
from test_revops import advance_month, report
from test_sales_journey_reliability import grant


def adjust(walk, at, rfq, revision, step, **kw):
    return walk.send("sales", walk.owner, rfq_id=rfq, expected_revision=revision, step=step,
                     occurred_at=at.isoformat(), reason="Ghi chú nội bộ của đơn.", **kw)["id"]


def ranked(walk, actor, **params):
    response = walk.api.get(walk.root + PATH, headers=actor["headers"], params=params | {"reductions": "true"})
    assert "no-store" in response.headers["cache-control"]
    data = accepted(response)
    reductions = data.pop("reductions")
    assert set(reductions) == {"order_count", "net_vnd", "largest_count", "orders"}
    return data, reductions


def test_order_reductions_require_finance_scope_and_closed_approved_month(api, agency, monkeypatch):
    walk, sale, opened, receipt = start(api, agency, monkeypatch)
    now = advance_month(monkeypatch, opened)
    month = opened.strftime("%Y-%m")
    owner, root = walk.owner, walk.root
    query = dict(month=month, reductions="true")
    editor = reader(api, owner, "editor")
    operator = reader(api, owner, "viewer")
    grant(api, root + "/business-desk", owner, operator, "business_owner")
    assert api.get(root + PATH, params=query).status_code == 401
    for actor in (editor, operator, walk.customer, walk.stranger):
        denied = api.get(root + PATH, headers=actor["headers"], params=query)
        assert denied.status_code in (403, 404)
        assert all(marker not in denied.text for marker in (receipt, "prior", "net_vnd", "50000"))
    wrong = root.replace(owner["tenant"], editor["tenant"])
    assert api.get(wrong + PATH, headers=editor["headers"], params=query).status_code == 404
    campaigns = walk.base + "/campaigns"
    sibling = create(api, campaigns, owner, dict(brand_id=walk.brand, name="Other campaign",
                     brief="Separate order book", objective="Verify campaign isolation"))
    for cid in (walk.scope["campaigns"] | walk.other["campaigns"] | {sibling["id"]}) - {walk.cid}:
        denied = api.get(campaigns + "/" + cid + PATH, headers=owner["headers"], params=query)
        assert denied.status_code == 409 and receipt not in denied.text

    def status(params):
        return api.get(root + PATH, headers=owner["headers"], params=params).status_code

    assert status(query | {"month": sale}) == 409
    assert status(query | {"month": now.strftime("%Y-%m")}) == 422
    assert status(query | {"month": "2027-13"}) == 422
    assert status({"reductions": "true"}) == status(query | {"reductions": "maybe"}) == 422
    assert status(query | {"snapshot": "a" * 63}) == 422
    parent = trace(api, root, owner, month)
    assert trace(api, root, owner, month, reductions="false") == parent
    assert trace(api, root, owner, month, adjustments="false") == parent
    assert status(dict(month=month, adjustments="maybe")) == 422
    assert status(dict(month=month, compare="maybe")) == 422
    for params in (dict(month=month, compare="true"), dict(month=month, adjustments="true"), query | {"adjustments": "true"}):
        for actor in (editor, operator, walk.customer, walk.stranger):
            denied = api.get(root + PATH, headers=actor["headers"], params=params)
            assert denied.status_code in (403, 404) and "adjustments" not in denied.json()
            assert "comparison" not in denied.json()
        assert status(params | {"month": sale}) == 409
        assert status(params | {"month": now.strftime("%Y-%m")}) == 422
        denied = api.get(campaigns + "/" + sibling["id"] + PATH, headers=owner["headers"], params=params)
        assert denied.status_code == 409 and "adjustments" not in denied.json()
    actual, reductions = ranked(walk, owner, month=month)
    assert actual == parent
    assert ranked(walk, walk.approver, month=month) == (parent, reductions)
    assert reductions == dict(order_count=1, net_vnd=-50_000, largest_count=1, orders=[
        dict(rfq_id="prior", receipt_id=receipt, sale_month=sale, net_vnd=-50_000, entry_count=1, late_count=0)])


def test_order_reductions_rank_whole_month_net_with_ties_and_cancellation(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    initial = report(api, walk.root, walk.owner)
    at = datetime.fromisoformat(initial["as_of"])
    monkeypatch.setattr(Store, "now", lambda self: at)
    orders = {"zeta": 800_000, "alpha": 600_000, "older": 300_000, "tiny": 20_000, "today": 0, "zero": 0}
    for name, amount in orders.items():
        walk.request(name, at.isoformat())
        if amount:
            walk.serve(name, at.isoformat(), amount)
    month = approve(api, walk.root, walk.owner, walk.approver, 1_000_000)["month"]
    opened = advance_month(monkeypatch, at)
    # The biggest individual refund is more than offset by a sale in the same month.
    walk.serve("today", opened.isoformat(), 3_000_000)
    adjust(walk, opened, "today", 6, "refund", amount_vnd=1_300_000)
    walk.serve("zero", opened.isoformat(), 30_000)
    adjust(walk, opened, "zero", 6, "cancel")
    adjust(walk, opened, "tiny", 6, "refund", amount_vnd=10_001)
    older = adjust(walk, opened, "older", 6, "refund", amount_vnd=40_000)
    for i in range(4):
        adjust(walk, opened, "older", 7 + i, "refund", amount_vnd=40_000)
    # A positive first receipt is still the drill-through anchor. ID breaks the tie.
    zeta = adjust(walk, opened, "zeta", 6, "correct", amount_vnd=900_000)
    adjust(walk, opened, "zeta", 7, "refund", amount_vnd=700_000)
    alpha = adjust(walk, opened, "alpha", 6, "refund", amount_vnd=100_000)
    advance_month(monkeypatch, opened)
    adjust(walk, opened, "alpha", 7, "cancel")
    parent = trace(api, walk.root, walk.owner, month)
    assert parent["entry_count"] == 14 and parent["net_vnd"] == 289_999
    assert parent["next_offset"] == 10 and all(row["receipt_id"] != alpha for row in parent["entries"])
    actual, reductions = ranked(walk, walk.owner, month=month)
    assert actual == parent
    sale = initial["month"]
    assert reductions == dict(order_count=4, net_vnd=-1_410_001, largest_count=2, orders=[
        dict(rfq_id="alpha", receipt_id=alpha, sale_month=sale, net_vnd=-600_000, entry_count=2, late_count=1),
        dict(rfq_id="zeta", receipt_id=zeta, sale_month=sale, net_vnd=-600_000, entry_count=2, late_count=0),
        dict(rfq_id="older", receipt_id=older, sale_month=sale, net_vnd=-200_000, entry_count=5, late_count=0)])
    assert all(marker not in str(reductions) for marker in ("Ghi chú nội bộ", walk.owner["id"], "today", "zero", "tiny"))
    query = dict(month=month, snapshot=parent["snapshot"])
    second = trace(api, walk.root, walk.owner, **query, offset=10)
    assert ranked(walk, walk.approver, **query, offset=10) == (second, reductions)
    totals = dict(sale=(2, 3_030_000), refund=(9, -2_310_001), cancellation=(2, -530_000),
                  correction_up=(1, 100_000), correction_down=(0, 0))
    for part in (parent, second):
        check_adjustments(api, walk.root, walk.owner, part, totals)
        check_adjustments(api, walk.root, walk.approver, part, totals, reductions=reductions)
    for row in reductions["orders"]:
        ledger = order(walk, walk.approver, query | {"receipt_id": row["receipt_id"]})
        assert ledger["rfq_id"] == row["rfq_id"]
        period, = [m for m in ledger["months"] if m["month"] == month]
        assert all(period[k] == row[k] for k in ("net_vnd", "entry_count", "late_count"))


def test_order_reductions_reject_stale_snapshot_and_keep_empty_results(api, agency, monkeypatch):
    walk, _, opened, _ = start(api, agency, monkeypatch)
    current = advance_month(monkeypatch, opened)
    month = opened.strftime("%Y-%m")
    before, reductions = ranked(walk, walk.owner, month=month)
    assert reductions["net_vnd"] == -50_000
    move(walk, 7, "correct", opened, amount_vnd=370_000)
    move(walk, 8, "refund", opened, amount_vnd=20_000)
    query = dict(month=month, snapshot=before["snapshot"], reductions="true")
    stale = api.get(walk.root + PATH, headers=walk.owner["headers"], params=query)
    assert stale.status_code == 409 and "reductions" not in stale.json()
    after, updated = ranked(walk, walk.approver, month=month)
    assert before["snapshot"] != after["snapshot"]
    assert before["net_vnd"] == after["net_vnd"] == updated["net_vnd"] == -50_000
    assert updated["orders"][0]["entry_count"] == 3 and updated["orders"][0]["late_count"] == 2

    # Current refunds are now fully offset by corrections, although its forecast still has a shortfall.
    move(walk, 9, "correct", opened, amount_vnd=420_000)
    neutral, empty = ranked(walk, walk.owner, month=month)
    assert neutral["net_vnd"] == 0 and neutral["variance_vnd"] == -120_000
    assert empty == dict(order_count=0, net_vnd=0, largest_count=0, orders=[])
    check_adjustments(api, walk.root, walk.owner, neutral, dict(
        sale=(0, 0), refund=(2, -70_000), cancellation=(0, 0),
        correction_up=(2, 70_000), correction_down=(0, 0)), reductions=empty)
    move(walk, 10, "refund", current, amount_vnd=1_000)
    assert ranked(walk, walk.owner, month=month, snapshot=neutral["snapshot"]) == (neutral, empty)


def test_compare_monthly_adjustments_and_bind_both_periods(api, agency, monkeypatch):
    walk, _, prior, _ = start(api, agency, monkeypatch, sibling=True)
    root, owner, admin = walk.root, walk.owner, walk.approver
    walk.serve("other", prior.isoformat(), 500_000)
    month = approve(api, root, owner, admin, 0)["month"]
    at = advance_month(monkeypatch, prior)
    receipt = adjust(walk, at, "other", 6, "refund", amount_vnd=80_000)
    adjust(walk, at, "other", 7, "cancel")
    next_open = advance_month(monkeypatch, at)
    legacy = trace(api, root, owner, month, limit=1)
    assert trace(api, root, owner, month, limit=1, compare="false") == legacy

    def read(path=PATH, **params):
        response = api.get(root + path, headers=admin["headers"], params=dict(month=month, compare="true") | params)
        assert "no-store" in response.headers["cache-control"]
        return response

    prev = accepted(read(month=prior.strftime("%Y-%m"), adjustments="true"))
    assert prev["comparison"] is None  # Previous sale, no approved forecast.
    first = accepted(read(limit=1, adjustments="true", reductions="true"))
    assert first["comparison"] == dict(
        month=prev["month"], revision=prev["revision"], amount_vnd=120_000, entry_count=2, net_vnd=450_000,
        adjustments=prev["adjustments"], sales_delta_vnd=-500_000, delta_vnd=-450_000, net_delta_vnd=-950_000,
        order_metrics=dict(previous_count=1, count=0, count_delta=-1, previous_average_vnd=500_000,
                           average_vnd=None, average_delta_vnd=None, volume_effect_vnd=None, average_effect_vnd=None),
        changes=dict(refund=-30_000, cancellation=-420_000, correction_up=0, correction_down=0))
    assert first["snapshot"] != legacy["snapshot"]
    cursor = dict(offset=1, limit=1, snapshot=first["snapshot"])
    anchor = dict(snapshot=first["snapshot"], receipt_id=receipt)
    second = accepted(read(**cursor))
    assert second["entries"][0]["kind"] == "cancellation" and "comparison" not in second
    assert accepted(read(PATH + "/order", **anchor))["rfq_id"] == "other"
    assert read(**dict(cursor, snapshot=legacy["snapshot"])).status_code == 409
    assert read(PATH + "/order", compare="false", **anchor).status_code == 409

    # Backdated entries cancel out. The previous net stays identical, but the split changes.
    move(walk, 7, "correct", prior, amount_vnd=370_000)
    move(walk, 8, "refund", prior, amount_vnd=20_000)
    assert trace(api, root, owner, month, limit=1) == legacy
    assert read(**cursor).status_code == read(PATH + "/order", **anchor).status_code == 409
    updated = accepted(read(limit=1))["comparison"]
    assert updated["order_metrics"] == first["comparison"]["order_metrics"]
    assert updated["sales_delta_vnd"] == -500_000
    assert updated["net_delta_vnd"] == first["net_vnd"] - prev["net_vnd"] == -950_000
    assert updated["entry_count"] == 4 and updated["net_vnd"] == 450_000
    assert updated["delta_vnd"] == -450_000 and updated["changes"]["refund"] == -10_000
    assert updated["changes"]["correction_up"] == -20_000

    # Do not skip back over an approved month with no receipts.
    approve(api, root, owner, admin, 1)
    empty = advance_month(monkeypatch, next_open)
    target = approve(api, root, owner, admin, 1)["month"]
    later = advance_month(monkeypatch, empty)
    move(walk, 9, "refund", later, amount_vnd=1_000)
    advance_month(monkeypatch, later)
    assert accepted(read(month=target))["comparison"] is None
