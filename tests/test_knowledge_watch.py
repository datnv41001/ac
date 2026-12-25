"""Which work rests on a source, and which approved source ends soon: read through the API of the product."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from agency_fixtures import account, create
from app.knowledge_contracts import price_wording
from app.knowledge_store import Store
from app.models import Campaign, Membership, utcnow
from app.workforce_gateway import CORE
from app.workforce_models import WorkforceRun
from app.workforce_worker import process_one
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted, call, revision
from test_channel_editions import sqlite_channel
from test_claim_desk import reader
from test_workforce import DATA, LOCAL, call_model, workforce  # noqa: F401

SQLITE = pytest.mark.parametrize("api", ["sqlite"], indirect=True)
SECRET = "BANG-GIA-NHA-CUNG-CAP-KIN"


class Shop:
    """A notebook shop with one approved price and two campaigns that quote it."""

    def __init__(self, api, fixture, days=5):
        self.api, self.fixture = api, fixture
        self.owner, self.alice, self.bob, self.base, self.root, self.scope, self.bind, self.first = fixture
        self.brand = self.base + f"/clients/{self.scope.client}/brands/{self.scope.brand}"
        self.path, self.watch_url = self.brand + "/knowledge", self.brand + "/knowledge-watch"
        self.until = datetime.now(timezone.utc) + timedelta(days=days)
        product = self.make("so-tay", "product", {"name": "Sổ tay A5", "sku": "A5-80"})
        market = self.make("viet-nam", "market", {"name": "Việt Nam", "locales": ["vi-VN"]})
        self.placement = {"product": product["id"], "variant": None, "market": market["id"], "locale": "vi-VN", "channel": "web", "region": "VN-HN"}
        self.policy = self.make("thanh-toan", "policy", {"placement": self.placement, "payment": "Trả trước"})
        price = {"amount_minor": 20000, "currency": "VND", "unit": "piece", "basis_quantity": "1", "moq": "1", "tier_min": "1", "tax": "included",
                 "conditions": []}
        self.price = self.make("gia-so-tay", "offer", {"placement": self.placement, "price": price, "policy": self.policy["id"],
                                                       "valid_until": self.until.isoformat()})
        stored = accepted(self.get(self.path + "/revisions/" + self.price["id"]))["data"]["price"]
        self.price_said = {"placement": self.placement, "category": "price", "wording": price_wording(stored), "qualifiers": [],
                           "offer": self.price["id"], "price": stored, "quantity": "1"}
        self.claim = self.claimed("gia", self.price_said, "Bảng giá tháng này")

    def get(self, url, who=None):
        return self.api.get(url, headers=(who or self.owner)["headers"])

    def make(self, subject, kind, data, **options):
        return revision(self.api, self.owner, self.path, subject, kind, data, **options)

    def claimed(self, name, statement, document, visibility="public"):
        source = self.make(name + "-nguon", "source", {
            "publisher": "Cửa hàng", "document": document, "valid_until": "2099-01-01T00:00:00Z",
            "entries": [{"locator": "Dòng 1", "excerpt": statement["wording"], "assertion": statement}]}, visibility=visibility)
        binding = self.make(name + "-doi-chieu", "binding", {"source": source["id"], "locator": "Dòng 1", "assertion": statement}, visibility=visibility)
        claim = self.make(name + "-nhan-dinh", "claim", {"binding": binding["id"], "assertion": statement})
        return {**claim, "source": source}

    def brief(self, campaign, title):
        return create(self.api, self.root + "/briefs", self.owner, {"campaign_id": campaign, "recipient_id": self.alice["id"], "title": title})["id"]

    def campaign(self, name):
        return create(self.api, self.base + "/campaigns", self.owner, {"brand_id": self.scope.brand, "name": name, "brief": "Bán sổ tay cho năm học",
                                                                       "objective": "Tăng đơn đặt sổ"})["id"]

    def pin(self, campaign, brief, *claims):
        return accepted(call(self.api, self.owner, self.path, "/previews", claims=[row["id"] for row in claims or (self.claim,)],
                             target={"campaign_id": campaign, "brief_id": brief}))

    def produce(self, campaign, brief):
        accepted(self.api.put(self.root + f"/briefs/{brief}/submission", headers=self.alice["headers"], json=DATA))
        run = accepted(self.api.post(self.root + f"/briefs/{brief}/run", headers=self.owner["headers"], json={}))["id"]
        for _ in CORE:
            assert process_one(self.bind, replace(self.scope, campaign=campaign), LOCAL, call_model)
        return accepted(self.get(self.root + "/runs/" + run))["deliverable_id"]

    def share(self, did):
        doc = self.base + "/deliverables/" + did
        report = accepted(self.get(doc))["qa_evidence"]
        accepted(self.api.post(doc + "/review", headers=self.owner["headers"], json={
            "decision": "approved", "expected_content_digest": report["content_digest"], "expected_qa_revision": report["qa_revision"]}))
        return create(self.api, doc + "/share", self.owner, {"expires_at": (utcnow() + timedelta(days=1)).isoformat()})

    def two_campaigns(self):
        """The price stands behind two documents; the first was shared with the customer."""
        self.second = self.campaign("Kỳ tựu trường")
        other = self.brief(self.second, "Tờ rơi sổ tay")
        self.pin(self.scope.campaign, self.first["id"])
        self.pin(self.scope.campaign, self.first["id"])  # two snapshots of one brief stay one line
        self.pin(self.second, other)
        self.docs = [self.produce(self.scope.campaign, self.first["id"]), self.produce(self.second, other)]
        self.review = self.share(self.docs[0])
        return self

    def work(self, row=None, who=None):
        return accepted(self.get(self.watch_url + f"/revisions/{(row or self.price)['id']}/work", who))

    def watch(self, who=None, days=30):
        return accepted(self.get(self.watch_url + f"?days={days}", who))

    def end(self, row, state, sequence=1):
        accepted(call(self.api, self.owner, self.path, f"/revisions/{row['id']}/events", state=state, expected_sequence=sequence,
                      expected_digest=row["digest"], reason="Nhà cung cấp đổi giá"))


@pytest.fixture
def shop(api, workforce):  # noqa: F811
    return Shop(api, workforce)


def found(rows, row):
    return next((item for item in rows if item["id"] == row["id"]), None)


def test_a_person_sees_the_work_behind_a_price_before_and_after_it_is_withdrawn(shop):
    s = shop.two_campaigns()
    answer = s.work()
    lines = {line["campaign"]["name"]: line for line in answer["work"]}
    assert [line["campaign"]["name"] for line in answer["work"]] == ["Launch", "Kỳ tựu trường"]  # what the customer already has comes first
    assert set(lines) == {"Launch", "Kỳ tựu trường"} and len(answer["work"]) == 2 and answer["more"] is False
    titles = [accepted(s.get(s.base + "/deliverables/" + did))["title"] for did in s.docs]
    shared, waiting = lines["Launch"], lines["Kỳ tựu trường"]
    assert [shared["document"]["title"], waiting["document"]["title"]] == titles
    assert [shared["document"]["id"], waiting["document"]["id"]] == s.docs
    assert (shared["state"], shared["shared"]["review_id"], shared["shared"]["version"], shared["shared"]["state"]) == (
        "with_customer", s.review["id"], 1, "pending")
    assert (waiting["state"], waiting["shared"]) == ("awaiting_qa", None)
    assert shared["target"] == {"screen": "reviews", "brand": s.scope.brand, "campaign": s.scope.campaign}
    price = answer["revision"]["price"]
    assert (answer["revision"]["name"], answer["revision"]["state"], price["amount_minor"], price["unit"]) == ("Sổ tay A5", "approved", 20000, "piece")

    before = s.watch()
    assert s.get(s.watch_url).headers["cache-control"] == "private, no-store"
    row = found(before["ending"], s.price)
    assert (row["within_7_days"], row["works"], row["kind"]) == (True, 2, "offer")
    assert datetime.fromisoformat(row["date"]) == s.until and found(before["lost"], s.price) is None

    s.end(s.price, "withdrawn")
    after = s.watch()
    row = found(after["lost"], s.price)
    assert (row["state"], row["works"], row["successor"]) == ("withdrawn", 2, None) and found(after["ending"], s.price) is None
    # Preparing the brief of a finished document again without the price does not take the shared document out of the list.
    s.pin(s.scope.campaign, s.first["id"], s.claimed("tra-truoc", {"placement": s.placement, "category": "payment", "wording": "Trả trước", "qualifiers": [],
                                                                  "policy": s.policy["id"]}, "Quy định thanh toán"))
    # Reading changed nothing: the documents and the version of the customer are as they were.
    assert s.work()["work"] == answer["work"]


def test_the_customers_answer_and_a_new_draft_show_in_the_line(shop, monkeypatch):
    s, editor = shop.two_campaigns(), reader(shop.api, shop.owner, "editor")

    def line():
        return next(item for item in s.work()["work"] if item["document"]["id"] == s.docs[0])

    with monkeypatch.context() as later:
        later.setattr("app.delivery.utcnow", lambda: utcnow() + timedelta(days=2))
        assert (line()["state"], line()["shared"]["state"]) == ("customer_deadline_passed", "expired")
    accepted(s.api.put(s.base + f"/members/{s.alice['id']}/review-rights", headers=s.owner["headers"], json={"can_comment": True, "can_decide": True}))
    accepted(s.api.post(s.base + f"/reviews/{s.review['id']}/events", headers=s.alice["headers"], json={
        "kind": "changes_requested", "note": "Ghi thêm số trang", "digest": s.review["digest"], "request_key": uuid4().hex}))

    assert (line()["state"], line()["shared"]["state"]) == ("returned_by_customer", "changes_requested")
    accepted(s.api.patch(s.base + "/deliverables/" + s.docs[0] + "/draft", headers=editor["headers"], json={
        "title": "Sổ tay A5, bản sửa", "client_preview": "Sổ tay A5 có 80 trang."}))
    # The customer keeps the version that was sent, so the line still says that it was shared.
    assert (line()["state"], line()["document"]["title"], line()["shared"]["version"]) == ("editing", "Sổ tay A5, bản sửa", 1)
    accepted(s.api.post(s.base + "/deliverables/" + s.docs[0] + "/submit", headers=editor["headers"]))
    again = s.share(s.docs[0])
    assert (line()["state"], line()["shared"]["review_id"], line()["shared"]["version"]) == ("with_customer", again["id"], 2)


def test_restricted_items_stay_hidden_and_the_answer_says_that_they_may_exist(shop):
    s = shop
    editor, viewer = reader(s.api, s.owner, "editor"), reader(s.api, s.owner, "viewer")
    plain = s.watch(editor)
    private = s.claimed("gia-kin", {**s.price_said}, SECRET, visibility="restricted")
    s.end(private["source"], "withdrawn")
    ending = s.make("bang-gia-kin", "source", {"publisher": SECRET, "document": SECRET, "valid_until": (utcnow() + timedelta(days=3)).isoformat(),
                    "entries": [{"locator": "Dòng 1", "excerpt": s.price_said["wording"], "assertion": s.price_said}]}, visibility="restricted")
    third = s.campaign("Quà cuối năm")
    fresh = s.claimed("gia-kin-moi", {**s.price_said}, SECRET, visibility="restricted")
    s.pin(third, s.brief(third, "Thư chào quà"), fresh)
    s.pin(s.scope.campaign, s.first["id"])

    assert found(s.watch()["ending"], ending)["name"] == SECRET and s.watch()["restricted_may_exist"] is False
    assert len(s.work()["work"]) == 2 and found(s.watch()["ending"], s.price)["works"] == 2
    for person in (editor, viewer):
        seen, work = s.get(s.watch_url, person), s.get(s.watch_url + f"/revisions/{s.price['id']}/work", person)
        assert SECRET not in seen.text + work.text and "Quà cuối năm" not in work.text
        assert found(seen.json()["ending"], ending) is None and found(seen.json()["ending"], s.price)["works"] == 1
        # The same words whether or not something is hidden, and no number.
        assert seen.json()["restricted_may_exist"] is work.json()["restricted_may_exist"] is plain["restricted_may_exist"] is True
        for hidden in (private["source"], ending):
            assert s.get(s.watch_url + f"/revisions/{hidden['id']}/work", person).status_code == 404
    # The price of a product with a restricted name: its row stays, the name does not.
    product = s.make("may-in", "product", {"name": SECRET, "sku": "KIN-1"}, visibility="restricted")
    place = s.placement | {"product": product["id"]}
    terms = s.make("dieu-khoan-may-in", "policy", {"placement": place, "payment": "Trả sau"})
    offer = s.make("gia-may-in", "offer", {"placement": place, "price": s.price_said["price"], "policy": terms["id"], "valid_until": s.until.isoformat()})
    assert found(s.watch()["ending"], offer)["name"] == SECRET and found(s.watch(editor)["ending"], offer)["name"] is None
    assert SECRET not in s.get(s.watch_url + f"/revisions/{offer['id']}/work", editor).text
    # As on the claim desk, only an approver reads the wording of a claim here.
    soon = s.make("mua-som", "claim", {"binding": accepted(s.get(s.path + "/revisions/" + s.claim["id"]))["data"]["binding"],
                                       "assertion": s.price_said, "valid_until": (utcnow() + timedelta(days=2)).isoformat()})
    assert found(s.watch()["ending"], soon)["name"] == s.price_said["wording"]
    assert found(s.watch(editor)["ending"], soon)["name"] is None


def test_the_periods_include_their_last_instant_and_an_ended_source_is_lost(shop, monkeypatch):
    s = shop
    clock = s.until  # the price ends exactly now
    s.pin(s.scope.campaign, s.first["id"])
    tick = timedelta(microseconds=1)
    rows = {}
    for name, until in (("last-7", clock + timedelta(days=7)), ("after-7", clock + timedelta(days=7) + tick), ("last-30", clock + timedelta(days=30)),
                        ("after-30", clock + timedelta(days=30) + tick), ("next", clock + tick)):
        rows[name] = s.make(name, "policy", {"placement": s.placement, "warranty": name, "valid_until": until.isoformat()})
    draft = s.make("draft", "policy", {"placement": s.placement, "warranty": "draft", "valid_until": (clock + timedelta(days=1)).isoformat()}, approve=False)
    mandate = s.make("quyen-duyet", "qualification", {"approver_id": reader(s.api, s.owner, "admin")["id"], "category": "comparison",
                     "basis": "Đã kiểm tra chuyên môn", "valid_until": (clock + timedelta(days=2)).isoformat()}, visibility="restricted")

    monkeypatch.setattr(Store, "now", lambda self: clock - tick)
    assert found(s.watch()["ending"], s.price) and not found(s.watch()["lost"], s.price)
    monkeypatch.setattr(Store, "now", lambda self: clock)
    seen = s.watch()
    assert found(seen["lost"], s.price)["state"] == "expired" and not found(seen["ending"], s.price)
    assert [(row["id"], row["within_7_days"]) for row in seen["ending"]] == [
        (rows["next"]["id"], True), (mandate["id"], True), (rows["last-7"]["id"], True), (rows["after-7"]["id"], False), (rows["last-30"]["id"], False)]
    assert found(seen["ending"], mandate)["name"] == "comparison" and not found(seen["ending"], draft)
    assert {row["id"] for row in s.watch(days=7)["ending"]} == {rows["next"]["id"], mandate["id"], rows["last-7"]["id"]}
    assert found(s.watch(days=90)["ending"], rows["after-30"])
    for days in (0, 91):
        assert s.get(s.watch_url + f"?days={days}").status_code == 422


def test_a_replaced_source_names_its_successor_and_only_open_work_keeps_it_listed(shop):
    s = shop
    s.pin(s.scope.campaign, s.first["id"])
    data = accepted(s.get(s.path + "/revisions/" + s.price["id"]))["data"]
    body = dict(subject="gia-so-tay", kind="offer", expected_revision=1, visibility="public", data=data | {"valid_until": "2099-01-01T00:00:00Z"})
    newer = accepted(call(s.api, s.owner, s.path, "/revisions", **body))
    assert found(s.watch()["lost"], s.price) is None  # a draft replaces nothing
    accepted(call(s.api, s.owner, s.path, f"/revisions/{newer['id']}/events", state="approved", expected_sequence=0, expected_digest=newer["digest"],
                  reason="Giá mới của cửa hàng"))
    row = found(s.watch()["lost"], s.price)
    assert (row["state"], row["works"], row["successor"]["id"], row["successor"]["revision"]) == ("superseded", 1, newer["id"], 2)
    # The brief is prepared again from the new price: nothing rests on the old one any more.
    stored = accepted(s.get(s.path + "/revisions/" + newer["id"]))["data"]["price"]
    s.pin(s.scope.campaign, s.first["id"], s.claimed("gia-moi", s.price_said | {"offer": newer["id"], "price": stored}, "Bảng giá mới"))
    assert found(s.watch()["lost"], s.price) is None and s.work()["work"] == [] and len(s.work(newer)["work"]) == 1
    # Without work nothing needs a person: a withdrawn policy that no brief pinned is not listed.
    idle = s.make("giao-hang", "policy", {"placement": s.placement, "shipping": "Giao trong ngày"})
    s.end(idle, "withdrawn")
    assert found(s.watch()["lost"], idle) is None and s.work(idle)["work"] == []


@pytest.mark.parametrize("visibility", ["public", "restricted"])
def test_the_policy_a_person_preferred_is_named_unless_the_reader_may_not_see_it(shop, monkeypatch, visibility):
    s, editor = shop, reader(shop.api, shop.owner, "editor")
    s.pin(s.scope.campaign, s.first["id"])
    other = s.make("tra-gop", "policy", {"placement": s.placement, "payment": "Trả góp", "valid_until": (utcnow() + timedelta(days=2)).isoformat()},
                   visibility=visibility)
    accepted(call(s.api, s.owner, s.path, f"/revisions/{s.policy['id']}/events", state="superseded", expected_sequence=1, expected_digest=s.policy["digest"],
                  reason="Đổi cách thanh toán", preferred_revision=other["id"]))
    row = found(s.watch()["lost"], s.policy)
    assert (row["state"], row["successor"]["id"], row["successor"]["name"]) == ("superseded", other["id"], "Sổ tay A5 · Trả góp")
    row = found(s.watch(editor)["lost"], s.policy)
    assert row["works"] == 1 and (row["successor"] is None) is (visibility == "restricted")
    # A stand-in that lost its own validity is offered to nobody.
    with monkeypatch.context() as later:
        later.setattr(Store, "now", lambda self: datetime.now(timezone.utc) + timedelta(days=3))
        assert found(s.watch()["lost"], s.policy)["successor"] is None
    s.end(other, "withdrawn")
    assert found(s.watch()["lost"], s.policy)["successor"] is None


@SQLITE
def test_a_colleague_who_left_gets_404(shop):
    s, editor = shop, reader(shop.api, shop.owner, "editor")
    routes = (s.watch_url, s.watch_url + f"/revisions/{s.price['id']}/work")
    assert [s.get(url, editor).status_code for url in routes] == [200, 200]
    with Session(s.bind) as db:
        db.delete(db.get(Membership, (s.scope.tenant, editor["id"])))
        db.commit()
    assert [s.get(url, editor).status_code for url in routes] == [404, 404]


@SQLITE
def test_a_finished_campaign_needs_no_attention_and_stays_readable(shop):
    s = shop
    s.pin(s.scope.campaign, s.first["id"])
    s.end(s.price, "withdrawn")
    assert found(s.watch()["lost"], s.price)
    with Session(s.bind) as db:  # no route of the product finishes a campaign yet
        db.get(Campaign, s.scope.campaign).status = "completed"
        db.commit()
    assert found(s.watch()["lost"], s.price) is None and s.work()["work"][0]["open"] is False


def test_another_customer_brand_or_agency_gets_404(shop):
    s = shop
    s.pin(s.scope.campaign, s.first["id"])
    stranger = account(s.api, "WatchStranger")
    sister = create(s.api, s.base + "/brands", s.owner, {"client_id": s.scope.client, "name": "Bút mực Phố Giấy"})["id"]
    others = accepted(s.get(s.base + "/brands"))
    foreign = next(row for row in others if row["client_id"] != s.scope.client)
    work = f"/knowledge-watch/revisions/{s.price['id']}/work"
    for route in ("/knowledge-watch", work):
        for person in (s.alice, s.bob, stranger):
            assert s.get(s.brand + route, person).status_code == 404
        assert s.api.get(s.brand + route).status_code == 401
        # A brand under the wrong customer, and the ids of this agency under another one.
        assert s.get(s.base + f"/clients/{foreign['client_id']}/brands/{s.scope.brand}" + route).status_code == 404
        assert s.get(f"/api/tenants/{stranger['tenant']}/clients/{s.scope.client}/brands/{s.scope.brand}" + route, stranger).status_code == 404
    # A revision opens only under its own brand.
    for client, brand in ((s.scope.client, sister), (foreign["client_id"], foreign["id"])):
        assert s.get(s.base + f"/clients/{client}/brands/{brand}" + work).status_code == 404
        assert accepted(s.get(s.base + f"/clients/{client}/brands/{brand}/knowledge-watch"))["ending"] == []
    assert s.get(s.watch_url + f"/revisions/{uuid4()}/work").status_code == 404


@SQLITE
def test_the_number_of_queries_does_not_grow_with_the_work(shop):
    s = shop
    statements = []

    def count(*args):
        statements.append(args[2])

    def cost():
        statements.clear()
        s.watch()
        s.work()
        return len(statements)

    s.pin(s.scope.campaign, s.first["id"])
    event.listen(s.bind, "before_cursor_execute", count)
    try:
        one = cost()
        for n in range(4):
            campaign = s.campaign(f"Đợt {n}")
            s.pin(campaign, s.brief(campaign, f"Tin số {n}"))
            s.make(f"bao-hanh-{n}", "policy", {"placement": s.placement, "warranty": f"{n + 1} tháng", "valid_until": s.until.isoformat()})
        assert cost() == one and len(s.work()["work"]) == 5
    finally:
        event.remove(s.bind, "before_cursor_execute", count)


@SQLITE
def test_a_long_list_is_cut_and_says_so(shop, monkeypatch):
    from app import knowledge_watch
    s = shop
    monkeypatch.setattr(knowledge_watch, "PAGE", 2)
    for n in range(3):
        campaign = s.campaign(f"Đợt {n}")
        s.pin(campaign, s.brief(campaign, f"Tin số {n}"))
        s.make(f"bao-hanh-{n}", "policy", {"placement": s.placement, "warranty": f"{n + 1} tháng", "valid_until": s.until.isoformat()})
    answer = s.work()
    assert (len(answer["work"]), answer["total"], answer["more"]) == (2, 3, True)
    seen = s.watch()
    assert (len(seen["ending"]), seen["more"]) == (2, {"ending": True, "lost": False})
    s.end(s.claim, "withdrawn")
    s.end(s.claim["source"], "withdrawn")
    s.end(s.price, "withdrawn")
    seen = s.watch()
    assert (len(seen["lost"]), seen["more"]["lost"]) == (2, True) and all(row["works"] == 3 for row in seen["lost"])


@SQLITE
def test_an_approved_plan_and_the_pinned_run_decide_what_rests_on_a_source(api, workforce, monkeypatch):  # noqa: F811
    """An acoustic panel maker: a real manifest from a restricted source, an approved plan and a run that pins the manifest."""
    doc, snap, plan, editor, _, unplanned = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    owner, *_, scope, engine, _ = workforce
    brand = f"/api/tenants/{scope.tenant}/clients/{scope.client}/brands/{scope.brand}"
    offer, = accepted(api.get(brand + "/knowledge/revisions?kind=offer", headers=owner["headers"]))
    url = brand + f"/knowledge-watch/revisions/{offer['id']}/work"

    def lines():
        return {row["brief_id"]: row for row in accepted(api.get(url, headers=owner["headers"]))["work"]}

    before = lines()
    planned = next(row for row in before.values() if row["plan"])
    assert planned["document"]["id"] == doc.rsplit("/", 1)[1] and len(before) == 2
    assert planned["plan"] == {"id": plan["id"], "revision": plan["revision"]}
    other = next(row for row in before.values() if row is not planned)
    assert (other["state"], other["document"], other["target"]["screen"]) == ("not_started", None, "workforce")
    # The manifest is restricted because its source is: an editor learns only that something may be hidden.
    hidden = accepted(api.get(url, headers=editor["headers"]))
    assert (hidden["work"], hidden["restricted_may_exist"]) == ([], True)
    # A run made from another snapshot of the brief does not rest on this source.
    with Session(engine) as db:
        run = db.scalar(select(WorkforceRun).filter_by(deliverable_id=planned["document"]["id"]))
        run.knowledge = {**run.knowledge, "c3_manifest": {"id": str(uuid4()), "digest": "0" * 64}}
        db.commit()
    assert planned["brief_id"] in lines()  # the approved plan still names the manifest
    accepted(api.post(f"/api/tenants/{scope.tenant}/campaigns/{scope.campaign}/engine/plans", headers=owner["headers"], json={
        "manifest_ids": [unplanned["id"]], "budget_vnd": 500000, "duration_days": 14, "expected_revision": 1, "key": uuid4().hex}))
    assert lines()[planned["brief_id"]]["plan"]  # a proposal decides nothing
