"""WF-03: approved observations end in a customer profile of one product; a withdrawn source closes the part that rests on it until a person decides."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from agency_fixtures import account, create
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, call, revision, scope
from test_market_observations import change, days_ago, desk

NONE = "0" * 64


class Desk:
    """One product of one brand: an author who edits, an owner who approves, and sources written through the knowledge commands."""

    def __init__(self, api, label, product, kind="product"):
        self.api, self.owner = api, account(api, label + "Owner")
        self.base = "/api/tenants/" + self.owner["tenant"]
        self.path = scope(api, self.owner, product)
        self.icp = self.path.removesuffix("/knowledge") + "/icp"
        self.author = self.join(label + "Author", "editor")
        self.product = revision(api, self.owner, self.path, "main-item", kind, {"name": product})
        self.market = revision(api, self.owner, self.path, "market", "market", {"name": "Vietnam", "locales": ["vi-VN"]})

    def join(self, name, role, **terms):
        person = account(self.api, name)
        invite_member(self.api, self.base, self.owner["headers"], person["headers"], email=person["email"], role=role, **terms)
        return person

    def source(self, subject, *lines, product=None, **terms):
        place = dict(product=(product or self.product)["id"], variant=None, market=self.market["id"], locale="vi-VN", channel="web", region="HN")
        entries = [{"locator": f"row {n}", "excerpt": line, "assertion": dict(placement=place, category="description", wording="Declared", qualifiers=[])}
                   for n, line in enumerate(lines, 1)]
        return revision(self.api, self.owner, self.path, subject, "source",
                        {"publisher": "Synthetic panel", "document": subject, "valid_until": "2099-01-01T00:00:00Z", "entries": entries}, **terms)

    def seen(self, row, line=1, days=3, **data):
        body = {"key": uuid4().hex, "source_revision": row["id"], "source_digest": row["digest"], "locator": f"row {line}",
                "observed_at": None if days is None else days_ago(days), "fresh_days": 30, **data}
        return accepted(self.api.post(desk(self.path) + "/observations", headers=self.owner["headers"], json=body))["id"]

    def body(self, *parts, revision=0, **data):
        return {"key": uuid4().hex, "product": self.product["id"], "product_digest": self.product["digest"], "expected_revision": revision,
                "name": "Main buyers", "parts": list(parts), "change_note": "Read the sources again" if revision else None, **data}

    def write(self, *parts, actor=None, **data):
        return self.post("", self.body(*parts, **data), actor or self.author)

    def post(self, suffix, body, actor=None):
        return self.api.post(self.icp + suffix, headers=(actor or self.owner)["headers"], json=body)

    def approve(self, row, actor=None, **data):
        return self.post(f"/{row['id']}/approval", {"key": uuid4().hex, "expected_digest": row["digest"], **data}, actor)

    def approved(self, *parts, **data):
        row = accepted(self.write(*parts, **data))
        accepted(self.approve(row))
        return row

    def read(self, actor=None):
        return accepted(self.api.get(self.icp + "/products/main-item", headers=(actor or self.owner)["headers"]))

    def strategy(self, row, actor=None, digest=None):
        return self.api.get(f"{self.icp}/{row['id']}/strategy-basis?digest={digest or row['digest']}", headers=(actor or self.author)["headers"])

    def decide(self, row, part, explanation, choice, actor=None, **data):
        basis = data.pop("basis", None) or self.read()["current"]["parts"][part]["explanations"][explanation]["basis"]
        return self.post(f"/{row['id']}/decisions", {"key": uuid4().hex, "expected_digest": row["digest"], "part": part, "explanation": explanation,
                                                     "basis": basis or NONE, "choice": choice, "reason": "Read the notice of the publisher", **data}, actor)


def because(statement, *observations):
    return {"statement": statement, "observations": list(observations)}


def part(aspect, *explanations, question=None):
    return {"aspect": aspect, "explanations": list(explanations), "open_question": question}


def refused(response, status, words=""):
    assert response.status_code == status, response.text
    assert words in response.text, response.text


def test_profile_shows_two_explanations_side_by_side_and_a_withdrawn_source_closes_its_part_until_someone_decides(api):
    d = Desk(api, "Coffee", "Filter coffee 250 g")
    panel = d.source("panel", "Seven of ten visitors carry the small bag home", "Visitors come before work")
    street = d.source("street", "Office managers order twenty small bags at once")
    bags, early, offices = d.seen(panel, days=3), d.seen(panel, 2, days=90), d.seen(street, days=None)
    question = "Who pays for the small bag: the drinker or the office?"
    row = accepted(d.write(part("who", because("Single drinkers buy for home", bags), because("Offices buy for their staff", offices), question=question),
                           part("situation", because("The purchase happens before work", early))))
    refused(d.strategy(row), 409, "not approved")
    accepted(d.approve(row))

    seen = d.read()["current"]
    assert (seen["id"], seen["revision"], seen["state"], seen["product"]["name"]) == (row["id"], 1, "approved", "Filter coffee 250 g")
    who, situation = seen["parts"]
    # Both explanations stand in one part, each with its own evidence, under the question that would tell them apart.
    assert (who["contested"], who["open_question"], situation["contested"]) == (True, question, False)
    assert [(e["statement"], e["observations"][0]["excerpt"], e["observations"][0]["source"]["document"]) for e in who["explanations"]] == [
        ("Single drinkers buy for home", "Seven of ten visitors carry the small bag home", "panel"),
        ("Offices buy for their staff", "Office managers order twenty small bags at once", "street")]
    # How old each source is: the day it was observed, and apart from it the day the document was filed.
    ages = [(o["age_days"], o["date_state"], o["source"]["filed_days"]) for p in seen["parts"] for e in p["explanations"] for o in e["observations"]]
    assert ages == [(3, "current", 0), (None, "undated", 0), (90, "stale", 0)]
    before = accepted(d.strategy(row))
    assert [p["aspect"] for p in before["parts"]] == ["who", "situation"] and before["withheld"] == []
    assert [e["statement"] for e in before["parts"][0]["explanations"]] == ["Single drinkers buy for home", "Offices buy for their staff"]

    change(api, d.owner, d.path, street, "withdrawn")
    who, situation = d.read()["current"]["parts"]
    assert (who["withheld"], situation["withheld"]) == (True, False)
    assert [(e["use"], e["awaiting_decision"]) for e in who["explanations"]] == [("evidence", False), (None, True)]
    assert {"observation_id": offices, "issue": "source_withdrawn"} in who["explanations"][1]["reasons"]
    # The whole part is kept back: handing over the surviving explanation alone would hide the contradiction.
    closed = accepted(d.strategy(row))
    assert [p["aspect"] for p in closed["parts"]] == ["situation"]
    assert [(w["part"], w["aspect"]) for w in closed["withheld"]] == [(0, "who")]
    assert "Office" not in str(closed["parts"]) and closed["basis_digest"] != before["basis_digest"]

    accepted(d.decide(row, 0, 1, "assumption"))
    opened = accepted(d.strategy(row))
    assert opened["withheld"] == [] and [e["use"] for e in opened["parts"][0]["explanations"]] == ["evidence", "assumption"]
    # As an assumption it carries no excerpt of the withdrawn source.
    assert opened["parts"][0]["explanations"][1]["observations"] == [] and opened["parts"][0]["open_question"] == question

    # The next source that falls asks again, and a dropped explanation is named, not silently gone.
    change(api, d.owner, d.path, panel, "disputed")
    refused(d.strategy(row), 409, "waits for a decision")
    accepted(d.decide(row, 0, 0, "drop"))
    last = accepted(d.strategy(row))
    assert [e["statement"] for e in last["parts"][0]["explanations"]] == ["Offices buy for their staff"]
    assert last["parts"][0]["dropped"] == ["Single drinkers buy for home"] and last["parts"][0]["contested"] is True
    assert [w["aspect"] for w in last["withheld"]] == ["situation"]


def test_what_a_profile_accepts(api):
    d = Desk(api, "Clinic", "Dental check-up", kind="service")
    other = revision(api, d.owner, d.path, "other-item", "product", {"name": "Toothbrush"})
    panel, brush = d.source("panel", "Patients book by phone"), d.source("brush", "Buyers ask for soft bristles", product=other)
    secret = d.source("notes", "Two patients named their fear", visibility="restricted")
    phone, bristles, hidden = d.seen(panel), d.seen(brush), d.seen(secret)
    good = part("situation", because("Booking happens in a break", phone))
    refused(d.write(part("who", because("Parents", phone), because("Workers", phone))), 422, "open question")
    refused(d.write(part("who", because("Parents", phone), because("Parents", phone), question="Who?")), 422)
    refused(d.write(part("who", because("Parents", phone, phone))), 422)
    refused(d.write(part("who", because("Parents"))), 422)
    refused(d.write(part("mood", because("Parents", phone))), 422)
    refused(d.write(), 422)
    refused(d.write(part("who", because("Parents", bristles))), 422, "another product")
    refused(d.write(part("who", because("Parents", str(uuid4())))), 404)
    # A profile is read by the whole team: the approver may not put a restricted excerpt into it, the editor does not learn that it exists.
    refused(d.write(part("barrier", because("Fear", hidden)), actor=d.owner), 422, "restricted")
    refused(d.write(part("barrier", because("Fear", hidden))), 404)
    refused(d.write(good, product_digest=NONE), 409)
    refused(d.write(good, product=d.market["id"], product_digest=d.market["digest"]), 422)

    body = d.body(good)
    first = d.post("", body, d.author)
    row = accepted(first)
    assert d.post("", body, d.author).json() == row
    refused(d.post("", body | {"name": "Others"}, d.author), 409)
    refused(d.write(good), 409, "newer revision")
    refused(d.write(good, revision=1, change_note=None), 422, "what changed")
    change(api, d.owner, d.path, panel, "withdrawn")
    refused(d.approve(row), 409, "no longer approved")
    refused(d.write(good, revision=1), 409, "no longer approved")
    assert d.post("", body, d.author).json() == row  # a lost answer is given again


def test_approval_and_decisions_need_a_second_person_and_the_exact_revision(api):
    d = Desk(api, "Gym", "Morning class", kind="service")
    survey = d.source("survey", "Members train before work")
    poll = d.source("poll", "Members ask for a shower")
    work, shower = d.seen(survey), d.seen(poll)
    parts = part("situation", because("They train on the way to work", work, shower)), part("need", because("They need a shower", shower))
    own = accepted(d.write(*parts, actor=d.owner))
    refused(d.approve(own), 409, "second person")
    second = d.join("GymSecond", "admin")
    refused(d.approve(own, d.author), 404)
    refused(d.approve(own, second, expected_digest=NONE), 409)
    key = uuid4().hex
    receipt = accepted(d.approve(own, second, key=key))
    assert d.approve(own, second, key=key).json() == receipt
    refused(d.approve(own, second), 409, "already approved")

    # A new draft replaces nothing before it is approved, and only the newest one can be approved.
    draft, newer = accepted(d.write(parts[0], revision=1)), accepted(d.write(*parts, revision=2))
    state = d.read()
    assert (state["current"]["id"], state["draft"]["id"], [r["revision"] for r in state["history"]]) == (own["id"], newer["id"], [3, 2, 1])
    refused(d.approve(draft, second), 409, "newer revision")
    accepted(d.strategy(own))
    refused(d.strategy(own, digest=NONE), 409)

    refused(d.decide(own, 1, 0, "drop", second), 409, "Nothing to decide")
    change(api, d.owner, d.path, poll, "withdrawn")
    refused(d.strategy(own), 409, "waits for a decision")
    refused(d.decide(own, 0, 0, "drop"), 409, "second person")
    refused(d.decide(own, 0, 0, "drop", d.author), 404)
    refused(d.decide(own, 0, 0, "drop", second, basis=NONE), 409, "Reload")
    refused(d.decide(own, 5, 0, "drop", second, basis=NONE), 422)
    refused(d.decide(own, 0, 0, "drop", second, reason=""), 422)
    key, basis = uuid4().hex, d.read()["current"]["parts"][0]["explanations"][0]["basis"]
    kept = accepted(d.decide(own, 0, 0, "assumption", second, key=key))
    assert d.decide(own, 0, 0, "assumption", second, key=key, basis=basis).json() == kept
    refused(d.decide(own, 0, 0, "drop", second), 409, "Nothing to decide")
    # The assumption covers the loss that was seen. When its other source falls too, the question is asked again.
    assert [p["aspect"] for p in accepted(d.strategy(own))["parts"]] == ["situation"]
    change(api, d.owner, d.path, survey, "withdrawn")
    refused(d.strategy(own), 409, "waits for a decision")
    refused(d.decide(own, 0, 0, "drop", second, basis=basis), 409, "Reload")
    for index in (0, 1):
        accepted(d.decide(own, index, 0, "drop", second))
    refused(d.strategy(own), 409, "Nothing is left")


def test_a_new_revision_names_the_questions_it_closes_and_replaces_the_old_basis(api):
    d = Desk(api, "Farm", "Orange box")
    panel = d.source("panel", "Buyers sort by size", "Buyers ask for a gift box")
    size, gift = d.seen(panel), d.seen(panel, 2)
    old = d.approved(part("need", because("They cook with it", size), because("They give it away", gift), question="Kitchen or gift?"))
    new = accepted(d.write(part("need", because("They give it away", gift)), revision=1))
    assert d.read()["draft"]["closed_questions"] == ["Kitchen or gift?"]
    accepted(d.approve(new))
    refused(d.strategy(old), 409, "newer revision")
    refused(d.decide(old, 0, 0, "drop"), 409)
    assert accepted(d.strategy(new))["profile"]["revision"] == 2
    # The product itself is part of the basis: a new revision of the product asks for a new profile.
    accepted(call(api, d.owner, d.path, "/revisions", subject="main-item", kind="product", expected_revision=1, visibility="public",
                  data={"name": "Orange box 5 kg"}))
    accepted(d.strategy(new))  # a draft changes nothing
    listed = accepted(api.get(d.path + "/revisions?kind=product", headers=d.owner["headers"]))
    product = next(r for r in listed if r["revision"] == 2)
    accepted(call(api, d.owner, d.path, f"/revisions/{product['id']}/events", expected_digest=product["digest"], expected_sequence=0,
                  state="approved", reason="New size"))
    refused(d.strategy(new), 409, "product")
    d.product = product
    moved = d.approved(part("need", because("They give it away", gift)), revision=2)  # observations about the earlier product revision still count
    assert accepted(d.strategy(moved))["product"]["name"] == "Orange box 5 kg"


def test_scope_and_roles(api):
    d = Desk(api, "Hotel", "Two-night stay", kind="service")
    seen = d.seen(d.source("panel", "Guests book two nights"))
    row = d.approved(part("need", because("A short rest", seen)))
    customer = d.path.split("/clients/")[1].split("/")[0]
    viewer, buyer, outsider = d.join("HotelViewer", "viewer"), d.join("HotelBuyer", "client_viewer", client_id=customer), account(api, "Elsewhere")
    reads = "", "/products/main-item", f"/{row['id']}/strategy-basis?digest={row['digest']}"
    for suffix in reads:
        assert api.get(d.icp + suffix, headers=viewer["headers"]).status_code == 200
        for actor in (buyer, outsider):
            assert api.get(d.icp + suffix, headers=actor["headers"]).status_code == 404
    good = part("need", because("A short rest", seen))
    for actor in (viewer, buyer, outsider):
        refused(d.write(good, revision=1, actor=actor), 404)
        refused(d.approve(row, actor), 404)
        refused(d.decide(row, 0, 0, "drop", actor), 404)
    # Another customer of the tenant, and another brand of the same customer.
    sister = f"{d.base}/clients/{customer}/brands/{create(api, d.base + '/brands', d.owner, {'client_id': customer, 'name': 'Hostel'})['id']}/icp"
    for place in (scope(api, d.owner, "Bakery").removesuffix("/knowledge") + "/icp", sister):
        assert accepted(api.get(place, headers=d.owner["headers"]))["products"] == []
        for suffix in reads[1:]:
            assert api.get(place + suffix, headers=d.owner["headers"]).status_code == 404
        d.icp, own = place, d.icp
        refused(d.write(good), 404)
        refused(d.approve(row), 404)
        refused(d.post(f"/{row['id']}/decisions", {"key": uuid4().hex, "expected_digest": row["digest"], "part": 0, "explanation": 0, "basis": NONE,
                                                   "choice": "drop", "reason": "Guess"}), 404)
        d.icp = own


def test_the_desk_offers_only_evidence_about_the_product_that_everyone_may_read(api):
    d = Desk(api, "Book", "Children book")
    other = revision(api, d.owner, d.path, "other-item", "product", {"name": "Atlas"})
    d.source("panel", "Parents buy on Sunday", "Parents ask for thick pages")
    d.source("atlas", "Schools order in June", product=other)
    d.source("draft", "Nobody checked this", approve=False)
    d.source("notes", "A named parent complained", visibility="restricted")
    # One sheet that also speaks about a product only the approvers may see is closed as a whole.
    secret = revision(api, d.owner, d.path, "secret-item", "product", {"name": "Unannounced"}, visibility="restricted")
    sheet = accepted(api.get(d.path + "/revisions/" + d.source("mixed", "Parents wait for spring")["id"], headers=d.owner["headers"]))["data"]
    sheet["entries"].append({"locator": "row 2", "excerpt": "Parents ask about the unannounced book",
                             "assertion": {**sheet["entries"][0]["assertion"], "placement": {**sheet["entries"][0]["assertion"]["placement"], "product": secret["id"]}}})
    revision(api, d.owner, d.path, "mixed-two", "source", sheet)
    gone = d.source("old", "Parents buy in shops")
    lost = d.seen(gone)
    change(api, d.owner, d.path, gone, "withdrawn")
    for actor in (d.owner, d.author):
        state = d.read(actor)
        assert sorted(e["excerpt"] for e in state["evidence"]) == ["Parents ask for thick pages", "Parents buy on Sunday", "Parents wait for spring"]
        assert [(o["id"], o["source"]["state"]) for o in state["observations"]] == [(lost, "withdrawn")]
        assert (state["current"], state["draft"], state["may_write"]) == (None, None, True)
    names = {p["subject"]: p["state"] for p in accepted(api.get(d.icp, headers=d.author["headers"]))["products"]}
    assert names == {"main-item": "none", "other-item": "none"}


@pytest.mark.parametrize("days, state", [(28, "current"), (30, "stale")])
def test_age_grows_with_time_alone(api, monkeypatch, days, state):
    if api.__class__.__name__ == "Client":
        pytest.skip("The clock of PostgreSQL is not replaced")
    d = Desk(api, "Tea", "Green tea")
    row = d.approved(part("need", because("A calm hour", d.seen(d.source("panel", "Buyers drink it at night"), days=1))))
    later = datetime.now(timezone.utc) + timedelta(days=days)
    monkeypatch.setattr("app.knowledge_store.Store.now", lambda store: later)
    (item,) = accepted(d.strategy(row))["parts"][0]["explanations"][0]["observations"]
    assert (item["age_days"], item["date_state"], item["source"]["filed_days"]) == (days + 1, state, days)


def test_restricted_sources_do_not_push_the_usable_ones_off_the_desk(api, monkeypatch):
    if api.__class__.__name__ == "Client":
        pytest.skip("The page size of a running server is not replaced")
    monkeypatch.setattr("app.icp_profile.SOURCES", 1)
    d = Desk(api, "Toy", "Wooden train")
    d.source("panel", "Parents buy before a birthday")
    d.source("notes", "A named parent complained", visibility="restricted")
    for actor in (d.author, d.owner):
        state = d.read(actor)
        assert ([e["excerpt"] for e in state["evidence"]], state["more"]) == (["Parents buy before a birthday"], False)


def test_a_source_that_ends_by_itself_closes_its_part_too(api, monkeypatch):
    if api.__class__.__name__ == "Client":
        pytest.skip("The clock of PostgreSQL is not replaced")
    d = Desk(api, "Soap", "Olive soap")
    row = d.approved(part("need", because("Dry hands", d.seen(d.source("panel", "Buyers ask for a mild soap")))))
    accepted(d.strategy(row))
    monkeypatch.setattr("app.knowledge_store.Store.now", lambda store: datetime(2099, 1, 1, tzinfo=timezone.utc))
    refused(d.strategy(row), 409, "waits for a decision")
    (line,) = d.read()["current"]["parts"][0]["explanations"]
    assert (line["awaiting_decision"], line["observations"][0]["source"]["state"]) == (True, "expired")
