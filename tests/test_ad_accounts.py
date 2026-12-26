"""WF-12 · Ads: a paid action names the ad account it pays from, taken from a list of its customer that a second person approved.

An account that is missing, unknown, of another customer or brand, not approved, withdrawn, changed or in another currency stops the
action before it reserves or writes anything; the preview shows the account; work booked before the list existed is named first.
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from agency_fixtures import account
from app import ad_accounts, c3_assets, campaign_operations
from app.campaign_operations_contracts import Schedule
from app.knowledge_store import canonical, digest
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from test_action_outlook import Dispatcher
from test_campaign_role_desk import change_fixture_membership
from test_channel_editions import commission, sqlite_channel
from test_claim_desk import reader
from test_effect_preview import Gateway
from test_registry import PG, pool as registry_pool
from test_spend_lock import approved_plan, lock_spend, sandbox_sender
from test_studio_postgres import agency_draft
from test_workforce import workforce as workforce_fixture

workforce = workforce_fixture
pool = registry_pool
TERMS = {"platform": "google_ads", "number": "123-456-7890", "name": "Tài khoản chính", "currency": "VND", "time_zone": "Asia/Ho_Chi_Minh"}


class Book:
    """The list of ad accounts as the people of an agency use it, on the route of one campaign."""

    def __init__(self, api, root, proposer, approver):
        self.api, self.path, self.proposer, self.approver = api, root + "/ad-accounts", proposer, approver

    def call(self, method, path="", *, by=None, code=200, **body):
        answer = self.api.request(method, self.path + path, headers=(by or self.proposer)["headers"], **({"json": body} if body else {}))
        assert answer.status_code == code, (method, path, answer.status_code, answer.text[:400])
        return answer.json()

    def rows(self, by=None):
        return {row["id"]: row for row in self.call("GET", by=by)["accounts"]}

    def propose(self, *, by=None, code=201, key=None, revision=0, **terms):
        return self.call("POST", by=by, code=code, key=key or uuid4().hex, expected_revision=revision, **(TERMS | terms))

    def decide(self, row, decision="approve", *, by=None, code=200, key=None, digest=None):
        return self.call("POST", f"/{row['id']}/decisions", by=by or self.approver, code=code, key=key or uuid4().hex,
                         decision=decision, digest=digest or row["digest"])

    def approved(self, **terms):
        row = self.propose(**terms)
        self.decide(row)
        return ref(row)


def ref(row):
    return {"account_id": row["id"], "digest": row["digest"]}


def named_account(api, root, proposer, approver):
    """What `schedule` needs to name an approved account of this customer; the account is made on the first call."""
    book = Book(api, root, proposer, approver)
    held = next((row for row in book.rows().values() if row["state"] == "approved"), None)
    return {"ad_account": ref(held) if held else book.approved(number=str(uuid4().int % 9 * 10**9 + 10**9 + uuid4().int % 10**9))}


class Place:
    """One campaign with an approved plan and a spend lock; the QA gate of the document has its own tests."""

    def __init__(self, api, agency, monkeypatch, case):
        monkeypatch.setattr(campaign_operations, "current_asset", lambda *a, **kw: None)
        self.api, (self.owner, self.base, ((customer, scope), (self.stranger, other))) = api, agency
        campaigns = {c["id"]: c for c in accepted(api.get(self.base + "/campaigns", headers=self.owner["headers"]))}
        self.cid, sibling = sorted(scope["campaigns"])[:2]
        assert campaigns[self.cid]["brand_id"] != campaigns[sibling]["brand_id"]
        self.document = next(d["id"] for d in accepted(api.get(self.base + "/deliverables", headers=self.owner["headers"])) if d["campaign_id"] == self.cid)
        self.customer, self.client, self.approver = customer, next(iter(scope["clients"])), reader(api, self.owner, "admin")
        snaps, _ = prepare_inputs(api, self.owner, customer, self.client, campaigns[self.cid]["brand_id"], self.cid, case, workflows=(c3_assets.LANDING,))
        self.root = self.base + "/campaigns/" + self.cid
        self.plan = approved_plan(api, self.owner, self.base, self.root, snaps[0]["id"], 0, 30000)
        self.send = sandbox_sender(api, self.root, self.plan)
        self.book, self.sibling, self.other = (Book(api, self.base + "/campaigns/" + cid, self.owner, self.approver)
                                               for cid in (self.cid, sibling, sorted(other["campaigns"])[0]))
        lock_spend(api, self.root, self.plan, self.owner, self.approver, cap=10000)

    def view(self):
        return accepted(self.api.get(self.root + "/sandbox", headers=self.owner["headers"]))

    def row(self, name):
        return next(a for a in self.view()["actions"] if a["id"] == name)

    def schedule(self, name, cost=4000, code=200, **fields):
        return self.send("schedule", self.owner, code=code, action_id=name, deliverable_id=self.document, expected_revision=1, expected_digest="a" * 64,
                         cost_vnd=cost, due_at=(datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(), **fields)

    def stopped(self, kind, name, reason, **fields):
        """The step is refused for the named reason, the screen said so of a run before, and nothing was reserved or written."""
        before = self.view()
        if kind == "execute":
            said = before["action_refusals"].get(name, {})
            assert reason in said["execute"] or self.row(name)["state"] == "scheduled"
        assert reason in self.send(kind, self.approver, code=409, action_id=name, **fields)["detail"]
        after = self.view()
        assert (after["receipts"], after["actions"], after["burn"]) == (before["receipts"], before["actions"], before["burn"])


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_a_paid_action_stops_before_it_reserves_money_unless_its_account_is_approved_for_this_customer(api, agency, monkeypatch, case):
    at = Place(api, agency, monkeypatch, case)
    # Without an account nothing that costs money is authorized; free work needs none.
    at.schedule("search")
    at.stopped("authorize", "search", "Name the ad account of this action first")
    at.schedule("free", 0)
    at.send("authorize", at.approver, action_id="free")

    # Not on the list, on the list but not approved, approved for another customer or for another brand of the same one.
    draft = at.book.propose()
    before = at.view()
    elsewhere, sibling = at.other.approved(number="222-222-2222"), at.sibling.approved(number="333-333-3333")
    for wrong in ({"account_id": "google_ads-9999999999", "digest": "0" * 64}, ref(draft), elsewhere, sibling):
        for refuse in (lambda: at.send("name_account", at.owner, code=409, action_id="search", ad_account=wrong), lambda: at.schedule("wrong", 1, 409, ad_account=wrong)):
            assert "not on the approved list of this customer" in refuse()["detail"]
    assert (at.view()["receipts"], at.view()["actions"]) == (before["receipts"], before["actions"])
    # Another currency, and a digest that is not the one in force.
    dollars = at.book.approved(number="444-444-4444", currency="USD")
    assert "another currency" in at.send("name_account", at.owner, code=409, action_id="search", ad_account=dollars)["detail"]
    at.book.decide(draft)
    assert "ad account changed" in at.send("name_account", at.owner, code=409, action_id="search", ad_account=ref(draft) | {"digest": "0" * 64})["detail"]

    # Named, it is authorized by somebody else who says which account they read.
    named = at.send("name_account", at.owner, action_id="search", ad_account=ref(draft))["value"]["ad_account"]
    assert {k: named[k] for k in TERMS} == TERMS | {"number": "1234567890"}
    assert (named["customer"]["client_id"], named["customer"]["name"]) == (
        at.client, next(c["name"] for c in accepted(api.get(at.base + "/clients", headers=at.owner["headers"])) if c["id"] == at.client))
    at.stopped("authorize", "search", "not the one you read")
    at.stopped("authorize", "search", "not the one you read", account_digest=dollars["digest"])
    assert "different campaign approver" in at.send("authorize", at.owner, code=409, action_id="search", account_digest=draft["digest"])["detail"]
    at.send("authorize", at.approver, action_id="search", account_digest=draft["digest"])

    # The account is changed: the old entry holds until the change is approved, then the authorized action stops.
    newer = at.book.propose(revision=1, time_zone="Asia/Bangkok")
    assert at.view()["action_refusals"] == {}
    at.book.decide(newer)
    at.stopped("execute", "search", "ad account changed")
    assert "ad account changed" in at.view()["action_refusals"]["search"]["execute"]
    at.send("name_account", at.owner, action_id="search", ad_account=ref(newer))
    assert (at.row("search")["state"], at.row("search")["authorized_by"]) == ("scheduled", None)  # the authorization went with the old account
    assert "authorized" in at.send("execute", at.approver, code=409, action_id="search")["detail"]
    at.send("authorize", at.approver, action_id="search", account_digest=newer["digest"])
    # Withdrawn: it stops at once, and an entry approved again is another entry.
    at.book.decide(newer, "withdraw", by=at.owner)
    at.stopped("execute", "search", "ad account was withdrawn")
    back = at.book.propose(revision=2, time_zone="Asia/Bangkok")
    at.stopped("execute", "search", "ad account was withdrawn")
    at.book.decide(back)
    at.stopped("execute", "search", "ad account changed")
    at.send("name_account", at.owner, action_id="search", ad_account=ref(back))
    at.send("authorize", at.approver, action_id="search", account_digest=back["digest"])
    done = at.send("execute", at.approver, action_id="search")["value"]
    assert (done["state"], done["ad_account"]["digest"]) == ("executed", back["digest"])
    assert at.view()["report"]["simulated_spend_vnd"] == 4000
    assert "Only pending" in at.send("name_account", at.owner, code=409, action_id="search", ad_account=ref(back))["detail"]


def test_an_account_enters_the_list_by_two_people_and_belongs_to_one_customer(api, agency, monkeypatch):
    at = Place(api, agency, monkeypatch, CASES[1])
    book, owner, approver = at.book, at.owner, at.approver
    for wrong in ({"platform": "elsewhere"}, {"number": "123456789"}, {"number": "12345678901"}, {"number": "123 456 789a"}, {"number": "١٢٣٤٥٦٧٨٩٠"}, {"revision": True}, {"revision": "0"}, {"revision": -1}, {"platform": "meta_ads", "number": "act_"},
                  {"currency": "vnd"}, {"currency": "XXX"}, {"time_zone": "Hanoi"}, {"time_zone": "../etc/passwd"}, {"name": " "},
                  {"name": "Tài khoản \u202eDNV"}, {"name": "Tài\u200b khoản"}):  # a hidden character can turn the line that the second person reads
        book.propose(code=422, **wrong)
    key = uuid4().hex
    draft = book.propose(key=key)
    assert draft == book.propose(key=key)
    book.propose(code=409, key=key, name="Khác")
    book.propose(code=409, number="1234567890")  # the same account written without hyphens, and its revision moved
    assert (book.rows()[draft["id"]]["state"], at.view()["ad_accounts"]) == ("proposed", list(book.rows().values()))
    assert "different approver" in book.decide(draft, by=owner, code=409)["detail"]
    book.decide(draft, code=409, digest="0" * 64)
    key = uuid4().hex
    first = book.decide(draft, key=key)
    assert first == book.decide(draft, key=key)
    book.decide(draft, code=409)
    held = book.rows()[draft["id"]]
    assert (held["state"], held["proposed_by"], held["approved_by"]) == ("approved", owner["id"], approver["id"])

    # The same account cannot be approved for a second customer, however it is written, until the first one lets it go.
    assert "another customer" in at.other.propose(number="123 456 7890", code=409)["detail"]
    book.decide(draft, "withdraw")
    book.decide(draft, "withdraw", code=409)
    book.decide(draft, code=409)
    theirs = at.other.propose()
    again = book.propose(revision=1)
    at.other.decide(theirs)
    assert "another customer" in book.decide(again, code=409)["detail"]
    # A proposal can be turned down, and is not approved afterwards.
    book.decide(again, "withdraw")
    book.decide(again, code=409)
    # Meta writes its accounts with act_ in front.
    meta = book.propose(platform="meta_ads", number="act_2039485761029384")
    assert (meta["id"], book.propose(platform="meta_ads", number="2039485761029384", code=409)["detail"][:14]) == ("meta_ads-2039485761029384", "The ad account")

    # Nobody else reads the list or writes to it, and another customer or brand of the tenant does not know the account.
    foreign = account(api, "AdForeign")
    for actor in (reader(api, owner, "editor"), reader(api, owner, "viewer"), at.customer, at.stranger, foreign):
        book.call("GET", by=actor, code=404)
        book.propose(by=actor, code=404, number="555-555-5555")
        book.decide(meta, by=actor, code=404)
    for place in (at.sibling, at.other):
        assert meta["id"] not in place.rows()
        place.decide(meta, code=404)
    away = Book(api, "/api/tenants/" + foreign["tenant"] + "/campaigns/" + at.cid, foreign, foreign)
    away.call("GET", code=404)
    away.propose(code=404)
    away.decide(meta, code=404)


def test_the_list_is_read_once_for_a_screen_and_an_old_request_still_gets_its_answer(api, agency, monkeypatch):
    at = Place(api, agency, monkeypatch, CASES[1])
    mine = at.book.approved()
    reads, books = [], ad_accounts._books
    monkeypatch.setattr(ad_accounts, "_books", lambda store: reads.append(1) or books(store))

    def read():
        reads.clear()
        assert at.view()["ad_accounts"][0]["state"] == "approved"
        return len(reads)

    at.schedule("one", 10, ad_account=mine)
    first = read()
    for name in ("two", "three", "four"):
        at.schedule(name, 10, ad_account=mine)
        at.send("authorize", at.approver, action_id=name)
    assert read() == first

    # A booking sent by a client that knows no accounts keeps the fingerprint it had; naming an account is repeatable too.
    prints, append = [], campaign_operations.append
    monkeypatch.setattr(campaign_operations, "append", lambda *a: prints.append(a[-1]) or append(*a))
    key, due = uuid4().hex, (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    old = {"action_id": "old", "deliverable_id": at.document, "expected_revision": 1, "expected_digest": "a" * 64, "cost_vnd": 10, "due_at": due}
    at.send("schedule", at.owner, key=key, **old)
    sent = Schedule(kind="schedule", request_id=key, plan_id=at.plan["id"], **old).model_dump(mode="json")
    assert prints == [digest(canonical({k: v for k, v in sent.items() if k not in ("target", "ad_account")}))]
    once = at.send("name_account", at.owner, key=key[::-1], action_id="old", ad_account=mine)
    assert once == at.send("name_account", at.owner, key=key[::-1], action_id="old", ad_account=mine)
    # Whoever loses the right loses the list; what two people approved while they had it stays.
    change_fixture_membership(api, at.owner["tenant"], at.approver["id"], "editor")
    at.book.call("GET", by=at.approver, code=404)
    at.book.propose(by=at.approver, code=404, number="555-555-5555")
    assert at.view()["ad_accounts"][0]["usable"] is True


def test_an_account_two_customers_hold_pays_for_neither(api, agency, monkeypatch):
    """Two approvals at the same moment do not see each other; the use of the account does."""
    at = Place(api, agency, monkeypatch, CASES[0])
    mine = at.book.approved()
    at.schedule("search", ad_account=mine)
    at.send("authorize", at.approver, action_id="search")
    with monkeypatch.context() as blind:
        blind.setattr(ad_accounts, "held_elsewhere", lambda *a: False)
        at.other.approved()
    at.stopped("execute", "search", "another customer")


def work_booked_before_the_list_existed(desk, monkeypatch):
    timer = Dispatcher(desk, monkeypatch)
    ad = next(a for a in accepted(desk.api.get(desk.root + "/engine/plans/" + desk.plan["id"] + "/production", headers=desk.owner["headers"]))["assets"] if a["kind"] == "ad")
    paid = {"contract": "sandbox-capability/1", "mode": "manual", "group": "ad", "channel": "paid_media", "destination": "sandbox_ad_slot",
            "group_digest": ad["digest"], "action_type": "rehearse_placement"}
    lock_spend(desk.api, desk.root, desk.plan, desk.owner, desk.authorizer, cap=0)
    with monkeypatch.context() as earlier:  # the release before this one authorized without an account
        earlier.setattr(ad_accounts, "require", lambda *a, **kw: None)
        for name, mode in (("by-hand", "manual"), ("by-clock", "scheduled"), ("given-up", "manual")):
            desk.send("schedule", name, deliverable_id=ad["deliverable_id"], expected_revision=ad["revision"], expected_digest=ad["document_digest"],
                      cost_vnd=0, target=paid | {"mode": mode}, due_at=(datetime.now(timezone.utc) - timedelta(seconds=5)).isoformat())
            desk.send("authorize", name, by=desk.authorizer)
        assert timer.ready() == ["by-clock"]
    # It keeps its place and never runs silently: neither path takes it, and the screen says what is missing.
    first = "Name the ad account of this action first"
    desk.stopped("by-hand", first)
    assert timer.ready() == [] and first in timer.run("by-clock", 409)["detail"]
    assert first in desk.send("preview_action", "by-hand", code=409)["detail"]
    said = desk.view()["action_refusals"]
    assert all(first in said[name]["execute"] for name in ("by-hand", "by-clock", "given-up"))
    assert desk.send("cancel", "given-up")["value"]["state"] == "cancelled"  # nobody has to name an account to let the work go
    # Naming the account withdraws the old authorization; whoever named it is not the one who authorizes.
    book = Book(desk.api, desk.root, desk.owner, desk.authorizer)
    mine = book.approved(platform="meta_ads", number="act_2039485761029384")
    for name in ("by-hand", "by-clock"):
        row = desk.send("name_account", name, by=desk.reviewer, ad_account=mine)["value"]
        assert (row["state"], row["authorized_by"], "spend_lock_digest" in row) == ("scheduled", None, False)
        read = {"target_digest": row["target"]["capability_digest"], "account_digest": mine["digest"]}
        assert "different campaign approver" in desk.send("authorize", name, by=desk.reviewer, code=409, **read)["detail"]
        desk.send("authorize", name, by=desk.authorizer, **read)
    assert timer.ready() == ["by-clock"] and timer.run("by-clock", 200)["value"]["ad_account"]["digest"] == mine["digest"]

    # The preview shows the account. After a change the old preview opens nothing.
    shown = desk.preview("by-hand")
    assert shown["effect"]["ad_account"] == next(a for a in desk.view()["actions"] if a["id"] == "by-hand")["ad_account"]
    assert (shown["effect"]["ad_account"]["platform"], shown["effect"]["ad_account"]["number"]) == ("meta_ads", "2039485761029384")
    second = book.approved(platform="tiktok_ads", number="7012345678901234567", time_zone="Asia/Bangkok")
    desk.send("name_account", "by-hand", ad_account=second)
    seen = {"target_digest": paid_digest(desk, "by-hand")}
    assert "not the one you read" in desk.send("authorize", "by-hand", by=desk.authorizer, code=409, **seen, account_digest=mine["digest"])["detail"]
    desk.send("authorize", "by-hand", by=desk.authorizer, **seen, account_digest=second["digest"])
    desk.stopped("by-hand", "ad account changed after the preview", preview_id=shown["id"])
    now = desk.preview("by-hand")
    done = desk.send("execute", "by-hand", preview_id=now["id"])["value"]
    assert (done["sandbox_output"], done["ad_account"]["digest"]) == (now["effect"], second["digest"])


def paid_digest(desk, name):
    return next(a for a in desk.view()["actions"] if a["id"] == name)["target"]["capability_digest"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("case", CASES[:2], ids=lambda c: c["id"])
def test_work_booked_before_the_list_never_runs_silently_and_the_preview_shows_the_account(api, workforce, monkeypatch, case):
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, case)
    work_booked_before_the_list_existed(Gateway(api, workforce[3], workforce[0], doc, snap, plan, editor), monkeypatch)


@PG
def test_the_same_on_restricted_postgres(pool, monkeypatch):
    base, owner, _, _, cid = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, before_queue=lambda snap, *_: plan.update(commission(pool.api, base, owner, cid, snap)))
    work_booked_before_the_list_existed(Gateway(pool.api, base, owner, doc, snap, plan, reader(pool.api, owner, "editor")), monkeypatch)
