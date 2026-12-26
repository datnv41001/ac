"""WF-19 · Optimization Loop: «Khuyến nghị có kiểm nhiễu. Giảm HOLD bằng cách bỏ qualifier phải trượt.»

A question about two actions is registered before its data exists. The server shows visitors and days first, sets the window, and says keep,
change, stop or test only on a planned day with enough counted visitors; otherwise it says HOLD and names what is missing.
"""
from datetime import datetime, timedelta, timezone
from random import Random
from uuid import uuid4

import pytest

from agency_fixtures import account
from app import optimization_questions as questions, optimization_rules as rules
from app.knowledge_store import Store, stamp
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_owner_overview import Walk
from test_spend_lock import approved_plan, sandbox_sender

RFQ, VISIT = (next(c for c in CASES if c["buyer_action"] == kind) for kind in ("rfq", "appointment"))
LOCAL = timezone(timedelta(hours=7))
TERMS = {"metric": "rfq.qualified", "follow_up_days": 3, "baseline_bp": 1000, "lift_bp": 6000, "looks": 1, "visitors_per_day": 6,
         "assignment": "random", "hypothesis": "Trang mới nêu rõ thời gian giao hàng"}


# ---- the arithmetic, against published figures and an independent calculation

def test_the_interval_and_the_sample_size_match_published_figures():
    # 36/154 against 12/77, printed by two R packages on the CAMIS comparison page (Newcombe hybrid score, no continuity correction)
    low, high = rules.difference_interval(36, 154, 12, 77, rules.quantile(0.05))
    assert (round(low, 6), round(high, 6)) == (-0.036142, 0.175125)
    # the documented example of power.prop.test in R: p1 = .50, p2 = .75, power = .90 gives n = 76.7, so 77 whole visitors
    assert rules.per_group(0.50, 0.75, alpha=0.05, power=0.90) == 77


@pytest.mark.parametrize("x, n", [(0, 9), (1, 12), (6, 13), (13, 13), (250, 4000)])
def test_the_limits_of_one_share_solve_the_score_equation(x, n):
    """Found here by bisection of |share - p| = z * sqrt(p(1-p)/n), without the closed formula of the product."""
    z, share = 2.241402728, x / n  # two looks: alpha 0.025
    assert rules.quantile(0.025) == pytest.approx(z)

    def solve(inside, outside):
        for _ in range(200):
            middle = (inside + outside) / 2
            if (share - middle) ** 2 <= z * z * middle * (1 - middle) / n:
                inside = middle
            else:
                outside = middle
        return inside

    low, high = rules.share_interval(x, n, z)
    assert low == pytest.approx(solve(share, 0.0) if x else 0.0, abs=1e-9)
    assert high == pytest.approx(solve(share, 1.0) if x < n else 1.0, abs=1e-9)


def question(**changes):
    body = rules.Definition(**{"plan_id": "p", "action_a": "old", "action_b": "new", **TERMS, **changes})
    return rules.planned(body, datetime(2030, 1, 1, tzinfo=LOCAL).date())


def test_repeated_looks_at_two_equal_ads_do_not_invent_a_winner():
    """Two equal ads, 1500 synthetic questions with three looks each: the planned reading seldom names a winner, an uncorrected one often does."""
    asked, random = question(baseline_bp=3000, lift_bp=1500, looks=3, visitors_per_day=20), Random(20)
    assert asked["looks"] == 3 and asked["alpha_per_look"] == pytest.approx(0.05 / 3)
    planned = naive = 0
    for _ in range(1500):
        a = b = seen = 0
        winner = tempted = False
        for look in asked["schedule"]:
            step = look["needed_per_group"] - seen
            a, b, seen = a + sum(random.random() < .3 for _ in range(step)), b + sum(random.random() < .3 for _ in range(step)), seen + step
            read = rules.judge(asked, look, {"a": {"visitors": seen, "reached": a}, "b": {"visitors": seen, "reached": b}, "mixed": 0})
            winner |= read["verdict"] in ("change", "stop")
            low, high = rules.difference_interval(b, seen, a, seen, rules.quantile(0.05))
            tempted |= low > 0 or high < 0
        planned, naive = planned + winner, naive + tempted
    assert planned / 1500 <= 0.05 < 0.08 < naive / 1500


# ---- the rules of one reading

def read(asked, a, b, *, mixed=0, look=-1):
    return rules.judge(asked, asked["schedule"][look], {"a": dict(zip(("reached", "visitors"), a)), "b": dict(zip(("reached", "visitors"), b)), "mixed": mixed})


def test_every_rule_can_hold_the_recommendation_and_is_named():
    asked = question(baseline_bp=2000, lift_bp=2000)
    n = asked["per_group"]
    few, many = round(n * .2), round(n * .5)
    assert read(asked, (few, n), (many, n))["verdict"] == "change"
    assert read(asked, (many, n), (few, n))["verdict"] == "stop"
    assert read(asked, (few, n), (few, n))["verdict"] == "keep"
    # far more visitors than planned: the gain is real, yet smaller than the one the question calls worth a change
    small = read(asked, (n * 20, n * 100), (n * 22, n * 100))
    assert 0 < small["interval_bp"][0] < small["interval_bp"][1] < asked["lift_bp"] and small["verdict"] == "keep"

    def held(*args, **kw):
        answer = read(*args, **kw)
        assert answer["verdict"] == "hold"
        return {item["code"]: item for item in answer["missing"]}

    assert held(asked, (few, n), (many, n - 1))["sample"] == {"code": "sample", "needed": n, "a": n, "b": n - 1}
    assert "sample" in held(asked, (0, 0), (0, 0))
    assert "uneven" in held(asked, (few * 2, n * 2), (many, n))  # a coin does not split people like this
    assert "mixed" in held(asked, (few, n), (many, n), mixed=n // 5)
    assert "unclear" in held(asked, (few, n), (round(n * .31), n))  # neither a gain nor its absence is shown
    # people who chose their group themselves: a gap leads to a test with its size and days, never to a change
    loose = question(baseline_bp=2000, lift_bp=2000, assignment="not_random")
    gap = read(loose, (few, n), (many, n))
    assert gap["verdict"] == "test" and str(n) in gap["recommendation"] and str(loose["days"]) in gap["recommendation"]
    assert "not_random" in held(loose, (few, n), (few, n))
    # an early look needs its own share of the visitors and never says «keep»
    early = question(baseline_bp=2000, lift_bp=2000, looks=2)
    need = early["schedule"][0]["needed_per_group"]
    assert need < early["per_group"] and "wait" in held(early, (round(need * .2), need), (round(need * .2), need), look=0)


def test_only_visitors_of_the_registered_cohort_are_counted():
    asked = question(looks=2)
    start = rules.midnight(asked["starts_on"])
    cut = start + timedelta(days=asked["schedule"][0]["day"])
    state = {k: {} for k in ("sessions", "leads", "appointments")}

    def visit(who, action, at, plan="p"):
        sid = f"s{len(state['sessions'])}"
        state["sessions"][sid] = {"id": sid, "visitor": who, "action_id": action, "occurred_at": stamp(at), "plan_id": plan}
        return sid

    def lead(sid, at, missing=()):
        rid = f"r{len(state['leads'])}"
        state["leads"][rid] = {"id": rid, "plan_id": "p", "session_id": sid, "occurred_at": stamp(at), "missing": list(missing)}

    hour, day = timedelta(hours=1), timedelta(days=1)
    first = visit("one", "old", start)
    visit("one", "old", start + hour)  # the same person twice is one visitor
    lead(first, start + hour)
    lead(first, start + 2 * hour)      # two requests of one person count once
    lead(visit("late", "new", start + hour), start + hour + 3 * day + timedelta(seconds=1))  # after the follow-up days
    lead(visit("edge", "new", start + hour), start + hour + 3 * day)
    lead(visit("incomplete", "new", start + hour), start + 2 * hour, ["location"])
    visit("before", "old", start - timedelta(seconds=1))
    visit("before", "old", start + hour)  # known before the question
    visit("after", "new", cut)
    visit("both", "old", start + hour)
    visit("both", "new", start + 2 * hour)
    visit("other-plan", "new", start + hour, plan="q")
    visit("other-action", "third", start + hour)
    counted = rules.count(asked, asked["schedule"][0], state)
    assert counted == {"a": {"visitors": 1, "reached": 1}, "b": {"visitors": 3, "reached": 1}, "mixed": 1, "seen_before": 1}
    loose = rules.count(asked | {"metric": "rfq.received"}, asked["schedule"][0], state)
    assert loose["b"] == {"visitors": 3, "reached": 2}


# ---- what a person does

class Desk(Walk):
    def __init__(self, api, agency, case, monkeypatch):
        super().__init__(api, agency, case, monkeypatch)
        self.monkeypatch, self.clock, self.offset = monkeypatch, Store.now, timedelta(0)
        self.plan()
        self.send("schedule", self.owner, action_id="old-page", deliverable_id=self.document, expected_revision=1, expected_digest="a" * 64,
                  cost_vnd=0, due_at=self.now(minutes=-1))
        self.send("schedule", self.owner, action_id="new-page", deliverable_id=self.document, expected_revision=1, expected_digest="a" * 64,
                  cost_vnd=0, due_at=self.now(minutes=-1))
        for name in ("old-page", "new-page"):
            self.run(name)
        self.path = self.root + "/optimization-questions"

    def now(self, **kw):
        return (datetime.now(timezone.utc) + self.offset + timedelta(**kw)).isoformat()

    def travel(self, day, seconds=60):
        """Go to a local calendar day of the question."""
        self.offset = rules.midnight(day) + timedelta(seconds=seconds) - datetime.now(timezone.utc)
        self.monkeypatch.setattr(Store, "now", lambda s: self.clock(s) + self.offset)

    def terms(self, **changes):
        metric = "rfq.qualified" if self.case["buyer_action"] == "rfq" else "appointment.confirmed"
        return {"plan_id": self.approved["id"], "action_a": "old-page", "action_b": "new-page", **TERMS, "metric": metric, **changes}

    def post(self, path="", who=None, code=(200, 201), root=None, **body):
        answer = self.api.post((root or self.path) + path, headers=(who or self.owner)["headers"], json=body)
        assert answer.status_code in (code if isinstance(code, tuple) else (code,)), (answer.status_code, answer.text[:500])
        return answer.json()

    def register(self, code=(200, 201), digest=None, key=None, **changes):
        shown = digest or self.post("/estimate", **self.terms(**changes))["digest"]
        return self.post(code=code, key=key or uuid4().hex, expected_digest=shown, **self.terms(**changes))

    def look(self, asked, code=(200, 201), **more):
        return self.post(f"/{asked['id']}/looks", code=code, **{"key": uuid4().hex, "expected_digest": asked["digest"], **more})

    def listed(self, who=None):
        return accepted(self.api.get(self.path, headers=(who or self.owner)["headers"]))

    def visitors(self, action, total, reached, group="g"):
        for n in range(total):
            sid = f"{action}-{group}{n}"
            self.send("session", self.owner, session_id=sid, actor_key="person-" + sid, action_id=action, occurred_at=self.now(seconds=-30))
            if n < reached:
                self.reach(sid)

    def reach(self, sid):
        common = {"product_id": self.approved["product_id"], "unit": self.approved["selling_unit"], "quantity": "2", "location": "Xưởng",
                  "session_id": sid, "occurred_at": self.now(seconds=-20)}
        if self.case["buyer_action"] == "rfq":
            return self.send("rfq", self.owner, rfq_id="q-" + sid, required_date="2031-03-01", contact_purpose="quote_request", **common)
        self.send("appointment", self.owner, contract="service-appointment/1", appointment_id="v-" + sid, requested_for=self.now(days=1),
                  service_scope="Kiểm tra bơm", contact_purpose="appointment_request", **common)
        self.send("appointment_decision", self.owner, appointment_id="v-" + sid, expected_revision=1, step="confirm",
                  confirmed_for=self.now(days=1), occurred_at=self.now(seconds=-10))


@pytest.mark.parametrize("case", (RFQ, VISIT), ids=("quotes", "visits"))
def test_a_recommendation_waits_for_its_planned_day_and_visitors_and_a_second_person_accepts_it(api, agency, monkeypatch, case):
    desk = Desk(api, agency, case, monkeypatch)
    standing = desk.listed()["standing"]
    assert (standing["verdict"], [m["code"] for m in standing["missing"]]) == ("hold", ["registered_question"])
    shown = desk.post("/estimate", **desk.terms())
    assert shown["per_group"] * 2 == shown["total"] and shown["days"] % 7 == 0 and shown["days"] * 6 >= shown["total"]
    assert shown["starts_on"] == (datetime.now(LOCAL).date() + timedelta(days=1)).isoformat()
    asked = desk.register(key="one-question")
    assert desk.register(key="one-question", digest=shown["digest"]) == asked
    [entry] = desk.listed()["questions"]
    assert entry["state"] == "open" and entry["looks_taken"] == []
    assert "days" in desk.look(asked, code=409)["detail"]
    waiting = desk.listed()["standing"]
    assert (waiting["verdict"], waiting["missing"][0]["code"], waiting["missing"][0]["opens_on"]) == ("hold", "look_day", asked["schedule"][0]["opens_on"])

    desk.travel(asked["starts_on"], 3600)
    n = asked["per_group"]
    desk.visitors("old-page", n, 1)
    desk.visitors("new-page", n, n - 1)
    # the whole effect is there, but the planned day has not come: nothing is said, and nothing can be proposed from it
    desk.look(asked, code=409)
    desk.travel(asked["schedule"][-1]["opens_on"], -60)
    desk.look(asked, code=409)
    desk.travel(asked["schedule"][-1]["opens_on"])
    desk.look(asked, code=409, expected_digest="0" * 64)
    result = desk.look(asked, key="the-look")
    assert desk.look(asked, key="the-look") == result
    assert result["verdict"] == "change" and result["counts"]["b"] == {"visitors": n, "reached": n - 1}
    assert result["interval_bp"][0] > 0 and result["missing"] == []
    desk.look(asked, code=409)  # one planned look, one answer
    [entry] = desk.listed()["questions"]
    assert entry["state"] == "concluded" and entry["looks_taken"][0]["id"] == result["id"] and desk.listed()["standing"]["verdict"] == "change"

    desk.send("propose_optimization", desk.owner, proposal_id=result["id"])
    assert desk.listed()["approved"] == []
    desk.send("approve_optimization", desk.owner, proposal_id=result["id"], code=409)
    value = desk.send("approve_optimization", desk.approver, proposal_id=result["id"])["value"]
    assert (value["status"], value["verdict"], value["question"]["look_id"]) == ("approved", "change", result["id"])
    assert value["work_package"]["budget_vnd"] == 0
    [ready] = desk.listed()["approved"]
    assert (ready["verdict"], ready["approved_by"], ready["question"]["digest"]) == ("change", desk.approver["id"], asked["digest"])


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("verdict, old, new, assignment", [("keep", 1, 1, "random"), ("stop", -1, 1, "random"), ("test", 1, -1, "not_random")])
def test_the_other_answers_also_come_from_counted_visitors(api, agency, monkeypatch, verdict, old, new, assignment):
    desk = Desk(api, agency, RFQ, monkeypatch)
    asked = desk.register(assignment=assignment)
    n = asked["per_group"]
    desk.travel(asked["starts_on"], 3600)
    desk.visitors("old-page", n, old % n)
    desk.visitors("new-page", n, new % n)
    desk.travel(asked["schedule"][-1]["opens_on"])
    answer = desk.look(asked)
    assert (answer["verdict"], answer["missing"]) == (verdict, [])
    if verdict == "test":  # the size and the days are part of the answer, and the test itself is another question
        assert f"{n} khách mỗi nhóm" in answer["recommendation"] and f"{asked['days']} ngày" in answer["recommendation"]
        assert set(desk.post("/estimate", **desk.terms())["earlier"]["changed"]) == {"assignment", "window"}
    desk.send("propose_optimization", desk.owner, proposal_id=answer["id"])
    desk.send("approve_optimization", desk.approver, proposal_id=answer["id"])
    assert [r["verdict"] for r in desk.listed()["approved"]] == [verdict]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_new_plan_or_a_new_action_name_does_not_hide_the_earlier_question(api, agency, monkeypatch):
    desk = Desk(api, agency, RFQ, monkeypatch)
    asked = desk.register()
    n = asked["per_group"]
    desk.travel(asked["starts_on"], 3600)
    desk.visitors("old-page", n, 1)
    desk.visitors("new-page", n, n - 1)
    desk.travel(asked["schedule"][-1]["opens_on"])
    answer = desk.look(asked)
    before, desk.offset = desk.approved, timedelta(0)  # the brief of the fixture ends before the planned day
    desk.approved = approved_plan(api, desk.owner, desk.base, desk.root, before["manifests"]["landing"]["id"], 1, 30000)
    desk.send = sandbox_sender(api, desk.root, desk.approved)
    # the answer belongs to the plan it was asked for
    assert desk.listed()["standing"]["missing"] == [{"code": "registered_question"}]
    for plan in (before, desk.approved):
        desk.send("propose_optimization", desk.owner, proposal_id=answer["id"], plan_id=plan["id"], code=409)
    desk.post("/estimate", code=409, **desk.terms())
    for name in ("page-3", "page-4"):  # the same document under other names
        desk.send("schedule", desk.owner, action_id=name, deliverable_id=desk.document, expected_revision=1, expected_digest="a" * 64,
                  cost_vnd=0, due_at=desk.now(minutes=-1))
    shown = desk.post("/estimate", **desk.terms(action_a="page-3", action_b="page-4", lift_bp=8000))
    assert (shown["earlier"]["count"], shown["earlier"]["id"], shown["earlier"]["comparable"]) == (1, asked["id"], False)
    assert set(shown["earlier"]["changed"]) == {"lift_bp", "action_a", "action_b", "window"}


def test_too_few_visitors_hold_and_an_easier_question_starts_over_as_one_that_cannot_be_compared(api, agency, monkeypatch):
    desk = Desk(api, agency, RFQ, monkeypatch)
    asked = desk.register()
    desk.travel(asked["starts_on"], 3600)
    n = asked["per_group"]
    desk.visitors("old-page", n, 0)
    desk.visitors("new-page", n - 2, n - 2)
    # while the question runs, nobody asks an easier one about the same pages
    for change in ({"metric": "rfq.received"}, {"lift_bp": 8000}, {"action_a": "new-page", "action_b": "old-page"}):
        assert "open question" in desk.post("/estimate", code=409, **desk.terms(**change))["detail"]
    desk.travel(asked["schedule"][-1]["opens_on"])
    # receipts typed in after the count was closed do not fill the gap, they are only named
    for extra in ("x", "y"):
        desk.send("session", desk.owner, session_id=extra, actor_key=extra, action_id="new-page",
                  occurred_at=(rules.midnight(asked["starts_on"]) + timedelta(hours=2)).isoformat())
    held = desk.look(asked)
    assert held["verdict"] == "hold" and held["late"] == {"visitors": 2, "reached": 0}
    assert {"code": "sample", "needed": n, "a": n, "b": n - 2} in held["missing"]
    assert desk.listed()["standing"]["missing"] == held["missing"]
    assert "HOLD" in desk.send("propose_optimization", desk.owner, proposal_id=held["id"], code=409)["detail"]
    # the look is spent: the same question is not read again with a longer window
    desk.look(asked, code=409)
    desk.look(asked, code=422, days=60)
    # dropping the qualifier is a new question: it starts tomorrow, says what changed, and none of the visitors above count in it
    shown = desk.post("/estimate", **desk.terms(metric="rfq.received", lift_bp=7000))
    assert shown["earlier"]["count"] == 1 and shown["earlier"]["comparable"] is False
    assert set(shown["earlier"]["changed"]) == {"metric", "lift_bp", "window"}
    easier = desk.register(metric="rfq.received", lift_bp=7000)
    assert easier["earlier"] == shown["earlier"] and easier["starts_on"] > asked["schedule"][-1]["ends_on"]
    assert rules.count(easier, easier["schedule"][0], {"sessions": {}, "leads": {}, "appointments": {}})["b"]["visitors"] == 0
    # the first answer stays: a recommendation that was held is not replaced by silence
    assert [q["state"] for q in desk.listed()["questions"]] == ["open", "concluded"]
    # when the easier question gets its answer, the second approver and the next step read that it is not the earlier one
    desk.travel(easier["starts_on"], 3600)
    desk.visitors("old-page", easier["per_group"], 0, "h")
    desk.visitors("new-page", easier["per_group"], easier["per_group"], "h")
    desk.travel(easier["schedule"][-1]["opens_on"])
    won = desk.look(easier)
    assert won["verdict"] == "change"
    value = desk.send("propose_optimization", desk.owner, proposal_id=won["id"])["value"]
    assert "không so được" in value["evidence"]["primary_measurement"]["definition"]
    desk.send("approve_optimization", desk.approver, proposal_id=won["id"])
    [ready] = desk.listed()["approved"]
    assert (ready["question"]["earlier"]["count"], ready["question"]["earlier"]["comparable"]) == (1, False)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_each_planned_look_is_read_once_and_a_missed_one_is_gone(api, agency, monkeypatch):
    desk = Desk(api, agency, RFQ, monkeypatch)
    assert desk.post("/estimate", **desk.terms(looks=4))["looks"] == 1  # one week has room for one look
    for missed in (False, True):
        asked = desk.register(looks=2, visitors_per_day=2)
        first, last = asked["schedule"]
        assert asked["looks"] == 2 and first["needed_per_group"] < last["needed_per_group"] == asked["per_group"]
        if not missed:
            desk.travel(first["opens_on"])
            early = desk.look(asked)
            assert (early["number"], early["verdict"], early["interval_bp"]) == (1, "hold", None)
            desk.look(asked, code=409)
            assert desk.listed()["questions"][0]["state"] == "open"
            assert [m["code"] for m in desk.listed()["standing"]["missing"]] == ["sample", "look_day"]
        desk.travel(last["opens_on"])
        assert desk.look(asked)["number"] == 2
        assert desk.listed()["questions"][0]["state"] == "concluded"
        desk.look(asked, code=409)


def test_the_terms_are_shown_first_and_nothing_can_be_eased(api, agency, monkeypatch):
    desk = Desk(api, agency, RFQ, monkeypatch)
    shown = desk.post("/estimate", **desk.terms())
    desk.register(code=409, digest=shown["digest"], lift_bp=8000)  # other terms than the ones that were read
    for field in ("starts_on", "days", "per_group", "alpha", "power"):
        desk.post("/estimate", code=422, **desk.terms(), **{field: 1})
    for bad in ({"lift_bp": 0}, {"baseline_bp": 9000, "lift_bp": 1000}, {"looks": 9}, {"follow_up_days": 0}, {"metric": "clicks"}, {"action_b": "old-page"}):
        desk.post("/estimate", code=422, **desk.terms(**bad))
    assert "receipts" in desk.post("/estimate", code=409, **desk.terms(metric="appointment.confirmed"))["detail"]
    slow = desk.terms(baseline_bp=100, lift_bp=10)
    too_long = desk.post("/estimate", **slow)  # the size is said all the same
    assert too_long["registrable"] is False and too_long["per_group"] > 100_000 and too_long["days"] > 84
    assert "days" in desk.post(code=409, key="slow", expected_digest=too_long["digest"], **slow)["detail"]
    desk.post("/estimate", code=409, **desk.terms(action_b="nowhere"))
    desk.post("/estimate", code=409, **desk.terms(plan_id=uuid4().hex))
    asked = desk.register()
    assert "planned days" in desk.look(asked, code=409)["detail"]
    # a mistake is withdrawn with a reason and stays on the list
    desk.post(f"/{asked['id']}/withdrawal", code=422, key="w", expected_digest=asked["digest"], reason="")
    desk.post(f"/{asked['id']}/withdrawal", code=409, key="w", expected_digest="0" * 64, reason="Nhầm trang")
    desk.post(f"/{asked['id']}/withdrawal", key="w", expected_digest=asked["digest"], reason="Nhầm trang")
    desk.look(asked, code=409)
    again = desk.register()
    assert again["earlier"]["count"] == 1 and [q["state"] for q in desk.listed()["questions"]] == ["open", "withdrawn"]
    # a proposal without a question is a check to do, never a decision
    value = desk.send("propose_optimization", desk.owner, proposal_id="check-sources")["value"]
    assert (value["verdict"], value["missing"]) == ("hold", [{"code": "registered_question"}])
    report = accepted(api.get(desk.root + "/sandbox", headers=desk.owner["headers"]))["optimization"]
    assert (report["verdict"], report["missing"]) == ("hold", [{"code": "registered_question"}])


def test_only_approvers_of_this_customer_reach_the_questions(api, agency, monkeypatch):
    desk = Desk(api, agency, RFQ, monkeypatch)
    asked, foreign = desk.register(), account(api, "Foreign")
    for person in (reader(api, desk.owner, "editor"), reader(api, desk.owner, "viewer"), desk.customer, desk.stranger, foreign):
        assert api.get(desk.path, headers=person["headers"]).status_code in (403, 404)
        for path, body in (("/estimate", desk.terms()), ("", desk.terms() | {"key": "k", "expected_digest": asked["digest"]}),
                           (f"/{asked['id']}/looks", {"key": "k", "expected_digest": asked["digest"]}),
                           (f"/{asked['id']}/withdrawal", {"key": "k", "expected_digest": asked["digest"], "reason": "x"})):
            assert api.post(desk.path + path, headers=person["headers"], json=body).status_code in (403, 404), path
    # an approver who lost the right reads and decides nothing more
    change_fixture_membership(api, desk.tenant, desk.approver["id"], "viewer")
    assert api.get(desk.path, headers=desk.approver["headers"]).status_code == 404
    desk.post(f"/{asked['id']}/looks", who=desk.approver, code=(403, 404), key="k", expected_digest=asked["digest"])
    # a campaign of another customer or of another brand of the same agency does not know the question
    for scope in (desk.other, desk.scope):
        other = desk.base + "/campaigns/" + sorted(scope["campaigns"])[-1] + "/optimization-questions"
        assert accepted(api.get(other, headers=desk.owner["headers"]))["questions"] == []
        for path, extra in (("/looks", {}), ("/withdrawal", {"reason": "x"})):
            desk.post(f"/{asked['id']}{path}", root=other, code=404, key=uuid4().hex, expected_digest=asked["digest"], **extra)
    assert max(map(len, questions.OPS)) <= 24
