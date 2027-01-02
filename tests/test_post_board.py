"""C1 · The post board: one card per post, which reaches its hour only through the approval of somebody else on exactly its text.

Everything goes through the API as a person uses it, on both databases; nothing is posted anywhere."""
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from agency_fixtures import account
from knowledge_fixtures import accepted
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader

TEXT = "Ghế gỗ sồi giao trong 5 ngày.\n\nNhắn tin để giữ chỗ."
SOON = (datetime.now(timezone.utc) + timedelta(days=3)).replace(microsecond=0)


class Board:
    """The brand of the first customer, its staff, and the same address for the second customer."""

    def __init__(self, api, agency):
        self.api = api
        self.owner, self.base, ((self.contact, first), (_, second)) = agency
        self.path, self.other = (f"{self.base}/clients/{min(d['clients'])}/brands/{min(d['brands'])}/post-board" for d in (first, second))
        self.brand, self.second_brand = min(first["brands"]), max(first["brands"])
        self.sibling = self.path.replace(self.brand, self.second_brand)
        self.lan, self.binh, self.viewer = (reader(api, self.owner, role) for role in ("editor", "admin", "viewer"))

    def post(self, who, route, body, path=None):
        return self.api.post((path or self.path) + route, headers=who["headers"], json={"key": uuid4().hex} | body)

    def get(self, who, route="", path=None):
        return self.api.get((path or self.path) + route, headers=who["headers"])

    def add(self, who, **fields):
        return accepted(self.post(who, "", {"title": "Ghế gỗ sồi", "channel": "facebook"} | fields))

    def edit(self, who, card, **changes):
        kept = {k: card[k] for k in ("title", "channel", "text", "person_id", "due", "publish_at")}
        return self.post(who, "/" + card["card_id"], kept | {"expected_revision": card["revision"]} | changes)

    def move(self, who, card, to=None, **fields):
        return self.post(who, f"/{card['card_id']}/steps", {"expected_revision": card["revision"]} | ({"to": to} if to else {}) | fields)

    def review(self, who, card, decision="approve", **fields):
        return self.post(who, f"/{card['card_id']}/reviews", {"expected_revision": card["revision"], "digest": card["digest"], "decision": decision} | fields)

    def read(self, card, who=None):
        return accepted(self.get(who or self.owner, "/" + card["card_id"]))

    def approved(self, **fields):
        card = self.add(self.lan, text=TEXT, **fields)
        accepted(self.move(self.lan, card, "waiting"))
        accepted(self.review(self.binh, self.read(card)))
        return self.read(card)


@pytest.fixture
def desk(api, agency):
    return Board(api, agency)


def test_a_post_goes_from_an_idea_to_its_hour_through_the_approval_of_another_person(desk):
    card = desk.add(desk.lan, person_id=desk.binh["id"])
    assert (card["state"], card["revision"], card["text_by"]) == ("idea", 1, None)
    accepted(desk.edit(desk.lan, card, text=TEXT, person_id=desk.lan["id"], due=SOON.date().isoformat(), publish_at=SOON.isoformat()))
    card = desk.read(card)
    assert (card["state"], card["text"], card["text_by"], card["person_id"]) == ("writing", TEXT, desk.lan["id"], desk.lan["id"])
    accepted(desk.move(desk.lan, card, "waiting"))
    accepted(desk.review(desk.binh, desk.read(card), "return", note="Ghi rõ kích thước"))
    card = desk.read(card)
    assert (card["state"], card["review"]["decision"], card["review"]["note"]) == ("writing", "return", "Ghi rõ kích thước")
    accepted(desk.edit(desk.lan, card, text=TEXT + " Dài 45 cm."))
    accepted(desk.move(desk.lan, desk.read(card), "waiting"))
    card = desk.read(card)
    approval = accepted(desk.review(desk.binh, card))
    assert approval["review"] == {"decision": "approve", "digest": card["digest"], "note": "", "by": desk.binh["id"], "at": approval["at"]}
    accepted(desk.move(desk.lan, desk.read(card), "scheduled"))
    row, = accepted(desk.get(desk.viewer))["cards"]
    assert (row["state"], row["has_text"], row["review"]["by"], datetime.fromisoformat(row["publish_at"])) == ("scheduled", True, desk.binh["id"], SOON)
    assert "text" not in row
    accepted(desk.move(desk.lan, row, "dropped"))
    assert desk.edit(desk.lan, desk.read(card)).status_code == 409  # taken up again first
    accepted(desk.move(desk.lan, desk.read(card), "idea"))
    assert desk.read(card)["state"] == "idea"


def test_the_writer_never_approves_their_own_text(desk):
    for writer, other in ((desk.owner, desk.binh), (desk.lan, desk.owner)):
        card = desk.add(writer, text=TEXT)
        assert desk.review(other, card).status_code == 409  # not handed in yet
        accepted(desk.move(writer, card, "waiting"))
        card = desk.read(card)
        refused = desk.review(writer, card)
        assert (refused.status_code, refused.json()["detail"]) == (409, "The approver is another person than the writer")
        # somebody else who changes only the channel or the title does not become the writer of the text
        accepted(desk.edit(other, card, channel="zalo", title="Tên khác"))
        accepted(desk.move(other, desk.read(card), "waiting"))
        card = desk.read(card)
        assert card["text_by"] == writer["id"]
        assert desk.review(writer, card).status_code == 409 and desk.read(card)["state"] == "waiting"
        assert desk.review(other, card | {"digest": "0" * 64}).status_code == 409
        accepted(desk.review(other, card))
        assert desk.read(card)["state"] == "approved"


def test_another_text_or_channel_ends_the_approval_and_nothing_else_does(desk):
    for changes in ({"text": TEXT + "."}, {"channel": "linkedin"}, {"text": ""}):
        card = desk.approved(publish_at=SOON.isoformat())
        accepted(desk.edit(desk.binh, card, title="Tên mới", person_id=desk.binh["id"], due="2027-01-31", publish_at=(SOON + timedelta(hours=1)).isoformat()))
        assert desk.read(card)["state"] == "approved"
        accepted(desk.move(desk.lan, desk.read(card), "scheduled"))
        accepted(desk.edit(desk.binh, desk.read(card), **changes))
        assert desk.read(card)["state"] == "writing"
        # the old words come back, the old approval does not
        accepted(desk.edit(desk.lan, desk.read(card), text=TEXT, channel="facebook"))
        again = desk.read(card)
        assert (again["state"], again["digest"]) == ("writing", card["digest"])
        assert desk.move(desk.lan, again, "scheduled").status_code == 409
    waiting = desk.add(desk.lan, text=TEXT)
    accepted(desk.move(desk.lan, waiting, "waiting"))
    seen = desk.read(waiting)
    accepted(desk.edit(desk.lan, seen, text="Giá khác"))
    assert desk.review(desk.binh, seen).status_code == 409 and desk.read(waiting)["state"] == "writing"


def test_nobody_moves_a_card_to_approved_or_posted_and_a_scheduled_post_has_a_time_ahead(desk):
    card = desk.add(desk.lan, text=TEXT)
    for name in ("approved", "posted"):
        assert desk.move(desk.owner, card, name).status_code == 422
    assert desk.move(desk.owner, card, "scheduled").status_code == 409
    assert desk.move(desk.owner, desk.add(desk.lan), "waiting").status_code == 409  # nothing to read
    assert desk.move(desk.owner, card, "writing").status_code == 409  # already there
    assert desk.move(desk.owner, card).status_code == 422 and desk.move(desk.owner, card, "idea", publish_at=SOON.isoformat()).status_code == 422
    card, past = desk.approved(), (SOON - timedelta(days=9)).isoformat()
    assert desk.move(desk.lan, card, "scheduled").status_code == 409
    accepted(desk.move(desk.lan, card, publish_at=past))
    assert desk.move(desk.lan, desk.read(card), "scheduled").status_code == 409
    accepted(desk.move(desk.lan, desk.read(card), publish_at=SOON.isoformat()))
    accepted(desk.move(desk.lan, desk.read(card), "scheduled"))
    card = desk.read(card)
    assert desk.move(desk.lan, card, publish_at=past).status_code == 409 and desk.edit(desk.lan, card, publish_at=past).status_code == 409
    # without its time the post is no longer scheduled, and its text is still the approved one
    accepted(desk.edit(desk.lan, card, publish_at=None))
    assert desk.read(card)["state"] == "approved"


def test_a_post_late_on_the_31st_in_vietnam_lies_on_the_31st(desk):
    for sent in ("2027-01-31T23:30:00+07:00", "2027-01-31T16:30:00Z", "2027-01-31T08:30:00-08:00"):
        assert desk.add(desk.lan, publish_at=sent)["publish_at"] == "2027-01-31T23:30:00+07:00"
    card = desk.add(desk.lan)
    assert accepted(desk.move(desk.lan, card, publish_at="2027-01-31T16:30:00Z"))["publish_at"] == "2027-01-31T23:30:00+07:00"
    assert desk.post(desk.lan, "", {"title": "a", "channel": "zalo", "publish_at": "2027-01-31T23:30:00"}).status_code == 422  # whose half past eleven?
    now = datetime.now(timezone(timedelta(hours=7)))
    assert accepted(desk.get(desk.lan))["today"] in (now.date().isoformat(), (now - timedelta(minutes=5)).date().isoformat())


def test_the_second_of_two_people_is_told_and_overwrites_nothing(desk):
    card = desk.add(desk.lan, text=TEXT)
    accepted(desk.edit(desk.binh, card, text="Chữ của Bình"))
    for late in (desk.edit(desk.lan, card, text="Chữ của Lan"), desk.move(desk.lan, card, "waiting"), desk.review(desk.lan, card)):
        assert (late.status_code, late.json()["detail"]) == (409, "The post changed since you read it")
    now = desk.read(card)
    assert (now["text"], now["revision"], now["by"]) == ("Chữ của Bình", 2, desk.binh["id"])
    # an answer lost on the way is asked for again with the same key and is one change; the key names nothing else
    body = {"key": uuid4().hex, "expected_revision": 2, "to": "waiting"}
    route = f"/{card['card_id']}/steps"
    first = accepted(desk.post(desk.lan, route, body))
    assert accepted(desk.post(desk.lan, route, body)) == first and desk.read(card)["revision"] == 3
    assert desk.post(desk.lan, route, body | {"to": "dropped"}).status_code == 409


def test_the_person_in_charge_can_take_work_when_the_card_is_written(desk):
    outsider = account(desk.api, "OtherTeam")
    for person in (desk.viewer, desk.contact, outsider):
        assert desk.post(desk.owner, "", {"title": "a", "channel": "zalo", "person_id": person["id"]}).status_code == 404
    card = desk.add(desk.owner, person_id=desk.lan["id"])
    change_fixture_membership(desk.api, desk.owner["tenant"], desk.lan["id"], "viewer")
    assert desk.edit(desk.owner, card, title="Tên mới").status_code == 404
    assert desk.edit(desk.lan, card, person_id=None).status_code == 404  # lost the right to write
    accepted(desk.edit(desk.owner, card, title="Tên mới", person_id=desk.binh["id"]))
    assert desk.read(card)["person_id"] == desk.binh["id"]


def test_a_customer_another_client_and_another_organisation_see_no_card(desk):
    card = desk.add(desk.lan, text=TEXT, publish_at=SOON.isoformat())
    stranger = account(desk.api, "OtherBoard")
    requests = [("get", "", None), ("get", "/" + card["card_id"], None), ("post", "", {"title": "a", "channel": "zalo"}),
                ("post", "/" + card["card_id"], {"title": "a", "channel": "zalo", "expected_revision": 1}),
                ("post", f"/{card['card_id']}/steps", {"expected_revision": 1, "to": "waiting"}),
                ("post", f"/{card['card_id']}/reviews", {"expected_revision": 1, "digest": card["digest"], "decision": "approve"})]
    for method, route, body in requests:
        for who in (desk.contact, stranger):
            answer = desk.get(who, route) if method == "get" else desk.post(who, route, body)
            assert answer.status_code == 404 and TEXT not in answer.text, (method, route)
        if method == "post":  # staff who only read
            assert desk.post(desk.viewer, route, body).status_code == 404
        if route:  # the same staff under another brand or another customer
            for path in (desk.sibling, desk.other):
                assert (desk.get(desk.owner, route, path) if method == "get" else desk.post(desk.owner, route, body, path)).status_code == 404
    assert accepted(desk.get(desk.owner, path=desk.other))["cards"] == accepted(desk.get(desk.owner, path=desk.sibling))["cards"] == []
    assert desk.read(card)["revision"] == 1


def test_a_card_carries_no_money_and_refuses_what_it_does_not_know(desk):
    card = desk.add(desk.lan, text=TEXT)
    shown = json.dumps([accepted(desk.get(desk.lan)), desk.read(card, desk.lan)])
    assert not any(word in shown.lower() for word in ("budget", "vnd", "amount", "cost", "price"))
    for wrong in ({"budget_vnd": 1}, {"channel": "fax"}, {"title": ""}, {"title": "a\nb"}, {"text": "a\x07"}, {"text": "a" * 10001}, {"due": 20270131},
                  {"publish_at": "1999-12-31T00:00:00Z"}):
        assert desk.post(desk.lan, "", {"title": "a", "channel": "zalo"} | wrong).status_code == 422, wrong
    accepted(desk.move(desk.lan, card, "waiting"))
    assert desk.review(desk.binh, desk.read(card), "return").status_code == 422  # a reason is needed
