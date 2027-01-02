"""D5 · A post that a person puts out by hand: its hour reminds them, they take exactly the approved text, and the link they paste is an entry
of the one log of posts. Without a link the post is unconfirmed, never posted. Everything goes through the API, on both databases."""
from datetime import timedelta
from uuid import uuid4

import pytest

from app import my_work
from app.knowledge_store import canonical, digest
from knowledge_fixtures import accepted
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_my_work import kinds, work
from test_post_board import TEXT
from test_posted_log import NOW, Log, post

LINK = "https://facebook.com/p/posts/1"
NOT_APPROVED = "This is not the approved text of a scheduled post"


class Hand(Log):
    def due(self, monkeypatch, minutes=10, **fields):
        """A card of Lan that was approved and whose hour came so many minutes ago."""
        return self.planned(monkeypatch, NOW - timedelta(minutes=minutes), **{"person_id": self.lan["id"]} | fields)

    def standing(self, card, who=None, path=None):
        return self.get(who or self.lan, f"/{card['card_id']}/manual-post", path)

    def text(self, who, card, digest=None, path=None):
        return self.api.get(f"{path or self.path}/{card['card_id']}/manual-post/text", headers=who["headers"], params={"digest": digest or card["digest"]})

    def confirm(self, who, card, link=LINK, path=None, **more):
        """Said by default for the minute of the approval, the earliest one that can be true."""
        approved = self.read(card)["review"]["at"]
        return self.post(who, f"/{card['card_id']}/manual-post", {"digest": card["digest"], "link": link, "posted_at": approved} | more, path)

    def entries(self):
        """Every line of the log, of this week and the one of the plan, those taken out too."""
        found = {}
        for days in (0, 7):
            week = self.week(week=(NOW - timedelta(days=NOW.weekday() + days)).date().isoformat())
            found |= {row["entry"]["entry_id"]: row["entry"] for row in week["rows"] if row["entry"]} | {entry["entry_id"]: entry for entry in week["removed"]}
        return list(found.values())


@pytest.fixture
def desk(api, agency):
    return Hand(api, agency)


def refused(answer, status, detail=None):
    assert answer.status_code == status and (detail is None or answer.json()["detail"] == detail), (answer.status_code, answer.text[:300])
    assert TEXT[:12] not in answer.text


def test_the_hour_reminds_the_person_who_takes_the_approved_text_and_pastes_the_link(desk, monkeypatch):
    card = desk.due(monkeypatch, title="Ghế gỗ sồi")
    desk.approved(person_id=desk.lan["id"])  # approved without an hour: no reminder
    [row] = work(desk.api, desk.base, desk.lan)["items"]
    assert (row["kind"], row["why"], row["subject"], row["publish_at"], row["overdue"]) == ("post", "poster", "Ghế gỗ sồi", card["publish_at"], False)
    assert row["source"] == {"screen": "campaigns", "brand": desk.brand, "area": "post", "card": card["card_id"]}
    assert TEXT[:12] not in str(row)
    for other in (desk.binh, desk.owner, desk.viewer):
        assert kinds(work(desk.api, desk.base, other)) == []
    seen = accepted(desk.standing(card))
    assert (seen["state"], seen["yours"], seen["digest"], seen["entry"]) == ("due", True, card["digest"], None)
    copy = accepted(desk.text(desk.lan, card))
    assert copy["text"] == TEXT and digest(canonical({"channel": copy["channel"], "text": copy["text"]})) == copy["digest"] == card["digest"]
    assert copy["approved_by"] == desk.binh["id"]
    made = accepted(desk.confirm(desk.lan, card, "https://www.facebook.com/p/posts/1?fbclid=Ab1"))
    [entry] = desk.entries()
    assert made["entries"][0]["entry_id"] == entry["entry_id"]
    assert {k: entry[k] for k in ("card_id", "link", "digest", "planned_at", "by")} == {
        "card_id": card["card_id"], "link": LINK, "digest": card["digest"], "planned_at": card["publish_at"], "by": desk.lan["id"]}
    assert kinds(work(desk.api, desk.base, desk.lan)) == []
    seen = accepted(desk.standing(card, desk.viewer))
    assert (seen["state"], seen["yours"], seen["entry"]["link"], seen["entry"]["by"]) == ("posted", False, LINK, desk.lan["id"])
    refused(desk.text(desk.lan, card), 409, "Another post is already joined to this card")  # nobody posts it a second time


def test_an_hour_that_passed_without_a_link_is_unconfirmed_and_never_posted(desk, monkeypatch):
    ahead = desk.approved(publish_at=(NOW + timedelta(days=3)).isoformat(), person_id=desk.lan["id"])
    accepted(desk.move(desk.lan, ahead, "scheduled"))
    just, late = desk.due(monkeypatch, 10), desk.due(monkeypatch, 90)
    on_board = lambda: {card["card_id"]: (card["standing"], card["posted_at"]) for card in accepted(desk.get(desk.viewer))["cards"]}  # noqa: E731
    assert on_board() == {ahead["card_id"]: ("upcoming", None), just["card_id"]: ("due", None), late["card_id"]: ("unconfirmed", None)}
    assert accepted(desk.standing(late))["state"] == "unconfirmed"
    assert [(row["id"], row["overdue"]) for row in work(desk.api, desk.base, desk.lan)["items"]] == [(late["card_id"], True), (just["card_id"], False)]
    accepted(desk.confirm(desk.lan, late))
    assert on_board()[late["card_id"]][0] == "posted"
    # a link that was taken out of the log confirms nothing any more, and a post that will not go out waits for nobody
    [entry] = desk.entries()
    accepted(desk.write(desk.lan, route=f"/{entry['entry_id']}/end", reason="Nhập nhầm trang"))
    assert on_board()[late["card_id"]] == ("unconfirmed", None)
    for card in (just, late):
        accepted(desk.move(desk.lan, desk.read(card), "dropped"))
    assert kinds(work(desk.api, desk.base, desk.lan)) == [] and on_board()[late["card_id"]] == (None, None)


def test_a_text_that_changed_after_the_approval_is_not_taken_and_not_confirmed(desk, monkeypatch):
    for changes in ({"text": TEXT + " Giá mới."}, {"channel": "zalo"}):
        card = desk.due(monkeypatch)
        accepted(desk.text(desk.lan, card))
        accepted(desk.edit(desk.binh, card, **changes))
        now = desk.read(card)
        for version in (card, now):
            refused(desk.text(desk.lan, version), 409, NOT_APPROVED)
            refused(desk.confirm(desk.lan, version), 409, NOT_APPROVED)
        assert accepted(desk.standing(card))["state"] is None
        # approved and given an hour again: the new text goes out, the old one never does
        accepted(desk.move(desk.lan, now, "waiting"))
        accepted(desk.review(desk.owner, desk.read(card)))
        with monkeypatch.context() as patch:
            patch.setattr("app.post_board._goes_out", lambda *_: None)
            accepted(desk.move(desk.lan, desk.read(card), "scheduled"))
        refused(desk.text(desk.lan, card), 409, NOT_APPROVED)
        assert accepted(desk.text(desk.lan, now))["text"] == now["text"]
    assert desk.entries() == []


def test_a_post_the_checks_hold_is_not_taken_but_one_that_went_out_is_still_told(desk, monkeypatch):
    card = desk.due(monkeypatch)
    monkeypatch.setattr("app.post_check.check", lambda *_: {"held": True})
    refused(desk.text(desk.lan, card), 409, "The post is held by the checks before it goes out")
    accepted(desk.confirm(desk.lan, card))


def test_a_link_of_another_place_or_time_is_refused_and_the_same_link_adds_no_line(desk, monkeypatch):
    card, second = desk.due(monkeypatch), desk.due(monkeypatch)
    for link in ("https://youtube.com/watch?v=a", "https://facebook.com.mau.example/p/1", "https://mau.example/p/1", "https://facebook.com/", "javascript:alert(1)"):
        refused(desk.confirm(desk.lan, card, link), 422)
    refused(desk.confirm(desk.lan, card, posted_at=(NOW + timedelta(hours=2)).isoformat()), 409, "A post of the future has not gone out yet")
    refused(desk.confirm(desk.lan, card, posted_at=(NOW - timedelta(hours=2)).isoformat()), 409, "The post was approved after this time")
    assert desk.entries() == []
    key = uuid4().hex
    when = desk.read(card)["review"]["at"]
    first = accepted(desk.confirm(desk.lan, card, key=key, posted_at=when))
    assert accepted(desk.confirm(desk.lan, card, key=key, posted_at=when)) == first  # the answer of a lost connection
    for again in (card, second):
        refused(desk.confirm(desk.lan, again, "https://m.facebook.com/p/posts/1/?utm_source=x"), 409, "The log has this link already")
    refused(desk.confirm(desk.lan, card, LINK + "2"), 409, "Another post is already joined to this card")
    assert len(desk.entries()) == 1


def test_only_the_person_in_charge_or_an_approver_does_it(desk, monkeypatch):
    minh = reader(desk.api, desk.owner, "editor")
    card = desk.due(monkeypatch)
    for person in (minh, desk.viewer):
        assert not accepted(desk.standing(card, person))["yours"]
        refused(desk.text(person, card), 403)
        assert desk.confirm(person, card).status_code in (403, 404)
    refused(desk.standing(card, desk.contact), 404)
    refused(desk.text(desk.contact, card), 404)
    for path in (desk.sibling, desk.other):  # the card under another brand or another customer
        refused(desk.text(desk.owner, card, path=path), 404)
        refused(desk.confirm(desk.owner, card, path=path), 404)
    # who may not work any more loses it, and an approver is asked instead
    change_fixture_membership(desk.api, desk.owner["tenant"], desk.lan["id"], "viewer")
    refused(desk.text(desk.lan, card), 403)
    assert kinds(work(desk.api, desk.base, desk.lan)) == [] and [row["why"] for row in work(desk.api, desk.base, desk.binh)["items"]] == ["poster_left"]
    change_fixture_membership(desk.api, desk.owner["tenant"], desk.lan["id"], "editor")
    nobody = desk.due(monkeypatch, person_id=None)
    refused(desk.text(desk.lan, nobody), 403)
    assert [row["why"] for row in work(desk.api, desk.base, desk.owner)["items"]] == ["no_poster"]
    assert desk.entries() == []
    accepted(desk.confirm(desk.binh, card))
    accepted(desk.confirm(desk.owner, nobody, LINK + "2"))
    assert {entry["by"] for entry in desk.entries()} == {desk.binh["id"], desk.owner["id"]}


def test_the_approved_version_stays_with_its_card_and_a_link_of_the_log_names_none(desk, monkeypatch):
    card, other = desk.due(monkeypatch), desk.due(monkeypatch)
    entry, = accepted(desk.confirm(desk.lan, card))["entries"]
    route = f"/{entry['entry_id']}/card"
    accepted(desk.write(desk.binh, route=route, card_id=None, expected_card_id=card["card_id"]))
    assert len(kinds(work(desk.api, desk.base, desk.lan))) == 2 and [item["card_id"] for item in desk.entries()] == [None]
    accepted(desk.write(desk.binh, route=route, card_id=other["card_id"], expected_card_id=None))
    assert accepted(desk.standing(other))["entry"]["digest"] is None
    accepted(desk.write(desk.lan, post(NOW - timedelta(minutes=5), LINK + "2", card_id=card["card_id"])))
    seen = accepted(desk.standing(card))
    assert (seen["state"], seen["entry"]["digest"]) == ("posted", None)


def test_a_reminder_that_cannot_be_read_is_named(desk, monkeypatch):
    desk.due(monkeypatch)
    monkeypatch.setattr(my_work.manual_post, "waiting", lambda *_: 1 / 0)
    assert work(desk.api, desk.base, desk.lan)["unread"] == ["post"]
