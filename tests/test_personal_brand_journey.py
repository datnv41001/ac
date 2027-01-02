"""Journey «Tôi muốn xây dựng thương hiệu cá nhân»: the brand is a person, and the person is also the customer's contact.

What a shop does not have: nothing may be said or shown about this person that the person did not approve, a boast in an answer needs a
fact behind it, and a complaint about the person goes to somebody by name. An invented dietitian walks it through the API.
"""
from uuid import uuid4

import pytest

from agency_fixtures import account, create
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from test_community_desk import at
from test_reply_drafts import claim
from test_trade_journeys import Company, a_visit_is_confirmed_and_done, answer_the_questions, the_customer_decides

EXPERT = {
    "id": "expert", "sector": "Chuyên gia dinh dưỡng độc lập", "company": "Chuyên gia giả định Hạ Vy", "brand": "Hạ Vy",
    "product": "Buổi tư vấn bữa ăn gia đình", "sku": "HV-TUVAN", "audience": "Phụ huynh có con biếng ăn", "region": "Huế", "channel": "facebook",
    "objective": "Được phụ huynh ở Huế biết đến như người tư vấn bữa ăn", "kpi": "Buổi tư vấn được xác nhận", "kpi_unit": "buổi", "kpi_baseline": "2", "kpi_target": "10",
    "buyer_action": "appointment", "unit": "visit", "amount": 300000, "wording": "Hạ Vy xem nhật ký bữa ăn và gợi ý thực đơn tuần.",
    "qualifier": "Không thay cho khám bệnh.", "cta": "Gửi đề nghị hẹn tư vấn.", "details": None, "quantity": "1", "money": 300000,
    "discovery": {"problem": "Phụ huynh chưa biết Hạ Vy là ai và tư vấn điều gì.", "user": "Phụ huynh có con biếng ăn", "proof": "Chứng chỉ do Hạ Vy gửi"},
}
ABOUT = {"image": "Ảnh chân dung Hạ Vy; 12 tháng; Việt Nam", "claim": "Hạ Vy có chứng chỉ tư vấn dinh dưỡng", "statement": "Tôi bắt đầu từ bữa ăn của chính con mình."}


class Person(Company):
    def __init__(self, api):
        super().__init__(api, EXPERT)
        self.person, self.briefs = self.contact, self.base + "/influence/briefs"

    def brief(self):
        made = create(self.api, self.briefs, self.writer, {"client_id": self.client, "title": "Giới thiệu Hạ Vy", "request_key": uuid4().hex})
        return self.briefs + "/" + made["id"]

    def items(self, brief):
        return {row["kind"]: row for row in self.get(self.writer, brief)["items"]}

    def agree(self, brief, kind, code=201, who=None):
        row = self.items(brief)[kind]
        now = row["revisions"][-1]
        return self.post(who or self.person, f"{brief}/items/{row['id']}/approvals", code, revision=now["revision"], digest=now["digest"])

    def about_the_person(self):
        brief = self.brief()
        for kind, content in ABOUT.items():
            create(self.api, brief + "/items", self.writer, {"kind": kind, "content": content})
        return brief

    @property
    def scope(self):
        return f"{self.base}/clients/{self.client}/brands/{self.brand}"

    def comment(self, text, ref):
        page = "Hạ Vy tư vấn bữa ăn"
        permit = self.post(self.owner, self.scope + "/community/permissions", key=uuid4().hex, channel="facebook", page=page, basis="brand_owned_page",
                           valid_until=at(days=30), note="Trang do Hạ Vy sở hữu")
        read = self.post(self.writer, self.scope + "/community/comments", key=uuid4().hex, synthetic=True, permission_id=permit["id"], channel="facebook",
                         comments=[{"ref": ref, "page": page, "posted_at": at(hours=-3), "text": text}])
        return read["comments"][0]

    def reply(self, comment, text, revision=0, claims=(), code=None):
        return self.post(self.writer, f"{self.scope}/community/replies/{comment['id']}", code, key=uuid4().hex, text=text, claims=list(claims), expected_revision=revision)

    def publishable(self, comment, draft, code=None):
        return self.post(self.approver, f"{self.scope}/community/replies/{comment['id']}/decisions", code, key=uuid4().hex, decision="approve",
                         revision=draft["revision"], digest=draft["digest"], note="Đã đọc")


@pytest.fixture
def expert(api):
    return Person(api)


def test_an_expert_approves_the_introduction_and_the_campaign_leads_to_a_booked_session(expert):
    """Two separate records: the brief about the person, and the campaign with its own approved claim. Nothing compares one with the other."""
    confirm = answer_the_questions(expert)
    brief = expert.about_the_person()
    for kind in ABOUT:
        expert.agree(brief, kind)
    handed = expert.post(expert.writer, brief + "/handover")
    assert (handed["status"], {row["kind"]: row["revisions"][-1]["approved_by"] for row in handed["items"]}) == ("handed_over", dict.fromkeys(ABOUT, expert.person["id"]))
    plan = expert.propose(quarter_strategy=expert.strategy())
    confirm()
    expert.sign(plan)
    pack = expert.pack(plan)
    assert all(EXPERT["qualifier"] in post["copy"] and EXPERT["wording"] in post["copy"] for post in pack["social"])
    the_customer_decides(expert, pack)
    a_visit_is_confirmed_and_done(expert, plan)


def test_a_changed_claim_about_the_person_and_a_boast_without_a_fact_stop(expert):
    brief = expert.about_the_person()
    for kind in ABOUT:
        expert.agree(brief, kind)
    row = expert.items(brief)["claim"]
    expert.post(expert.writer, f"{brief}/items/{row['id']}/revisions", base_revision=1, content="Hạ Vy có 15 năm kinh nghiệm")
    assert "wait for approval" in expert.post(expert.writer, brief + "/handover", 409)["detail"]
    fact, _ = claim(expert.api, expert.owner, expert.scope + "/knowledge", EXPERT["wording"], [EXPERT["qualifier"].rstrip(".")])
    comment = expert.comment("Buổi tư vấn giá sao mà cao hơn chỗ khác vậy chị?", "c1")
    boast = expert.reply(comment, "Hạ Vy có 15 năm kinh nghiệm nên giá cao hơn ạ.", claims=[fact["id"]])
    assert "figure_without_claim" in {p["issue"] for p in boast["problems"]}
    expert.publishable(comment, boast, 409)
    honest = expert.reply(comment, "Dạ " + EXPERT["wording"] + " Buổi tư vấn không thay cho khám bệnh.", 1, [fact["id"]])
    assert honest["problems"] == []
    expert.publishable(comment, honest)


def test_an_introduction_with_nothing_or_something_unapproved_is_not_handed_over(expert):
    brief = expert.brief()
    assert "nothing to hand over" in expert.post(expert.writer, brief + "/handover", 409)["detail"]
    create(expert.api, brief + "/items", expert.writer, {"kind": "image", "content": ABOUT["image"]})
    create(expert.api, brief + "/items", expert.writer, {"kind": "claim", "content": ABOUT["claim"]})
    expert.agree(brief, "claim")
    view = expert.get(expert.person, brief)
    assert (view["ready"], view["waiting"]) == (False, {"claim": 0, "image": 1, "statement": 0})
    assert "wait for approval" in expert.post(expert.writer, brief + "/handover", 409)["detail"]


def test_nobody_speaks_for_the_person(expert):
    api, brief = expert.api, expert.about_the_person()
    other, stranger = account(api, "OtherExpert"), account(api, "Stranger")
    elsewhere = create(api, expert.base + "/clients", expert.owner, {"name": "Chuyên gia giả định Minh Khang"})["id"]
    invite_member(api, expert.base, expert.owner["headers"], other["headers"], email=other["email"], role="client_viewer", client_id=elsewhere)
    for actor in (other, stranger):
        assert api.get(brief, headers=actor["headers"]).status_code == 404
        expert.agree(brief, "image", 404, actor)
    for actor in (expert.owner, expert.approver, expert.writer):
        expert.agree(brief, "image", 403, actor)
    assert not any(row["approved"] for row in expert.items(brief).values())


def test_a_complaint_about_the_person_is_taken_over_by_somebody_by_name(expert):
    comment = expert.comment("Đặt lịch rồi mà trễ 2 tiếng, rất thất vọng, yêu cầu hoàn tiền!", "c2")
    assert comment["label"] == "complaint"
    words = "Hạ Vy xin lỗi, người phụ trách lịch sẽ gọi lại trong hôm nay."
    assert "owner" in expert.reply(comment, words, code=409)["detail"]
    route = f"{expert.scope}/community/complaints/{comment['id']}"
    expert.post(expert.owner, route + "/owner", key=uuid4().hex, owner_id=expert.writer["id"], expected_revision=0, note="Lịch hẹn")
    expert.post(expert.writer, route + "/accept", key=uuid4().hex, expected_revision=1, due_at=at(days=1))
    expert.publishable(comment, expert.reply(comment, words))
    shown = next(r for r in accepted(expert.api.get(expert.scope + "/community/replies", headers=expert.approver["headers"]))["replies"] if r["comment_id"] == comment["id"])
    assert (shown["state"], shown["sent"]) == ("approved", False)
