"""Six calendar months of campaign forecast decisions and dated net receipts, SQLite and PostgreSQL."""
from datetime import datetime, timedelta, timezone

from agency_fixtures import create
from app.knowledge_store import Store
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_campaign_role_desk import rfq_handoff
from test_claim_desk import reader
from test_owner_overview import Walk
from test_revops import LOCAL, advance_month, report
from test_revops_forecast import post, preview, propose, review, save
from test_sales_journey_reliability import grant


PATH = "/revops/forecast/history"
PEAK_ORDERS = "/revops/forecast/peak-orders"


def history(api, root, actor, month):
    response = api.get(root + PATH, headers=actor["headers"], params={"month": month})
    assert "no-store" in response.headers["cache-control"]
    data = accepted(response)
    assert set(data) == {"campaign_id", "month", "months"} and data["month"] == month
    assert data["campaign_id"] == root.rsplit("/", 1)[1]
    rows = data["months"]
    assert rows[0]["month"] == month
    for row in rows:
        assert set(row) == {"month", "status", "amount_vnd", "basis", "proposed_at", "approved_at",
                            "revision", "net_vnd", "variance_vnd"}
    return rows


def missing(month, net=None):
    return dict(month=month, status="missing", amount_vnd=None, basis=None, proposed_at=None,
                approved_at=None, revision=0, net_vnd=net, variance_vnd=None)


def test_forecast_history_is_financial_and_campaign_scoped(api, agency, monkeypatch):
    owner, desk, _, operator, sales, stranger, _ = rfq_handoff(api, agency)
    _, _, ((customer, _), _) = agency
    root = desk.removesuffix("/business-desk")
    campaigns, cid = root.rsplit("/", 1)
    brand = next(c["brand_id"] for c in accepted(api.get(campaigns, headers=owner["headers"])) if c["id"] == cid)
    other = create(api, campaigns, owner, dict(brand_id=brand, name="Separate history",
                   brief="Synthetic forecast history", objective="Verify campaign isolation"))
    admin, editor, business = (reader(api, owner, role) for role in ("admin", "editor", "viewer"))
    grant(api, desk, owner, business, "business_owner")
    body = propose(preview(api, root, owner), 654_321, "contracts")
    proposal = save(api, root, owner, body, "pending")
    decision = save(api, root, admin, review(preview(api, root, admin)), "approved")
    approved = preview(api, root, admin)
    advance_month(monkeypatch, datetime.fromisoformat(approved["approved_at"]))
    month = approved["month"]
    rows = history(api, root, owner, month)
    assert rows == history(api, root, admin, month) and len(rows) == 6
    assert rows[0] == dict(month=month, status="approved", amount_vnd=654_321, basis="contracts",
                           proposed_at=approved["proposed_at"], approved_at=approved["approved_at"],
                           revision=2, net_vnd=None, variance_vnd=None)
    assert all(marker not in str(rows) for marker in (
        owner["id"], admin["id"], proposal["proposal_id"], decision["id"], owner["email"], body["key"]))
    assert history(api, campaigns + "/" + other["id"], owner, month) == [missing(r["month"]) for r in rows]
    params = {"month": month, "trend": True}
    assert api.get(root + PATH, headers=owner["headers"], params=dict(params, trend="invalid")).status_code == 422
    blank = accepted(api.get(campaigns + "/" + other["id"] + PATH, headers=owner["headers"], params=params))
    assert blank["order_trend"] == dict(covered_months=0, count=None, average_vnd=None, months=[
        dict(month=r["month"], count=None, sales_vnd=None, average_vnd=None) for r in rows])
    comparison = dict(month=month, compare_periods=True)
    assert api.get(root + PATH, headers=owner["headers"], params=dict(comparison, compare_periods="bad")).status_code == 422
    periods = accepted(api.get(campaigns + "/" + other["id"] + PATH, headers=owner["headers"], params=comparison))
    pair = periods["order_trend"]["comparison"]
    assert pair["count_delta"] is pair["average_delta_vnd"] is None
    assert pair["previous"]["covered_months"] == pair["recent"]["covered_months"] == 0
    assert pair["impact"] is None
    for path, query in ((PATH, {"month": month}), (PATH, params), (PATH, comparison), (PEAK_ORDERS, {"month": month})):
        assert api.get(root + path, params=query).status_code == 401
        for actor in (operator, sales, business, editor, stranger, customer):
            denied = api.get(root + path, headers=actor["headers"], params=query)
            assert denied.status_code in (403, 404) and "654321" not in denied.text
        wrong_tenant = root.replace(owner["tenant"], operator["tenant"])
        assert api.get(wrong_tenant + path, headers=operator["headers"], params=query).status_code == 404
    params = {"month": month}
    future = preview(api, root, owner)["month"]
    assert api.get(root + PEAK_ORDERS, headers=owner["headers"], params={"month": future}).status_code == 422
    isolated = campaigns + "/" + other["id"] + PEAK_ORDERS
    assert api.get(isolated, headers=admin["headers"], params=params).status_code == 409
    for actor, role in ((operator, "marketing_operator"), (business, "business_owner")):
        team = accepted(api.get(f"{desk}/{role}/revops", headers=actor["headers"], params=params))
        assert all(field not in str(team) for field in ("forecast", "654321", "contracts", "net_vnd", "variance_vnd"))


def test_forecast_history_rolls_at_vietnam_midnight_and_uses_latest_revision(api, agency, monkeypatch):
    owner, base, ((_, scope), _) = agency
    root = base + "/campaigns/" + next(iter(scope["campaigns"]))
    admin = reader(api, owner, "admin")

    def clock(at):
        monkeypatch.setattr(Store, "now", lambda self: at.astimezone(timezone.utc))

    def submit(amount, basis):
        save(api, root, owner, propose(preview(api, root, owner), amount, basis), "pending")
        return preview(api, root, admin)

    def decide(pending, step):
        save(api, root, admin, review(pending, step), "approved" if step == "approve" else "rejected")
        return preview(api, root, admin)

    new_year = datetime(2028, 1, 1, tzinfo=LOCAL)
    tick = timedelta(microseconds=1)
    clock(new_year - tick)
    for params in ({}, {"month": "2028-01"}, {"month": "1999-12"}, {"month": "2027-13"}, {"month": "2027-1"}):
        assert api.get(root + PATH, headers=owner["headers"], params=params).status_code == 422
    assert history(api, root, owner, "2000-01") == [missing("2000-01")]
    assert history(api, root, admin, "2000-03") == [missing("2000-03"), missing("2000-02"), missing("2000-01")]
    rejected = decide(submit(10_000, "trend"), "reject")
    assert all(r["status"] == "missing" for r in history(api, root, owner, "2027-12"))
    clock(new_year)
    january = dict(missing("2028-01"), status="rejected", amount_vnd=10_000, basis="trend",
                   revision=2, proposed_at=rejected["proposed_at"])
    assert history(api, root, owner, "2028-01")[0] == january

    decide(submit(20_000, "contracts"), "reject")
    clock(datetime(2028, 2, 1, tzinfo=LOCAL) - tick)
    waiting = submit(30_000, "pipeline")
    clock(datetime(2028, 2, 1, tzinfo=LOCAL))
    assert post(api, root, admin, review(waiting)).status_code == 409
    february = dict(missing("2028-02"), status="expired", amount_vnd=30_000, basis="pipeline",
                    revision=3, proposed_at=waiting["proposed_at"])
    assert history(api, root, owner, "2028-02")[:2] == [february, january]

    march_start = datetime(2028, 3, 1, tzinfo=LOCAL)
    clock(march_start - tick)
    decide(submit(40_000, "pipeline"), "reject")
    zero = decide(submit(0, "trend"), "approve")
    clock(march_start)
    march = dict(missing("2028-03"), status="approved", amount_vnd=0, basis="trend", revision=4,
                 proposed_at=zero["proposed_at"], approved_at=zero["approved_at"])
    expected = [march, february, january, missing("2027-12"), missing("2027-11"), missing("2027-10")]
    assert history(api, root, admin, "2028-03") == expected
    clock(datetime(2028, 7, 1, tzinfo=LOCAL))
    assert history(api, root, admin, "2028-03") == expected
    assert history(api, root, owner, "2028-07") == [
        missing("2028-07"), missing("2028-06"), missing("2028-05"), missing("2028-04"), march, february]


def test_forecast_history_reconciles_signed_receipts_without_filling_missing_forecasts(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    root, owner, admin = walk.root, walk.owner, walk.approver
    initial = report(api, root, owner)
    at = initial["as_of"]
    walk.request("order", at)
    walk.request("sibling", at)
    walk.request("third", at)
    walk.serve("order", at, 350_000)

    def approve_next(amount):
        save(api, root, owner, propose(preview(api, root, owner), amount), "pending")
        save(api, root, admin, review(preview(api, root, admin)), "approved")
        return preview(api, root, owner)

    approved = approve_next(120_000)
    month = approved["month"]
    later = advance_month(monkeypatch, datetime.fromisoformat(at))
    start = later.replace(day=1).astimezone(timezone.utc)
    expected = dict(missing(month), status="approved", amount_vnd=120_000, basis="pipeline",
                    proposed_at=approved["proposed_at"], approved_at=approved["approved_at"], revision=2)
    assert history(api, root, admin, month)[:2] == [expected, missing(initial["month"], 350_000)]
    walk.send("sales", owner, rfq_id="order", step="correct", expected_revision=6, amount_vnd=450_000,
              reason="Sửa số tiền tháng trước.", occurred_at=(start - timedelta(seconds=1)).isoformat())
    refund = dict(rfq_id="order", step="refund", expected_revision=7, amount_vnd=50_000,
                  reason="Hoàn một phần.", occurred_at=start.isoformat(), key="one-history-refund")
    receipt = walk.send("sales", owner, **refund)
    assert walk.send("sales", owner, **refund) == receipt
    prior = missing(initial["month"], 450_000)
    assert history(api, root, admin, month)[:2] == [dict(expected, net_vnd=-50_000, variance_vnd=-170_000), prior]
    assert report(api, root, owner, month)["forecast"]["forecast_vnd"] == 350_000

    # A second correction in this month offsets the refund exactly. Zero is measured.
    walk.send("sales", owner, rfq_id="order", step="correct", expected_revision=8, amount_vnd=500_000,
              reason="Điều chỉnh kỳ này.", occurred_at=later.isoformat())
    zero = dict(expected, net_vnd=0, variance_vnd=-120_000)
    assert history(api, root, owner, month)[:2] == [zero, prior]
    cancellation_month = approve_next(50_000)
    following = advance_month(monkeypatch, later)
    walk.send("sales", owner, rfq_id="order", step="cancel", expected_revision=9,
              reason="Hủy sau khi hoàn một phần.", occurred_at=following.isoformat())
    end = following.strftime("%Y-%m")
    rows = history(api, root, owner, end)
    cancelled = dict(missing(end, -450_000), status="approved", amount_vnd=50_000, basis="pipeline",
                     proposed_at=cancellation_month["proposed_at"], approved_at=cancellation_month["approved_at"],
                     revision=2, variance_vnd=-500_000)
    assert rows[:3] == [cancelled, zero, prior]
    assert api.get(root + PEAK_ORDERS, headers=owner["headers"], params={"month": end}).status_code == 409
    response = api.get(root + PATH, headers=admin["headers"], params=dict(month=end, analysis=True, trend=True))
    assert "no-store" in response.headers["cache-control"]
    data = accepted(response)
    assert data["months"] == rows and data["analysis"]["compared_count"] == 1
    assert data["order_trend"] == dict(covered_months=2, count=1, average_vnd=350_000, months=[
        dict(month=end, count=0, sales_vnd=0, average_vnd=None),
        dict(month=month, count=0, sales_vnd=0, average_vnd=None),
        dict(month=initial["month"], count=1, sales_vnd=350_000, average_vnd=350_000),
        *(dict(month=r["month"], count=None, sales_vnd=None, average_vnd=None) for r in rows[3:])])
    for row in rows[:3]:
        view = report(api, root, admin, row["month"])
        assert row["net_vnd"] == view["figures"]["net_vnd"]
        assert row["variance_vnd"] == view["opening_forecast"]["variance_vnd"]

    # Exercise a full pair of adjacent windows, including a sale corrected after posting.
    for i in range(3, 12):
        if i in (5, 8):
            approve_next(10_000)
        following = advance_month(monkeypatch, following)
        if i in (3, 6):
            walk.serve("sibling" if i == 3 else "third", following.isoformat(), 500_000 if i == 3 else 300_000)
        if i >= 4:
            walk.send("sales", owner, rfq_id="sibling", step="refund", amount_vnd=1_000, expected_revision=i + 2,
                      occurred_at=following.isoformat(), reason="Hoàn từng phần.")
    # Equal and opposite corrections leave the old totals intact but must both remain observable.
    for revision, amount in ((6, 310_000), (7, 300_000)):
        walk.send("sales", owner, rfq_id="third", step="correct", amount_vnd=amount, expected_revision=revision,
                  occurred_at=following.isoformat(), reason="Điều chỉnh giá cuối kỳ.")
    current = advance_month(monkeypatch, following)
    results = []
    for at in (current, following):
        params = dict(month=at.strftime("%Y-%m"), compare_periods=True, analysis=True)
        response = api.get(root + PATH, headers=owner["headers"], params=params)
        assert "no-store" in response.headers["cache-control"]
        pair = accepted(response)["order_trend"]["comparison"]
        for period in (pair["previous"], pair["recent"]):
            assert period["covered_months"] == len(period["months"]) == 6
            for item in period["months"]:
                assert set(item) == {"month", "count", "sales_vnd", "average_vnd"}
        results.append(pair)
    assert results[0] == results[1]
    assert pair["previous"]["count"] == 2 and pair["previous"]["average_vnd"] == 425_000
    assert pair["recent"]["count"] == 1 and pair["recent"]["average_vnd"] == 300_000
    assert pair["count_delta"] == -1 and pair["average_delta_vnd"] == -125_000
    # Sales, corrections, cancellation and refunds are independently observable in the real journal.
    keys = [p["month"] for period in ("recent", "previous") for p in pair[period]["months"]]
    amounts = [-1_000] * 5 + [299_000, -1_000, -1_000, 500_000, -450_000, 0, 450_000]
    def breakdown(before, after, amounts):
        return dict(previous_vnd=before, recent_vnd=after, delta_vnd=after - before,
                    by_month_vnd=dict(zip(keys, amounts, strict=True)))

    adjustments = dict(
        refund=breakdown(-52_000, -6_000, [-1_000] * 8 + [0, 0, -50_000, 0]),
        cancellation=breakdown(-450_000, 0, [0] * 9 + [-450_000, 0, 0]),
        correction_up=breakdown(150_000, 10_000, [10_000] + [0] * 9 + [50_000, 100_000]),
        correction_down=breakdown(0, -10_000, [-10_000] + [0] * 11))
    assert pair["impact"] == dict(volume_effect_vnd=-425_000, average_effect_vnd=-125_000, adjustments=adjustments,
                                  sales_delta_vnd=-550_000, adjustments_delta_vnd=346_000, net_delta_vnd=-204_000,
                                  peak_adjustment=dict(previous_month=keys[9], recent_month=keys[3],
                                                       previous_vnd=-450_000, recent_vnd=-1_000,
                                                       delta_vnd=449_000, tie_count=1),
                                  net_by_month_vnd=dict(zip(keys, amounts, strict=True)))

    # Both the current selection and its last closed month must reconcile to the same peak.
    for actor, at in ((owner, current), (admin, following)):
        selected = at.strftime("%Y-%m")
        response = api.get(root + PEAK_ORDERS, headers=actor["headers"], params={"month": selected, "snapshot": pair["peak_snapshot"]})
        assert "no-store" in response.headers["cache-control"]
        detail = accepted(response)
        assert detail["campaign_id"] == walk.cid and detail["month"] == selected
        assert detail["peak"] == pair["impact"]["peak_adjustment"]
        assert detail["increase_vnd"] == 450_000 and detail["decrease_vnd"] == -1_000
        assert detail["snapshot"] == pair["peak_snapshot"]
        assert detail["order_count"] == 2 and detail["other_delta_vnd"] == 0
        assert [(r["rfq_id"], r["previous_vnd"], r["recent_vnd"], r["delta_vnd"], r["changes"])
                for r in detail["orders"]] == [
            ("order", -450_000, 0, 450_000, dict(refund=0, cancellation=450_000, correction_up=0, correction_down=0)),
            ("sibling", 0, -1_000, -1_000, dict(refund=-1_000, cancellation=0, correction_up=0, correction_down=0))]

    wrong = "0" * 64 if pair["peak_snapshot"] != "0" * 64 else "1" * 64
    stale = api.get(root + PEAK_ORDERS, headers=owner["headers"], params={"month": selected, "snapshot": wrong})
    assert stale.status_code == 409 and "sibling" not in stale.text

    # A late refund moves the largest swing to a pair without two approved forecasts.
    walk.send("sales", owner, rfq_id="sibling", step="refund", amount_vnd=475_000, expected_revision=14,
              occurred_at=following.isoformat(), reason="Hoàn bổ sung sau khi kết thúc tháng.")
    for extra in ({"snapshot": pair["peak_snapshot"]}, {}):
        denied = api.get(root + PEAK_ORDERS, headers=owner["headers"], params={"month": selected, **extra})
        assert denied.status_code == 409 and "sibling" not in denied.text
        if not extra:
            assert "duyệt" in denied.text


def test_peak_orders_reconcile_top_three_and_signed_remainder_to_both_journals(api, agency, monkeypatch):
    from test_campaign_role_desk import change_fixture_membership
    from test_forecast_trace import approve, trace

    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    root, owner, admin = walk.root, walk.owner, walk.approver
    initial = report(api, root, owner)["as_of"]
    names = ("flat", "delta", "charlie", "alpha", "bravo", "echo")
    for name in names:
        walk.request(name, initial)

    def adjust(name, revision, step, amount=None):
        walk.send("sales", owner, rfq_id=name, expected_revision=revision, step=step, amount_vnd=amount,
                  occurred_at=at.isoformat(), reason="Đối chiếu điều chỉnh theo đơn.")

    # The first and seventh months align. Flat's identical refunds keep all twelve months measured.
    months = []
    at = datetime.fromisoformat(initial)
    for index in range(12):
        if index in (0, 6):
            months.append(approve(api, root, owner, admin, 100_000)["month"])
        at = advance_month(monkeypatch, at)
        if index == 0:
            for name in names[:-1]:
                walk.serve(name, at.isoformat(), 350_000)
            adjust("delta", 6, "correct", 390_000)
            adjust("charlie", 6, "correct", 310_000)
            adjust("alpha", 6, "refund", 100_000)
            adjust("bravo", 6, "refund", 20_000)
        if index == 6:
            walk.serve("echo", at.isoformat(), 350_000)
            adjust("alpha", 7, "refund", 10_000)
            adjust("bravo", 7, "cancel")
            adjust("alpha", 8, "correct", 390_000)
            adjust("echo", 6, "correct", 360_000)
        adjust("flat", 6 + index, "refund", 1_000)
    selected = at.strftime("%Y-%m")
    advance_month(monkeypatch, at)
    query = dict(month=selected, compare_periods=True)
    data = accepted(api.get(root + PATH, headers=admin["headers"], params=query))
    pair = data["order_trend"]["comparison"]
    peak = pair["impact"]["peak_adjustment"]
    assert peak == dict(previous_month=months[0], recent_month=months[1], previous_vnd=-121_000,
                        recent_vnd=-291_000, delta_vnd=-170_000, tie_count=1)

    def journal(month):
        first = page = trace(api, root, admin, month, limit=2)
        entries = list(first["entries"])
        assert first["next_offset"] is not None
        while page["next_offset"] is not None:
            page = trace(api, root, admin, month, limit=2, offset=page["next_offset"], snapshot=first["snapshot"])
            assert page["snapshot"] == first["snapshot"]
            entries.extend(page["entries"])
        assert len({row["receipt_id"] for row in entries}) == len(entries) == first["entry_count"]
        assert sum(row["amount_vnd"] for row in entries) == first["net_vnd"]
        return [row for row in entries if row["kind"] != "sale"]

    before, after = map(journal, months)
    assert sum(row["amount_vnd"] for row in before) == peak["previous_vnd"]
    assert sum(row["amount_vnd"] for row in after) == peak["recent_vnd"]

    def amounts(entries, name):
        changes = dict(refund=0, cancellation=0, correction_up=0, correction_down=0)
        for row in entries:
            if row["rfq_id"] == name:
                kind, amount = row["kind"], row["amount_vnd"]
                if kind == "correction":
                    kind = "correction_up" if amount > 0 else "correction_down"
                changes[kind] += amount
        return changes

    ranked = []
    for name in {row["rfq_id"] for row in before + after}:
        left, right = amounts(before, name), amounts(after, name)
        changes = {key: right[key] - left[key] for key in left}
        if delta := sum(changes.values()):
            ranked.append(dict(rfq_id=name, previous_vnd=sum(left.values()), recent_vnd=sum(right.values()),
                               delta_vnd=delta, changes=changes, by_month_vnd={months[0]: left, months[1]: right}))
    ranked.sort(key=lambda row: (-abs(row["delta_vnd"]), row["rfq_id"]))
    # Charlie wins the tie for third despite delta being posted first. The two omitted orders partially offset.
    assert [(row["rfq_id"], row["delta_vnd"]) for row in ranked] == [
        ("bravo", -310_000), ("alpha", 130_000), ("charlie", 40_000), ("delta", -40_000), ("echo", 10_000)]
    ranking = dict(month=selected, snapshot=pair["peak_snapshot"])
    response = api.get(root + PEAK_ORDERS, headers=admin["headers"], params=ranking)
    assert "no-store" in response.headers["cache-control"]
    detail = accepted(response)
    assert detail["peak"] == peak and detail["snapshot"] == pair["peak_snapshot"]
    assert detail["orders"] == ranked[:3] and detail["order_count"] == len(ranked)
    deltas = [row["delta_vnd"] for row in ranked]
    assert detail["increase_vnd"] == sum(v for v in deltas if v > 0) == 180_000
    assert detail["decrease_vnd"] == sum(v for v in deltas if v < 0) == -350_000
    assert detail["other_delta_vnd"] == sum(deltas[3:]) == -30_000
    assert sum(row["delta_vnd"] for row in detail["orders"]) + detail["other_delta_vnd"] == peak["delta_vnd"]
    others = {"flat", "delta", "echo"}
    for month, rows in zip(months, (before, after), strict=True):
        groups = detail["other_by_month_vnd"][month]
        assert groups == {k: sum(amounts(rows, order)[k] for order in others) for k in groups}
        for key in ("refund", "cancellation", "correction_up", "correction_down"):
            total = groups[key] + sum(row["by_month_vnd"][month][key] for row in detail["orders"])
            assert total == pair["impact"]["adjustments"][key]["by_month_vnd"][month]

    # A still-valid journal snapshot is not a grant. Reuse the same credentials and URLs.
    trace_path = "/revops/forecast/trace"
    page = trace(api, root, admin, months[1])
    receipt = page["entries"][0]["receipt_id"]
    order = dict(month=months[1], receipt_id=receipt, snapshot=page["snapshot"])
    assert accepted(api.get(root + trace_path + "/order", headers=admin["headers"], params=order))["rfq_id"] in names
    change_fixture_membership(api, owner["tenant"], admin["id"], "viewer")
    private = (receipt, page["snapshot"], ranking["snapshot"], "forecast", "net_vnd", "variance_vnd",
               "order_trend", "rfq_id", "snapshot", "by_month_vnd", "bravo", "310000", "170000")

    def denied():
        for path, params in ((trace_path + "/order", order), (trace_path, dict(month=months[1])),
                             (PEAK_ORDERS, ranking), (PATH, query)):
            response = api.get(root + path, headers=admin["headers"], params=params)
            assert response.status_code == 404, path
            assert all(marker not in response.text for marker in private), path

    denied()
    grant(api, root + "/business-desk", owner, admin, "business_owner")
    team = accepted(api.get(root + "/business-desk/business_owner/revops", headers=admin["headers"],
                            params=dict(month=months[1])))
    assert team["campaign_id"] == walk.cid and team["month"] == months[1]
    assert set(team) == {"month", "status", "as_of", "won", "lost", "closed", "win_rate",
                         "recommendations", "campaign_id", "synthetic", "feedback"}
    assert all(marker not in str([team["feedback"], team["recommendations"]]) for marker in private)
    denied()
