"""AGY-02 · Discovery & Brief — «Xác nhận vấn đề, người dùng, hạn sử dụng. Trả brief thiếu P1.»

Staff answer plain questions about one campaign. A sheet that lacks a priority-1 fact is returned with the facts by name and who must
answer each; a complete one is confirmed by an approver on the exact revision they read, or returned because an answer is unclear. The
confirmation counts: a campaign that opened its discovery gets no plan approved without it, nor one that ends after the time of use.
"""
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from agency_fixtures import account, create
from app import c3_assets, discovery_brief
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from test_claim_desk import reader

P1 = ["problem", "user", "usage_date", "proof"]
BAKERY = {"problem": "Khách đặt bánh sinh nhật hay phải gọi lại vì quên ghi giờ lấy.", "user": "Phụ huynh đặt bánh cho con dưới 10 tuổi",
          "proof": "Bảng giá tháng này dán ở quầy"}
CLINIC = {"problem": "Chủ nuôi mèo không biết khi nào cần tiêm nhắc.", "user": "Người nuôi mèo lần đầu", "proof": "Sổ tiêm mẫu của phòng khám"}


def ahead(days):
    return (datetime.now(timezone.utc).date() + timedelta(days=days)).isoformat()


class Sheet:
    """The discovery of the n-th campaign of the first customer, as its users call it."""

    def __init__(self, api, agency, index=0):
        self.api, (self.owner, self.base, ((self.customer, scope), (self.other_customer, _))) = api, agency
        self.client = next(iter(scope["clients"]))
        self.campaign = sorted((c for c in accepted(api.get(self.base + "/campaigns", headers=self.owner["headers"]))
                                if c["id"] in scope["campaigns"]), key=lambda c: c["id"])[index]
        self.root = self.base + "/campaigns/" + self.campaign["id"]
        self.path = self.root + "/discovery"

    def read(self, actor=None):
        return self.api.get(self.path, headers=(actor or self.owner)["headers"])

    def answer(self, revision, answers, actor=None, key=None):
        return self.api.post(self.path, headers=(actor or self.owner)["headers"],
                             json={"key": key or uuid4().hex, "expected_revision": revision, "answers": answers})

    def decide(self, sheet, decision="confirm", actor=None, **fields):
        return self.api.post(self.path + "/decision", headers=(actor or self.owner)["headers"], json={
            "key": uuid4().hex, "expected_revision": sheet["revision"], "expected_digest": sheet["digest"], "decision": decision, **fields})


def read(desk, actor=None):
    """The sheet as it reads now, without the list of questions."""
    return {k: v for k, v in accepted(desk.read(actor)).items() if k != "questions"}


def names(sheet):
    return [m["fact"] for m in sheet["missing"]]


def test_a_brief_without_a_priority_one_fact_is_returned_and_a_complete_one_is_confirmed(api, agency):
    desk = Sheet(api, agency)
    editor = reader(api, desk.owner, "editor")
    start = accepted(desk.read(editor))
    assert (start["state"], start["revision"], names(start)) == ("not_started", 0, P1)
    assert [q["fact"] for q in start["questions"] if q["priority"] == 1] == P1
    # somebody who knows no marketing reads whole questions in their own language, without the words of the trade
    for question in start["questions"]:
        assert all(question["question"][lang].endswith("?") and question["who"][lang] for lang in ("vi", "en"))
        assert not {"kpi", "icp", "persona", "insight", "brief", "target", "usp"} & set(question["question"]["vi"].lower().replace("?", "").split())

    returned = accepted(desk.answer(0, {"problem": BAKERY["problem"], "user": " Chưa biết. ", "proof": "Khong co ạ!"}, editor))
    assert (returned["state"], returned["revision"], names(returned)) == ("returned", 1, ["user", "usage_date", "proof"])
    assert returned["returned_to"] == editor["id"]
    asked = {q["fact"]: q for q in start["questions"]}
    assert all((m["who"], m["question"], m["reason"]) == (asked[m["fact"]]["who"], asked[m["fact"]]["question"], "not_answered") for m in returned["missing"])
    assert read(desk) == returned
    refused = desk.decide(returned)
    assert refused.status_code == 409 and all(f in refused.text for f in ("user", "usage_date", "proof"))
    assert all(m["question"]["en"] in refused.text for m in returned["missing"])  # words, not only the name of a field
    assert accepted(desk.read())["decision"] is None

    # the next sheet carries what was answered; the optional question may stay open
    day = ahead(40)
    ready = accepted(desk.answer(1, {"user": BAKERY["user"], "usage_date": day, "proof": BAKERY["proof"]}, editor))
    assert (ready["state"], ready["missing"], ready["returned_to"]) == ("ready", [], None)
    assert ready["answers"] == BAKERY | {"usage_date": day} and ready["answered_by"] == editor["id"]
    confirmed = accepted(desk.decide(ready))
    assert (confirmed["state"], confirmed["digest"]) == ("confirmed", ready["digest"])
    assert (confirmed["decision"]["by"], confirmed["decision"]["decision"]) == (desk.owner["id"], "confirm")
    assert read(desk, editor) == confirmed
    assert desk.decide(confirmed).status_code == 409
    # a later change opens the question again
    assert accepted(desk.answer(2, {"problem": None}, editor))["state"] == "returned"
    assert names(accepted(desk.read())) == ["problem"]


def test_an_unclear_answer_is_returned_by_a_person_and_must_be_given_again(api, agency):
    desk = Sheet(api, agency, 1)
    ready = accepted(desk.answer(0, CLINIC | {"usage_date": ahead(30)}))
    for wrong in ({}, {"facts": ["user"]}, {"note": "Rõ hơn"}, {"facts": ["user", "user"], "note": "x"}, {"facts": ["tried"], "note": "x"}):
        assert desk.decide(ready, "return", **wrong).status_code == 422, wrong
    assert desk.decide(ready, facts=["user"], note="x").status_code == 422
    back = accepted(desk.decide(ready, "return", facts=["user"], note="Mèo con hay mèo lớn?"))
    assert (back["state"], names(back), back["missing"][0]["reason"]) == ("returned", ["user"], "unclear")
    assert (back["decision"]["note"], back["returned_to"]) == ("Mèo con hay mèo lớn?", desk.owner["id"])
    # an answer to something else does not settle the unclear one
    other = accepted(desk.answer(1, {"tried": "Đã nhắn tin nhắc, ít người đọc."}))
    assert (other["state"], names(other)) == ("returned", ["user"]) and "user" not in other["answers"]
    assert accepted(desk.answer(2, {"user": "Người nuôi mèo con lần đầu"}))["state"] == "ready"


def test_the_time_of_use_is_a_day_still_to_come(api, agency, monkeypatch):
    desk = Sheet(api, agency)
    for wrong in ("2027-02-30", "tuần sau", "25/12/2027"):
        refused = desk.answer(0, {"usage_date": wrong})
        assert refused.status_code == 422 and "YYYY-MM-DD" in refused.text, wrong
    assert desk.answer(0, {"problem": "a\0b"}).status_code == 422
    late = accepted(desk.answer(0, CLINIC | {"usage_date": ahead(0)}))
    assert (late["state"], names(late), late["missing"][0]["reason"]) == ("returned", ["usage_date"], "date_passed")
    ready = accepted(desk.answer(1, {"usage_date": ahead(3)}))
    assert ready["state"] == "ready"
    # nobody confirms a day that passed while the sheet waited
    monkeypatch.setattr(discovery_brief, "plan_day", lambda now: date.fromisoformat(ahead(3)))
    assert desk.decide(ready).status_code == 409
    assert names(accepted(desk.read())) == ["usage_date"]


def test_who_may_answer_and_confirm_and_what_a_retry_or_a_stale_reader_gets(api, agency):
    desk, other = Sheet(api, agency), Sheet(api, agency, 1)
    editor, viewer = reader(api, desk.owner, "editor"), reader(api, desk.owner, "viewer")
    stranger = account(api, "Stranger")
    full, key = BAKERY | {"usage_date": ahead(40)}, uuid4().hex
    first = accepted(desk.answer(0, full, editor, key))
    assert accepted(desk.answer(0, full, editor, key)) == first
    assert desk.answer(0, full | {"user": "Người khác"}, editor, key).status_code == 409
    assert desk.answer(0, full, editor).status_code == 409
    assert accepted(desk.read(viewer))["revision"] == 1
    for actor in (stranger, desk.customer, desk.other_customer):
        assert desk.read(actor).status_code == 404
        assert desk.answer(1, full, actor).status_code == 404
        assert desk.decide(first, actor=actor).status_code == 404
    assert desk.answer(1, full, viewer).status_code == 404
    assert desk.decide(first, actor=viewer).status_code == desk.decide(first, actor=editor).status_code == 404
    # the sheet of one campaign says nothing about the campaign of another brand, nor about the next one of the same brand
    sibling = Sheet(api, agency)
    sibling.path = desk.base + "/campaigns/" + create(api, desk.base + "/campaigns", desk.owner, {
        "brand_id": desk.campaign["brand_id"], "name": "Bánh trung thu", "brief": "Synthetic seasonal brief", "objective": "Đơn đặt trước"})["id"] + "/discovery"
    for elsewhere in (other, sibling):
        assert accepted(elsewhere.read())["state"] == "not_started"
        assert elsewhere.decide(first).status_code == 404
    foreign = desk.path.replace(desk.owner["tenant"], stranger["tenant"])
    assert api.get(foreign, headers=stranger["headers"]).status_code == 404

    second = accepted(desk.answer(1, {"proof": "Phiếu kiểm nghiệm bột"}, editor))
    assert desk.decide(first).status_code == 409
    assert desk.decide(second | {"digest": first["digest"]}).status_code == 409
    admin = reader(api, desk.owner, "admin")
    body = {"key": uuid4().hex, "expected_revision": 2, "expected_digest": second["digest"], "decision": "confirm"}
    done = accepted(api.post(desk.path + "/decision", headers=admin["headers"], json=body))
    assert done["decision"]["by"] == admin["id"]
    assert accepted(api.post(desk.path + "/decision", headers=admin["headers"], json=body)) == done


@pytest.mark.parametrize("usage,allowed", [(14, True), (13, False)])
def test_no_plan_is_approved_against_a_returned_brief_or_after_its_time_of_use(api, agency, usage, allowed):
    desk = Sheet(api, agency)
    [snap], _ = prepare_inputs(api, desk.owner, desk.customer, desk.client, desk.campaign["brand_id"], desk.campaign["id"], CASES[1],
                               workflows=(c3_assets.LANDING,))
    plan = accepted(api.post(desk.root + "/engine/plans", headers=desk.owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 0, "manifest_ids": [snap["id"]], "duration_days": 14, "budget_vnd": 50000}))

    def approve():
        return api.post(desk.root + "/engine/plans/" + plan["id"] + "/approve", headers=desk.owner["headers"],
                        json={"key": uuid4().hex, "expected_digest": plan["digest"]})

    def active():
        return accepted(api.get(desk.root + "/engine/planner", headers=desk.owner["headers"]))["active"]

    accepted(desk.answer(0, {"problem": "Bơm hỏng giữa ca làm, cả xưởng phải dừng."}))
    refused = approve()
    assert refused.status_code == 409 and "user" in refused.text
    ready = accepted(desk.answer(1, {"user": "Quản đốc nhà máy", "usage_date": ahead(usage), "proof": "Phiếu kiểm tra mẫu"}))
    assert approve().status_code == 409 and active() is None  # complete, but nobody confirmed it yet
    accepted(desk.decide(ready))
    assert approve().status_code == (200 if allowed else 409)
    assert bool(active()) is allowed
