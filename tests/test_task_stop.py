"""AIO-01 · AI Director Command Center — «Chia mục tiêu thành việc có owner, đầu vào, đầu ra và điều kiện dừng.»

A goal is split by the campaign plan into work packages. Each one is read as a task with its owner, inputs, output and stop condition.
The planner may set the stop; without it the last day of the plan applies and the plan keeps the bytes (and the digest) it always had.
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from agency_fixtures import account
from app import c3_assets
from app.knowledge_store import Store, canonical, digest
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from test_claim_desk import reader

DAYS = 12


@pytest.fixture(params=CASES, ids=lambda case: case["id"])
def desk(request, api, agency):
    """One campaign with approved inputs for one of two industries, and the calls a planner makes on it."""
    owner, base, ((customer, scope), (other_customer, other_scope)) = agency
    cid = next(iter(scope["campaigns"]))
    brand = next(c["brand_id"] for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == cid)
    snaps, _ = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), brand, cid, request.param, workflows=(c3_assets.LANDING,))

    class Desk:
        case, root, others = request.param, base + "/campaigns/" + cid, (customer, other_customer)
        elsewhere = base + "/campaigns/" + next(iter(other_scope["campaigns"]))
        sibling = base + "/campaigns/" + next(c for c in scope["campaigns"] if c != cid)

        def call(self, method, path, status=200, *, actor=owner, root=None, **body):
            answer = api.request(method, (root or self.root) + path, headers=actor["headers"], **({"json": body} if body else {}))
            assert answer.status_code == status, (answer.status_code, answer.text[:400])
            return answer.json()

        def propose(self, status=201, *, revision=0, key=None, **fields):
            return self.call("POST", "/engine/plans", status, **({"key": key or uuid4().hex, "expected_revision": revision,
                "manifest_ids": [snaps[0]["id"]], "budget_vnd": 30000, "duration_days": DAYS} | fields))

        def approve(self, plan, status=200):
            return self.call("POST", "/engine/plans/" + plan["id"] + "/approve", status, key=uuid4().hex, expected_digest=plan["digest"])

        def command(self, plan, kind, **fields):
            return self.call("POST", "/sandbox/commands", kind=kind, request_id=uuid4().hex, plan_id=plan["id"], **fields)

        def read(self, plan):
            return self.call("GET", "/engine/plans/" + plan["id"] + "/tasks")

        def tasks(self, plan):
            return {t["id"]: t for t in self.read(plan)["tasks"]}

        def work(self, plan, package, seconds):
            self.command(plan, "labor", package_id=package, phase="editing", seconds=seconds, observation="Synthetic editing time.")

    return Desk()


def test_a_goal_is_split_into_tasks_whose_stop_is_read_before_approval_and_shown_when_reached(desk):
    stops = {"landing": {"last_day": 9, "max_effort_minutes": 60}, "social": {"max_effort_minutes": 5}}
    plan = desk.propose(stops=stops, owners={"landing": "Biên tập trang"})
    due = {p["id"]: p["due_day"] for p in plan["work_packages"]}
    # the limits are part of what the approver signs
    assert plan["stop_conditions"] == stops and plan["digest"] == digest(canonical({k: v for k, v in plan.items() if k != "digest"}))
    before = desk.read(plan)
    assert (before["goal"], before["plan_digest"]) == (desk.case["objective"], plan["digest"])
    tasks = {t["id"]: t for t in before["tasks"]}
    assert set(tasks) == set(due) and before["reached"] == []
    for task in tasks.values():
        assert task["owner"] and task["output"] and task["criteria"] and task["inputs"]["manifest"]["digest"]
        assert task["stop"]["done_when"] and task["stop"]["stop_when"]
        assert task["status"] == "proposed" and due[task["id"]] <= task["stop"]["last_day"] <= DAYS
    assert tasks["landing"]["owner"] == "Biên tập trang" and tasks["seo"]["inputs"]["tasks"] == ["landing"]
    assert "strategy" not in tasks["social"]["inputs"]["tasks"]  # this plan has no strategy task to wait for
    landing = tasks["landing"]["stop"]
    assert (landing["last_day"], landing["max_effort_minutes"]) == (9, 60)
    # readable without the plan at hand: which day is day 1, both limits, and the output by its name instead of its id
    assert "ngày 9 (ngày 1 là ngày duyệt)" in landing["stop_when"] and "60 phút" in landing["stop_when"]
    assert (tasks["landing"]["output"], tasks["social"]["output"]) == ("Nội dung trang đích", "Bài mạng xã hội")
    assert (tasks["social"]["stop"]["last_day"], tasks["social"]["stop"]["max_effort_minutes"]) == (DAYS, 5)
    assert (tasks["ad"]["stop"]["last_day"], tasks["ad"]["stop"]["max_effort_minutes"]) == (DAYS, None)

    desk.approve(plan)
    assert {t["status"] for t in desk.tasks(plan).values()} == {"open"}
    # effort: one second under the cap is still open, the cap itself is reached
    desk.work(plan, "social", 299)
    assert desk.tasks(plan)["social"]["status"] == "open"
    desk.work(plan, "social", 1)
    after = desk.read(plan)
    assert after["reached"] == ["social"]
    social = next(t for t in after["tasks"] if t["id"] == "social")
    assert (social["status"], social["reached"], social["effort_seconds"]) == ("stop", ["max_effort_minutes"], 300)
    # days: a late input moves the task up to its last day (open) and then past it; the task behind it has a later last day
    desk.command(plan, "delay_work_order", package_id="landing", slip_days=9 - due["landing"], reason="Synthetic late input.")
    assert desk.tasks(plan)["landing"]["status"] == "open"
    desk.command(plan, "delay_work_order", package_id="landing", slip_days=1, reason="Synthetic late input again.")
    late = desk.tasks(plan)
    assert (late["landing"]["effective_due_day"], late["landing"]["reached"]) == (10, ["last_day"])
    assert late["seo"]["status"] == "open" and late["calendar"]["status"] == "stop"  # the calendar ends on the last day of the plan


def test_a_plan_without_stops_keeps_its_digest_and_stops_after_its_last_day(desk, monkeypatch):
    key, asked, command = uuid4().hex, [], Store.command

    def spy(self, *args, **options):
        asked.append(options.get("fingerprint_input"))
        return command(self, *args, **options)

    with monkeypatch.context() as patch:
        patch.setattr(Store, "command", spy)
        plan = desk.propose(key=key)
        assert "stop_conditions" not in plan and desk.propose(key=key) == plan
    # the retry of a proposal made before the field existed is compared without it
    assert len(asked) == 2 and all("stops" not in inputs and "budget_vnd" in inputs for inputs in asked)
    assert plan["digest"] == digest(canonical({k: v for k, v in plan.items() if k != "digest"}))
    desk.approve(plan)
    real = Store.now

    def day(number):
        """The tasks read on that day of the plan; the day of approval is day 1."""
        monkeypatch.setattr(Store, "now", lambda self: real(self) + timedelta(days=number - 1))
        try:
            return desk.read(plan)
        finally:
            monkeypatch.setattr(Store, "now", real)

    assert day(DAYS)["reached"] == []
    assert set(day(DAYS + 1)["reached"]) == {p["id"] for p in plan["work_packages"]}


def test_a_plan_scheduled_from_its_time_of_use_may_stop_no_later_than_the_day_before_it(desk):
    usage = (datetime.now(timezone.utc).date() + timedelta(days=25)).isoformat()
    plan = desk.propose(usage_date=usage)
    assert {t["stop"]["last_day"] for t in desk.tasks(plan).values()} == {25}
    desk.propose(409, revision=1, usage_date=usage, stops={"landing": {"last_day": 26}})
    limited = desk.propose(revision=1, usage_date=usage, stops={"landing": {"last_day": 25}})
    desk.approve(limited)
    assert desk.read(limited)["reached"] == []
    # a time of use more than a year away: the due days pass 365 and a last day can still be named
    far = (datetime.now(timezone.utc).date() + timedelta(days=500)).isoformat()
    assert desk.tasks(desk.propose(revision=2, usage_date=far, stops={"calendar": {"last_day": 500}}))["calendar"]["stop"]["last_day"] == 500


def test_a_stop_that_cannot_hold_is_refused_at_proposal_and_at_approval(desk):
    due = {p["id"]: p["due_day"] for p in desk.propose()["work_packages"]}
    for wrong in ({"newsletter": {"last_day": 9}}, {"strategy": {"last_day": 9}},  # no such task in this plan
                  {"landing": {"last_day": due["landing"] - 1}}, {"landing": {"last_day": DAYS + 1}}):
        desk.propose(409, revision=1, stops=wrong)
    for untyped in ({}, {"landing": {}}, {"landing": {"last_day": "9"}}, {"landing": {"max_effort_minutes": 0}}, {"landing": {"note": "x"}}):
        desk.propose(422, revision=1, stops=untyped)
    key, stops = uuid4().hex, {"landing": {"last_day": due["landing"], "max_effort_minutes": 10}}
    first = desk.propose(revision=1, key=key, stops=stops)
    assert desk.propose(revision=1, key=key, stops=stops) == first
    desk.propose(409, revision=1, key=key, stops={"landing": {"max_effort_minutes": 11}})
    desk.approve(first)
    desk.work(first, "landing", 600)
    # the next revision continues the same work: a cap already used up cannot be approved, a larger one can
    spent = desk.propose(revision=2, stops=stops)
    desk.approve(spent, 409)
    assert desk.tasks(first)["landing"]["status"] == "stop" and desk.tasks(spent)["landing"]["status"] == "proposed"
    larger = desk.propose(revision=3, stops={"landing": {"max_effort_minutes": 11}})
    desk.approve(larger)
    now = desk.tasks(larger)["landing"]
    assert (now["status"], now["effort_seconds"]) == ("open", 600)
    assert desk.tasks(first)["landing"]["status"] == "superseded"


def test_the_tasks_of_a_plan_are_read_by_the_approvers_of_its_campaign_only(desk, api, agency):
    plan = desk.propose()
    path = "/engine/plans/" + plan["id"] + "/tasks"
    assert desk.call("GET", path)["plan_id"] == plan["id"]
    for actor in (*desk.others, account(api, "AgencyB"), reader(api, agency[0], "editor"), reader(api, agency[0], "viewer")):
        desk.call("GET", path, 404, actor=actor)
    for root in (desk.elsewhere, desk.sibling):
        desk.call("GET", path, 404, root=root)
    desk.call("GET", "/engine/plans/" + uuid4().hex + "/tasks", 404)


def test_an_accepted_task_is_done_even_when_it_was_late_and_a_rejected_one_is_not():
    from app import task_stop

    at = datetime(2027, 3, 1, 9, tzinfo=timezone.utc)
    plan = {"id": "p2", "status": "approved", "approval": {"at": at.isoformat()}, "duration_days": 6, "locale": "en-US", "manifests": {"landing": {}},
            "work_packages": [{"id": "ad", "kind": "ad", "role": "Media", "criteria": "Draft", "due_day": 4}]}

    def status(outcome, plan_id="p2"):
        unit = {"id": "u", "package_id": "ad", "plan_id": "p2", "labor": [], "acceptance": outcome and {"status": outcome, "plan_id": plan_id}}
        return task_stop.tasks(plan, {"work_units": {"u": unit}}, at + timedelta(days=30))[0]["status"]

    assert [status(o) for o in ("business_accepted", "fixture_accepted", "rejected", None)] == ["done", "done", "stop", "stop"]
    assert "day 6 of the plan" in task_stop.condition(plan, "ad")["stop_when"]
    assert status("fixture_accepted", "p1") == "stop"  # accepted under an earlier plan, commissioned again by this one
