"""MS181. Reconcile an approved variance to its signed journal, including late entries."""
from datetime import datetime, timedelta, timezone
import re

from app.knowledge_store import Store
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_campaign_role_desk import rfq_handoff
from test_claim_desk import reader
from test_forecast_history import history
from test_owner_overview import Walk
from test_revops import advance_month, report
from test_revops_forecast import preview, propose, review, save
from test_sales_journey_reliability import grant

PATH = "/revops/forecast/trace"


def approve(api, root, owner, admin, amount):
    save(api, root, owner, propose(preview(api, root, owner), amount), "pending")
    save(api, root, admin, review(preview(api, root, admin)), "approved")
    return preview(api, root, admin)


def check_adjustments(api, root, actor, page, expected, *, reductions=None):
    query = dict(month=page["month"], adjustments="true")
    if page["offset"]:
        query.update(offset=page["offset"], snapshot=page["snapshot"])
    if reductions is not None:
        query["reductions"] = "true"
        page = dict(page, reductions=reductions)
    response = api.get(root + PATH, headers=actor["headers"], params=query)
    assert "no-store" in response.headers["cache-control"]
    groups = {key: dict(entry_count=n, net_vnd=value) for key, (n, value) in expected.items()}
    assert accepted(response) == dict(page, adjustments=groups)
    assert sum(r["entry_count"] for r in groups.values()) == page["entry_count"]
    assert sum(r["net_vnd"] for r in groups.values()) == page["net_vnd"]


def trace(api, root, actor, month, **params):
    response = api.get(root + PATH, headers=actor["headers"], params=dict(month=month, **params))
    assert "no-store" in response.headers["cache-control"]
    data = accepted(response)
    assert set(data) == {"campaign_id", "month", "revision", "amount_vnd", "net_vnd", "variance_vnd",
                         "entry_count", "late_count", "snapshot", "offset", "next_offset", "entries"}
    assert data["month"] == month and data["campaign_id"] == root.rsplit("/", 1)[1]
    assert re.fullmatch("[0-9a-f]{64}", data["snapshot"])
    assert data["offset"] == params.get("offset", 0)
    end = min(data["offset"] + params.get("limit", 10), data["entry_count"])
    assert len(data["entries"]) == end - data["offset"] > 0
    assert data["next_offset"] == (end if end < data["entry_count"] else None)
    for row in data["entries"]:
        assert set(row) == {"receipt_id", "rfq_id", "kind", "amount_vnd", "sale_month", "occurred_at",
                            "recorded_at", "late", "running_variance_vnd"}
        assert type(row["late"]) is bool
    return data


def offset_window(api, agency, monkeypatch):
    """Build a real page starting at offset 40 for the shared parameter contract."""
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    root, owner = walk.root, walk.owner
    walk.request("order", report(api, root, owner)["as_of"])
    approved = approve(api, root, owner, walk.approver, 120_000)
    opened = advance_month(monkeypatch, datetime.fromisoformat(approved["approved_at"]))
    walk.serve("order", opened.isoformat(), 350_000)
    for i in range(40):
        walk.send("sales", owner, rfq_id="order", expected_revision=6 + i, step="refund", amount_vnd=1_000,
                  reason="Đối chiếu hoàn tiền.", occurred_at=opened.isoformat(), key=f"trace-page-{i}")
    advance_month(monkeypatch, opened)
    first = trace(api, root, owner, approved["month"])
    assert first["entry_count"] == 41
    return root, owner, dict(month=approved["month"], snapshot=first["snapshot"])


def test_trace_is_finance_only_and_requires_a_closed_comparable_month(api, agency, monkeypatch):
    owner, desk, _, operator, sales, stranger, _ = rfq_handoff(api, agency)
    _, _, ((customer, _), _) = agency
    root = desk.removesuffix("/business-desk")
    admin, editor, business = (reader(api, owner, role) for role in ("admin", "editor", "viewer"))
    grant(api, desk, owner, business, "business_owner")
    approved = approve(api, root, owner, admin, 987_654)
    month = approved["month"]
    params = {"month": month}

    def status(query):
        return api.get(root + PATH, headers=owner["headers"], params=query).status_code

    assert status(params) == 422  # future
    opened = advance_month(monkeypatch, datetime.fromisoformat(approved["approved_at"]))
    assert status(params) == 422  # still open
    advance_month(monkeypatch, opened)
    assert status(params) == 409  # no receipts, even though approved
    assert status({"month": "2000-01"}) == 409  # no approved forecast
    for invalid in ({}, {"month": "1999-12"}, {"month": "2028-13"}, dict(params, limit=0),
                    dict(params, limit=26), dict(params, offset=-1), dict(params, offset=1),
                    dict(params, offset=100_001, snapshot="a" * 64), dict(params, snapshot="short")):
        assert status(invalid) == 422
    assert api.get(root + PATH, params=params).status_code == 401
    for actor in (operator, sales, business, editor, stranger, customer):
        denied = api.get(root + PATH, headers=actor["headers"], params=params)
        assert denied.status_code in (403, 404)
        assert all(key not in denied.text for key in ("987654", "entry_count", "variance_vnd"))
    wrong_tenant = root.replace(owner["tenant"], operator["tenant"])
    assert api.get(wrong_tenant + PATH, headers=operator["headers"], params=params).status_code == 404


def test_trace_reconciles_signed_entries_and_zero_net_across_pages(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    root, owner, admin = walk.root, walk.owner, walk.approver
    initial = report(api, root, owner)["as_of"]
    walk.request("order", initial)
    approved = approve(api, root, owner, admin, 120_000)
    month = approved["month"]
    opened = advance_month(monkeypatch, datetime.fromisoformat(approved["approved_at"]))
    at = opened.isoformat()
    walk.serve("order", at, 350_000)
    refund = dict(rfq_id="order", expected_revision=6, step="refund", amount_vnd=50_000,
                  occurred_at=at, reason="Lý do hoàn tiền riêng.", key="trace-refund-once")
    event = walk.send("sales", owner, **refund)
    assert walk.send("sales", owner, **refund) == event
    corrected = walk.send("sales", owner, rfq_id="order", expected_revision=7, step="correct", amount_vnd=400_000,
                          reason="Lý do sửa riêng.", occurred_at=at)
    cancelled = walk.send("sales", owner, rfq_id="order", expected_revision=8, step="cancel",
                          reason="Lý do hủy riêng.", occurred_at=at)
    boundary = advance_month(monkeypatch, opened).replace(day=1).astimezone(timezone.utc)
    monkeypatch.setattr(Store, "now", lambda self: boundary - timedelta(microseconds=1))
    assert api.get(root + PATH, headers=owner["headers"], params=dict(month=month)).status_code == 422
    monkeypatch.setattr(Store, "now", lambda self: boundary)
    full = trace(api, root, owner, month)
    assert full == trace(api, root, admin, month, limit=25)
    assert full["entry_count"] == 4 and full["late_count"] == 0
    assert (full["revision"], full["amount_vnd"], full["net_vnd"], full["variance_vnd"]) == (2, 120_000, 0, -120_000)
    assert all(s not in str(full) for s in ("Lý do", owner["id"], admin["id"], approved["proposal_id"], refund["key"]))
    view = history(api, root, owner, month)[0]
    assert all(full[k] == view[k] for k in ("revision", "amount_vnd", "net_vnd", "variance_vnd"))
    period, = accepted(api.get(root + "/period-report", headers=owner["headers"],
                               params={"from_month": month, "to_month": month}))["periods"]
    lines = full["entries"]
    assert [(r["kind"], r["amount_vnd"], r["running_variance_vnd"]) for r in lines] == [
        ("sale", 350_000, 230_000), ("refund", -50_000, 180_000),
        ("correction", 50_000, 230_000), ("cancellation", -350_000, -120_000)]
    assert [r["receipt_id"] for r in lines[1:]] == [e["id"] for e in (event, corrected, cancelled)]
    for row, entry in zip(lines, period["entries"], strict=True):
        assert row["late"] is False and row["rfq_id"] == "order" and row["sale_month"] == month
        assert all(row[k] == v for k, v in entry.items() if k != "month")

    # All movements occurred at the same instant. The journal's sequence is the tie breaker.
    first = trace(api, root, owner, month, limit=3)
    snapshot = first["snapshot"]
    last = trace(api, root, admin, month, offset=first["next_offset"], snapshot=snapshot, limit=3)
    assert snapshot == full["snapshot"] == last["snapshot"]
    assert first["entries"] + last["entries"] == lines
    assert last["entry_count"] == 4 and last["variance_vnd"] == lines[-1]["running_variance_vnd"]
    assert api.get(root + PATH, headers=owner["headers"], params=dict(month=month, offset=4, snapshot=snapshot)).status_code == 422
    other = next(cid for cid in walk.scope["campaigns"] if cid != walk.cid)
    denied = api.get(walk.base + "/campaigns/" + other + PATH, headers=owner["headers"], params=dict(month=month))
    assert denied.status_code == 409 and event["id"] not in denied.text


def test_trace_rejects_stale_pages_even_if_late_entries_offset(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    root, owner, admin = walk.root, walk.owner, walk.approver
    initial = report(api, root, owner)
    walk.request("prior", initial["as_of"])
    walk.serve("prior", initial["as_of"], 350_000)
    month = approve(api, root, owner, admin, 0)["month"]
    opened = advance_month(monkeypatch, datetime.fromisoformat(initial["as_of"]))

    def move(step, revision, amount):
        return walk.send("sales", owner, rfq_id="prior", expected_revision=revision, step=step, amount_vnd=amount,
                         reason="Đối chiếu theo kỳ.", occurred_at=opened.isoformat())

    move("refund", 6, 50_000)
    move("correct", 7, 300_000)
    advance_month(monkeypatch, opened)
    # Prior month has a sale, but no approved forecast.
    assert api.get(root + PATH, headers=owner["headers"], params=dict(month=initial["month"])).status_code == 409
    first = trace(api, root, admin, month, limit=1)
    assert first["variance_vnd"] == first["net_vnd"] == -100_000
    assert first["late_count"] == 0 and first["entry_count"] == 2
    params = dict(month=month, limit=1, offset=first["next_offset"], snapshot=first["snapshot"])
    assert api.get(root + PATH, headers=owner["headers"], params=params).status_code == 200
    move("correct", 8, 320_000)
    move("refund", 9, 20_000)
    stale = api.get(root + PATH, headers=owner["headers"], params=params)
    assert stale.status_code == 409 and "entries" not in stale.json()
    current = trace(api, root, owner, month)
    assert current["snapshot"] != first["snapshot"]
    assert current["net_vnd"] == current["variance_vnd"] == first["net_vnd"]
    assert current["late_count"] == 2 and current["entry_count"] == 4
    assert all(row["sale_month"] == initial["month"] and row["rfq_id"] == "prior" for row in current["entries"])
    assert [(row["amount_vnd"], row["late"], row["running_variance_vnd"]) for row in current["entries"]] == [
        (-50_000, False, -50_000), (-50_000, False, -100_000), (20_000, True, -80_000), (-20_000, True, -100_000)]
    stale_adjusted = api.get(root + PATH, headers=owner["headers"], params=params | {"adjustments": "true"})
    assert stale_adjusted.status_code == 409 and "adjustments" not in stale_adjusted.json()
    check_adjustments(api, root, admin, current, dict(
        sale=(0, 0), refund=(2, -70_000), cancellation=(0, 0),
        correction_up=(1, 20_000), correction_down=(1, -50_000)))
