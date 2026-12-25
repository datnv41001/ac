"""WF-10 · Community & Reputation: «Bản nháp xử lý phản đối. Khiếu nại chuyển người có trách nhiệm.»

A member of staff writes the answer to a comment of the community desk and another person approves that exact text. A complaint is
answered only by the owner who accepted it. A figure needs an approved public claim that states it, with its conditions. Every step
goes through the API; nothing is posted anywhere.
"""
import pytest

from agency_fixtures import account
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, call, revision, scope
from test_claim_desk import reader
from test_community_desk import Desk, at

OBJECTION = "Tủ này giá sao mà cao hơn chỗ khác vậy shop?"


def claim(api, owner, path, wording, qualifiers, subject="board", visibility="public"):
    """One claim of the brand, approved by a qualified person other than its author, with the source it rests on."""
    def write(name, kind, data, shown="public"):
        return revision(api, owner, path, subject + "-" + name, kind, data, visibility=shown)

    product = write("product", "product", {"name": subject, "sku": subject.upper()})
    market = write("market", "market", {"name": "Việt Nam", "locales": ["vi-VN"]})
    statement = {"placement": {"product": product["id"], "variant": None, "market": market["id"], "locale": "vi-VN", "channel": "web", "region": "HN"},
                 "category": "description", "wording": wording, "qualifiers": qualifiers}
    source = write("sheet", "source", {"publisher": "Synthetic workshop", "document": "Data sheet", "valid_until": "2099-01-01T00:00:00Z",
                                       "entries": [{"locator": "row 1", "excerpt": wording, "assertion": statement}]}, visibility)
    binding = write("binding", "binding", {"source": source["id"], "locator": "row 1", "assertion": statement}, visibility)
    judge = reader(api, owner, "admin")
    mandate = write("mandate", "qualification", {"approver_id": judge["id"], "category": "unclassified", "basis": "Synthetic product reviewer",
                                                 "valid_until": "2099-01-01T00:00:00Z"}, "restricted")
    made = revision(api, owner, path, subject + "-claim", "claim", {"binding": binding["id"], "assertion": statement}, visibility=visibility, approve=False)
    accepted(call(api, judge, path, f"/revisions/{made['id']}/events", state="approved", expected_digest=made["digest"], expected_sequence=0,
                  reason="Compared with the sheet", qualification_revision=mandate["id"]))
    return made, source


class Replies(Desk):
    def __init__(self, api):
        super().__init__(api)
        self.approver = reader(api, self.owner, "admin")
        self.knowledge = f"{self.tenant}/clients/{self.client}/brands/{self.brand}/knowledge"
        self.permission = accepted(self.permit())

    def comment(self, text, ref="c1"):
        return accepted(self.read(self.permission, {ref: text}))["comments"][0]["id"]

    def write(self, comment, text, claims=(), revision=0, who=None, base=None, **more):
        return self.post(who or self.editor, "/replies/" + comment, {"text": text, "claims": [c["id"] for c in claims], "expected_revision": revision} | more, base)

    def decide(self, draft, decision="approve", who=None, base=None, **more):
        return self.post(who or self.approver, f"/replies/{draft['comment_id']}/decisions",
                         {"decision": decision, "revision": draft["revision"], "digest": draft["digest"], "note": "Đã đọc"} | more, base)

    def shown(self, comment, who=None):
        return next(r for r in accepted(self.api.get(self.path() + "/replies", headers=(who or self.approver)["headers"]))["replies"] if r["comment_id"] == comment)


@pytest.fixture
def desk(api):
    return Replies(api)


def test_an_objection_gets_a_draft_that_another_person_approves_and_that_is_never_sent(desk):
    fact, _ = claim(desk.api, desk.owner, desk.knowledge, "Mặt tủ dày 18 mm", ["dùng trong nhà"])
    comment = desk.comment(OBJECTION)
    # a figure nobody approved, and a claim without its condition, are named and stop the approval
    bold = accepted(desk.write(comment, "Mặt tủ dày 25 mm nên giá cao hơn ạ.", [fact]))
    assert {(p["issue"], p["text"]) for p in bold["problems"]} == {("figure_without_claim", "25 mm"), ("condition_missing", "dùng trong nhà")}
    assert (bold["state"], bold["sent"]) == ("draft", False)
    assert desk.decide(bold).status_code == 409
    text = "Dạ mặt tủ dày 18 mm, dùng trong nhà. Shop gửi mình bảng so sánh vật liệu nhé."
    good = accepted(desk.write(comment, text, [fact], 1))
    assert (good["revision"], good["problems"]) == (2, [])
    assert desk.write(comment, text + "!", [fact], 1).status_code == 409  # written on the revision before
    # the writer does not approve; the old revision and another digest do not either
    assert desk.decide(good, who=desk.editor).status_code == 404
    assert desk.decide(bold).status_code == 409 and desk.decide(good, digest="0" * 64).status_code == 409
    own = accepted(desk.write(desk.comment(OBJECTION, "c2"), text, [fact], who=desk.approver))
    assert desk.decide(own).status_code == 409
    done = accepted(desk.decide(good, key="one-decision"))
    assert done == accepted(desk.decide(good, key="one-decision"))
    assert desk.decide(good, key="one-decision", note="Khác").status_code == 409 and desk.decide(good).status_code == 409
    seen = desk.shown(comment)
    assert (seen["state"], seen["text"], seen["approved_by"], seen["sent"]) == ("approved", text, desk.approver["id"], False)
    # a reader who may not see the mandate behind the claim is told to ask, not that the answer is good
    viewer = reader(desk.api, desk.owner, "viewer")
    assert (desk.shown(comment, viewer)["state"], desk.shown(comment, viewer)["claims_not_checked"]) == ("ask_approver", [fact["id"]])
    # a new text needs a new approval
    accepted(desk.write(comment, text + " Cảm ơn mình.", [fact], 2))
    assert (desk.shown(comment)["state"], desk.shown(comment)["approved_by"]) == ("draft", None)


def test_a_complaint_is_answered_only_by_the_owner_who_accepted_it(desk):
    comment, words = desk.comment("Bàn giao trễ 5 ngày, mặt gỗ bị trầy"), "Shop xin lỗi, bạn phụ trách sẽ kiểm tra và trả lời trong hôm nay."
    assert "owner" in desk.write(comment, words).json()["detail"]
    route = f"/complaints/{comment}"
    accepted(desk.post(desk.owner, route + "/owner", {"owner_id": desk.editor["id"], "expected_revision": 0, "note": "Giao hàng"}))
    assert desk.write(comment, words).status_code == 409  # named, not accepted yet
    accepted(desk.post(desk.editor, route + "/accept", {"expected_revision": 1, "due_at": at(days=1)}))
    assert desk.write(comment, words, who=desk.approver).status_code == 409
    draft = accepted(desk.write(comment, words))
    accepted(desk.decide(draft))
    assert desk.shown(comment)["state"] == "approved"
    # the complaint moves to somebody else: the text of the former owner is out of use
    accepted(desk.post(desk.owner, route + "/owner", {"owner_id": desk.approver["id"], "expected_revision": 2, "note": "Đổi người"}))
    seen = desk.shown(comment)
    assert (seen["state"], [p["issue"] for p in seen["problems"]]) == ("out_of_use", ["complaint_owner"])


def test_a_comment_a_person_calls_a_complaint_ends_an_approved_answer(desk):
    comment = desk.comment("Hôm qua mình có ghé cửa hàng")
    accepted(desk.decide(accepted(desk.write(comment, "Cảm ơn bạn đã ghé shop."))))
    assert desk.shown(comment, desk.editor)["state"] == "approved"  # no claim behind it: every reader sees that it stands
    accepted(desk.post(desk.owner, f"/complaints/{comment}/owner", {"owner_id": desk.approver["id"], "expected_revision": 0, "note": "Gọi lại", "treat_as_complaint": True}))
    assert desk.shown(comment)["state"] == "out_of_use"


def test_an_answer_ends_with_the_claim_or_the_permission_it_rests_on(desk):
    fact, source = claim(desk.api, desk.owner, desk.knowledge, "Mặt tủ dày 18 mm", [])
    first, second = desk.comment(OBJECTION), desk.comment("Ghế đẹp lắm", "c2")
    accepted(desk.decide(accepted(desk.write(first, "Mặt tủ dày 18 mm ạ.", [fact]))))
    accepted(desk.decide(accepted(desk.write(second, "Cảm ơn bạn!"))))
    waiting = accepted(desk.write(desk.comment("Tủ này bao nhiêu tiền?", "c3"), "Mặt tủ dày 18 mm ạ.", [fact]))
    accepted(call(desk.api, desk.owner, desk.knowledge, f"/revisions/{source['id']}/events", state="withdrawn", expected_digest=source["digest"],
                  expected_sequence=1, reason="The sheet was wrong"))
    assert (desk.shown(first)["state"], desk.shown(second)["state"]) == ("out_of_use", "approved")
    assert desk.decide(waiting).status_code == 409
    accepted(desk.post(desk.owner, f"/permissions/{desk.permission['id']}/withdraw", {"note": "Hết phép"}))
    assert (desk.shown(second)["state"], [p["issue"] for p in desk.shown(second)["problems"]]) == ("out_of_use", ["page_closed"])
    assert desk.write(second, "Cảm ơn!", revision=1).status_code == 409


def test_spam_contact_details_and_restricted_claims(desk):
    assert desk.write(desk.comment("Việc nhẹ lương cao, nhấn vào link"), "Chào bạn").status_code == 409
    comment = desk.comment("Ghế này còn hàng không?", "c2")
    assert [p["issue"] for p in accepted(desk.write(comment, "Bạn gọi 0912 345 678 nhé"))["problems"]] == ["contact_details"]
    secret, _ = claim(desk.api, desk.owner, desk.knowledge, "Giá vốn 90 nghìn", [], "cost", "restricted")
    assert desk.write(comment, "Giá vốn 90 nghìn", [secret], 1).status_code == 404  # an editor does not learn that it exists
    assert desk.write(comment, "Giá vốn 90 nghìn", [secret], 1, who=desk.approver).status_code == 409


def test_only_staff_of_the_brand_reach_the_answers(desk):
    comment = desk.comment(OBJECTION)
    draft = accepted(desk.write(comment, "Dạ shop gửi mình bảng so sánh nhé."))
    foreign, buyer, viewer = account(desk.api, "Foreign"), account(desk.api, "Buyer"), reader(desk.api, desk.owner, "viewer")
    invite_member(desk.api, desk.tenant, desk.owner["headers"], buyer["headers"], email=buyer["email"], role="client_viewer", client_id=desk.client)
    for person in (foreign, buyer):
        assert desk.api.get(desk.path() + "/replies", headers=person["headers"]).status_code == 404
    for person in (foreign, buyer, viewer):
        assert desk.write(comment, "Chào", revision=1, who=person).status_code in (403, 404)
        assert desk.decide(draft, who=person).status_code in (403, 404)
    for base in (desk.path(brand=desk.sibling), desk.path(desk.other_client, desk.other_brand)):
        assert accepted(desk.api.get(base + "/replies", headers=desk.owner["headers"]))["replies"] == []
        assert desk.write(comment, "Chào", revision=1, base=base).status_code == 404
        assert desk.decide(draft, base=base).status_code == 404
    other = scope(desk.api, desk.owner, "Phòng khám")
    foreign_claim, _ = claim(desk.api, desk.owner, other, "Mở cửa 7 ngày", [])
    assert desk.write(comment, "Mở cửa 7 ngày", [foreign_claim], 1).status_code == 404
