"""MKT-09 · Social & Community — «Phân loại bình luận được phép đọc. Khiếu nại có owner tiếp nhận.»

Synthetic comments of a page with a permission in force are classified by a fixed phrase rule that names its phrases; a complaint
gets an owner, who accepts it with a due time. Everything goes through the API as a person uses it; nothing is posted anywhere."""
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from agency_fixtures import account, create
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from test_claim_desk import reader


def at(**ahead):
    return (datetime.now(timezone.utc) + timedelta(**ahead)).isoformat()


class Desk:
    """One agency with a furniture brand and a second brand of the same customer, and a clinic of another customer."""

    def __init__(self, api):
        self.api, self.owner = api, account(api, "CommunityAgency")
        self.tenant = "/api/tenants/" + self.owner["tenant"]
        self.client, self.brand = self.make("Nội thất Mộc")
        self.sibling = create(api, self.tenant + "/brands", self.owner, {"client_id": self.client, "name": "Mộc Outlet"})["id"]
        self.other_client, self.other_brand = self.make("Nha khoa An")
        self.editor = reader(api, self.owner, "editor")

    def make(self, name):
        client = create(self.api, self.tenant + "/clients", self.owner, {"name": name})["id"]
        return client, create(self.api, self.tenant + "/brands", self.owner, {"client_id": client, "name": name})["id"]

    def path(self, client=None, brand=None):
        return f"{self.tenant}/clients/{client or self.client}/brands/{brand or self.brand}/community"

    def post(self, who, route, body, base=None):
        return self.api.post((base or self.path()) + route, headers=who["headers"], json={"key": uuid4().hex} | body)

    def get(self, who, base=None):
        return self.api.get(base or self.path(), headers=who["headers"])

    def permit(self, page="Mộc Studio", base=None, who=None, **changes):
        return self.post(who or self.owner, "/permissions", {"channel": "facebook", "page": page, "basis": "brand_owned_page",
                         "valid_until": at(days=30), "note": "The brand owns this page"} | changes, base)

    def read(self, permission, texts, base=None, who=None, page="Mộc Studio", **changes):
        rows = [{"ref": ref, "page": page, "posted_at": at(hours=-3), "text": text} for ref, text in texts.items()]
        return self.post(who or self.editor, "/comments", {"synthetic": True, "permission_id": permission["id"], "channel": "facebook",
                                                          "comments": rows} | changes, base)


@pytest.fixture
def desk(api):
    return Desk(api)


FURNITURE = {
    "f1": "Bàn giao trễ 5 ngày, mặt gỗ bị trầy. Shop xử lý giúp!",
    "f2": "Tủ này giá bao nhiêu vậy shop?",
    "f3": "Gỗ sồi có hợp phòng ẩm không ạ",
    "f4": "Ghế đẹp lắm, rất hài lòng",
    "f5": "Việc nhẹ lương cao, nhấn vào link https://example.com/?a=1",
    "f6": "Hôm qua trời mưa",
}


def test_permitted_comments_are_classified_and_a_complaint_gets_an_owner_who_accepts_it(desk):
    permission = accepted(desk.permit())
    result = accepted(desk.read(permission, FURNITURE))
    labels = {c["ref"]: c["label"] for c in result["comments"]}
    assert labels == {"f1": "complaint", "f2": "purchase_interest", "f3": "question", "f4": "praise", "f5": "spam", "f6": "unknown"}
    late = next(c for c in result["comments"] if c["ref"] == "f1")
    assert late["matched"] == {"complaint": ["bị trầy", "giao trễ"]}
    # every staff member reads the desk; a complaint nobody owns yet is visible as such, other comments carry no complaint
    viewer = reader(desk.api, desk.owner, "viewer")
    seen = {c["ref"]: c for c in accepted(desk.get(viewer))["comments"]}
    assert (seen["f1"]["text"], seen["f1"]["complaint"]["state"]) == (FURNITURE["f1"], "unowned")
    assert {ref for ref, c in seen.items() if c["complaint"]} == {"f1"}

    route = f"/complaints/{late['id']}"
    naming = {"key": uuid4().hex, "owner_id": desk.editor["id"], "expected_revision": 0, "note": "Phụ trách giao hàng"}
    named = accepted(desk.post(desk.owner, route + "/owner", naming))
    assert (named["state"], named["owner_id"], named["revision"], named["due_at"]) == ("named", desk.editor["id"], 1, None)
    due = at(days=2)
    # only the named owner accepts, not the approver who named them
    assert desk.post(desk.owner, route + "/accept", {"expected_revision": 1, "due_at": due}).status_code == 404
    taking = {"key": uuid4().hex, "expected_revision": 1, "due_at": due}
    taken = accepted(desk.post(desk.editor, route + "/accept", taking))
    assert (taken["state"], taken["owner_id"], taken["revision"]) == ("accepted", desk.editor["id"], 2)
    assert datetime.fromisoformat(taken["due_at"]) == datetime.fromisoformat(due)
    shown = next(c for c in accepted(desk.get(viewer))["comments"] if c["ref"] == "f1")["complaint"]
    assert (shown["state"], shown["owner_id"], shown["due_at"]) == ("accepted", desk.editor["id"], taken["due_at"])
    # the same key gives the same answer and the same key with other inputs is refused
    assert accepted(desk.post(desk.owner, route + "/owner", naming)) == named
    assert accepted(desk.post(desk.editor, route + "/accept", taking)) == taken
    assert desk.post(desk.editor, route + "/accept", taking | {"due_at": at(days=3)}).status_code == 409


def test_comments_without_a_permission_in_force_for_their_page_are_refused_and_nothing_is_kept(desk):
    one = {"c1": "Giao nhầm hàng"}
    permission = accepted(desk.permit())
    assert desk.read({"id": str(uuid4())}, one).status_code == 404
    # one comment of another page, or another channel, refuses the whole batch
    assert desk.read(permission, one, page="Trang khác").status_code == 409
    assert desk.read(permission, one, channel="tiktok").status_code == 409
    mixed = [{"ref": "a", "page": "Mộc Studio", "posted_at": at(hours=-1), "text": "Đẹp"},
             {"ref": "b", "page": "Trang khác", "posted_at": at(hours=-1), "text": "Đẹp"}]
    assert desk.read(permission, one, comments=mixed).status_code == 409
    assert desk.read(permission, one, synthetic=False).status_code == 422
    assert accepted(desk.get(desk.editor))["comments"] == []
    # a permission needs a future end within a year, and an approver
    assert desk.permit(valid_until=at(days=-1)).status_code == 409
    assert desk.permit(valid_until=at(days=800)).status_code == 409
    assert desk.permit(valid_until="9999-12-31T23:59:59-14:00").status_code == 422
    assert desk.permit(who=desk.editor).status_code == 404

    accepted(desk.read(permission, one))
    ending = {"key": uuid4().hex, "note": "Khách rút phép"}
    route = f"/permissions/{permission['id']}/withdraw"
    assert desk.post(desk.editor, route, ending).status_code == 404
    gone = accepted(desk.post(desk.owner, route, ending))
    assert accepted(desk.post(desk.owner, route, ending)) == gone
    assert desk.post(desk.owner, route, {"note": "again"}).status_code == 409
    assert desk.read(permission, {"c2": "Đẹp quá"}).status_code == 409
    # the text is closed with the permission; the complaint stays on the desk and can still be handled
    kept = accepted(desk.get(desk.owner))["comments"]
    assert [(c["ref"], c["text"], c["label"]) for c in kept] == [("c1", None, "complaint")]
    accepted(desk.post(desk.owner, f"/complaints/{kept[0]['id']}/owner", {"owner_id": desk.editor["id"], "expected_revision": 0, "note": "n"}))
    # a new permission for the page opens the text again; a comment already read is not read twice, an edited one is
    renewed = accepted(desk.permit())
    again = accepted(desk.read(renewed, one | {"c3": "Đẹp"}))
    assert (again["already_read"], [c["ref"] for c in again["comments"]]) == (["c1"], ["c3"])
    assert [c["ref"] for c in accepted(desk.read(renewed, {"c1": "Đã đổi hàng, cảm ơn shop"}))["comments"]] == ["c1"]
    assert accepted(desk.get(desk.owner))["comments"][0]["text"] == one["c1"]


def test_an_expired_permission_refuses_new_comments_and_closes_the_text(desk, monkeypatch):
    from app import knowledge_store

    permission = accepted(desk.permit(valid_until=at(days=1)))
    accepted(desk.read(permission, {"c1": "Đẹp"}))
    later = datetime.now(timezone.utc) + timedelta(days=1, minutes=1)
    monkeypatch.setattr(knowledge_store.Store, "now", lambda self: later)
    assert desk.read(permission, {"c2": "Đẹp"}).status_code == 409
    assert [c["text"] for c in accepted(desk.get(desk.owner))["comments"]] == [None]


def test_the_writer_the_time_and_the_size_of_a_batch_are_checked_and_a_replay_keeps_closed_text_closed(desk):
    permission = accepted(desk.permit())
    viewer = reader(desk.api, desk.owner, "viewer")
    assert desk.read(permission, {"c1": "Đẹp"}, who=viewer).status_code == 404
    row = {"ref": "c1", "page": "Mộc Studio", "posted_at": at(minutes=5), "text": "Đẹp"}
    assert desk.read(permission, {}, comments=[row]).status_code == 409  # posted in the future
    past = row | {"posted_at": at(hours=-1)}
    for refused in ([], [past] * 51, [past | {"text": "  "}], [past | {"text": "a" * 1001}], [past | {"posted_at": "2026-01-01T00:00:00"}]):
        assert desk.read(permission, {}, comments=refused).status_code == 422
    # the page is the same page in either Unicode form, as a phone or a Mac may send it
    sent = {"key": uuid4().hex, "comments": [past | {"page": unicodedata.normalize("NFD", "Mộc Studio")}]}
    first = accepted(desk.read(permission, {}, **sent))
    assert [(c["ref"], "text" in c) for c in first["comments"]] == [("c1", False)]
    assert accepted(desk.get(viewer))["comments"][0]["text"] == "Đẹp"
    accepted(desk.post(desk.owner, f"/permissions/{permission['id']}/withdraw", {"note": "n"}))
    assert accepted(desk.read(permission, {}, **sent)) == first
    assert len(accepted(desk.get(viewer))["comments"]) == 1


def test_the_owner_of_a_complaint_changes_only_on_the_current_revision(desk):
    second = reader(desk.api, desk.owner, "admin")
    viewer = reader(desk.api, desk.owner, "viewer")
    stranger = account(desk.api, "Stranger")
    rows = accepted(desk.read(accepted(desk.permit()), {"c1": "Tủ bị nứt", "c2": "Hôm qua trời mưa", "c3": "Đẹp"}))["comments"]
    complaint, silent, praise = [f"/complaints/{c['id']}" for c in rows]

    def name(who, revision, route=complaint, by=desk.owner, **more):
        return desk.post(by, route + "/owner", {"owner_id": who["id"], "expected_revision": revision, "note": "n"} | more)

    def accept(who, revision, route=complaint, **ahead):
        return desk.post(who, route + "/accept", {"expected_revision": revision, "due_at": at(**(ahead or {"days": 1}))})

    assert accept(desk.editor, 0).status_code == 404  # nobody is named yet
    assert name(desk.editor, 0, by=desk.editor).status_code == 404
    assert name(viewer, 0).status_code == 409  # a viewer could not accept
    assert name(stranger, 0).status_code == 404
    assert name({"id": "\x00" * 36}, 0).status_code == 422  # PostgreSQL cannot compare it
    assert name(desk.editor, 1).status_code == 409
    accepted(name(desk.editor, 0))
    assert name(second, 0).status_code == 409
    assert accept(second, 1).status_code == 404
    assert accept(desk.editor, 1, hours=-1).status_code == 409
    assert accept(desk.editor, 1, days=60).status_code == 409
    accepted(accept(desk.editor, 1))
    assert accept(desk.editor, 1).status_code == 409
    assert accept(desk.editor, 2).status_code == 409  # already accepted
    # a new owner starts over: the former one no longer accepts
    accepted(name(second, 2))
    assert accept(desk.editor, 3).status_code == 404
    accepted(accept(second, 3))
    # a comment the rule did not take for a complaint gets an owner only when the approver says that it is one
    assert name(second, 0, silent).status_code == 409
    accepted(name(second, 0, silent, treat_as_complaint=True))
    shown = {c["ref"]: c for c in accepted(desk.get(viewer))["comments"]}
    assert (shown["c2"]["label"], shown["c2"]["complaint"]["state"], shown["c3"]["complaint"]) == ("unknown", "named", None)
    assert accept(second, 0, praise).status_code == 404


def test_other_tenants_customers_brands_and_clients_do_not_reach_the_desk(desk):
    permission = accepted(desk.permit())
    comment = accepted(desk.read(permission, {"c1": "Hàng lỗi"}))["comments"][0]
    foreign, buyer = account(desk.api, "Foreign"), account(desk.api, "Buyer")
    invite_member(desk.api, desk.tenant, desk.owner["headers"], buyer["headers"], email=buyer["email"], role="client_viewer", client_id=desk.client)
    naming = {"owner_id": desk.editor["id"], "expected_revision": 0, "note": "n"}
    for outsider in (foreign, buyer):
        assert desk.get(outsider).status_code == 404
        assert desk.permit(who=outsider).status_code == 404
        assert desk.read(permission, {"c2": "Đẹp"}, who=outsider).status_code == 404
        assert desk.post(outsider, f"/complaints/{comment['id']}/owner", naming).status_code == 404
    # the ids of this brand are unknown under another brand of the customer and under another customer
    for base in (desk.path(brand=desk.sibling), desk.path(desk.other_client, desk.other_brand)):
        assert accepted(desk.get(desk.owner, base)) | {"rule": None} == {"synthetic": True, "rule": None, "permissions": [], "comments": []}
        assert desk.read(permission, {"c2": "Đẹp"}, base).status_code == 404
        assert desk.post(desk.owner, f"/permissions/{permission['id']}/withdraw", {"note": "n"}, base).status_code == 404
        assert desk.post(desk.owner, f"/complaints/{comment['id']}/owner", naming, base).status_code == 404
    assert desk.get(desk.owner, desk.path(desk.other_client, desk.brand)).status_code == 404


def test_contact_details_in_a_comment_are_not_kept(desk):
    text = "Muốn mua 2 ghế 1.200.000.000 đ, gọi 0912 345 678 hoặc an.nguyen@example.com"
    permission = accepted(desk.permit())
    accepted(desk.read(permission, {"c1": text}))
    kept = accepted(desk.get(desk.owner))["comments"][0]
    assert kept["text"] == "Muốn mua 2 ghế 1.200.000.000 đ, gọi [contact] hoặc [contact]"
    ways = ("Gọi,0912345678", "ĐT.0912.345.678", "(028) 3823 4567", "+84 (0)912 345 678")
    accepted(desk.read(permission, {f"w{n}": way for n, way in enumerate(ways)}))
    shown = [c["text"] for c in accepted(desk.get(desk.owner))["comments"][1:]]
    assert not [way for way in shown if "[contact]" not in way or sum(c.isdigit() for c in way) > 2]
    # a long hostile comment is masked at once: the brand is locked while a batch is read
    began = time.monotonic()
    accepted(desk.read(permission, {"h1": "@." * 500, "h2": "a@" * 500, "h3": "!" * 1000}))
    assert time.monotonic() - began < 2
    # an author is not a field of a comment
    row = {"ref": "c9", "page": "Mộc Studio", "posted_at": at(hours=-1), "text": "Đẹp", "author": "An"}
    assert desk.read(permission, {}, comments=[row]).status_code == 422


@pytest.mark.parametrize("text,label", [
    # clinic, restaurant, software, logistics; Vietnamese with and without marks, English
    ("Đặt lịch 9h mà chờ lâu quá", "complaint"),
    ("Cho mình đặt lịch khám răng", "purchase_interest"),
    ("Bác sĩ nhẹ nhàng, tuyệt vời", "praise"),
    ("Phòng khám mở cửa mấy giờ", "question"),
    ("Bên mình có đặt cọc trước không shop", "question"),
    ("Hàng khác hình, chán quá", "complaint"),
    ("giao hang tre qua, that vong", "complaint"),
    ("Shop ko trả lời tin nhắn", "complaint"),
    ("gia bao nhieu vay shop", "purchase_interest"),
    ("My order never arrived", "complaint"),
    ("The app doesn’t work after the update", "complaint"),
    ("The soup was cold and the waiter was rude", "complaint"),
    ("How much is the annual plan?", "purchase_interest"),
    ("Does it support Vietnamese?", "question"),
    ("Delicious food, great service", "praise"),
    ("Click here to make money online", "spam"),
    ("🙂🙂", "unknown"),
    # a complaint wins over everything else in the same comment
    ("Ghế đẹp nhưng giao trễ, giá bao nhiêu?", "complaint"),
    ("Great, broken again. Click here https://example.com", "complaint"),
    # a negation turns praise into a complaint and takes a defect or a wish to buy back
    ("Món này không ngon", "complaint"),
    ("Not very good", "complaint"),
    ("Hàng không bị lỗi, rất đẹp", "praise"),
    ("Never broken, excellent", "praise"),
    ("Mình không muốn mua", "unknown"),
    ("Shop không hoàn tiền", "complaint"),
    ("Love your cold brew, do you open late?", "question"),
    ("Thái độ phục vụ rất tốt", "praise"),
    ("an no ngon qua", "praise"),
    ("I wouldn’t recommend this clinic", "complaint"),
    ("Can't recommend this place", "complaint"),
    ("k ngon", "complaint"),
    ("Giá 200 k", "unknown"),
    ("chua hai long", "complaint"),
    ("Canh chua ngon quá", "praise"),
    ("No thanks", "unknown"),
    ("Won't buy again, thank you", "complaint"),
    ("Mình sẽ không quay lại, cảm ơn", "complaint"),
    # praise next to a defect, and goods that did not come
    ("Ghế đẹp nhưng bị gãy", "complaint"),
    ("I love it but it broke", "complaint"),
    ("Đặt 3 tuần rồi chưa nhận hàng", "complaint"),
    ("Đã 5 ngày chưa giao", "complaint"),
    ("Late delivery", "complaint"),
    # an apology, a word inside another word and a question mark inside an address are no signals
    ("Xin lỗi, cho hỏi shop ở đâu", "question"),
    ("The latest goodwill update https://example.com/?a=1", "unknown"),
])
def test_the_rule_is_the_same_for_every_industry_and_language(text, label):
    from app.community_desk import classify

    found = classify(text)
    assert (found["label"], found) == (label, classify(text))
    assert bool(found["matched"]) == (label != "unknown") and (label == "unknown" or label in found["matched"])
