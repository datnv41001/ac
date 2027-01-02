"""WF-18 · Marketing Reporting: «One weekly report for a customer shows, for the same dates and time zone, orders by cohort, refunds in the
week they happened, what is not measured and why, every statement with its number and source, exceptions, and the next actions with owner and
day; it is approved by revision and shared; a late correction makes a new revision that says what changed.»

Historical orders are settled through the sandbox API in several ended weeks, two of them on either side of midnight in Viet Nam. One
approver saves the report, another approves that revision, the customer reads it in the portal; then an order of that week is corrected late.
"""
from contextlib import closing
from datetime import datetime, time, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException

from agency_fixtures import account, create
from app import weekly_report
from app.campaign_planner import campaign_store
from app.database import get_db
from app.models import User
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from sales_order_fixtures import legacy_order
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_owner_overview import Walk
from test_period_report import approved
from test_spend_lock import approved_plan

LOCAL = timezone(timedelta(hours=7))
GOODS, SERVICE = CASES[0], next(c for c in CASES if c["buyer_action"] == "appointment")


def today():
    return datetime.now(LOCAL).date()


def monday(back):
    """The Monday of the week that many weeks ago; 1 is the last ended week."""
    return today() - timedelta(days=today().weekday() + 7 * back)


def at(back, day=0, hour=9, minute=0, second=0):
    return datetime.combine(monday(back) + timedelta(days=day), time(hour, minute, second), LOCAL).isoformat()


def short(day):
    return day.strftime("%d/%m/%Y")


class Desk:
    def __init__(self, api, agency, case):
        self.owner, self.base, ((self.customer, self.scope), (self.stranger, self.other)) = agency
        self.api = api
        self.root, self.plan = approved(api, self.owner, self.customer, self.scope, case)
        self.admin = reader(api, self.owner, "admin")

    def send(self, kind, **fields):
        return accepted(self.api.post(self.root + "/sandbox/commands", headers=self.owner["headers"], json={
            "kind": kind, "request_id": uuid4().hex, "plan_id": self.plan["id"], **fields}))

    def ask(self, name, asked, **fields):
        return self.send("rfq", **{"rfq_id": name, "product_id": self.plan["product_id"], "unit": self.plan["selling_unit"], "quantity": "500",
                                   "location": "Xưởng", "required_date": "2027-03-01", "contact_purpose": "quote_request", "occurred_at": asked} | fields)

    def sales(self, name, revision, step, moment, **fields):
        return self.send("sales", rfq_id=name, expected_revision=revision, step=step, occurred_at=moment, **fields)

    def order(self, name, asked, confirmed, amount):
        self.ask(name, asked)
        self.sales(name, 1, "assign", asked, assignee_id=self.owner["id"])
        self.sales(name, 2, "accept", asked, reason="Còn hàng")
        legacy_order(self.owner, self.plan, name, asked)
        return self.sales(name, 5, "confirm", confirmed, amount_vnd=amount, reason="Đối chiếu đơn cũ")["id"]

    def read(self, back, who=None, code=200, root=None):
        answer = self.api.get(f"{root or self.root}/weekly-reports/{monday(back)}", headers=(who or self.owner)["headers"])
        assert answer.status_code == code, (answer.status_code, answer.text[:400])
        return answer.json()

    def action(self, **more):
        return {"what": "Gọi lại khách chưa có đơn", "owner_id": self.admin["id"], "owner_name": "Chị Lan", "due": (today() + timedelta(days=3)).isoformat()} | more

    def save(self, seen, code=201, who=None, root=None, **more):
        body = {"key": uuid4().hex, "week": seen["week"], "expected_revision": seen["revision"], "expected_digest": seen["digest"],
                "actions": [self.action()], "reason": ""} | more
        answer = self.api.post((root or self.root) + "/weekly-reports", headers=(who or self.owner)["headers"], json=body)
        assert answer.status_code == code, (answer.status_code, answer.text[:400])
        return answer.json()

    def document(self, made, step, code=200, who=None, body=None, method="post"):
        answer = getattr(self.api, method)(f"{self.base}/deliverables/{made['deliverable_id']}/{step}", headers=(who or self.owner)["headers"], json=body)
        assert answer.status_code == code, (step, answer.status_code, answer.text[:400])
        return answer.json()

    def approve(self, made, code=200, who=None, **more):
        return self.document(made, "review", code, who or self.admin, {
            "decision": "approved", "note": "Đã đối chiếu với sổ", "expected_qa_revision": made["qa_revision"], "expected_content_digest": made["content_digest"]} | more)

    def share(self, made, code=201):
        return self.document(made, "share", code, body={"expires_at": (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()})


def facts(report):
    return {fact["key"]: fact for section in report["sections"] for fact in section["facts"]}


def test_a_customer_gets_one_weekly_report_that_is_approved_shared_and_revised_after_a_late_correction(api, agency):
    desk = Desk(api, agency, GOODS)
    owner, customer = desk.owner, desk.customer

    # Nothing is recorded yet: no figure of the report is a zero.
    empty = desk.read(3)
    assert empty["revision"] == 0 and empty["ended"] and all(f["value"] is None for f in facts(empty).values())
    assert ": 0" not in empty["text"] and "chưa ghi nhận" in empty["text"]

    # Two orders confirmed in the week, one asked for a week before; one second before and one at the midnight that ends the week.
    early = desk.order("first", at(4, 2), at(3, 1), 500_000)
    last = desk.order("second", at(3, 3), at(3, 6, 23, 59, 59), 300_000)
    desk.order("third", at(3, 4), at(2, 0, 0, 0, 0), 900_000)
    desk.ask("fourth", at(3, 5), location=None)
    refund = desk.sales("first", 6, "refund", at(2, 1), amount_vnd=120_000, reason="Trả lại một phần")["id"]

    seen = desk.read(3)
    assert seen["period"] == {"starts_at": f"{monday(3)}T00:00:00+07:00", "ends_before": f"{monday(2)}T00:00:00+07:00", "time_zone": "Asia/Ho_Chi_Minh"}
    found = facts(seen)
    cohorts = {k: (f["value"], f["count"], f["receipts"]) for k, f in found.items() if k.startswith("cohort:")}
    assert cohorts == {f"cohort:{monday(4)}": (500_000, 1, [early]), f"cohort:{monday(3)}": (300_000, 1, [last])}
    assert (found["requests"]["value"], found["requests_ordered"]["value"], found["orders"]["value"]) == (3, 1, 2)
    # The refund happened a week later: this week has none, and says that none was recorded instead of a zero.
    assert found["net"]["value"] == 800_000 and found["refunds"]["value"] is None
    after = facts(desk.read(2))
    assert (after["refunds"]["value"], after["refunds"]["receipts"]) == (120_000, [refund])
    assert after[f"refund:{monday(3)}"]["value"] == 120_000 and after["net"]["value"] == 780_000
    # What is not measured has a reason; nobody linked the three requests to a visit or an advert.
    unmeasured = next(s for s in seen["sections"] if s["key"] == "unmeasured")["facts"]
    assert {"unattributed", "visits", "ads", "bank"} <= {f["key"] for f in unmeasured} and all(f["why"] for f in unmeasured)
    assert (found["unattributed"]["value"], found["unattributed"]["count"]) == (3, 3)
    # Exceptions: every receipt of the week was written after it had ended, and one request lacks its place.
    assert found["incomplete"]["value"] == 1 and found["late_records"]["value"] == len(found["late_records"]["receipts"]) > 0
    known = {r["id"] for r in accepted(api.get(desk.root + "/sandbox", headers=owner["headers"]))["receipts"]}
    for fact in found.values():
        assert fact["said"] in seen["text"] and fact["source"] and set(fact["receipts"]) <= known
        assert fact["value"] is None or fact["receipts"] or fact["key"] == "late_work", fact["key"]

    # Saving needs the figures that were read, somebody of this workspace and a day that has not passed.
    desk.save(seen, 409, expected_digest="0" * 64)
    desk.save(seen, 409, expected_revision=1)
    desk.save(seen, 409, actions=[desk.action(owner_id=desk.stranger["id"])])
    desk.save(seen, 409, actions=[desk.action(due=(today() - timedelta(days=1)).isoformat())])
    desk.save(seen, 422, actions=[])
    desk.save(desk.read(0), 409)  # the running week has no report yet
    body = {"key": "week-one", "actions": [desk.action(), desk.action(what="Gửi ảnh xưởng", owner_id=customer["id"], owner_name="Anh Minh")]}
    first = desk.save(seen, **body)
    assert desk.save(seen, **body) == first  # a lost answer is asked for again
    desk.save(seen, 409, key="week-one", actions=[desk.action()])  # the same key never stands for another report
    desk.save(seen, 409)  # a second person who read the week before it was saved
    assert (first["revision"], first["changes"], first["basis_digest"]) == (1, [], seen["digest"])
    text = first["text"]
    assert short(monday(3)) in text and short(monday(2) - timedelta(days=1)) in text and "giờ Việt Nam" in text and "500.000 đ" in text
    due = short(today() + timedelta(days=3))
    assert text.count("Người làm: Chị Lan. Hạn: ") == 1 and text.count("Người làm: Anh Minh. Hạn: ") == 1 and text.count(due) >= 2

    # Approval is by revision and by somebody else; before it nothing is shared.
    desk.share(first, 409)
    desk.document(first, "submit")
    desk.approve(first, 403, owner)
    desk.approve(first, 412, expected_content_digest="0" * 64)
    desk.approve(first)
    assert desk.read(3)["approved"] == first["id"]
    review = desk.share(first)
    path = desk.base + "/reviews/" + review["id"]
    assert accepted(api.get(path, headers=customer["headers"]))["preview"] == text
    assert api.get(path, headers=desk.stranger["headers"]).status_code == 404  # another customer of the agency
    accepted(api.put(f"{desk.base}/members/{customer['id']}/review-rights", headers=owner["headers"], json={"can_comment": True, "can_decide": True}))
    accepted(api.post(path + "/events", headers=customer["headers"], json={"digest": review["digest"], "request_key": uuid4().hex, "kind": "approved"}))
    assert (desk.read(3)["state"], desk.read(3)["stale"]) == ("customer_approved", False)

    # A late correction of an order of that week. The approved text stays what it was; the desk says what no longer holds.
    fixed = desk.sales("second", 6, "correct", at(3, 6, 23, 59, 59), amount_vnd=250_000, reason="Ghi nhầm số tiền")["id"]
    stale = desk.read(3)
    assert stale["stale"] and stale["revisions"][0]["text"] == text and stale["digest"] != seen["digest"]
    desk.save(stale, 422)  # a new revision says why
    second = desk.save(stale, reason="Đơn thứ hai ghi nhầm số tiền")
    changed = {c["key"]: c for c in second["changes"]}
    assert (changed["net"]["before"], changed["net"]["after"]) == (800_000, 750_000)
    assert changed["corrections"]["before"] is None and changed["corrections"]["after"] == -50_000 and fixed in facts(second)["corrections"]["receipts"]
    assert "cohort:" + str(monday(4)) not in changed  # what did not change is not named
    tail = second["text"].split("THAY ĐỔI SO VỚI BẢN 1")[1]
    assert "800.000 đ" in tail and "750.000 đ" in tail and "Đơn thứ hai ghi nhầm số tiền" in tail
    assert second["deliverable_id"] == first["deliverable_id"] and second["revision"] == 2 and second["qa_revision"] > first["qa_revision"]
    assert desk.read(3)["approved"] is None
    desk.document(second, "submit")
    desk.approve(first, 412)  # the approval of revision one does not cover revision two
    desk.approve(second)
    again = desk.share(second)
    assert again["version"] == 2 and accepted(api.get(desk.base + "/reviews/" + again["id"], headers=customer["headers"]))["preview"] == second["text"]
    assert [(r["revision"], r["id"]) for r in desk.read(3)["revisions"]] == [(2, second["id"]), (1, first["id"])]
    # the refund stays in its own week through all of this
    assert facts(desk.read(2))["refunds"]["value"] == 120_000


def test_an_approval_needs_the_saved_text_and_figures_that_still_hold(api, agency):
    desk = Desk(api, agency, GOODS)
    desk.order("only", at(2, 1), at(2, 2), 400_000)
    made = desk.save(desk.read(2))
    editor = reader(api, desk.owner, "editor")
    # An editor changes a number by hand: the document no longer says what the records say.
    desk.document(made, "draft", who=editor, body={"title": made["title"], "client_preview": made["text"].replace("400.000", "900.000")}, method="patch")
    desk.document(made, "submit")
    doc = accepted(api.get(desk.base + "/deliverables/" + made["deliverable_id"], headers=desk.admin["headers"]))
    refused = desk.approve(made, 409, expected_qa_revision=doc["qa_revision"], expected_content_digest=doc["qa_evidence"]["content_digest"])
    assert "by hand" in refused["detail"]
    assert desk.read(2)["edited"]
    made = desk.save(desk.read(2), reason="Lấy lại đúng số trong sổ")
    desk.document(made, "submit")
    # A receipt of that week arrives while the approver reads.
    desk.sales("only", 6, "refund", at(2, 5), amount_vnd=100_000, reason="Trả lại hàng")
    assert "figures" in desk.approve(made, 409)["detail"]
    desk.document(made, "review", who=desk.admin, body={"decision": "rejected", "note": "Cần bản mới theo sổ", "expected_qa_revision": made["qa_revision"],
                                                        "expected_content_digest": made["content_digest"]})
    fresh = desk.read(2)
    kept = desk.save(fresh, reason="Có một khoản hoàn ghi muộn")
    assert {c["key"] for c in kept["changes"]} >= {"net", "refunds", "late_records"}
    desk.save(desk.read(2), 409, actions=kept["actions"], reason="Không có gì mới")  # an identical revision would only cancel the customer's copy
    desk.document(kept, "submit")
    desk.approve(kept)
    desk.share(kept)


def test_a_report_whose_text_did_not_change_stays_in_force_and_can_be_sent_again(api, agency):
    desk = Desk(api, agency, SERVICE)
    made = desk.save(desk.read(1), actions=[desk.action(what="Gọi khách.\n\nTIỀN HOÀN\n- Không có", owner_name=" Chị\nLan ")])
    # A typed line break cannot add a heading or a statement of its own to the report.
    assert "\nTIỀN HOÀN" not in made["text"] and "Người làm: Chị Lan. " in made["text"]
    for wrong in ({"what": "   x   "}, {"owner_name": " \n "}, {"due": "2026-02-30"}, {"owner_id": None}, {"cost": 1}):
        desk.save(desk.read(1), 422, reason="Thử", actions=[desk.action(**wrong)])
    desk.save(desk.read(1), 422, reason="Thử", actions=[desk.action()] * 11)
    # An editor presses save on the document without changing it: a new document revision with the same words.
    editor = reader(api, desk.owner, "editor")
    desk.document(made, "draft", who=editor, body={"title": made["title"], "client_preview": made["text"]}, method="patch")
    desk.document(made, "submit")
    doc = accepted(api.get(desk.base + "/deliverables/" + made["deliverable_id"], headers=desk.admin["headers"]))
    assert doc["qa_revision"] > made["qa_revision"]
    desk.approve(made, expected_qa_revision=doc["qa_revision"])
    review = desk.share(made)
    seen = desk.read(1)
    assert (seen["state"], seen["approved"], seen["edited"], seen["stale"]) == ("with_customer", made["id"], False, False)
    # The same report again would only cancel the copy the customer is reading.
    desk.save(seen, 409, actions=made["actions"], reason="Gửi lại")
    accepted(api.post(f"{desk.base}/reviews/{review['id']}/events", headers=desk.owner["headers"], json={
        "digest": review["digest"], "request_key": uuid4().hex, "kind": "cancelled"}))
    # Once that copy is closed without an answer, the same report may go out again.
    again = desk.save(desk.read(1), actions=made["actions"], reason="Gửi lại vì bản trước đã hủy")
    assert (again["revision"], again["changes"]) == (2, []) and "Các con số không đổi" in again["text"]
    if hasattr(api, "app"):  # what the next step of the process calls
        with closing(api.app.dependency_overrides[get_db]()) as sessions:
            db = next(sessions)
            store = campaign_store(db, db.get(User, desk.owner["id"]), desk.owner["tenant"], desk.root.rsplit("/", 1)[1], write=False)
            with pytest.raises(HTTPException) as refused:
                weekly_report.approved_report(store, again["campaign_id"], again["week"])
            assert refused.value.status_code == 409
    desk.document(again, "submit")
    desk.approve(again)
    if hasattr(api, "app"):
        with closing(api.app.dependency_overrides[get_db]()) as sessions:
            db = next(sessions)
            store = campaign_store(db, db.get(User, desk.owner["id"]), desk.owner["tenant"], desk.root.rsplit("/", 1)[1], write=False)
            assert weekly_report.approved_report(store, again["campaign_id"], again["week"]) == again


def test_visits_are_counted_by_the_week_they_were_asked_for_and_carry_no_money(api, agency):
    desk = Desk(api, agency, SERVICE)

    def visit(name, asked, steps):
        desk.send("appointment", contract="service-appointment/1", appointment_id=name, requested_for=asked, service_scope="Kiểm tra máy",
                  contact_purpose="appointment_request", product_id=desk.plan["product_id"], unit=desk.plan["selling_unit"], quantity="1",
                  location="Xưởng", occurred_at=asked)
        for revision, (step, moment, extra) in enumerate(steps, start=1):
            desk.send("appointment_decision", appointment_id=name, expected_revision=revision, step=step, occurred_at=moment, **extra)

    who = {"assignee_id": desk.owner["id"]}
    visit("a", at(3, 1), [("confirm", at(3, 2), {"confirmed_for": at(2, 1)}), ("assign", at(3, 2), who), ("complete", at(2, 1), {"feedback": "Đã làm xong"})])
    visit("b", at(2, 1), [("confirm", at(2, 2), {"confirmed_for": at(2, 3)}), ("assign", at(2, 2), who), ("no_show", at(2, 3), {"feedback": "Khách không đến"})])
    visit("c", at(2, 1), [])
    earlier, found = facts(desk.read(3)), facts(desk.read(2))
    # In its own week the first visit was only confirmed; it was done a week later and belongs to the earlier group there.
    assert (earlier["visits_asked"]["value"], earlier["visits_confirmed"]["value"], earlier["visits_done"]["value"]) == (1, 1, None)
    assert (found["visits_asked"]["value"], found["visits_confirmed"]["value"], found["visits_done"]["value"]) == (2, 1, 1)
    assert found[f"visit:{monday(3)}"]["value"] == 1 and found["no_show"]["value"] == 1
    assert found["visit_money"]["value"] is None and found["visit_money"]["why"]
    assert found["net"]["value"] is None


def test_work_past_its_day_at_the_end_of_the_week_is_an_exception(api, agency, monkeypatch):
    desk = Desk(api, agency, GOODS)
    ahead = monday(-3)  # three weeks from now that week has ended and every day of the plan has passed
    monkeypatch.setattr(weekly_report, "clock", lambda s: datetime.combine(ahead + timedelta(days=8), time(9), LOCAL))
    seen = desk.read(-3)
    late = facts(seen)["late_work"]
    assert late["value"] == len(desk.plan["work_packages"]) and late["said"] in seen["text"]
    assert "work" not in facts(seen)


def test_only_approvers_of_this_customer_reach_the_report(api, agency):
    desk = Desk(api, agency, GOODS)
    desk.order("mine", at(2, 1), at(2, 2), 400_000)
    seen = desk.read(2)
    made = desk.save(seen)
    outsider = account(api, "AgencyB")
    editor = reader(api, desk.owner, "editor")
    for actor in (desk.customer, desk.stranger, editor, reader(api, desk.owner, "viewer"), outsider):
        desk.read(2, actor, 404)
        assert api.post(desk.root + "/weekly-reports", headers=actor["headers"], json={
            "key": uuid4().hex, "week": seen["week"], "expected_revision": 1, "expected_digest": seen["digest"], "actions": [desk.action()], "reason": "x"}
        ).status_code == 404
    desk.read(2, outsider, 404, desk.root.replace(desk.owner["tenant"], outsider["tenant"]))
    # Another campaign of this brand, another brand and another customer have their own, empty report of the same week.
    own = desk.root.rsplit("/", 1)[1]
    brand = accepted(api.get(desk.root, headers=desk.owner["headers"]))["brand_id"]
    sister = create(api, desk.base + "/campaigns", desk.owner, {"brand_id": brand, "name": "Campaign beside", "brief": "Synthetic marketing brief",
                                                                "objective": "Keep the reports apart"})["id"]
    for cid in (desk.scope["campaigns"] - {own}) | desk.other["campaigns"] | {sister}:
        other = desk.read(2, root=desk.root.replace(own, cid))
        assert other["revisions"] == [] and facts(other)["net"]["value"] is None and "400.000" not in other["text"]
        desk.save(seen, 409, root=desk.root.replace(own, cid))  # the figures of one campaign do not fit another
    for week, code in (((monday(2) + timedelta(days=1)).isoformat(), 422), ("2026-02-30", 422), (monday(-1).isoformat(), 409)):
        assert api.get(f"{desk.root}/weekly-reports/{week}", headers=desk.owner["headers"]).status_code == code
    change_fixture_membership(api, desk.owner["tenant"], desk.admin["id"], "viewer")  # the same session after the role was taken away
    desk.read(2, desk.admin, 404)
    desk.save(desk.read(2), 409, reason="Đổi việc")  # nobody may be given work after losing the right to write
    desk.document(made, "submit")
    assert api.post(f"{desk.base}/deliverables/{made['deliverable_id']}/review", headers=desk.admin["headers"], json={
        "decision": "approved", "note": "Không còn quyền", "expected_qa_revision": 1, "expected_content_digest": made["content_digest"]}).status_code in (403, 404)


def test_what_an_earlier_plan_spent_is_taken_off_what_the_new_plan_has_left(api, agency, monkeypatch):
    walk = Walk(api, agency, GOODS, monkeypatch)
    first = walk.plan()
    walk.send("approve_spend_lock", walk.approver, expected_digest=walk.lock(10000)["digest"])
    walk.schedule("search", 8500)
    walk.run("search")
    burn = walk.get("/campaigns/" + walk.cid + "/sandbox")["burn"]
    assert (burn["spent_vnd"], burn["other_plans_spent_vnd"], burn["remaining_vnd"]) == (8500, 0, 21500)
    second = approved_plan(api, walk.owner, walk.base, walk.root, first["manifests"]["landing"]["id"], 1, 10000)
    burn = walk.get("/campaigns/" + walk.cid + "/sandbox")["burn"]
    assert (burn["plan_id"], burn["cap_vnd"], burn["spent_vnd"], burn["other_plans_spent_vnd"], burn["remaining_vnd"]) == (second["id"], 10000, 0, 8500, 1500)
    assert burn["remaining_vnd"] == walk.mine(walk.see())["remaining_vnd"]  # the owner's screen counts by the same rule
