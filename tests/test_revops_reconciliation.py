"""V2-R05: aggregate explicit close factors separately from signed revenue by source."""
from datetime import datetime
from uuid import uuid4

import pytest

from app import c3_assets
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_channel_editions import commission, workforce as workforce_fixture
from test_claim_desk import reader
from test_owner_overview import Walk
from test_registry import PG, pool as pool_fixture
from test_revops import advance_month, match_period, report
from test_rfq_aftercare import bind_form, care, decision, settle
from test_rfq_consultation import ROUTE, SALES, stocked_facts
from test_rfq_quotes import OWNER, quote_journey, sqlite_quotes
from test_sales_journey_reliability import transition
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture


def groups(view):
    data = view["reconciliation"]
    index = {(r["action_id"], r["gap"]): r for r in data}
    assert len(data) == len(index)
    for r in data:
        assert set(r) == {"action_id", "gap", "entry_count", "figures"}
        assert bool(r["action_id"]) != bool(r["gap"]) and r["entry_count"] > 0
        f = r["figures"]
        assert set(f) == set(view["figures"])
        assert f["net_vnd"] == f["sales_vnd"] + f["corrections_vnd"] - f["refunds_vnd"] - f["cancellations_vnd"]
    if data:
        for field, amount in view["figures"].items():
            assert sum(r["figures"][field] for r in data) == amount
        assert sum(r["entry_count"] for r in data if r["gap"]) == view["unattributed_entries"]
        for key, label in (("gap", "unattributed_vnd"), ("action_id", "attributed_vnd")):
            assert sum(r["figures"]["net_vnd"] for r in data if r[key]) == view[label]
    return index


def test_media_costs_and_money_movements_reconcile_without_hiding_zero_net_gaps(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    plan = walk.plan()
    root, owner = walk.root, walk.owner
    walk.schedule("search", 7_000)
    lock = walk.lock(10_000)
    walk.send("approve_spend_lock", walk.approver, expected_digest=lock["digest"])
    walk.run("search")
    spend = report(api, root, owner)
    assert spend["cost_vnd"] == 7_000 and not groups(spend) and spend["feedback"] == []
    action, = accepted(api.get(root + "/sandbox", headers=owner["headers"]))["actions"]
    at = action["executed_at"]
    for rid, source, amount in (("sale-a", "search", 500_000), ("sale-b", "search", 300_000), ("direct", None, 60_000)):
        visit = "visit-" + rid
        walk.send("session", owner, session_id=visit, actor_key="same-visitor", action_id=source, occurred_at=at)
        walk.send("rfq", owner, rfq_id=rid, product_id=plan["product_id"], unit=plan["selling_unit"],
                  quantity="2", location="Xưởng", required_date="2027-03-01", contact_purpose="quote_request",
                  session_id=visit, occurred_at=at)
        walk.serve(rid, at, amount)
    walk.request("no-visit", at)
    walk.serve("no-visit", at, 120_000)

    def adjust(rid, step, revision, **fields):
        return walk.send("sales", owner, rfq_id=rid, expected_revision=revision, step=step, occurred_at=at,
                         reason="Đối chiếu riêng theo đơn.", **fields)

    adjust("sale-a", "correct", 6, amount_vnd=450_000)
    refund = adjust("sale-a", "refund", 7, amount_vnd=100_000, key="partial-refund")
    assert adjust("sale-a", "refund", 7, amount_vnd=100_000, key="partial-refund") == refund
    adjust("sale-b", "cancel", 6)
    adjust("no-visit", "cancel", 6)
    view = report(api, root, walk.approver)
    match_period(api, root, owner, view)
    index = groups(view)
    assert set(index) == {("search", None), (None, "missing_session"), (None, "missing_action")}
    assert view["sources"] == [{"action_id": "search", "cost_vnd": 7_000, "net_vnd": 350_000}]
    media = index["search", None]
    assert media["entry_count"] == 5
    assert media["figures"] == dict(sales_vnd=800_000, corrections_vnd=-50_000, refunds_vnd=100_000,
                                    cancellations_vnd=300_000, net_vnd=350_000)
    assert index[None, "missing_session"]["entry_count"] == 2
    assert index[None, "missing_session"]["figures"]["net_vnd"] == 0
    assert index[None, "missing_action"]["figures"]["net_vnd"] == 60_000
    assert view["figures"]["net_vnd"] == 410_000 and view["feedback"] == []
    assert all(text not in str(view) for text in ("sale-a", "no-visit", "same-visitor", "Đối chiếu riêng theo đơn."))
    for actor in (walk.stranger, walk.customer):
        assert api.get(root + "/revops", headers=actor["headers"]).status_code == 404
    sibling, = walk.scope["campaigns"] - {walk.cid}
    assert groups(report(api, walk.base + "/campaigns/" + sibling, owner)) == {}

    # A new month's refund has a source but no new media spend.
    later = advance_month(monkeypatch, datetime.fromisoformat(at))
    walk.send("sales", owner, rfq_id="sale-a", expected_revision=8, step="refund", occurred_at=later.isoformat(),
              amount_vnd=15_000, reason="Hoàn tiếp theo đơn.")
    next_view = report(api, root, owner)
    assert next_view["cost_vnd"] is None
    row, = groups(next_view).values()
    assert row["action_id"] == "search" and row["entry_count"] == 1 and row["figures"]["net_vnd"] == -15_000
    assert groups(report(api, root, owner, view["month"])) == index


def factors(view):
    rows = view["feedback"]
    assert all(set(r) == {"code", "won", "lost", "next_check"} and r["next_check"].strip()
               and r["won"] + r["lost"] > 0 for r in rows)
    assert len({r["code"] for r in rows}) == len(rows)
    for key in ("won", "lost"):
        assert sum(r[key] for r in rows) == view[key]
    return {r["code"]: (r["won"], r["lost"]) for r in rows}


def check_factors(api, owner, operator, sales, alternate, base, plan, first, second):
    root = base + "/campaigns/" + plan["campaign_id"]
    desk = root + "/business-desk"
    a, b = first["entity_id"], second["entity_id"]
    reason = "Khách cần xem lại giá nội bộ."
    bind_form(api, owner, base, second, "offers")

    def submit(body, actor=sales, role=SALES):
        return decision(api, desk, actor, role, body)

    def cmd(rid, step, revision, **fields):
        return transition(plan["id"], rid, step, revision, kind="quotation", **fields)

    def summary(actor, role):
        return api.get(f"{desk}/{role}/revops", headers=actor["headers"])

    draft = cmd(a, "draft", 3)
    assert submit({**draft, "outcome_factor": "price"}).status_code in (409, 422)
    version, = accepted(submit(draft))["value"]["opportunity"]["versions"]
    approve = cmd(a, "approve", 4, quote_digest=version["digest"])
    assert submit({**approve, "outcome_factor": "supply"}, owner, OWNER).status_code in (409, 422)
    accepted(submit(approve, owner, OWNER))
    win = cmd(a, "win", 5, quote_digest=version["digest"], outcome_factor="price")
    assert submit(win).status_code in (409, 422)
    won = accepted(submit({**win, "reason": reason}))
    assert won["value"]["opportunity"]["outcome_factor"] == "price"
    lose = cmd(b, "lose", 3, reason=reason, outcome_factor="timing")
    for code in ("unclassified", "bad-code"):
        assert submit({**lose, "outcome_factor": code}).status_code in (409, 422)
    assert submit(lose, alternate).status_code == 404
    lost = accepted(submit(lose))
    assert lost["value"]["opportunity"]["outcome_factor"] == "timing"
    assert accepted(submit(lose)) == lost
    assert submit({**lose, "outcome_factor": "other"}).status_code == 409
    accepted(submit(care(plan, second, "nurture", 4), operator, ROUTE))
    settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000)
    settle(api, owner, base, plan, first, "cancel", 7, reason="Hủy sau khi chốt.")

    # A Sales rejection requires an opportunity to carry a factor. Never guess a factor from prose.
    source = first["value"]["landing_source"]
    package = f"{base}/deliverables/{source['document_id']}/studio/production/{source['package_id']}"
    for code in ("price", None):
        visit = accepted(api.post(package + "/visits", headers=owner["headers"], json={"request_id": uuid4().hex}))
        event = accepted(api.post(package + "/submissions", headers=owner["headers"], json={
            "request_id": uuid4().hex, "visit_id": visit["entity_id"], "contract_digest": source["intake_contract_digest"],
            "consent": True, "answers": first["value"]["intake"]["answers"]}))
        rid = event["entity_id"]
        accepted(submit(transition(plan["id"], rid, "assign", 1, assignee_id=sales["id"]), operator, ROUTE))
        premature = transition(plan["id"], rid, "reject", 2, reason=reason, outcome_factor="fit")
        assert submit(premature).status_code in (409, 422)
        accepted(submit(transition(plan["id"], rid, "accept", 2, reason="Đủ thông tin.")))
        reject = transition(plan["id"], rid, "reject", 3, reason=reason)
        if code:
            reject["outcome_factor"] = code
        closed = accepted(submit(reject))
        assert closed["value"]["opportunity"].get("outcome_factor") == code

    view = report(api, root, owner)
    assert factors(view) == {"price": (1, 1), "timing": (0, 1), "unclassified": (0, 1)}
    assert view["closed"] == 4
    gap, = groups(view).values()
    assert gap["gap"] == "missing_action" and gap["entry_count"] == 2 and gap["figures"]["net_vnd"] == 0
    hidden = (reason, first["entity_id"], b, sales["id"], "0900 000 681", "Lê An",
              won["value"]["opportunity"]["order_id"], lost["value"]["opportunity"]["id"])
    assert all(text not in str(view) for text in hidden)
    for actor, role in ((owner, OWNER), (operator, ROUTE)):
        response = summary(actor, role)
        assert "no-store" in response.headers["cache-control"]
        public = accepted(response)
        assert factors(public) == factors(view)
        assert all(text not in str(public) for text in (*hidden, "reconciliation", "vnd", "VND", "2150000", "sources"))
    assert api.get(root + "/revops", headers=operator["headers"]).status_code == 404
    assert summary(sales, SALES).status_code == 404
    accepted(api.post(desk + "/grants", headers=owner["headers"], json={
        "key": uuid4().hex, "subject": operator["id"], "role": ROUTE, "enabled": False, "expected_revision": 1}))
    assert summary(operator, ROUTE).status_code == 404


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_first_close_feedback_and_privacy_sqlite(api, workforce, monkeypatch):
    sqlite_quotes(api, workforce, monkeypatch, check_factors)


@PG
def test_first_close_feedback_and_privacy_postgres(pool):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snap, *_: plan.update(commission(api, base, owner, campaign, snap)))
    quote_journey(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), check_factors)
