"""AD-27 · Overview for the business owner: «An owner who knows no marketing opens one screen and sees, for the chosen period, money spent
and its cap, work finished, running and late, customers and requests, revenue recorded, risks, and the decisions waiting for them, each
linked to its source; missing data is said, never shown as zero.»

Two industries: a quote request that becomes an order, and a visit that is booked and done. Every figure is compared with the screen it links to.
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import event, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from agency_fixtures import account, create
from app import c3_assets, owner_overview, product_guide_studio
from app.knowledge_models import KnowledgeCommand
from app.knowledge_store import Store, aware
from app.workforce_models import WorkforceRun
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from sales_order_fixtures import legacy_order
from test_billing_invoicing import rate_of
from test_campaign_role_desk import change_fixture_membership
from test_channel_editions import lifecycle, sqlite_channel
from test_claim_desk import reader
from test_spend_lock import FORECAST, approved_plan, sandbox_sender
from test_workforce import workforce as workforce_fixture

workforce = workforce_fixture
LOCAL = timezone(timedelta(hours=7))


def month_at(moment):
    return moment.astimezone(LOCAL).strftime("%Y-%m")


def ago(**kw):
    return (datetime.now(timezone.utc) - timedelta(**kw)).isoformat()


def overview(api, actor, tenant, code=200, **params):
    answer = api.get("/api/tenants/" + tenant + "/owner-overview", headers=actor["headers"], params=params)
    assert answer.status_code == code, (answer.status_code, answer.text[:400])
    return answer.json()


def of(rows, kind):
    return [row for row in rows if row["kind"] == kind]


class Walk:
    """One campaign with an approved plan, and what its team does on it."""

    def __init__(self, api, agency, case, monkeypatch):
        from app import campaign_operations
        # The QA gate of a document has its own tests; here every action stands on a QA-approved document.
        monkeypatch.setattr(campaign_operations, "current_asset", lambda *a, **kw: None)
        self.api, self.case = api, case
        self.owner, self.base, ((customer, self.scope), (self.stranger, self.other)) = agency
        self.customer, self.tenant, self.client = customer, self.owner["tenant"], next(iter(self.scope["clients"]))
        self.cid = sorted(self.scope["campaigns"])[0]
        self.document = next(d["id"] for d in self.get("/deliverables") if d["campaign_id"] == self.cid)
        self.brand = next(c["brand_id"] for c in self.get("/campaigns") if c["id"] == self.cid)
        self.root = self.base + "/campaigns/" + self.cid
        self.approver = reader(api, self.owner, "admin")

    def get(self, path, **params):
        return accepted(self.api.get(self.base + path, headers=self.owner["headers"], params=params))

    def plan(self):
        snaps, _ = prepare_inputs(self.api, self.owner, self.customer, self.client, self.brand, self.cid, self.case, workflows=(c3_assets.LANDING,))
        self.approved = approved_plan(self.api, self.owner, self.base, self.root, snaps[0]["id"], 0, 30000)
        self.send = sandbox_sender(self.api, self.root, self.approved)
        return self.approved

    def schedule(self, name, cost):
        from test_ad_accounts import named_account
        self.send("schedule", self.owner, action_id=name, deliverable_id=self.document, expected_revision=1, expected_digest="a" * 64,
                  cost_vnd=cost, due_at=ago(minutes=1), **(named_account(self.api, self.root, self.owner, self.approver) if cost else {}))

    def run(self, name):
        self.send("authorize", self.approver, action_id=name)
        self.send("execute", self.approver, action_id=name)

    def lock(self, cap):
        draft = self.send("propose_spend_lock", self.owner, expected_revision=0, cap_vnd=cap, owner_id=self.owner["id"], forecast=FORECAST)
        return draft["value"]

    def request(self, name, at):
        """What a customer of this industry sends: a request for a quote, or a request for a visit."""
        common = {"product_id": self.approved["product_id"], "unit": self.approved["selling_unit"], "quantity": "2", "location": "Xưởng",
                  "occurred_at": at}
        if self.case["buyer_action"] == "rfq":
            return self.send("rfq", self.owner, rfq_id=name, required_date="2027-03-01", contact_purpose="quote_request", **common)
        return self.send("appointment", self.owner, contract="service-appointment/1", appointment_id=name, requested_for=at,
                         service_scope="Kiểm tra bơm", contact_purpose="appointment_request", **common)

    def serve(self, name, at, amount):
        """The order is confirmed, or the visit is done. A visit records no money."""
        if self.case["buyer_action"] == "rfq":
            # Forecast history includes corrections to pre-quotation sales.
            common = dict(rfq_id=name, occurred_at=at)
            self.send("sales", self.owner, **common, expected_revision=1, step="assign", assignee_id=self.owner["id"])
            self.send("sales", self.owner, **common, expected_revision=2, step="accept", reason="Còn hàng")
            legacy_order(self.owner, self.approved, name, at)
            self.send("sales", self.owner, **common, expected_revision=5, step="confirm", amount_vnd=amount, reason="Đối chiếu đơn cũ")
        else:
            for revision, (step, extra) in enumerate((("confirm", {"confirmed_for": at}), ("assign", {"assignee_id": self.owner["id"]}),
                                                      ("complete", {"feedback": "Đã kiểm tra"})), start=1):
                self.send("appointment_decision", self.owner, appointment_id=name, expected_revision=revision, step=step, occurred_at=at, **extra)

    def see(self, actor=None, code=200, **params):
        return overview(self.api, actor or self.owner, self.tenant, code, **params)

    def mine(self, seen):
        return next(c for c in seen["campaigns"] if c["id"] == self.cid)


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_the_owner_sees_money_work_customers_revenue_risks_and_decisions_of_a_month_on_one_screen(api, agency, monkeypatch, case):
    walk = Walk(api, agency, case, monkeypatch)
    owner, approver, month = walk.owner, walk.approver, month_at(datetime.now(timezone.utc))

    # Before any plan nothing was measured. Every figure is absent, none of them is a zero.
    empty = walk.see()
    assert (empty["month"], empty["synthetic"], empty["money_label"]) == (month, True, "simulated_vnd")
    totals = empty["totals"]
    assert set(totals) == {"spent_vnd", "cap_vnd", "used_vnd", "remaining_vnd", "finished", "running", "late", "requests", "customers", "revenue_vnd"}
    assert all(t == {"value": None, "measured": 0, "missing": 4} for t in totals.values())
    assert (len(empty["campaigns"]), empty["clients"], empty["risks"]) == (4, 2, [])
    # four external requests of the fixture are listed; the lab blocks them and no screen decides them, so they wait for nobody here
    waiting = of(empty["decisions"]["items"], "external_action")
    assert len(waiting) == empty["decisions"]["total"] == 4 and empty["decisions"]["yours"] == 0
    assert walk.see(approver)["decisions"]["yours"] == 0

    plan = walk.plan()
    packages = len(accepted(api.get(walk.root + "/engine/plans/" + plan["id"] + "/tasks", headers=owner["headers"]))["tasks"])
    started = walk.see()
    row = walk.mine(started)
    # A plan makes work and its cap measurable; money spent, customers and revenue still have no receipt.
    assert (row["finished"], row["running"], row["late"], row["cap_vnd"], row["cap_from"]) == (0, packages, 0, 30000, "plan_budget")
    assert [row[k] for k in ("spent_vnd", "requests", "customers", "revenue_vnd")] == [None] * 4
    assert started["totals"]["running"] == {"value": packages, "measured": 1, "missing": 3}

    # Money: the first action waits for a lock, the lock waits for another approver, then the action waits for one too.
    walk.schedule("search", 7000)
    assert [r["count"] for r in of(walk.see()["risks"], "no_spend_lock")] == [1]
    draft = walk.lock(10000)
    for actor, yours in ((owner, False), (approver, True)):
        seen = walk.see(actor)
        [lock] = of(seen["decisions"]["items"], "spend_lock")
        [action] = of(seen["decisions"]["items"], "action")
        assert (lock["yours"], lock["amount_vnd"], lock["digest"], lock["revision"]) == (yours, 10000, draft["digest"], 1)
        assert (action["yours"], action["amount_vnd"], action["subject"]) == (yours, 7000, "search")
        assert lock["source"] == {"screen": "campaigns", "brand": walk.brand, "campaign": walk.cid, "area": "execution"}
    walk.send("approve_spend_lock", approver, expected_digest=draft["digest"])
    walk.run("search")
    walk.schedule("display", 1500)
    walk.run("display")

    # Customers: one served this month, one still waiting for a person; and a delay the team reported.
    walk.request("first", ago(seconds=2))
    walk.request("second", ago(seconds=2))
    walk.serve("first", ago(seconds=1), 500_000)
    walk.send("delay_work_order", owner, package_id="landing", slip_days=2, reason="Ảnh sản phẩm đến muộn")
    seen = walk.see()
    row = walk.mine(seen)
    sandbox = accepted(api.get(walk.root + "/sandbox", headers=owner["headers"]))
    late = [r for r in sandbox["work_schedule"] if r["effective_due_day"] > r["due_day"]]
    assert late and (row["finished"], row["running"], row["late"]) == (0, packages - len(late), len(late))
    assert row["spent_vnd"] == sandbox["report"]["simulated_spend_vnd"] == 8500
    assert (row["cap_vnd"], row["cap_from"], row["used_vnd"], row["remaining_vnd"]) == (10000, "spend_lock", 8500, 1500)
    assert (row["requests"], row["customers"]) == (2, 1)
    [period] = accepted(api.get(walk.root + "/period-report", headers=owner["headers"], params={"from_month": month, "to_month": month}))["periods"]
    assert row["revenue_vnd"] == period["figures"]["net_vnd"] == (500_000 if case["buyer_action"] == "rfq" else None)
    assert seen["totals"]["revenue_vnd"]["missing"] == (3 if case["buyer_action"] == "rfq" else 4)
    risks = {r["kind"]: r for r in seen["risks"]}
    assert (risks["late_work"]["count"], risks["late_work"]["days"], risks["near_cap"]["percent"]) == (len(late), 2, 85)
    assert "no_spend_lock" not in risks and all(r["source"]["campaign"] == walk.cid for r in risks.values())
    [assign] = of(seen["decisions"]["items"], "assign_request")
    assert (assign["count"], assign["yours"], assign["source"]["area"]) == (1, True, "sales")
    assert not of(seen["decisions"]["items"], "spend_lock") + of(seen["decisions"]["items"], "action")

    # Another month of the same campaign has no receipt: it says so. Risks and decisions are those of today in every month.
    before = walk.see(month="2025-10")
    assert (before["month"], before["status"]) == ("2025-10", "ended")
    assert all(t["value"] is None for t in before["totals"].values())
    assert before["risks"] == seen["risks"] and before["decisions"] == seen["decisions"]


def test_an_ended_month_keeps_what_it_was_and_the_next_one_starts_without_figures(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    plan = walk.plan()
    leaver = reader(api, walk.owner, "admin")
    walk.send("approve_spend_lock", leaver, expected_digest=walk.lock(10000)["digest"])
    walk.schedule("search", 7000)
    walk.run("search")
    walk.request("first", ago(seconds=2))
    walk.serve("first", ago(seconds=1), 500_000)
    now = walk.see()
    real, tick = Store.now, owner_overview.clock
    monkeypatch.setattr(Store, "now", lambda self: real(self) + timedelta(days=40))
    monkeypatch.setattr(owner_overview, "clock", lambda db: tick(db) + timedelta(days=40))
    then, later = walk.mine(walk.see(month=now["month"])), walk.see()
    figures = ("spent_vnd", "cap_vnd", "used_vnd", "remaining_vnd", "requests", "customers", "revenue_vnd", "finished")
    assert {k: then[k] for k in figures} == {k: walk.mine(now)[k] for k in figures}
    # the approver of the lock leaves afterwards: that ends the lock of today, not the one the ended month had
    change_fixture_membership(api, walk.tenant, leaver["id"], "viewer")
    then, later = walk.mine(walk.see(month=now["month"])), walk.see()
    assert (then["cap_vnd"], then["cap_from"], walk.mine(later)["cap_from"]) == (10000, "spend_lock", "plan_budget")
    row = walk.mine(later)
    assert later["month"] > now["month"] and [row[k] for k in ("spent_vnd", "requests", "customers", "revenue_vnd")] == [None] * 4
    # every task is past its day by now, and past the day at which the plan says to stop and ask
    tasks = accepted(api.get(walk.root + "/engine/plans/" + plan["id"] + "/tasks", headers=walk.owner["headers"]))
    assert (row["running"], row["late"]) == (0, len(tasks["tasks"]))
    risks = {r["kind"]: r for r in later["risks"]}
    assert risks["stopped_work"]["count"] == len(tasks["reached"]) == row["late"]
    # a refund of the next month is money of that month; the month of the sale keeps its figure and names it
    walk.send("sales", walk.owner, rfq_id="first", expected_revision=6, step="refund", amount_vnd=120_000, reason="Trả một phần hàng",
              occurred_at=(datetime.now(timezone.utc) + timedelta(days=40, seconds=-1)).isoformat())
    assert walk.mine(walk.see())["revenue_vnd"] == -120_000
    sold = walk.mine(walk.see(month=now["month"]))
    assert (sold["revenue_vnd"], sold["later_changes"]["refunds_vnd"]) == (500_000, 120_000)


def test_a_new_plan_a_failed_action_a_lost_approver_and_an_unpaid_invoice_are_named_with_their_source(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[1], monkeypatch)
    plan = walk.plan()
    leaver = reader(api, walk.owner, "admin")
    walk.send("approve_spend_lock", leaver, expected_digest=walk.lock(10000)["digest"])
    walk.schedule("visit-ad", 6000)
    walk.send("authorize", walk.approver, action_id="visit-ad")
    walk.send("execute", walk.approver, action_id="visit-ad", outcome="temporary_failure")
    # what failed has spent nothing, and still holds its place under the cap
    row = walk.mine(walk.see())
    assert (row["spent_vnd"], row["used_vnd"], row["remaining_vnd"]) == (None, 6000, 4000)
    assert [r["kind"] for r in walk.see()["risks"]] == ["failed_action"]
    # the lock ends with the authority of the person who approved it: the cap falls back to the plan, and the owner is told
    change_fixture_membership(api, walk.tenant, leaver["id"], "viewer")
    walk.see(leaver, 404)
    row, kinds = walk.mine(walk.see()), {r["kind"] for r in walk.see()["risks"]}
    assert (row["cap_vnd"], row["cap_from"], kinds) == (30000, "plan_budget", {"failed_action", "no_spend_lock"})

    # A newer proposal waits; the plan in force keeps its figures until somebody approves the new one.
    draft = accepted(api.post(walk.root + "/engine/plans", headers=walk.owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 1, "manifest_ids": [ref["id"] for ref in plan["manifests"].values()], "budget_vnd": 5000,
        "duration_days": 14}))
    seen = walk.see()
    [waiting] = of(seen["decisions"]["items"], "plan")
    assert (waiting["id"], waiting["digest"], waiting["revision"], waiting["amount_vnd"], waiting["yours"]) == (
        draft["id"], draft["digest"], 2, 5000, True)
    assert seen["decisions"]["items"][0] == waiting and walk.mine(seen)["cap_vnd"] == 30000

    billing = walk.base + "/billing"
    accepted(api.post(billing + "/subscription", headers=walk.owner["headers"], json={"plan_code": "sandbox-starter"}))
    rate_of(api, walk.base, walk.owner)
    [invoice] = accepted(api.get(billing + "/invoices", headers=walk.owner["headers"]))
    assert not of(walk.see()["risks"], "unpaid_invoice")  # a draft is no debt
    accepted(api.post(billing + "/invoices/" + invoice["id"] + "/issue", headers=walk.owner["headers"], json={"expected_version": 1}))
    assert of(walk.see()["risks"], "unpaid_invoice") == [{"kind": "unpaid_invoice", "count": 1, "source": {"screen": "billing"}}]
    assert not of(walk.see(client_id=walk.client)["risks"], "unpaid_invoice")  # it is a debt of the agency, not of one customer
    paid = accepted(api.post(billing + "/invoices/" + invoice["id"] + "/payments", headers=walk.owner["headers"], json={
        "amount_minor": 1000, "simulated_outcome": "succeeded", "request_key": uuid4().hex}))["payment"]
    asked = accepted(api.post(billing + "/payments/" + paid["id"] + "/refunds", headers=walk.owner["headers"], json={
        "amount_minor": 500, "reason": "Trả nhầm", "request_key": uuid4().hex}))
    [refund] = of(walk.see()["decisions"]["items"], "refund")
    assert (refund["count"], refund["yours"], refund["source"]) == (1, True, {"screen": "billing"})
    assert not of(walk.see(client_id=walk.client)["decisions"]["items"], "refund")
    accepted(api.post(billing + "/refunds/" + asked["id"] + "/decide", headers=walk.owner["headers"], json={"decision": "reject", "expected_version": 1}))
    assert not of(walk.see()["decisions"]["items"], "refund")


def test_a_visit_with_an_agreed_hour_and_no_person_still_waits(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[1], monkeypatch)
    walk.plan()
    walk.request("visit", ago(seconds=2))
    when = ago(seconds=1)
    earlier = (datetime.fromisoformat(when) - timedelta(microseconds=1)).isoformat()
    walk.send("appointment_decision", walk.owner, appointment_id="visit", expected_revision=1, step="confirm",
              confirmed_for=earlier, occurred_at=when, code=409)
    walk.send("appointment_decision", walk.owner, appointment_id="visit", expected_revision=1, step="confirm",
              confirmed_for=when, occurred_at=when)
    # the hour is agreed but nobody was named to come: the request still waits for a person
    [assign] = of(walk.see()["decisions"]["items"], "assign_request")
    assert assign["count"] == 1
    walk.send("appointment_decision", walk.owner, appointment_id="visit", expected_revision=2, step="assign", assignee_id=walk.owner["id"],
              occurred_at=ago(seconds=1))
    assert not of(walk.see()["decisions"]["items"], "assign_request") and walk.mine(walk.see())["customers"] is None


def test_a_month_starts_in_viet_nam_a_cancelled_order_is_no_customer_and_a_lowered_cap_is_passed(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    start = datetime.now(LOCAL).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    walk.request("before", (start - timedelta(seconds=1)).isoformat())
    walk.request("after", start.isoformat())
    walk.request("order", ago(seconds=3))
    this, last = walk.see(), walk.see(month=month_at(start - timedelta(seconds=1)))
    assert (walk.mine(this)["requests"], walk.mine(last)["requests"], last["status"]) == (2, 1, "ended")
    walk.serve("order", ago(seconds=2), 500_000)
    assert walk.mine(walk.see())["customers"] == 1
    walk.send("sales", walk.owner, rfq_id="order", expected_revision=6, step="cancel", reason="Khách đổi ý", occurred_at=ago(seconds=1))
    row = walk.mine(walk.see())
    assert (row["revenue_vnd"], row["customers"]) == (0, None)  # the money was given back: a measured zero, and nobody bought

    # The cap may be lowered under what was already spent, and a proposal of one approver waits for the other.
    walk.send("approve_spend_lock", walk.approver, expected_digest=walk.lock(10000)["digest"])
    walk.schedule("search", 7000)
    walk.run("search")
    lower = walk.send("propose_spend_lock", walk.owner, expected_revision=1, cap_vnd=5000, owner_id=walk.owner["id"],
                      forecast=FORECAST | {"spend_low_vnd": 0, "spend_high_vnd": 5000})["value"]
    walk.send("approve_spend_lock", walk.approver, expected_digest=lower["digest"])
    [over] = walk.see()["risks"]
    assert (over["kind"], over["used_vnd"], over["cap_vnd"], walk.mine(walk.see())["remaining_vnd"]) == ("over_cap", 7000, 5000, -2000)
    # a new plan is in force: what the campaign spent under the earlier one still counts against its cap
    ids = [ref["id"] for ref in walk.approved["manifests"].values()]
    draft = accepted(api.post(walk.root + "/engine/plans", headers=walk.owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 1, "manifest_ids": ids, "budget_vnd": 20000, "duration_days": 14}))
    accepted(api.post(walk.root + "/engine/plans/" + draft["id"] + "/approve", headers=walk.owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": draft["digest"]}))
    row = walk.mine(walk.see())
    assert (row["cap_vnd"], row["cap_from"], row["used_vnd"], row["remaining_vnd"]) == (20000, "plan_budget", 7000, 13000)
    walk.send("propose_optimization", walk.owner, plan_id=draft["id"], proposal_id="check-sources")
    for actor, yours in ((walk.owner, False), (walk.approver, True)):
        [proposal] = of(walk.see(actor)["decisions"]["items"], "optimization")
        assert (proposal["yours"], proposal["source"]["area"]) == (yours, "analytics")


def test_what_does_not_fit_on_the_screen_is_counted(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    monkeypatch.setattr(owner_overview, "MAX_DECISIONS", 3)
    seen = walk.see()
    assert (seen["decisions"]["total"], len(seen["decisions"]["items"]), seen["campaigns_left_out"]) == (4, 3, 0)
    monkeypatch.setattr(owner_overview, "MAX_CAMPAIGNS", 3)
    seen = walk.see()
    assert (len(seen["campaigns"]), seen["campaigns_left_out"], seen["totals"]["spent_vnd"]["missing"]) == (3, 1, 3)


def test_only_the_owner_and_admins_of_the_tenant_read_it_and_a_customer_filter_stays_inside(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    walk.request("first", ago(seconds=1))
    foreign = account(api, "Elsewhere")
    for actor in (reader(api, walk.owner, "editor"), reader(api, walk.owner, "viewer"), walk.customer, walk.stranger, foreign):
        walk.see(actor, 404)
    assert api.get(walk.base + "/owner-overview").status_code == 401
    mine, theirs = walk.see(client_id=walk.client), walk.see(client_id=next(iter(walk.other["clients"])))
    assert {c["id"] for c in mine["campaigns"]} == set(walk.scope["campaigns"]) and mine["clients"] == 1
    assert mine["totals"]["requests"]["value"] == 1 and mine["decisions"]["total"] == 3  # two external requests, one buyer to assign
    assert {c["id"] for c in theirs["campaigns"]} == set(walk.other["campaigns"])
    assert theirs["totals"]["requests"]["value"] is None and theirs["risks"] == [] and theirs["decisions"]["total"] == 2
    away = create(api, "/api/tenants/" + foreign["tenant"] + "/clients", foreign, {"name": "Quán cà phê Đồi"})
    walk.see(code=404, client_id=away["id"])
    walk.see(code=404, client_id=str(uuid4()))
    for wrong in ("2026-13", "2026-1", "2999-01", "", "2026-10-01"):
        walk.see(code=422, month=wrong)
    # an agency without customers yet is told that nothing was recorded
    blank = overview(api, foreign, foreign["tenant"], client_id=away["id"])
    assert blank["campaigns"] == [] and blank["totals"]["spent_vnd"] == {"value": None, "measured": 0, "missing": 0}


def test_the_number_of_queries_does_not_grow_with_the_campaigns(api, agency, monkeypatch):
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()

    def queries():
        seen = []

        def count(connection, cursor, statement, *rest):
            seen.append(statement)
        event.listen(Engine, "before_cursor_execute", count)
        try:
            walk.see()
        finally:
            event.remove(Engine, "before_cursor_execute", count)
        return len(seen)

    few = queries()
    for n in range(8):
        create(api, walk.base + "/campaigns", walk.owner, {"brand_id": walk.brand, "name": f"Đợt {n}", "brief": "Tóm tắt giả lập",
                                                           "objective": "Mục tiêu giả lập"})
    assert queries() == few <= 30, few


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_work_the_customer_accepted_is_finished_and_a_document_waits_for_the_person_who_may_decide(api, workforce, monkeypatch):
    """The real way of one channel edition: drafted, checked, shared, accepted by the customer (SQLite seeds only the worker run)."""
    owner, buyer, _, base, *_ = workforce
    doc, snap, plan, editor, other, _ = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    seen = []

    def watch(*_):
        seen.append(next(c for c in overview(api, owner, owner["tenant"])["campaigns"] if c["id"] == plan["campaign_id"]))
    lifecycle(api, base, owner, buyer, other, doc, snap, plan, editor, observe=watch)
    tasks = accepted(api.get(base + "/campaigns/" + plan["campaign_id"] + "/engine/plans/" + plan["id"] + "/tasks", headers=owner["headers"]))["tasks"]
    done = [t for t in tasks if t["status"] == "done"]
    assert done and (seen[0]["finished"], seen[0]["running"] + seen[0]["late"]) == (len(done), len(tasks) - len(done))
    # the editor writes a text and submits it: the editor may not decide on it, the owner may
    text = create(api, base + "/deliverables", editor, {"campaign_id": plan["campaign_id"], "title": "Bài giới thiệu xưởng", "content": {}})
    accepted(api.post(base + "/deliverables/" + text["id"] + "/submit", headers=editor["headers"]))
    [item] = [d for d in of(overview(api, owner, owner["tenant"])["decisions"]["items"], "document") if d["id"] == text["id"]]
    assert (item["yours"], item["subject"], item["source"]["screen"]) == (True, "Bài giới thiệu xưởng", "reviews")
    # what the owner wrote waits for somebody else
    own = create(api, base + "/deliverables", owner, {"campaign_id": plan["campaign_id"], "title": "Thư ngỏ", "content": {}})
    accepted(api.post(base + "/deliverables/" + own["id"] + "/submit", headers=owner["headers"]))
    listed = {d["id"]: d["yours"] for d in of(overview(api, owner, owner["tenant"])["decisions"]["items"], "document")}
    assert (listed[text["id"]], listed[own["id"]]) == (True, False)
    # a document that its own screen closes to this person is not named here either
    monkeypatch.setattr(product_guide_studio, "subject_runs", lambda db, tenant, ids: {text["id"]: WorkforceRun(id="closed")})
    monkeypatch.setattr(product_guide_studio, "can_read", lambda *args: False)
    assert text["id"] not in {d["id"] for d in of(overview(api, owner, owner["tenant"])["decisions"]["items"], "document")}
    # the customer's decision counts from the moment it was made, although the team recorded it afterwards
    with Session(workforce[6]) as db:
        rows = db.scalars(select(KnowledgeCommand).where(KnowledgeCommand.operation == "campaign_sandbox_v2")).all()
        receipt = next(r for r in rows if r.result["kind"] == "unit_receipt")
        at = datetime.fromisoformat(receipt.result["value"]["acceptance"]["at"])
        assert at < aware(receipt.effective_at)
        units = [owner_overview._state(rows, moment)[2]["work_units"] for moment in (at - timedelta(microseconds=1), at)]
    assert [bool(u.get(receipt.result["entity_id"], {}).get("acceptance")) for u in units] == [False, True]


def test_brand_memory_counts_only_the_latest_proposals_this_approver_can_decide(api, agency, monkeypatch):
    from test_brand_memory import correct, decide, memory, states, write

    walk = Walk(api, agency, CASES[0], monkeypatch)
    owner, admin = walk.owner, walk.approver
    editor = reader(api, owner, "editor")
    path = f"{walk.base}/clients/{walk.client}/brands/{walk.brand}/knowledge"

    def waiting(actor):
        return of(walk.see(actor)["decisions"]["items"], "brand_memory")

    first = accepted(write(api, editor, path, "Use the short brand name", learned_in=walk.cid))
    own = accepted(write(api, owner, path, "Put the size first"))
    assert set(states(api, owner, path).values()) == {"proposed"}
    [row] = waiting(owner)
    assert row["yours"] is True and row["count"] == 1
    assert row["source"] == {"screen": "campaigns", "area": "memory", "brand": walk.brand, "campaign": walk.cid}
    [both] = waiting(admin)
    assert both["yours"] is True and both["count"] == 2
    monkeypatch.setattr("app.brand_memory.LISTED", 1)
    listed = accepted(api.get(memory(path), headers=owner["headers"]))
    assert listed["more"] and listed["items"][0]["item_id"] == first["item_id"]
    assert waiting(owner)[0]["count"] == 1 and not waiting(owner)[0]["more"]
    assert waiting(admin)[0]["count"] == 1 and waiting(admin)[0]["more"]
    assert "Use the short brand name" not in str(waiting(owner))
    assert decide(api, owner, path, own, "approve").status_code == 409
    accepted(decide(api, owner, path, first, "approve"))
    assert waiting(owner) == []
    accepted(decide(api, admin, path, own, "reject"))
    assert waiting(admin) == []

    # The older approval does not close the correction. Only its latest author is excluded.
    revised = accepted(correct(api, owner, path, first, "Use the short name on labels"))
    assert waiting(owner) == [] and [r["count"] for r in waiting(admin)] == [1]
    latest = accepted(correct(api, editor, path, revised, "Use the full name on labels"))
    assert [r["count"] for r in waiting(owner)] == [1] == [r["count"] for r in waiting(admin)]
    accepted(decide(api, editor, path, latest, "withdraw"))
    assert waiting(owner) == waiting(admin) == []


def test_brand_memory_has_one_link_per_visible_brand_inside_the_selected_client(api, agency, monkeypatch):
    from test_brand_memory import campaign, write

    walk = Walk(api, agency, CASES[0], monkeypatch)
    editor = reader(api, walk.owner, "editor")
    other_client = next(iter(walk.other["clients"]))
    other_brand = next(iter(walk.other["brands"]))
    hidden = create(api, walk.base + "/brands", walk.owner, {"client_id": walk.client, "name": "No campaign yet"})
    for client, brand in ((walk.client, walk.brand), (other_client, other_brand), (walk.client, hidden["id"])):
        path = f"{walk.base}/clients/{client}/brands/{brand}/knowledge"
        accepted(write(api, editor, path))
        if brand == walk.brand:
            campaign(api, walk.owner, path, "Another launch")
            accepted(write(api, editor, path, "Spell out the unit"))

    def counts(**params):
        seen = walk.see(**params)
        brands = {c["id"]: c["sources"]["work"]["brand"] for c in seen["campaigns"]}
        rows = of(seen["decisions"]["items"], "brand_memory")
        assert len(rows) == len({r["source"]["brand"] for r in rows}) == seen["decisions"]["yours"]
        for row in rows:
            source = row["source"]
            assert source["brand"] == brands[source["campaign"]]
        return {r["source"]["brand"]: r["count"] for r in rows}

    assert counts() == {walk.brand: 2, other_brand: 1}
    assert counts(client_id=walk.client) == {walk.brand: 2}
    assert counts(client_id=other_client) == {other_brand: 1}
    for actor in (editor, reader(api, walk.owner, "viewer"), walk.customer, account(api, "Elsewhere")):
        walk.see(actor, 404)
    monkeypatch.setattr(owner_overview, "MAX_CAMPAIGNS", 1)
    assert counts() == {walk.brand: 2}  # Only "Another launch" fits.
