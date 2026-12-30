"""MS180. Opt-in analysis covers only closed, comparable campaign months."""
from datetime import datetime, timedelta, timezone

from app import revops_forecast
from app.knowledge_store import Store
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_campaign_role_desk import rfq_handoff
from test_claim_desk import reader
from test_forecast_history import PATH, history, missing
from test_owner_overview import Walk
from test_revops import advance_month, report
from test_revops_forecast import preview, propose, review, save
from test_sales_journey_reliability import grant


def expected(closed, *, above=0, below=0, exact=0, net=None, absolute=None, peak=None):
    return dict(closed_count=closed, compared_count=above + below + exact, above_count=above,
                below_count=below, on_target_count=exact, net_variance_vnd=net,
                absolute_error_vnd=absolute, largest_month=peak)


def analysis(api, root, actor, month):
    response = api.get(root + PATH, headers=actor["headers"], params={"month": month, "analysis": "true"})
    assert "no-store" in response.headers["cache-control"]
    data = accepted(response)
    assert set(data) == {"campaign_id", "month", "months", "analysis"}
    assert data["campaign_id"] == root.rsplit("/", 1)[1] and data["month"] == month
    return data["analysis"]


def test_variance_is_opt_in_and_finance_only(api, agency, monkeypatch):
    owner, desk, _, operator, sales, stranger, _ = rfq_handoff(api, agency)
    _, _, ((customer, _), _) = agency
    root = desk.removesuffix("/business-desk")
    admin, editor, business = (reader(api, owner, role) for role in ("admin", "editor", "viewer"))
    grant(api, desk, owner, business, "business_owner")
    save(api, root, owner, propose(preview(api, root, owner), 987_654), "pending")
    save(api, root, admin, review(preview(api, root, admin)), "approved")
    approved = preview(api, root, owner)
    month = approved["month"]
    opened = advance_month(monkeypatch, datetime.fromisoformat(approved["approved_at"]))
    assert analysis(api, root, owner, month) == expected(5)
    advance_month(monkeypatch, opened)
    assert analysis(api, root, admin, month) == expected(6)  # no net receipt
    assert analysis(api, root, admin, "2000-01") == expected(1)
    legacy = history(api, root, owner, month)
    base = dict(campaign_id=root.rsplit("/", 1)[1], month=month, months=legacy)
    query = {"month": month, "analysis": "true"}
    response = api.get(root + PATH, headers=owner["headers"], params=dict(query, analysis="false"))
    assert accepted(response) == base
    assert accepted(api.get(root + PATH, headers=owner["headers"], params=query)) == dict(base, analysis=expected(6))
    assert api.get(root + PATH, params=query).status_code == 401
    for actor in (operator, sales, business, editor, stranger, customer):
        denied = api.get(root + PATH, headers=actor["headers"], params=query)
        assert denied.status_code in (403, 404)
        assert "987654" not in denied.text and "net_variance_vnd" not in denied.text
    wrong_tenant = root.replace(owner["tenant"], operator["tenant"])
    assert api.get(wrong_tenant + PATH, headers=operator["headers"], params=query).status_code == 404
    for invalid in ({"analysis": "true"}, dict(query, month="1999-12"), dict(query, analysis="invalid")):
        assert api.get(root + PATH, headers=owner["headers"], params=invalid).status_code == 422


def test_variance_closes_at_local_midnight_and_recomputes_overlapping_windows(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    owner, admin, root = walk.owner, walk.approver, walk.root

    def approve(amount):
        save(api, root, owner, propose(preview(api, root, owner), amount), "pending")
        save(api, root, admin, review(preview(api, root, admin)), "approved")

    def adjust(revision, at, step, amount):
        walk.send("sales", owner, rfq_id="order", expected_revision=revision, step=step,
                  reason="Đối chiếu chứng từ.", occurred_at=at.isoformat(), amount_vnd=amount)

    initial = report(api, root, owner)["as_of"]
    walk.request("order", initial)
    walk.serve("order", initial, 350_000)
    approve(120_000)
    first = advance_month(monkeypatch, datetime.fromisoformat(initial))
    m1 = first.strftime("%Y-%m")
    adjust(6, first, "refund", 50_000)
    approve(0)
    second = advance_month(monkeypatch, first)
    m2 = second.strftime("%Y-%m")
    boundary = second.replace(day=1).astimezone(timezone.utc)
    before = boundary - timedelta(microseconds=1)
    monkeypatch.setattr(Store, "now", lambda self: before)
    assert analysis(api, root, owner, m1) == expected(5)
    monkeypatch.setattr(Store, "now", lambda self: boundary)
    deficit = expected(6, below=1, net=-170_000, absolute=170_000, peak=m1)
    assert analysis(api, root, admin, m1) == deficit
    adjust(7, second.replace(day=1), "correct", 520_000)
    # The live row has a real delta, but it is not closed yet.
    rows = history(api, root, owner, m2)
    assert [r["variance_vnd"] for r in rows[:2]] == [170_000, -170_000]
    assert analysis(api, root, owner, m2) == dict(deficit, closed_count=5)
    third = advance_month(monkeypatch, second)
    assert analysis(api, root, owner, m2) == expected(6, above=1, below=1, net=0, absolute=340_000, peak=m2)
    alternate = next(cid for cid in walk.scope["campaigns"] if cid != walk.cid)
    assert analysis(api, walk.base + "/campaigns/" + alternate, owner, m2) == expected(6)

    # A late correction changes only the second month's actual and dependent windows.
    adjust(8, second, "correct", 520_001)
    assert analysis(api, root, admin, m1) == deficit
    assert analysis(api, root, admin, m2) == expected(6, above=1, below=1, net=1, absolute=340_001, peak=m2)
    assert history(api, root, owner, m2) == [dict(rows[0], net_vnd=170_001, variance_vnd=170_001), *rows[1:]]
    later = third
    for _ in range(5):
        later = advance_month(monkeypatch, later)
    eighth = later.strftime("%Y-%m")
    seventh = (later - timedelta(days=4)).strftime("%Y-%m")
    assert analysis(api, root, admin, seventh) == expected(6, above=1, net=170_001, absolute=170_001, peak=m2)
    assert analysis(api, root, admin, eighth) == expected(5)


def approved(month, amount, net):
    return dict(missing(month, net), status="approved", amount_vnd=amount,
                variance_vnd=None if net is None else net - amount, revision=2)


def test_variance_ignores_open_unapproved_and_absent_actuals():
    rows = [approved("2028-04", 1, 5), approved("2028-03", 0, None),
            dict(missing("2028-02", 1), status="expired", amount_vnd=50),
            dict(missing("2028-01", 2), status="rejected", amount_vnd=30),
            missing("2027-12", 100), missing("2027-11")]
    assert revops_forecast.analyze_variance(rows, "2028-04") == expected(5)
    assert revops_forecast.analyze_variance(rows, "2028-05") == expected(6, above=1, net=4, absolute=4, peak="2028-04")


def test_variance_distinguishes_exact_zero_from_no_comparison():
    rows = [approved("2000-01", 0, 0)]
    assert revops_forecast.analyze_variance(rows, "2000-01") == expected(0)
    assert revops_forecast.analyze_variance(rows, "2000-02") == expected(1, exact=1, net=0, absolute=0)
    rows.insert(0, approved("2000-02", 17, 17))
    assert revops_forecast.analyze_variance(rows, "2000-03") == expected(2, exact=2, net=0, absolute=0)


def test_variance_keeps_exact_signed_totals_and_latest_tie():
    limit = 9_000_000_000_000
    rows = [approved("2028-04", 30, 30), approved("2028-03", limit, -1),
            approved("2028-02", 0, limit + 1), approved("2028-01", 9, 8)]
    original = [row.copy() for row in rows]
    assert revops_forecast.analyze_variance(rows, "2028-05") == expected(
        4, above=1, below=2, exact=1, net=-1, absolute=18_000_000_000_003, peak="2028-03")
    assert rows == original
