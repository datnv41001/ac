"""WF-21: a customer marks a passage and asks for a change, the editor answers every point before the draft can go back, and the reviewer reads
each answer beside the changed text."""
from uuid import uuid4

import pytest

from agency_fixtures import account, agency, api  # noqa: F401
from test_review_changes import desk  # noqa: F401

# Two industries: a flooring supplier's offer and a dental clinic's care leaflet.
OFFER = ("Báo giá lát sàn gốm", "Phạm vi: lát 120 m2 sàn gốm.\nThanh toán: đặt cọc 30%, phần còn lại sau nghiệm thu.\n"
                                "Bảo hành: 12 tháng.\nVận chuyển: miễn phí nội thành.")
CLINIC = ("Tờ hướng dẫn lịch hẹn", "Đặt lịch trước 24 giờ.\nĐổi lịch miễn phí một lần.")


class Points:
    def __init__(self, http, d):
        self.api, self.d = http, d

    def mark(self, who, review, quote, reason="wrong_fact", note="", field="preview", root=None, sent=None, **changes):
        text = review[field]
        body = {"digest": review["digest"], "request_key": uuid4().hex, "field": field, "start": text.index(quote), "end": text.index(quote) + len(quote),
                "quote": quote, "reason": reason, "note": note, **changes, **(sent or {})}
        return self.api.post((root or self.d.base) + f"/reviews/{review['id']}/points", headers=who["headers"], json=body)

    def read(self, who, review, root=None):
        return self.api.get((root or self.d.base) + f"/reviews/{review['id']}/points", headers=who["headers"])

    def work(self, who=None, root=None):
        return self.api.get((root or self.d.base) + "/change-points", headers=(who or self.d.editor)["headers"])

    def on(self, path):
        return next((item for item in self.work().json()["items"] if item["id"] == path.rsplit("/", 1)[1]), None)

    def answer(self, path, point, outcome="done", note="", who=None, **changes):
        now = self.on(path) or {"qa_revision": 1, "content_digest": "0" * 64}
        body = {"key": uuid4().hex, "outcome": outcome, "note": note, "expected_qa_revision": now["qa_revision"],
                "expected_content_digest": now["content_digest"], **changes}
        return self.api.post(path + f"/change-points/{point}/answers", headers=(who or self.d.editor)["headers"], json=body)

    def submit(self, path):
        return self.api.post(path + "/submit", headers=self.d.editor["headers"])


@pytest.fixture
def points(api, desk):  # noqa: F811
    return Points(api, desk)


def ok(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_every_marked_point_is_answered_before_the_draft_goes_back_and_the_reviewer_reads_the_answers(points):
    p, d, (title, text) = points, points.d, OFFER
    path = d.draft(OFFER)
    v1 = d.share(path)
    assert ok(p.read(d.alice, v1))["points"] == []
    asked = [("đặt cọc 30%", "wrong_fact", "Chúng tôi đã thống nhất 20%."), ("Bảo hành: 12 tháng.", "remove", ""),
             ("miễn phí nội thành", "other", "Ghi rõ những quận nào."), ("lát 120 m2 sàn gốm", "unclear", "")]
    for quote, reason, note in asked:
        ok(p.mark(d.alice, v1, quote, reason, note))
    seen = ok(p.read(d.alice, v1))["points"]
    assert [(x["quote"], x["reason"], x["note"], x["version"], x["digest"]) for x in seen] == [(*a, 1, v1["digest"]) for a in asked]
    assert [x["line"] for x in seen] == [2, 3, 4, 1]
    # The journal of the version stays readable for a person: the passage, the reason and the own words.
    history = p.api.get(d.base + "/reviews/" + v1["id"], headers=d.alice["headers"]).json()["history"]
    assert history[0]["kind"] == "comment" and "đặt cọc 30%" in history[0]["note"] and "20%" in history[0]["note"]
    d.decide(d.alice, v1, "changes_requested", note="Xem bốn điểm đã đánh dấu").raise_for_status()

    row = p.on(path)
    assert (row["title"], row["open"], len(row["points"])) == (title, 4, 4)
    price, warranty, transport, scope = (x["id"] for x in row["points"])
    # The deposit is corrected, the warranty is dropped, the scope moves below; the transport line stays as it was.
    edited = "Thanh toán: đặt cọc 20%, phần còn lại sau nghiệm thu.\nVận chuyển: miễn phí nội thành.\nPhạm vi mới: lát 120 m2 sàn gốm."
    d.edit(path, title, edited)
    row = p.on(path)
    assert [x["place"]["state"] for x in row["points"]] == ["changed", "gone", "here", "moved"] and row["open"] == 4
    refused = p.submit(path)
    assert refused.status_code == 409 and "4" in refused.json()["detail"]

    ok(p.answer(path, price))
    ok(p.answer(path, warranty, note="Bỏ theo yêu cầu."))
    ok(p.answer(path, scope))
    assert p.on(path)["open"] == 1 and p.submit(path).status_code == 409
    ok(p.answer(path, transport, "not_done", "Danh sách quận nằm ở phụ lục hợp đồng."))
    assert p.on(path)["open"] == 0

    v2 = d.share(path)
    answers = ok(p.read(d.alice, v2))
    assert answers["points"] == [] and answers["version"] == 2
    shown = {x["quote"]: x for x in answers["earlier"]}
    assert len(shown) == 4
    assert shown["đặt cọc 30%"]["answer"]["outcome"] == "done"
    assert shown["đặt cọc 30%"]["place"] == {"state": "changed", "line": 1, "before": [text.split("\n")[1]], "after": [edited.split("\n")[0]]}
    assert shown["Bảo hành: 12 tháng."]["place"] == {"state": "gone", "line": None, "before": ["Bảo hành: 12 tháng."], "after": []}
    assert shown["Bảo hành: 12 tháng."]["answer"]["note"] == "Bỏ theo yêu cầu."
    assert (shown["lát 120 m2 sàn gốm"]["place"]["state"], shown["lát 120 m2 sàn gốm"]["place"]["line"]) == ("moved", 3)
    kept = shown["miễn phí nội thành"]
    assert (kept["place"]["state"], kept["answer"]["outcome"], kept["answer"]["note"]) == ("here", "not_done", "Danh sách quận nằm ở phụ lục hợp đồng.")
    # Everything was answered and sent: nothing waits on the editor's list. The answers read the same after the decision.
    assert p.on(path) is None
    d.decide(d.alice, v2, "approved").raise_for_status()
    assert ok(p.read(d.alice, v2))["earlier"] == answers["earlier"]


def test_only_a_reader_with_the_comment_right_marks_and_only_that_scope_reads(api, points):  # noqa: F811
    p, d = points, points.d
    review = d.share(d.draft(CLINIC))
    client = next(iter(d.data["clients"]))
    decider = d.join("DeciderOnly", "client_viewer", client_id=client)
    d.rights(decider, can_comment=False)
    sibling = d.join("OtherBrand", "client_viewer", client_id=client)
    d.rights(sibling, brand_id=next(iter(d.data["brands"] - {review["brand_id"]})))
    staff, outsider = d.join("StaffReader", "viewer"), account(api, "Outside")
    for who in (decider, sibling, staff, d.bob, outsider):
        assert p.mark(who, review, "24 giờ").status_code == 404
    assert p.mark(outsider, review, "24 giờ", root="/api/tenants/" + outsider["tenant"]).status_code == 404
    ok(p.mark(d.alice, review, "24 giờ", "unclear"))
    ok(p.mark(d.editor, review, "một lần", "wrong_fact"))  # a colleague of the agency may mark too, as with comments
    for who in (sibling, d.bob, outsider):
        refused = p.read(who, review)
        assert refused.status_code == 404 and "24" not in refused.text
    for who in (decider, staff):
        found = ok(p.read(who, review))
        assert len(found["points"]) == 2 and not found["can_mark"]
    # The editor's list is for staff.
    for who in (d.alice, d.bob, outsider):
        assert p.work(who).status_code == 404
    assert p.work(outsider, "/api/tenants/" + outsider["tenant"]).json()["items"] == []
    assert p.work(staff).json()["items"][0]["open"] == 2
    assert api.get(d.base + "/change-points").status_code == 401
    # A person taken off the customer reads and marks nothing more; what was marked stays with the document.
    assert api.delete(d.base + f"/members/{d.alice['id']}/client-scope", headers=d.owner["headers"]).status_code == 204
    assert p.read(d.alice, review).status_code == 404 and p.mark(d.alice, review, "24 giờ").status_code == 404
    assert p.work().json()["items"][0]["open"] == 2


def test_a_mark_is_bound_to_the_version_that_was_read(points, monkeypatch):
    p, d = points, points.d
    path = d.draft(CLINIC)
    v1 = d.share(path)
    key = uuid4().hex
    first = ok(p.mark(d.alice, v1, "24 giờ", request_key=key))
    assert ok(p.mark(d.alice, v1, "24 giờ", request_key=key)) == first and len(first["points"]) == 1
    assert p.mark(d.alice, v1, "một lần", request_key=key).status_code == 409
    assert p.mark(d.alice, v1, "24 giờ", request_key=key, note="Lời khác").status_code == 409
    assert p.mark(d.alice, v1, "24 giờ", digest="0" * 64).status_code == 409
    for wrong in ({"quote": "48 giờ"}, {"start": 0}, {"end": 40000}, {"reason": "other"}, {"reason": "vì thế"}, {"quote": " ", "start": 3, "end": 4}):
        assert p.mark(d.alice, v1, "24 giờ", sent=wrong).status_code == 422, wrong
    ok(p.mark(d.alice, v1, "hướng dẫn", "tone", field="title"))
    monkeypatch.setattr("app.change_points.PER_VERSION", 2)
    full = p.mark(d.alice, v1, "một lần")
    assert full.status_code == 409 and "at most 2" in full.json()["detail"]
    d.decide(d.alice, v1, "changes_requested", note="Sửa hai chỗ").raise_for_status()
    assert p.mark(d.alice, v1, "một lần").status_code == 409
    assert ok(p.mark(d.alice, v1, "24 giờ", request_key=key)) != first  # a replay is answered, with what is known now


def test_an_answer_needs_the_right_the_exact_draft_and_a_reason(api, points):  # noqa: F811
    p, d = points, points.d
    path, other = d.draft(CLINIC), d.draft(OFFER)
    v1, w1 = d.share(path), d.share(other)
    point = ok(p.mark(d.alice, v1, "24 giờ"))["points"][0]["id"]
    foreign = ok(p.mark(d.alice, w1, "30%"))["points"][0]["id"]
    d.edit(path, CLINIC[0], CLINIC[1].replace("24 giờ", "48 giờ"))
    staff, outsider = d.join("StaffReader", "viewer"), account(api, "Outside")
    for who in (staff, d.alice, outsider):
        assert p.answer(path, point, who=who).status_code in (403, 404)
    assert p.answer(path.replace(d.owner["tenant"], outsider["tenant"]), point, who=outsider).status_code == 404
    assert p.answer(path, foreign).status_code == 404 and p.answer(path, uuid4().hex).status_code == 404
    assert p.answer(path, point, "not_done").status_code == 422
    assert p.answer(path, point, expected_qa_revision=1).status_code == 412
    assert p.answer(path, point, expected_content_digest=v1["digest"]).status_code == 412
    key = uuid4().hex
    first = ok(p.answer(path, point, key=key))
    assert ok(p.answer(path, point, key=key)) == first
    assert p.answer(path, point, note="Khác", key=key).status_code == 409
    assert p.submit(path).status_code == 200
    # QA reads the answers as they are; they stand still until the draft is edited again.
    assert p.answer(path, point, note="Sau khi gửi QA").status_code == 409


def test_an_answer_falls_when_its_passage_changes_again(points):
    p, d, (title, text) = points, points.d, OFFER
    path = d.draft(OFFER)
    v1 = d.share(path)
    for quote in ("30%", "12 tháng"):
        ok(p.mark(d.alice, v1, quote))
    deposit, warranty = (x["id"] for x in p.on(path)["points"])
    d.edit(path, title, text.replace("30%", "20%"))
    ok(p.answer(path, deposit))
    # «Done» over a passage that still stands says what was done instead.
    assert p.answer(path, warranty).status_code == 422
    ok(p.answer(path, warranty, note="Thêm điều kiện bảo hành ở cuối bài."))
    assert p.on(path)["open"] == 0
    # An edit elsewhere keeps both answers; putting the old deposit back takes the first one away.
    d.edit(path, title, "Kính gửi quý khách.\n" + text.replace("30%", "20%"))
    assert p.on(path)["open"] == 0
    d.edit(path, title, text)
    row = p.on(path)
    assert [bool(x["answer"]) for x in row["points"]] == [False, True] and p.submit(path).status_code == 409


def test_a_point_stays_until_a_version_with_its_answer_was_decided_on(points):
    p, d, (title, text) = points, points.d, CLINIC
    path = d.draft(CLINIC)
    v1 = d.share(path)
    ok(p.mark(d.alice, v1, "24 giờ"))
    d.edit(path, title, text.replace("24", "48"))  # version 1 was cancelled by the edit; nobody decided on it
    ok(p.answer(path, p.on(path)["points"][0]["id"]))
    v2 = d.share(path)
    ok(p.mark(d.alice, v2, "một lần", "unclear"))
    d.edit(path, title, text.replace("24", "36").replace("một", "hai"))  # version 2 was not decided on either
    row = p.on(path)
    assert [(x["version"], bool(x["answer"])) for x in row["points"]] == [(1, False), (2, False)]
    for point in row["points"]:
        ok(p.answer(path, point["id"]))
    v3 = d.share(path)
    earlier = ok(p.read(d.alice, v3))["earlier"]
    assert [(x["version"], x["place"]["after"], x["answer"]["outcome"]) for x in earlier] == [
        (1, ["Đặt lịch trước 36 giờ."], "done"), (2, ["Đổi lịch miễn phí hai lần."], "done")]
    # Read, answered and sent back once more: only the new point is open.
    ok(p.mark(d.alice, v3, "36 giờ"))
    d.decide(d.alice, v3, "changes_requested", note="Vẫn chưa đúng").raise_for_status()
    assert [(x["version"], x["quote"]) for x in p.on(path)["points"]] == [(3, "36 giờ")]
    # The older version still reads as it did.
    assert [x["version"] for x in ok(p.read(d.alice, v2))["earlier"]] == [1]


def test_points_on_an_approved_version_are_answered_too_and_come_back_with_an_edit(points):
    p, d = points, points.d
    path = d.draft(CLINIC)
    v1 = d.share(path)
    ok(p.mark(d.alice, v1, "24 giờ", "unclear"))
    assert p.on(path)["with_customer"] and p.on(path)["open"] == 1
    d.decide(d.alice, v1, "approved").raise_for_status()
    # Approved with a remark: the editor still reads it, and it leaves the list with an answer.
    row = p.on(path)
    assert (row["open"], row["with_customer"], row["approved"]) == (1, False, True)
    ok(p.answer(path, row["points"][0]["id"], "not_done", "Khách đã duyệt câu này."))
    assert p.on(path) is None and len(ok(p.read(d.alice, v1))["points"]) == 1
    d.edit(path, CLINIC[0], CLINIC[1].replace("24", "48"))
    assert p.on(path)["open"] == 1 and p.submit(path).status_code == 409


def test_finished_documents_do_not_push_a_waiting_draft_off_the_list(points, monkeypatch):
    """The gate stops a draft with open points, so the place to answer them must be there however many documents were shared later."""
    p, d = points, points.d
    draft, finished, pending = (d.draft(content) for content in (OFFER, CLINIC, CLINIC))
    ok(p.mark(d.alice, d.share(draft), "12 tháng"))
    d.edit(draft, *OFFER)
    ok(p.mark(d.alice, d.share(finished), "24 giờ"))
    d.edit(finished, CLINIC[0], CLINIC[1].replace("24", "48"))
    ok(p.answer(finished, p.on(finished)["points"][0]["id"]))
    d.decide(d.alice, d.share(finished), "approved").raise_for_status()
    ok(p.mark(d.alice, d.share(pending), "một lần"))
    names = {draft.rsplit("/", 1)[1]: "draft", pending.rsplit("/", 1)[1]: "pending"}
    for page, shown, more in ((1, ["draft"], True), (2, ["draft", "pending"], False)):
        monkeypatch.setattr("app.change_points.PAGE", page)
        found = ok(p.work())
        assert ([names[item["id"]] for item in found["items"]], found["more"]) == (shown, more)


def test_a_rewritten_long_article_is_searched_in_time():
    """Fifty points on fifty long paragraphs, all rewritten: the editor's list, sharing and the gate each do this work."""
    from random import Random
    from time import perf_counter
    from app.passages import place
    words, pick = "giá bán sàn gỗ thi công nhà ở mới đẹp bền".split(), Random(7)
    old, new = ("\n".join(" ".join(pick.choice(words) for _ in range(120)) for _ in range(50)) for _ in range(2))
    began = perf_counter()
    for start in range(0, len(old), len(old) // 49):
        place(old, start, min(start + 40, len(old)), new)
    repeated = "a " * 14000
    for start in range(0, 100, 2):
        place(repeated, start, start + 1, repeated + "b")
    assert perf_counter() - began < 5


def test_a_comment_written_by_hand_is_no_answer_of_the_agency(points):
    p, d = points, points.d
    path = d.draft(CLINIC)
    v1 = d.share(path)
    ok(p.mark(d.alice, v1, "24 giờ"))
    point = p.on(path)["points"][0]["id"]
    d.decide(d.alice, v1, "comment", note="Bình luận thường", key="pin:preview:0:99999:tone:" + "a" * 24).raise_for_status()
    assert len(ok(p.read(d.alice, v1))["points"]) == 1
    d.decide(d.alice, v1, "comment", note="Đã sửa", key=f"ans:{point}:done").raise_for_status()
    assert p.on(path)["open"] == 1  # it does not take the point off the editor's list either
    d.edit(path, *CLINIC)
    ok(p.answer(path, point, "not_done", "Quy định của phòng khám."))
    v2 = d.share(path)
    for who in (d.alice, d.owner):  # the owner shared this version; the answer of that moment stands
        d.decide(who, v2, "comment", note="Đã sửa", key=f"ans:{point}:done").raise_for_status()
    answer, = ok(p.read(d.alice, v2))["earlier"]
    assert (answer["answer"]["outcome"], answer["answer"]["note"]) == ("not_done", "Quy định của phòng khám.")


@pytest.mark.parametrize("old,quote,nth,new,state,after", [
    ("Giá 20 triệu.\nBảo hành 12 tháng.", "20", 0, "Mở đầu.\nGiá 20 triệu.\nBảo hành 12 tháng.", "here", ["Giá 20 triệu."]),
    ("Giá 20 triệu.", "20", 0, "Giá 200 triệu.", "changed", ["Giá 200 triệu."]),  # 20 is not found inside 200
    ("Giá 20 đồng.", "20", 0, "Giá 20.000 đồng.", "changed", ["Giá 20.000 đồng."]),
    # A line above that ends without a full stop is not a part of the first word of this one.
    ("Điều khoản\nBảo hành 12 tháng", "Bảo hành", 0, "Điều khoản:\nBảo hành 24 tháng", "here", ["Bảo hành 24 tháng"]),
    # The same words twice: the one that was marked is gone, the other one is not taken for it.
    ("Sàn gỗ: bảo hành 12 tháng.\nSàn gốm: bảo hành 12 tháng.", "12 tháng", 0, "Sàn gốm: bảo hành 12 tháng.", "gone", []),
    ("Gỗ 12 tháng, gốm 12 tháng.", "12 tháng", 0, "Gỗ 6 tháng, gốm 12 tháng.", "changed", ["Gỗ 6 tháng, gốm 12 tháng."]),
    ("Gỗ 12 tháng, gốm 12 tháng.", "12 tháng", 1, "Gỗ 6 tháng, gốm 12 tháng.", "here", ["Gỗ 6 tháng, gốm 12 tháng."]),
    ("A\nB hai\nba C\nD", "hai\nba", 0, "A\nB hai\nmới\nba C\nD", "changed", ["B hai", "mới", "ba C"]),
    ("Một.\nHai.\nBa.", "Một.", 0, "Hai.\nBa.\nMột.", "moved", ["Một."]),
    ("Chỉ một câu", "một", 0, "", "gone", []),
    # Two neighbours change together: each mark finds the line that followed its own, a line written anew stands for the one it replaced.
    ("Đặt cọc 30% khi ký.\nBảo hành 12 tháng.", "30%", 0, "Đặt cọc 20% khi ký.\nBảo hành 24 tháng.", "changed", ["Đặt cọc 20% khi ký."]),
    ("Đặt cọc 30% khi ký.\nBảo hành 12 tháng.", "12 tháng", 0, "Đặt cọc 20% khi ký.\nHỏi nhân viên.", "changed", ["Hỏi nhân viên."]),
    ("Đặt cọc 30% khi ký.\nBảo hành 12 tháng.", "12 tháng", 0, "Đặt cọc 20% khi ký.", "gone", []),
])
def test_where_a_marked_passage_is_now(old, quote, nth, new, state, after):
    from app.change_points import place
    start = -1
    for _ in range(nth + 1):
        start = old.index(quote, start + 1)
    found = place(old, start, start + len(quote), new)
    assert (found["state"], found["after"]) == (state, after)
    if after:
        assert new.split("\n")[found["line"] - 1:][:len(after)] == after
