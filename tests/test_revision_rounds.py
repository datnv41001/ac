"""The agreed number of revision rounds: stated in the signed statement of work, counted from the customer's own requests with a reason, and
a round beyond the number starts only after a free choice or a price the customer signed."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from agency_fixtures import account, create
from app.revision_rounds import counted
from test_review_changes import desk  # noqa: F401

SOWS = "/commercial/sows"
# Three industries: a noodle shop, a dental clinic and a flooring supplier.
MENU = ("Bài giới thiệu thực đơn mùa hè", "Phở bò tái chín, mở cửa từ 6 giờ sáng.")
CLINIC = ("Tờ hướng dẫn lịch hẹn", "Đặt lịch trước 24 giờ.")
FLOOR = ("Báo giá lát sàn gốm", "Lát 120 m2 sàn gốm, bảo hành 12 tháng.")


@pytest.fixture
def rounds(api, desk):  # noqa: F811
    """The desk of a customer whose contact signed a statement of work, with the steps a person takes on the screens."""
    d = desk
    d.client = next(iter(d.data["clients"]))
    path = d.base + "/revision-rounds"

    def agree(number=2, title="Nội dung quý", client=None, sign=True, **terms):
        sow = create(api, d.base + SOWS, d.owner, {"client_id": client or d.client, "title": title, "scope": "Viết bài cho trang web.", "price_amount": "9000000",
                                                   "currency": "VND", "request_key": uuid4().hex, "revision_rounds": number, **terms})
        return d.sign(sow) if sign else sow

    def sign(sow, who=None):
        current = sow["revisions"][-1]
        answer = api.post(d.base + SOWS + f"/{sow['id']}/signoffs", headers=(who or d.alice)["headers"], json={"revision": current["revision"], "digest": current["digest"]})
        assert answer.status_code == 201, answer.text
        return answer.json()

    def read(who=None, **query):
        answer = api.get(path, headers=(who or d.editor)["headers"], params=query)
        assert answer.status_code == 200, answer.text
        return answer.json()

    def item(doc):
        return next(x for x in read()["items"] if x["deliverable_id"] == doc.rsplit("/", 1)[1])

    def body(line, doc, **values):
        found = item(doc)
        return {"key": uuid4().hex, "digest": line["digest"], "sequence": found["sequence"], **values}

    def reason(doc, kind, note="Khách đổi ý sau khi đọc bản đã gửi", who=None, line=-1, **changes):
        row = item(doc)["lines"][line]
        sent = body(row, doc, reason=kind, note=note, sow_id=read()["agreements"][0]["id"]) | changes
        return api.post(path + f"/{row['id']}/reason", headers=(who or d.editor)["headers"], json=sent)

    def choose(doc, choice, who=None, line=-1, **values):
        row = item(doc)["lines"][line]
        return api.post(path + f"/{row['id']}/choice", headers=(who or d.owner)["headers"], json=body(row, doc, choice=choice) | values)

    def save(doc, text):
        return api.patch(doc + "/draft", headers=d.editor["headers"], json={"title": "Bản sửa", "client_preview": text})

    def ask(review, note="Đổi câu mở đầu cho vui hơn", kind="changes_requested"):
        answer = d.decide(d.alice, review, kind, note=note)
        assert answer.status_code == 200, answer.text
        return answer.json()

    def used_up(content, number=1):
        """A document whose agreed rounds are used, with one more request of the customer that is a new wish."""
        doc = d.draft(content)
        for n in range(number + 1):
            ask(d.share(doc), f"Yêu cầu mới số {n + 1}")
            assert reason(doc, "new_wish").status_code == 200
            if n < number:
                assert save(doc, f"{content[1]} Lần sửa {n + 1}.").status_code == 200
        return doc

    d.__dict__.update(path=path, agree=agree, sign=sign, read=read, item=item, reason=reason, choose=choose, save=save, ask=ask, used_up=used_up, body=body)
    return d


def test_a_round_beyond_the_signed_number_waits_for_a_free_choice_or_a_price_the_customer_signs(api, rounds):
    d = rounds
    sow = d.agree(1)
    # The number is part of the text the customer signed, so the digest covers it.
    assert (sow["effective"], sow["revisions"][0]["revision_rounds"]) == (True, 1)
    assert "1 vòng cho mỗi tài liệu" in sow["revisions"][0]["scope"] and sow["revisions"][0]["scope_text"] == "Viết bài cho trang web."

    doc = d.draft(MENU)
    # 1. Our own mistake. No reason is recorded yet, so the next version does not start.
    d.ask(d.share(doc), "Sai giờ mở cửa, quán mở lúc 5 giờ")
    stopped = d.save(doc, "Phở bò, mở cửa từ 5 giờ sáng.")
    assert (stopped.status_code, "reason" in stopped.json()["detail"]) == (409, True), stopped.text
    assert api.get(doc, headers=d.editor["headers"]).json()["status"] == "shared"
    assert d.reason(doc, "our_mistake", "Chúng tôi chép sai giờ mở cửa").status_code == 200
    assert d.save(doc, "Phở bò, mở cửa từ 5 giờ sáng.").status_code == 200
    # 2. A new wish uses the one agreed round.
    second = d.share(doc)
    d.ask(second, "Thêm món gà")
    assert d.reason(doc, "new_wish").status_code == 200
    assert [(x["state"], x["position"]) for x in d.item(doc)["lines"]] == [("our_mistake", None), ("included", 1)]
    assert d.save(doc, "Phở bò và phở gà, mở cửa từ 5 giờ sáng.").status_code == 200
    # The next version carries the count to the customer, line by line.
    third = d.share(doc)
    note = third["history"][0]["note"]
    assert third["history"][0]["kind"] == "comment" and "đã đếm 1 vòng, hợp đồng «Nội dung quý» gồm 1 vòng" in note and "Chúng tôi chép sai giờ mở cửa" in note
    # 3. The customer may always ask; the round beyond the number waits.
    d.ask(third, "Đổi sang giọng trẻ trung")
    assert d.reason(doc, "new_wish").status_code == 200
    now = d.item(doc)
    assert (now["included"], now["used"], now["lines"][-1]["state"], now["lines"][-1]["position"]) == (1, 2, "needs_choice", 2)
    assert d.save(doc, "Phở ngon hết ý!").status_code == 409
    assert d.choose(doc, "priced", price_amount="500000", who=d.editor).status_code == 403
    priced = d.choose(doc, "priced", price_amount="500000")
    assert priced.status_code == 200, priced.text
    assert (d.item(doc)["lines"][-1]["state"], d.read()["charges"]) == ("waiting_customer", [])
    assert d.save(doc, "Phở ngon hết ý!").status_code == 409
    # The customer reads what is asked for, why, and how it was counted, and signs exactly that.
    order = next(x for x in api.get(d.base + SOWS, headers=d.alice["headers"]).json() if x["id"] == priced.json()["order_id"])
    text = order["revisions"][0]["scope"]
    assert (order["revisions"][0]["price_minor"], order["revisions"][0]["currency"]) == (50000000, "VND")
    assert all(words in text for words in ("Đổi sang giọng trẻ trung", "Khách đổi ý sau khi đọc", "Chúng tôi chép sai giờ mở cửa", "Nội dung quý"))
    d.sign(order)
    charge, = d.read()["charges"]
    assert (charge["order_id"], charge["price_minor"], charge["currency"], charge["request_id"]) == (order["id"], 50000000, "VND", d.item(doc)["lines"][-1]["id"])
    assert d.save(doc, "Phở ngon hết ý!").status_code == 200
    assert len(d.read()["agreements"]) == 1  # the priced round is no second agreement about the number


def test_a_free_round_starts_at_once_and_ends_an_offer_that_was_made(api, rounds):
    d = rounds
    d.agree(1)
    doc = d.used_up(CLINIC)
    order_id = d.choose(doc, "priced", price_amount="300000").json()["order_id"]
    assert d.choose(doc, "priced", price_amount="200000").status_code == 409  # a price is changed in the statement that carries it
    assert d.choose(doc, "free", who=d.editor).status_code == 403
    assert d.choose(doc, "free").status_code == 200
    assert (d.item(doc)["lines"][-1]["state"], d.read()["charges"]) == ("free", [])
    order = api.get(d.base + SOWS + "/" + order_id, headers=d.alice["headers"]).json()
    assert (order["current_revision"], order["revisions"][-1]["price_minor"]) == (2, 0)
    assert d.save(doc, "Đặt lịch trước 12 giờ.").status_code == 200
    # A round that has started is not priced afterwards.
    late = d.choose(doc, "priced", price_amount="300000")
    assert (late.status_code, "started" in late.json()["detail"]) == (409, True)


def test_a_mistake_found_later_leaves_the_count_and_takes_the_charge_back(api, rounds):
    d = rounds
    d.agree(1)
    doc = d.used_up(FLOOR)
    order = d.choose(doc, "priced", price_amount="700000").json()["order_id"]
    d.sign(api.get(d.base + SOWS + "/" + order, headers=d.alice["headers"]).json())
    assert len(d.read()["charges"]) == 1
    # The first request turns out to be our mistake: the second one moves into the agreed number. A signed price is an approver's to take back.
    assert d.reason(doc, "our_mistake", "Bản đầu ghi sai diện tích", line=0).status_code == 403
    assert d.reason(doc, "our_mistake", "Bản đầu ghi sai diện tích", line=0, who=d.owner).status_code == 200
    now = d.item(doc)
    assert ([(x["state"], x["position"]) for x in now["lines"]], d.read()["charges"]) == ([("our_mistake", None), ("included", 1)], [])
    assert api.get(d.base + SOWS + "/" + order, headers=d.alice["headers"]).json()["revisions"][-1]["price_minor"] == 0
    # The other way is closed: a round that was done as our mistake does not become the customer's.
    back = d.reason(doc, "new_wish", line=0)
    assert (back.status_code, "started" in back.json()["detail"]) == (409, True)


def test_an_unsigned_change_of_the_terms_neither_lifts_nor_moves_the_number(api, rounds):
    d = rounds
    sow = d.agree(1)
    doc = d.used_up(MENU)
    revised = api.post(d.base + SOWS + f"/{sow['id']}/revisions", headers=d.editor["headers"],
                       json={"base_revision": 1, "scope": sow["revisions"][0]["scope_text"], "revision_rounds": 3, "price_amount": "9000000", "currency": "VND", "reason": "Khách cần thêm vòng"})
    assert revised.status_code == 201, revised.text
    assert (revised.json()["revisions"][-1]["revision_rounds"], revised.json()["revisions"][-1]["scope"].count("vòng cho mỗi tài liệu")) == (3, 1)
    assert (d.item(doc)["included"], d.save(doc, "Bún bò.").status_code) == (1, 409)
    d.sign(revised.json())
    assert (d.item(doc)["included"], d.item(doc)["lines"][-1]["state"], d.save(doc, "Bún bò.").status_code) == (3, "included", 200)


def test_the_same_text_sent_again_opens_no_second_round_and_an_accepted_text_opens_none(api, rounds):
    d = rounds
    d.agree(1)
    doc = d.draft(CLINIC)
    d.ask(d.share(doc), "Không dùng được, viết lại", "rejected")
    assert d.reason(doc, "new_wish").status_code == 200
    # The agency sends the same text once more.
    d.edit(doc, *CLINIC)
    d.ask(d.share(doc), "Vẫn chưa được, viết lại giúp")
    assert d.reason(doc, "new_wish").status_code == 200
    assert ([x["state"] for x in d.item(doc)["lines"]], d.item(doc)["used"]) == (["included", "same_round"], 1)
    # The customer takes the text as it was: no round was done.
    d.edit(doc, *CLINIC)
    assert d.decide(d.alice, d.share(doc), "approved").status_code == 200
    assert ([x["state"] for x in d.item(doc)["lines"]], d.item(doc)["used"]) == (["withdrawn", "withdrawn"], 0)


def test_requests_from_before_the_signature_and_customers_without_a_number_are_left_alone(api, rounds):
    d = rounds
    doc = d.draft(MENU)
    d.ask(d.share(doc))
    d.agree(None, title="Hợp đồng không nêu số vòng")
    assert (d.read()["agreements"], d.read()["items"]) == ([], [])
    sow = d.agree(1, sign=False)
    assert d.read()["agreements"] == []  # nobody signed the number yet
    d.sign(sow)
    assert (len(d.read()["agreements"]), d.read()["items"]) == (1, [])
    assert d.save(doc, "Bún chả Hà Nội.").status_code == 200
    d.ask(d.share(doc))
    assert [(x["state"], x["position"]) for x in d.item(doc)["lines"]] == [("before_agreement", None), ("needs_reason", None)]


def test_other_people_and_stale_screens_are_refused(api, rounds):
    d = rounds
    d.agree(1)
    doc = d.used_up(FLOOR)
    row = d.item(doc)["lines"][-1]
    url = d.path + f"/{row['id']}"
    good = d.body(row, doc, choice="free")
    said = d.body(row, doc, reason="our_mistake", note="Chúng tôi ghi sai", sow_id=d.read()["agreements"][0]["id"])
    stranger, viewer = account(api, "Elsewhere"), d.join("RoundViewer", "viewer")
    outside = "/api/tenants/" + stranger["tenant"] + "/revision-rounds"
    for who, root in ((stranger, d.path), (stranger, outside), (d.alice, d.path), (d.bob, d.path), (viewer, d.path)):
        for tail, sent in (("choice", good), ("reason", said)):
            assert api.post(f"{root}/{row['id']}/{tail}", headers=who["headers"], json=sent).status_code == 404
    assert api.get(outside, headers=stranger["headers"]).json()["items"] == []
    for who in (stranger, d.alice, d.bob):
        assert api.get(d.path, headers=who["headers"]).status_code == 404
    # Another customer of the tenant has its own list; a customer of another tenant is not found.
    other = next(c["id"] for c in api.get(d.base + "/clients", headers=d.owner["headers"]).json() if c["id"] != d.client)
    assert (d.read(viewer, client_id=other)["items"], len(d.read(viewer, client_id=d.client)["items"])) == ([], 1)
    assert api.get(outside, headers=stranger["headers"], params={"client_id": d.client}).status_code == 404
    theirs = d.sign(d.agree(1, client=other, sign=False), d.bob)
    assert api.post(url + "/reason", headers=d.editor["headers"], json=said | {"sow_id": theirs["id"]}).status_code == 404
    # A screen that read something else is refused; the same press twice gives one answer.
    assert api.post(url + "/choice", headers=d.owner["headers"], json=good | {"digest": "0" * 64}).status_code == 409
    assert api.post(url + "/choice", headers=d.owner["headers"], json=good | {"sequence": good["sequence"] - 1}).status_code == 409
    assert api.post(url + "/choice", headers=d.owner["headers"], json=good | {"choice": "priced"}).status_code == 422
    first = api.post(url + "/choice", headers=d.owner["headers"], json=good)
    assert first.status_code == 200 and api.post(url + "/choice", headers=d.owner["headers"], json=good).json() == first.json()
    assert api.post(url + "/choice", headers=d.owner["headers"], json=good | {"key": uuid4().hex}).status_code == 409


def test_a_document_under_another_agreement_is_moved_by_an_approver_and_counted_again_from_the_start(api, rounds):
    d = rounds
    small, large = d.agree(1, title="Gói nhỏ"), d.agree(3, title="Gói lớn")
    doc = d.draft(CLINIC)
    d.ask(d.share(doc))
    assert d.reason(doc, "new_wish", sow_id=None).status_code == 403  # work outside every agreement is said by an approver
    assert d.reason(doc, "new_wish", sow_id=small["id"]).status_code == 200
    assert d.save(doc, "Đặt lịch trước 6 giờ.").status_code == 200
    d.ask(d.share(doc))
    assert d.reason(doc, "new_wish", sow_id=large["id"]).status_code == 403
    assert d.reason(doc, "new_wish", sow_id=large["id"], who=d.owner).status_code == 200
    assert (d.item(doc)["included"], d.item(doc)["used"]) == (3, 2)


def test_an_editor_does_not_change_the_price_an_approver_offered(api, rounds):
    d = rounds
    d.agree(1)
    doc = d.used_up(CLINIC)
    order = d.choose(doc, "priced", price_amount="300000").json()["order_id"]
    d.sign(api.get(d.base + SOWS + "/" + order, headers=d.alice["headers"]).json())

    def reprice(who, base, amount):
        return api.post(d.base + SOWS + f"/{order}/revisions", headers=who["headers"],
                        json={"base_revision": base, "scope": "Một vòng sửa thêm", "price_amount": amount, "currency": "VND", "reason": "Đổi giá vòng sửa"})
    assert (reprice(d.editor, 1, "0").status_code, reprice(d.editor, 1, "1").status_code) == (403, 403)
    assert [x["price_minor"] for x in d.read()["charges"]] == [30000000]
    # An approver may, and what the customer signed stands until the customer signs the new price.
    raised = reprice(d.owner, 1, "400000")
    assert raised.status_code == 201, raised.text
    assert [x["price_minor"] for x in d.read()["charges"]] == [30000000]
    d.sign(raised.json())
    assert [x["price_minor"] for x in d.read()["charges"]] == [40000000]


def test_a_contact_of_another_brand_never_sees_or_signs_the_price_of_a_round(api, rounds):
    d = rounds
    sow = d.agree(1)
    doc = d.used_up(MENU)
    order = d.choose(doc, "priced", price_amount="300000").json()["order_id"]
    campaign = api.get(doc, headers=d.owner["headers"]).json()["campaign_id"]
    brand = next(c["brand_id"] for c in api.get(d.base + "/campaigns", headers=d.owner["headers"]).json() if c["id"] == campaign)
    sibling = d.join("SiblingBrand", "client_viewer", client_id=d.client)
    d.rights(sibling, brand_id=next(b for b in d.data["brands"] if b != brand))

    def listed(who):
        return {x["id"] for x in api.get(d.base + SOWS, headers=who["headers"]).json()}
    # The offer quotes the document and the request, so it is read by those who may read the document.
    assert (listed(sibling), listed(d.alice)) == ({sow["id"]}, {sow["id"], order})
    terms = api.get(d.base + SOWS + "/" + order, headers=d.alice["headers"]).json()["revisions"][0]
    assert api.get(d.base + SOWS + "/" + order, headers=sibling["headers"]).status_code == 404
    assert api.post(d.base + SOWS + f"/{order}/signoffs", headers=sibling["headers"], json={"revision": 1, "digest": terms["digest"]}).status_code == 404
    d.rights(sibling, brand_id=brand)
    assert listed(sibling) == {sow["id"], order}
    d.rights(sibling, brand_id=brand, campaign_id=next(c["id"] for c in api.get(d.base + "/campaigns", headers=d.owner["headers"]).json() if c["brand_id"] == brand))
    assert listed(sibling) == {sow["id"], order}
    # A contact who was removed signs nothing any more.
    assert api.delete(d.base + f"/members/{d.alice['id']}/client-scope", headers=d.owner["headers"]).status_code == 204
    assert api.post(d.base + SOWS + f"/{order}/signoffs", headers=d.alice["headers"], json={"revision": 1, "digest": terms["digest"]}).status_code == 404


def test_a_long_history_still_gives_an_offer_whose_price_can_be_changed(api, rounds):
    d = rounds
    d.agree(1)
    doc, long = d.draft((MENU[0] + " " + "x" * 120, MENU[1])), "Khách muốn đổi giọng văn " + "rất dài " * 45
    for n in range(14):
        d.ask(d.share(doc), long + str(n))
        assert d.reason(doc, "new_wish", long).status_code == 200
        if n:
            assert d.choose(doc, "priced", price_amount="100000").status_code == 200
        if n < 13:
            assert (not n or d.choose(doc, "free").status_code == 200) and d.save(doc, f"Bản sửa {n}").status_code == 200
    offer = api.get(d.base + SOWS + "/" + d.item(doc)["lines"][-1]["order_id"], headers=d.owner["headers"]).json()["revisions"][-1]
    assert "yêu cầu trước đó" in offer["scope"]
    changed = api.post(d.base + SOWS + f"/{d.item(doc)['lines'][-1]['order_id']}/revisions", headers=d.owner["headers"],
                       json={"base_revision": 1, "scope": offer["scope_text"], "price_amount": "90000", "currency": "VND", "reason": "Giảm giá"})
    assert changed.status_code == 201, changed.text


def test_a_document_that_waits_stands_before_later_ones_that_do_not(api, rounds):
    d = rounds
    d.agree(1)
    waiting, later = d.used_up(CLINIC), d.draft(FLOOR)
    d.ask(d.share(later))
    assert d.reason(later, "new_wish").status_code == 200
    assert [x["title"] for x in d.read()["items"]] == ["Bản sửa", FLOOR[0]]
    assert d.choose(waiting, "free").status_code == 200
    assert [x["title"] for x in d.read()["items"]] == [FLOOR[0], "Bản sửa"]


def test_the_number_in_a_statement_is_one_number(api, rounds):
    d = rounds
    body = {"client_id": d.client, "title": "Hai số", "price_amount": "1", "currency": "VND"}
    line = d.agree(2, sign=False)["revisions"][0]["scope"].splitlines()[-1]
    two = api.post(d.base + SOWS, headers=d.owner["headers"], json=body | {"request_key": uuid4().hex, "scope": f"{line}\n{line.replace('2', '5')}"})
    assert two.status_code == 422, two.text
    over = api.post(d.base + SOWS, headers=d.owner["headers"], json=body | {"request_key": uuid4().hex, "scope": "Viết bài", "revision_rounds": 100})
    assert over.status_code == 422
    none = create(api, d.base + SOWS, d.owner, body | {"request_key": uuid4().hex, "scope": "Viết bài"})
    assert (none["revisions"][0]["revision_rounds"], none["revisions"][0]["scope"]) == (None, "Viết bài")


def test_a_version_sent_again_unchanged_does_not_start_the_round_that_waits():
    """The agency may send the same text again after a refusal; the request on it still waits for its choice."""
    signed = datetime(2026, 1, 1, tzinfo=timezone.utc)
    sow = {"id": "s", "client_id": "c", "title": "Gói nhỏ", "since": signed, "included": 0, "signed": None, "current": None}
    note = {"kind": "round_reason", "request_id": "r1", "reason": "new_wish", "note": "Khách đổi ý", "sow_id": "s", "sequence": 1}

    def version(number, digest, kind=None):
        return SimpleNamespace(deliverable_id="d", client_id="c", version=number, digest=digest, title="Bài", status="shared", entry_id=f"r{number}", id=f"v{number}",
                               kind=kind, note="Viết lại", created_at=signed + timedelta(days=number))

    def states(*rows):
        return [(x["state"], x["started"]) for x in counted(rows, [note], {"s": sow}, [sow])["lines"]]
    first = version(1, "a", "rejected")
    assert states(first) == states(first, version(2, "a")) == states(first, version(2, "a", "cancelled")) == [("needs_choice", False)]
    assert states(first, version(2, "a", "cancelled"), version(3, "b")) == [("needs_choice", True)]
    assert states(first, version(2, "a", "approved"), version(3, "b")) == [("withdrawn", True)]
