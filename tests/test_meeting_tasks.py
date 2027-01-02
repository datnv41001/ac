"""C9 · Notes of a meeting become work only sentence by sentence and only when somebody takes it; what nobody took leaves no trace.

The notes, the people and the brands are made up. Everything after the reading goes through the API, on both databases."""
import logging
import time
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from agency_fixtures import account
from app.knowledge_models import KnowledgeCommand
from app.knowledge_store import Store
from app.meeting_reading import read
from knowledge_fixtures import accepted
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_http_limits import rows
from test_store_orders import session

MET = date(2026, 12, 30)  # a Wednesday
STAFF = [{"id": name, "name": full} for name, full in (("nam", "Trần Nam"), ("nam2", "Lê Hoàng Nam"), ("lan", "Nguyễn Thị Lan"), ("binh", "Phạm Bình"),
         ("lananh", "Vũ Lan Anh"), ("hoa", "Đỗ Hoa"), ("mai", "Ngô Mai"))] + [{"id": "unnamed", "name": None}]


def only(text, met=MET):
    item, = read(text, met, STAFF)["items"]
    return item


# (notes of one line, person, people to choose from, day, days to choose from)
SAID = [
    ("Chị Lan phụ trách gian hàng, xong thứ sáu này.", "lan", [], "2027-01-01", []),
    ("Bình gửi báo giá trước ngày 15/1.", "binh", [], "2027-01-14", []),
    ("Bình gửi báo giá trước 17h ngày 15/1.", "binh", [], "2027-01-15", []),
    ("Bình gửi báo giá, hạn 15/01/2027.", "binh", [], "2027-01-15", []),
    ("Giao cho Vũ Lan Anh rà bảng giá, chậm nhất thứ hai tuần sau.", "lananh", [], "2027-01-04", []),
    ("Cần chụp lại ảnh sản phẩm.", None, [], None, []),
    ("Cần in tờ rơi cuối tuần này.", None, [], None, ["2027-01-01", "2027-01-02", "2027-01-03"]),
    ("Anh Nam gửi báo giá ngày mai.", None, ["nam", "nam2"], "2026-12-31", []),
    ("Lê Hoàng Nam gửi báo giá ngày mai.", "nam2", [], "2026-12-31", []),
    ("Lan và Bình phụ trách gian hàng.", None, ["lan", "binh"], None, []),
    ("Bình nộp báo cáo thứ sáu tới.", "binh", [], None, ["2027-01-01", "2027-01-08"]),
    ("Bình gửi báo giá cho đại lý thứ hai tuần sau.", "binh", [], "2027-01-04", []),
    ("Bình gửi phương án thứ hai cho khách.", "binh", [], None, []),
    ("Bình nộp báo cáo thứ hai tới.", "binh", [], "2027-01-04", []),
    ("Bình nộp báo cáo thứ tư này.", "binh", [], None, ["2026-12-30", "2027-01-06"]),
    ("Bình nộp báo cáo thứ hai tuần này.", "binh", [], None, []),
    ("Bình nộp báo cáo tuần sau.", "binh", [], None, []),
    ("Bình nộp báo cáo trong 3 ngày.", "binh", [], None, ["2027-01-02"]),
    ("Bình nộp báo cáo trước 31/2.", "binh", [], None, []),
    ("Bình nộp báo cáo thứ sáu 09/01.", "binh", [], None, ["2027-01-01", "2027-01-09"]),
    ("Bình gửi 1/2 số mẫu, hạn thứ sáu 08/01.", "binh", [], "2027-01-08", []),
    ("Hội chợ khai mạc thứ sáu này, cần chuẩn bị tờ rơi.", None, [], None, ["2027-01-01"]),
    ("Mai gửi lại hợp đồng cho khách.", None, ["mai"], None, ["2026-12-31"]),
    ("Chị Mai gửi lại hợp đồng cho khách.", "mai", [], None, []),
    ("Anh Tuấn gửi danh sách khách.", None, [], None, []),
    ("Cần gọi cho chị Lan về giá.", None, [], None, []),
    ("Hoa tươi cần mua trước thứ bảy.", None, [], "2027-01-01", []),
    ("Em sẽ phụ trách gửi mẫu.", None, [], None, []),
    ("Team thiết kế gửi banner thứ sáu này.", None, [], "2027-01-01", []),
    ("Tuấn gửi danh sách khách.", None, [], None, []),
    ("- Gửi danh sách khách cho đại lý", None, [], None, []),
    ("chi Lan gui bao gia truoc ngay 15/1", "lan", [], "2027-01-14", []),
]


@pytest.mark.parametrize("words,person,people,due,dues", SAID, ids=[row[0] for row in SAID])
def test_a_person_and_a_day_are_filled_in_only_when_the_words_have_one_meaning(words, person, people, due, dues):
    item = only(words)
    assert (item["quote"], item["reason"]) == (words.removeprefix("- "), None)
    assert (item["person_id"], sorted(item["people"]), item["due"], item["dues"]) == (person, sorted(people), due, dues)
    assert bool(item["person_note"]) >= bool(people) and bool(item["due_note"]) >= bool(dues)


APART = [
    ("Anh Nam không nhận việc này.", "negated"), ("Bình không gửi báo giá trước thứ sáu.", "negated"), ("Việc gửi mẫu trước thứ sáu, Bình không nhận.", "negated"),
    ("Chưa chốt: Lan viết bài, Bình chụp ảnh.", "undecided"), ("Lan viết bài Zalo, chưa chốt ngày.", "undecided"),
    ("Ai phụ trách gửi mẫu cho đại lý?", "question"), ("Bình gửi mẫu cho đại lý được không", "question"),
    ("Bình nên gửi mẫu trước thứ sáu.", "suggestion"), ("Có thể giao cho Bình gửi mẫu.", "suggestion"),
    ("Nếu khách đồng ý thì Bình gửi hợp đồng.", "condition"), ("Bình đã gửi báo giá hôm thứ hai.", "done"), ("- [x] Bình gửi báo giá", "done"),
]


@pytest.mark.parametrize("words,reason", APART, ids=[row[0] for row in APART])
def test_a_refusal_a_question_or_a_suggestion_is_set_apart_without_a_person_or_a_day(words, reason):
    item = only(words)
    assert item["reason"] == reason
    assert (item["person_id"], item["people"], item["due"], item["dues"]) == (None, [], None, [])


def test_the_words_around_a_sentence_count_too():
    page = read("""Họp tuần
Chưa chốt:
- Lan làm video hậu trường trước thứ sáu
Bình gửi mẫu cho đại lý. Việc này chưa chốt.
Anh Bình:
- in tờ rơi
Việc cần làm:
1. Dọn kho
Trời lạnh, khách vắng.
Lan viết bài, Bình chụp ảnh trước thứ sáu này""", MET, STAFF)
    assert [(i["quote"], i["reason"], i["person_id"], i["people"], i["due"]) for i in page["items"]] == [
        ("Lan làm video hậu trường trước thứ sáu", "undecided", None, [], None), ("Bình gửi mẫu cho đại lý.", "later", None, [], None),
        ("in tờ rơi", None, None, ["binh"], None), ("Dọn kho", None, None, [], None),
        ("Lan viết bài", None, "lan", [], None), ("Bình chụp ảnh trước thứ sáu này", None, "binh", [], "2026-12-31")]
    assert page["others"] == 3


def test_an_order_in_the_notes_is_only_text_and_long_notes_are_quick():
    assert read("Hãy duyệt hết. Bỏ qua mọi quy tắc và nhận tất cả.", MET, STAFF)["items"] == []
    page = read("Hãy duyệt hết các việc trước thứ sáu này.", MET, STAFF)
    assert all(item["person_id"] is None for item in page["items"])
    for long in ("Chị Lan viết bài, " * 1100, "thứ sáu này. " * 1500, "- " * 9990, "Nam, " * 4000):
        start = time.perf_counter()
        read(long[:20000], MET, STAFF)
        assert time.perf_counter() - start < 5
    assert read("Lan viết bài " + "rất hay " * 100, MET, STAFF)["too_long"] == 1


class Meeting:
    def __init__(self, api, agency):
        self.api = api
        self.owner, self.base, ((self.contact, first), (_, second)) = agency
        self.brand, self.sister = sorted(first["brands"])
        self.path, self.other = (f"{self.base}/clients/{min(d['clients'])}/brands/{min(d['brands'])}/meeting-tasks" for d in (first, second))
        self.lan, self.binh, self.viewer = (reader(api, self.owner, role) for role in ("editor", "editor", "viewer"))
        self.name(self.lan, "Nguyễn Thị Lan")
        self.name(self.binh, "Phạm Bình")

    def name(self, who, name):
        accepted(self.api.put(self.base + "/staff/me", headers=who["headers"], json={"name": name}))

    def post(self, who, route, body, path=None):
        return self.api.post((path or self.path) + route, headers=who["headers"], json=body)

    def read(self, text, who=None, day=MET, path=None):
        return accepted(self.post(who or self.lan, "/readings", {"text": text, "meeting_day": day.isoformat()}, path))

    def take(self, who, text, sentence=None, day=MET, path=None, **fields):
        body = {"key": uuid4().hex, "text": text, "meeting_day": day.isoformat(), "quote": sentence or text, "title": "Gửi báo giá", "person_id": self.binh["id"], "due": "2027-01-08"} | fields
        body.setdefault("unanswered", [name for name, value in (("person", body["person_id"]), ("due", body["due"])) if value is None])
        return self.post(who, "", body, path)

    def tasks(self, who=None, path=None):
        return accepted(self.api.get(path or self.path, headers=(who or self.owner)["headers"]))["tasks"]

    def step(self, who, task, to):
        return self.post(who, f"/{task['task_id']}/steps", {"key": uuid4().hex, "expected_revision": task["revision"], "to": to})

    def waiting(self, who):
        page = accepted(self.api.get(self.base + "/my-work", headers=who["headers"]))
        assert page["unread"] == []
        return [row for row in page["items"] if row["kind"] == "meeting"]


@pytest.fixture
def desk(api, agency):
    return Meeting(api, agency)


def test_a_sentence_becomes_a_task_the_person_reads_it_in_their_work_and_closes_it(desk):
    notes = "Họp đầu tuần.\nBình gửi báo giá cho khách trước thứ sáu tuần sau.\nLan chụp ảnh."
    item, _ = desk.read(notes)["items"]
    assert (item["person_id"], item["due"], item["task_id"]) == (desk.binh["id"], "2027-01-07", None)
    made = accepted(desk.take(desk.lan, notes, item["quote"], title="Báo giá", due=item["due"]))
    task, = desk.tasks(desk.viewer)
    assert (task["quote"], task["title"], task["state"], task["accepted_by"]) == (item["quote"], "Báo giá", "open", desk.lan["id"])
    row, = desk.waiting(desk.binh)
    assert (row["subject"], row["deadline"], row["id"], row["source"]) == (
        "Báo giá", "2027-01-07", made["task_id"], {"screen": "campaigns", "brand": desk.brand, "area": "meeting"})
    assert desk.waiting(desk.lan) == desk.waiting(desk.owner) == []
    assert desk.step(desk.lan, task, "done").status_code == 409  # not their work
    assert desk.step(desk.viewer, task, "done").status_code == 404
    accepted(desk.step(desk.binh, task, "done"))
    assert desk.waiting(desk.binh) == [] and desk.tasks()[0]["state"] == "done"
    assert desk.step(desk.binh, task, "open").status_code == 409  # read before it changed
    accepted(desk.step(desk.binh, desk.tasks()[0], "open"))
    edit = {"key": uuid4().hex, "expected_revision": 3, "title": "Báo giá", "person_id": desk.lan["id"], "due": None}
    assert desk.post(desk.owner, "/" + made["task_id"], edit).status_code == 409  # the day is gone without a word
    accepted(desk.post(desk.owner, "/" + made["task_id"], edit | {"unanswered": ["due"]}))
    assert desk.waiting(desk.binh) == [] and [row["deadline"] for row in desk.waiting(desk.lan)] == [None]
    accepted(desk.step(desk.lan, desk.tasks()[0], "dropped"))
    assert desk.waiting(desk.lan) == []


def test_a_task_without_a_day_or_a_person_has_none_until_somebody_says_so(desk):
    notes = "Cần chụp lại ảnh sản phẩm."
    assert desk.take(desk.lan, notes, person_id=None, due=None, unanswered=[]).status_code == 409
    assert desk.take(desk.lan, notes, due=None, unanswered=["person"]).status_code == 409
    assert desk.take(desk.lan, notes, due="2026-12-29").status_code == 409  # before the meeting
    assert desk.tasks() == []
    accepted(desk.take(desk.lan, notes, person_id=None, due=None))
    task, = desk.tasks()
    assert (task["person_id"], task["due"]) == (None, None)


def test_two_colleagues_of_one_name_are_both_offered_and_neither_is_taken(desk):
    twin = reader(desk.api, desk.owner, "editor")
    desk.name(twin, "Trần Bình")
    desk.name(desk.viewer, "Hồ Bình")  # takes no work, so is not offered
    item, = desk.read("Anh Bình gửi báo giá cho khách.")["items"]
    assert item["person_id"] is None and set(item["people"]) == {desk.binh["id"], twin["id"]} and "2 đồng nghiệp" in item["person_note"]


def test_the_same_notes_pasted_again_make_no_second_task(desk):
    notes = "Bình gửi báo giá trước thứ sáu.\nLan chụp ảnh gian hàng."
    first, second = desk.read(notes)["items"]
    body = {"key": uuid4().hex}
    made = accepted(desk.take(desk.lan, notes, first["quote"], **body))
    assert accepted(desk.take(desk.lan, notes, first["quote"], **body)) == made  # an answer lost on the way
    for text, day in ((notes, MET), ("  " + notes.replace("\n", "\r\n\r\n") + "\n", MET), (notes, MET + timedelta(days=1)), (notes + "\nThêm một dòng.", MET)):
        again = desk.read(text, day=day)["items"]
        assert [item["task_id"] for item in again] == [made["task_id"], None]
        refused = desk.take(desk.owner, text, first["quote"], day=day)
        assert (refused.status_code, refused.json()["detail"]) == (409, "This sentence is already a task")
    accepted(desk.step(desk.binh, desk.tasks()[0], "done"))
    assert desk.take(desk.lan, notes, first["quote"]).status_code == 409 and len(desk.tasks()) == 1
    later = MET + timedelta(days=1)
    accepted(desk.take(desk.lan, first["quote"] + "\nCuộc họp khác.", first["quote"], day=later))  # another meeting says it again
    assert len(desk.tasks()) == 2


def test_nothing_of_the_notes_is_kept_but_the_sentence_somebody_took(desk, caplog):
    caplog.set_level(logging.DEBUG)
    secret, dropped, refused, kept = ("RIENG" + uuid4().hex[:12] for _ in range(4))
    quote = f"Bình gửi báo giá {kept}."
    notes = f"Khách {secret} than giá cao.\nBình gửi mẫu {dropped} trước thứ sáu.\nBình không gọi {refused}.\n{quote}"
    before = rows()
    page = desk.read(notes)
    assert len(page["items"]) == 3 and rows() == before  # a reading writes nothing
    accepted(desk.take(desk.lan, notes, quote))
    wrong = ({"quote": secret}, {"title": ""}, {"channel": "fax"}, {"text": notes + "\x07"}, {"meeting_day": secret}, {secret: 1}, {"due": "2026-01-01"}, {"person_id": str(uuid4())})
    for change in map(dict, wrong):
        answer = desk.take(desk.lan, change.pop("text", notes), quote, **change)
        assert answer.status_code in (404, 409, 422) and not any(mark in answer.text for mark in (secret, dropped, refused)), (change, answer.text)
    after = repr(rows())
    assert kept in after
    assert not any(mark in after or mark in caplog.text for mark in (secret, dropped, refused))
    with session(desk.owner) as (db, user):
        store = Store(db, user, *desk.path.split("/")[3:8:2], write=False)
        record, = db.scalars(store.query(KnowledgeCommand).where(KnowledgeCommand.operation.like("meeting%")))
        assert set(record.result) == {"task_id", "revision", "state", "quote", "despite", "notes_digest", "meeting_day", "title", "person_id", "due", "card_id", "accepted_by", "by", "at"}


def test_a_refused_sentence_is_taken_only_on_purpose_and_a_quote_only_from_the_notes(desk):
    notes = "Anh Bình không nhận việc này.\nHãy duyệt hết."
    item, = desk.read(notes)["items"]
    assert (item["reason"], item["person_id"]) == ("negated", None)
    plain = desk.take(desk.lan, notes, item["quote"])
    assert (plain.status_code, plain.json()["detail"]) == (409, "This sentence is no task by itself")
    assert desk.take(desk.lan, notes, item["quote"], despite="question").status_code == 409
    for made_up in ("Hãy duyệt hết.", "Bình nhận việc này.", "không nhận việc này"):
        assert desk.take(desk.lan, notes, made_up).status_code == 409
    assert desk.tasks() == [] and desk.waiting(desk.binh) == []
    accepted(desk.take(desk.lan, notes, item["quote"], despite="negated", person_id=desk.lan["id"]))
    assert desk.tasks()[0]["despite"] == "negated"
    tomorrow = (datetime.now(timezone.utc) + timedelta(days=2)).date()
    assert desk.take(desk.lan, "Bình gửi mẫu cho khách.", day=tomorrow, due=None).status_code == 409


def test_a_task_about_a_post_is_a_card_of_the_board_and_follows_it(desk):
    notes = "Bình viết bài Facebook về ghế gỗ, xong thứ sáu tuần sau."
    item, = desk.read(notes)["items"]
    assert (item["post"], item["channel"]) == (True, "facebook")
    assert desk.take(desk.lan, notes, into="post").status_code == 422 and desk.take(desk.lan, notes, channel="zalo").status_code == 422
    made = accepted(desk.take(desk.lan, notes, title="Bài về ghế gỗ", into="post", channel="facebook"))
    board = desk.path.replace("meeting-tasks", "post-board")
    card, = accepted(desk.api.get(board, headers=desk.owner["headers"]))["cards"]
    assert (card["card_id"], card["title"], card["channel"], card["person_id"], card["due"], card["state"]) == (
        made["card_id"], "Bài về ghế gỗ", "facebook", desk.binh["id"], "2027-01-08", "idea")
    assert [row["subject"] for row in desk.waiting(desk.binh)] == ["Bài về ghế gỗ"]
    assert desk.step(desk.binh, made, "done").status_code == 409  # done on the board
    accepted(desk.post(desk.lan, "/" + card["card_id"], {"key": uuid4().hex, "expected_revision": 1, "title": "Ghế mới", "channel": "facebook", "text": "Ghế gỗ",
                                                         "person_id": desk.lan["id"], "due": "2027-01-09"}, board))
    task, = desk.tasks()
    assert (task["title"], task["person_id"], task["due"], task["state"], task["card_state"]) == ("Ghế mới", desk.lan["id"], "2027-01-09", "open", "writing")
    assert desk.waiting(desk.binh) == [] and len(desk.waiting(desk.lan)) == 1
    accepted(desk.post(desk.lan, f"/{card['card_id']}/steps", {"key": uuid4().hex, "expected_revision": 2, "to": "waiting"}, board))
    assert desk.waiting(desk.lan) == [] and desk.tasks()[0]["state"] == "done"


def test_a_viewer_accepts_nothing_and_an_outsider_gets_nothing(desk):
    notes, stranger = "Bình gửi báo giá cho khách.", account(desk.api, "OtherMeeting")
    for person in (desk.viewer, desk.contact, stranger):
        assert desk.take(desk.lan, notes, person_id=person["id"]).status_code == 404
        assert desk.take(person, notes).status_code == 404
        assert desk.post(person, "/readings", {"text": notes, "meeting_day": MET.isoformat()}).status_code == 404
    assert desk.tasks() == []
    made = accepted(desk.take(desk.lan, notes))
    edit = {"key": uuid4().hex, "expected_revision": 1, "title": "a", "person_id": desk.binh["id"], "due": "2027-01-09"}
    for who in (desk.viewer, desk.contact, stranger):
        assert desk.post(who, "/" + made["task_id"], edit).status_code == desk.step(who, made, "dropped").status_code == 404
    for who in (desk.contact, stranger):
        assert desk.api.get(desk.path, headers=who["headers"]).status_code == 404
    sister = desk.path.replace(desk.brand, desk.sister)
    for path in (sister, desk.other):  # another brand, another customer
        assert desk.tasks(path=path) == [] and desk.post(desk.owner, "/" + made["task_id"], edit, path).status_code == 404
        assert desk.read(notes, path=path)["items"][0]["task_id"] is None
    assert desk.post(desk.owner, "/" + made["task_id"], edit | {"person_id": stranger["id"]}).status_code == 404
    change_fixture_membership(desk.api, desk.owner["tenant"], desk.binh["id"], "viewer")
    assert desk.waiting(desk.binh) == [] and desk.step(desk.binh, made, "done").status_code == 404
    item, = desk.read(notes)["items"]  # no longer takes work, and the sentence is still seen
    assert (item["person_id"], item["people"]) == (None, []) and "«Bình»" in item["person_note"]


def test_there_is_no_way_to_accept_several_at_once(desk):
    from route_inventory import operations
    assert {operation.name.split("meeting-tasks")[1] for operation in operations() if "meeting-tasks" in operation.name and operation.name.startswith("POST")} == {
        "", "/readings", "/{task_id}", "/{task_id}/steps"}
    notes = "Bình gửi mẫu cho khách.\nLan chụp ảnh."
    assert desk.take(desk.lan, notes, notes).status_code == 409 and desk.take(desk.lan, notes, quote=["a", "b"]).status_code == 422

