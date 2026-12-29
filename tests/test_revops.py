"""V2-W06. Reconcile opportunity outcomes, simulated media and dated order receipts without mixing their scopes."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app import c3_assets
from app.knowledge_store import Store
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_channel_editions import commission, workforce as workforce_fixture
from test_claim_desk import reader
from test_owner_overview import Walk
from test_registry import PG, pool as pool_fixture
from test_rfq_aftercare import bind_form, care, decision, lose, settle, win
from test_rfq_consultation import ROUTE, SALES, sqlite_consultation, stocked_facts
from test_rfq_quotes import OWNER, quote_journey, sqlite_quotes
from test_sales_journey_reliability import transition
from test_studio_postgres import agency_draft


pool, workforce = pool_fixture, workforce_fixture
LOCAL = timezone(timedelta(hours=7))


def advance_month(monkeypatch, moment):
    """Move the lab journal clock into the following VN month, leaving authentication time alone."""
    start = moment.astimezone(LOCAL).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    later = (start + timedelta(days=32)).replace(day=2)
    monkeypatch.setattr(Store, "now", lambda self: later.astimezone(timezone.utc))
    return later


def report(api, root, actor, month=None):
    params = {"month": month} if month is not None else {}
    data = accepted(api.get(root + "/revops", headers=actor["headers"], params=params))
    assert data["campaign_id"] == root.rsplit("/", 1)[1] and data["synthetic"] and data["currency"] == "VND"
    if month is not None:
        assert data["month"] == month
    return data


def match_period(api, root, owner, view):
    period, = accepted(api.get(root + "/period-report", headers=owner["headers"], params={
        "from_month": view["month"], "to_month": view["month"],
    }))["periods"]
    assert view["figures"] == period["figures"] and view["recorded_late"] == period["recorded_late"]
    assert view["status"] == period["status"]


def check_outcomes(api, owner, operator, sales, alternate, base, plan, first, second):
    root = base + "/campaigns/" + plan["campaign_id"]
    desk = root + "/business-desk"

    def summary(actor, role):
        return api.get(desk + "/" + role + "/revops", headers=actor["headers"])

    def check_summary(expected):
        for actor, role in ((operator, ROUTE), (owner, OWNER)):
            view = accepted(summary(actor, role))
            assert set(view) == {"month", "status", "as_of", "won", "lost", "closed", "win_rate",
                                 "recommendations", "campaign_id", "synthetic", "feedback"}
            assert all(view[key] == expected[key] for key in view if key not in {"as_of", "recommendations"})
            assert all(text not in str(view) for text in ("VND", "2.150.000", "2,150,000", "2150000", first["entity_id"]))

    # A role in the handoff workflow alone confers no access to the money journal.
    assert summary(sales, SALES).status_code == summary(sales, ROUTE).status_code == 404
    assert summary(owner, ROUTE).status_code == 404
    for actor in (operator, sales, alternate):
        assert api.get(root + "/revops", headers=actor["headers"]).status_code == 404
    assert api.get(root + "/revops").status_code == 401
    assert api.get(root.replace(owner["tenant"], operator["tenant"]) + "/revops", headers=operator["headers"]).status_code == 404
    initial = report(api, root, owner)
    assert initial["status"] == "running" and initial["closed"] == 0 and initial["win_rate"] is None
    assert initial["figures"]["net_vnd"] is initial["attributed_vnd"] is initial["unattributed_vnd"] is None

    check_summary(initial)
    bind_form(api, owner, base, second, "offers")
    won = win(api, owner, sales, base, plan, first)
    pending = report(api, root, owner)
    assert (pending["won"], pending["lost"], pending["closed"], pending["win_rate"]) == (1, 0, 1, 1)
    assert pending["figures"]["net_vnd"] is None  # a commercial win has no payment receipt yet
    reason = "Khách chưa có kế hoạch mua trong quý này."
    lost = lose(api, sales, base, plan, second, reason)
    queued = care(plan, second, "nurture", 4)
    receipt = accepted(decision(api, desk, operator, ROUTE, queued))
    assert accepted(decision(api, desk, operator, ROUTE, queued)) == receipt
    settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000)
    settle(api, owner, base, plan, first, "refund", 7, amount_vnd=150_000, reason="Hoàn tiền vận chuyển.")

    # Each landing is known, but neither session is evidence for an executed media action.
    view = report(api, root, owner)
    assert (view["won"], view["lost"], view["closed"], view["win_rate"]) == (1, 1, 2, 0.5)
    assert view["cost_vnd"] is None and not view["sources"]
    assert view["attributed_vnd"] == 0 and view["unattributed_entries"] == 2
    assert view["unattributed_vnd"] == view["figures"]["net_vnd"] == 2_000_000
    assert view["recommendations"] and all(isinstance(r, str) and r.strip() for r in view["recommendations"])
    assert all(secret not in str(view) for secret in (
        first["entity_id"], second["entity_id"], reason, "0900 000 681", "Lê An",
        won["opportunity"]["order_id"], lost["opportunity"]["id"], sales["id"],
    ))
    match_period(api, root, owner, view)
    check_summary(view)
    sandbox = accepted(api.get(root + "/sandbox", headers=owner["headers"]))["report"]
    assert sandbox["unattributed_revenue_vnd"] == view["unattributed_vnd"]
    assert sandbox["confirmed_revenue_vnd"] == view["figures"]["net_vnd"]

    settle(api, owner, base, plan, first, "cancel", 8, reason="Khách hủy sau khi chốt.")
    cancelled = report(api, root, owner)
    assert (cancelled["won"], cancelled["lost"], cancelled["closed"], cancelled["win_rate"]) == (1, 1, 2, 0.5)
    assert cancelled["figures"]["cancellations_vnd"] == 2_000_000
    assert cancelled["figures"]["net_vnd"] == cancelled["unattributed_vnd"] == 0
    # Net zero must not hide three money receipts with missing attribution.
    assert cancelled["unattributed_entries"] == 3
    match_period(api, root, owner, cancelled)
    check_summary(cancelled)
    accepted(api.post(desk + "/grants", headers=owner["headers"], json={
        "key": uuid4().hex, "subject": operator["id"], "role": ROUTE, "enabled": False, "expected_revision": 1,
    }))
    assert summary(operator, ROUTE).status_code == 404


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_revops_sqlite(api, workforce, monkeypatch):
    sqlite_quotes(api, workforce, monkeypatch, check_outcomes)


@PG
def test_revops_postgres(pool):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snapshot, *_: plan.update(commission(api, base, owner, campaign, snapshot)))
    quote_journey(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), check_outcomes)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_consultation_rejection_is_not_a_closed_deal(api, workforce, monkeypatch):
    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        root = base + "/campaigns/" + plan["campaign_id"]
        cmd = transition(plan["id"], first["entity_id"], "reject", 2, reason="Số lượng dưới mức tối thiểu.")
        rejected = accepted(decision(api, root + "/business-desk", sales, SALES, cmd))["value"]
        assert "opportunity" not in rejected
        view = report(api, root, owner)
        assert view["lost"] == view["closed"] == 0 and view["win_rate"] is None

    sqlite_consultation(api, workforce, monkeypatch, inspect)


def test_refund_and_late_correction_leave_opening_forecast_intact(api, agency, monkeypatch):
    # Walk isolates document QA. Media authorization, spend lock and all money events use the sandbox API.
    walk = Walk(api, agency, CASES[0], monkeypatch)
    plan = walk.plan()
    owner, root = walk.owner, walk.root
    walk.schedule("search", 7_000)
    terms = walk.lock(10_000)
    walk.send("approve_spend_lock", walk.approver, expected_digest=terms["digest"])
    walk.run("search")
    cost = report(api, root, owner)
    source, = cost["sources"]
    assert cost["cost_vnd"] == source["cost_vnd"] == 7_000 and source["action_id"] == "search"
    assert source["net_vnd"] is None and cost["figures"]["net_vnd"] is None

    action, = accepted(api.get(root + "/sandbox", headers=owner["headers"]))["actions"]
    at = action["executed_at"]
    walk.send("session", owner, session_id="visit", actor_key="visitor", action_id="search", occurred_at=at)
    walk.send("rfq", owner, rfq_id="linked", product_id=plan["product_id"], unit=plan["selling_unit"],
              quantity="2", location="Xưởng", required_date="2027-03-01", contact_purpose="quote_request", session_id="visit", occurred_at=at)
    walk.serve("linked", at, 500_000)
    walk.request("unlinked", at)
    walk.serve("unlinked", at, 300_000)
    sold = report(api, root, walk.approver)
    source, = sold["sources"]
    assert (sold["attributed_vnd"], sold["unattributed_vnd"], sold["figures"]["net_vnd"]) == (500_000, 300_000, 800_000)
    assert sold["unattributed_entries"] == 1
    assert source["action_id"] == "search" and source["net_vnd"] == 500_000 and source["cost_vnd"] == 7_000
    assert sold["closed"] == 0 and sold["win_rate"] is None  # legacy manual orders are not opportunities
    assert sold["forecast"]["forecast_vnd"] is None
    match_period(api, root, owner, sold)

    sibling, = walk.scope["campaigns"] - {walk.cid}
    other = report(api, walk.base + "/campaigns/" + sibling, owner)
    assert other["figures"]["net_vnd"] is None and other["cost_vnd"] is None and not other["sources"]
    for actor in (walk.customer, walk.stranger):
        assert api.get(root + "/revops", headers=actor["headers"]).status_code == 404
    for bad in ("2025-1", "2025-13", "1999-12", "2099-12"):
        assert api.get(root + "/revops", headers=owner["headers"], params={"month": bad}).status_code == 422

    next_day = advance_month(monkeypatch, datetime.fromisoformat(at))
    start = next_day.replace(day=1).astimezone(timezone.utc)
    current = next_day.strftime("%Y-%m")
    opening = report(api, root, owner, current)
    assert opening["forecast"]["previous_month"] == sold["month"]
    assert opening["forecast"]["method"] == "prior_month_net_at_open"
    assert opening["forecast"]["forecast_vnd"] == 800_000
    assert opening["forecast"]["previous_forecast_vnd"] is opening["forecast"]["variance_vnd"] is None

    # Backdated by a single second across midnight in Viet Nam. Today we know more about the prior
    # month than we knew at opening; this must not improve (or worsen) the benchmark retrospectively.
    walk.send("sales", owner, rfq_id="unlinked", step="correct", expected_revision=6,
              occurred_at=(start - timedelta(seconds=1)).isoformat(), amount_vnd=350_000, reason="Sửa giá ghi nhận.")
    refund = dict(rfq_id="linked", step="refund", expected_revision=6, occurred_at=start.isoformat(),
                  amount_vnd=120_000, reason="Hoàn một phần.", key="one-refund")
    returned = walk.send("sales", owner, **refund)
    assert walk.send("sales", owner, **refund) == returned
    prior = report(api, root, owner, sold["month"])
    assert prior["figures"]["net_vnd"] == 850_000 and prior["recorded_late"] == 1
    assert prior["unattributed_vnd"] == 350_000 and prior["attributed_vnd"] == 500_000
    assert prior["unattributed_entries"] == 2
    match_period(api, root, owner, prior)

    advance_month(monkeypatch, next_day)
    ended = report(api, root, owner, current)
    assert ended["status"] == "ended" and ended["figures"]["refunds_vnd"] == 120_000
    assert ended["figures"]["net_vnd"] == ended["attributed_vnd"] == -120_000 and ended["unattributed_vnd"] == 0
    assert ended["unattributed_entries"] == 0
    refund_source, = ended["sources"]
    assert refund_source["net_vnd"] == -120_000 and refund_source["action_id"] == "search"
    assert ended["cost_vnd"] is refund_source["cost_vnd"] is None
    forecast = ended["forecast"]
    assert forecast["previous_actual_vnd"] == 850_000 and forecast["forecast_vnd"] == 800_000
    assert forecast["variance_vnd"] == -920_000
    match_period(api, root, owner, ended)
    assert report(api, root, owner)["forecast"]["previous_forecast_vnd"] == 800_000
