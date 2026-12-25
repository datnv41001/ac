"""MKT-01: an observation carries the excerpt and the date of its source, and a conclusion is checked again when a source is withdrawn."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from agency_fixtures import account, create
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, call, revision, scope

PRIVATE = "Interview notes: buyers ask for delivery before 7 am"


def days_ago(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def source(api, actor, path, subject, lines, product="public", **terms):
    """An approved source with one entry per line, written through the knowledge commands."""
    item = revision(api, actor, path, subject + "-p", "product", {"name": "Item " + subject}, visibility=product)
    market = revision(api, actor, path, subject + "-m", "market", {"name": "Vietnam", "locales": ["vi-VN"]})
    place = dict(product=item["id"], variant=None, market=market["id"], locale="vi-VN", channel="web", region="HN")
    entries = [{"locator": f"row {n}", "excerpt": line,
                "assertion": dict(placement=place, category="description", wording="Matte surface", qualifiers=[])} for n, line in enumerate(lines, 1)]
    return revision(api, actor, path, subject, "source",
                    {"publisher": "Synthetic panel", "document": subject, "valid_until": "2099-01-01T00:00:00Z", "entries": entries}, **terms)


def change(api, actor, path, row, state):
    return accepted(call(api, actor, path, f"/revisions/{row['id']}/events", expected_digest=row["digest"], expected_sequence=1,
                         state=state, reason="Synthetic decision"))


def terms(row, locator="row 1", **data):
    return {"key": uuid4().hex, "source_revision": row["id"], "source_digest": row["digest"], "locator": locator,
            "observed_at": days_ago(3), "fresh_days": 30, **data}


def desk(path):
    return path.removesuffix("/knowledge") + "/market"


def observe(api, actor, path, row, locator="row 1", **data):
    return api.post(desk(path) + "/observations", headers=actor["headers"], json=terms(row, locator, **data))


def conclude(api, actor, path, statement, *observations, **data):
    return api.post(desk(path) + "/conclusions", headers=actor["headers"],
                    json={"key": uuid4().hex, "statement": statement, "observations": [o["id"] for o in observations], **data})


def listed(api, actor, path, name):
    return {item["id"]: item for item in accepted(api.get(f"{desk(path)}/{name}", headers=actor["headers"]))["items"]}


def test_observation_keeps_excerpt_and_date_and_the_conclusion_falls_with_its_source(api):
    owner = account(api, "MarketDesk")
    coffee = scope(api, owner, "Coffee roaster")
    panel = source(api, owner, coffee, "panel", ["Seven of ten visitors chose the small bag", "Visitors asked for a grind size"])
    street = source(api, owner, coffee, "street", ["Two shops nearby sell only large bags"])
    when = days_ago(3)
    small = accepted(observe(api, owner, coffee, panel, observed_at=when))
    grind = accepted(observe(api, owner, coffee, panel, "row 2", observed_at=days_ago(90)))
    shops = accepted(observe(api, owner, coffee, street, observed_at=None))

    seen = listed(api, owner, coffee, "observations")
    assert {key: item["excerpt"] for key, item in seen.items()} == {
        small["id"]: "Seven of ten visitors chose the small bag", grind["id"]: "Visitors asked for a grind size",
        shops["id"]: "Two shops nearby sell only large bags"}
    assert datetime.fromisoformat(seen[small["id"]]["observed_at"]) == datetime.fromisoformat(when)
    assert [seen[o["id"]]["date_state"] for o in (small, grind, shops)] == ["current", "stale", "undated"]
    assert seen[shops["id"]]["observed_at"] is None and seen[shops["id"]]["fresh_until"] is None
    assert seen[small["id"]]["source"]["revision_id"] == panel["id"] and seen[small["id"]]["source"]["state"] == "approved"
    # The date the document was filed stays apart: it is never shown as the date of the observation.
    filed = accepted(api.get(f"{coffee}/revisions/{street['id']}", headers=owner["headers"]))["created_at"]
    assert datetime.fromisoformat(seen[shops["id"]]["source"]["recorded_at"]) == datetime.fromisoformat(filed)

    firm = accepted(conclude(api, owner, coffee, "Lead with the small bag", small))
    aged = accepted(conclude(api, owner, coffee, "Print the grind size on the bag", small, grind))
    mixed = accepted(conclude(api, owner, coffee, "Nobody nearby offers a small bag", small, shops))
    other = accepted(conclude(api, owner, coffee, "Large bags are common nearby", shops))
    before = listed(api, owner, coffee, "conclusions")
    assert [before[c["id"]]["state"] for c in (firm, aged, mixed, other)] == ["supported", "needs_review", "needs_review", "needs_review"]
    assert before[aged["id"]]["reasons"] == [{"observation_id": grind["id"], "issue": "stale"}]
    assert before[mixed["id"]]["reasons"] == [{"observation_id": shops["id"], "issue": "undated"}]

    change(api, owner, coffee, panel, "withdrawn")
    after = listed(api, owner, coffee, "conclusions")
    assert [after[c["id"]]["state"] for c in (firm, aged, mixed, other)] == ["unsupported", "unsupported", "unsupported", "needs_review"]
    assert after[firm["id"]]["reasons"] == [{"observation_id": small["id"], "issue": "source_withdrawn"}]
    assert {r["issue"] for r in after[mixed["id"]]["reasons"]} == {"source_withdrawn", "undated"}
    # The statement and the pinned excerpt stay readable as history, marked with what happened to the source.
    assert after[firm["id"]]["statement"] == "Lead with the small bag"
    assert after[firm["id"]]["observations"][0]["excerpt"] == "Seven of ten visitors chose the small bag"
    assert conclude(api, owner, coffee, "Small bags again", small).status_code == 409
    assert conclude(api, owner, coffee, "Small bags again", shops, small).status_code == 409
    assert observe(api, owner, coffee, panel).status_code == 409


def test_a_replaced_or_disputed_source_also_ends_the_support(api):
    owner = account(api, "GymDesk")
    gym = scope(api, owner, "Fitness studio")
    survey = source(api, owner, gym, "survey", ["Members train mostly before work"])
    poll = source(api, owner, gym, "poll", ["Members ask for a rowing class"])
    first, second = [accepted(observe(api, owner, gym, row)) for row in (survey, poll)]
    early, rowing = accepted(conclude(api, owner, gym, "Open at six", first)), accepted(conclude(api, owner, gym, "Add a rowing class", second))
    data = accepted(api.get(f"{gym}/revisions/{survey['id']}", headers=owner["headers"]))["data"]
    data["entries"][0]["excerpt"] = "Members train mostly after work"
    newer = accepted(call(api, owner, gym, "/revisions", subject="survey", kind="source", expected_revision=1, visibility="public", data=data))
    assert listed(api, owner, gym, "conclusions")[early["id"]]["state"] == "supported"  # a draft replaces nothing
    assert observe(api, owner, gym, newer).status_code == 409  # a draft carries no observation
    accepted(call(api, owner, gym, f"/revisions/{newer['id']}/events", expected_digest=newer["digest"], expected_sequence=0,
                  state="approved", reason="New survey round"))
    change(api, owner, gym, poll, "disputed")
    rows = listed(api, owner, gym, "conclusions")
    assert [(rows[c["id"]]["state"], rows[c["id"]]["reasons"][0]["issue"]) for c in (early, rowing)] == [
        ("unsupported", "source_superseded"), ("unsupported", "source_disputed")]
    assert rows[early["id"]]["observations"][0]["excerpt"] == "Members train mostly before work"


def test_an_observation_must_match_the_pinned_source(api):
    owner = account(api, "ClinicDesk")
    clinic = scope(api, owner, "Dental clinic")
    panel = source(api, owner, clinic, "panel", ["Patients book by phone"])
    product = revision(api, owner, clinic, "chair", "product", {"name": "Chair"})
    assert observe(api, owner, clinic, panel, source_digest="0" * 64).status_code == 409
    assert observe(api, owner, clinic, panel, "row 9").status_code == 422
    assert observe(api, owner, clinic, product).status_code == 422
    # Nothing can be observed after the document that reports it was filed. The bound is the server's own filing time.
    filed = accepted(api.get(f"{clinic}/revisions/{panel['id']}", headers=owner["headers"]))["created_at"]
    later = (datetime.fromisoformat(filed) + timedelta(microseconds=1)).isoformat()
    assert observe(api, owner, clinic, panel, observed_at=later).status_code == 422
    # A time without an offset is ambiguous. A date written as a number would be read as seconds since 1970, and year 1 has no UTC form.
    for wrong in ("2026-01-02T08:00:00", "2026-01-02", 20260102, "20260102", "0001-01-01T00:00:00+14:00"):
        assert observe(api, owner, clinic, panel, observed_at=wrong).status_code == 422, wrong
    assert observe(api, owner, clinic, panel, fresh_days=0).status_code == 422
    assert observe(api, owner, clinic, panel, excerpt="Patients book online").status_code == 422
    # A date left out by mistake is refused; "unknown" is said with an explicit null.
    silent = terms(panel)
    del silent["observed_at"]
    assert api.post(desk(clinic) + "/observations", headers=owner["headers"], json=silent).status_code == 422
    assert listed(api, owner, clinic, "observations") == {}

    body = terms(panel, observed_at=filed)  # the last moment that is allowed
    first = observe(api, owner, clinic, panel, **body)
    kept = accepted(first)
    link = uuid4().hex
    said = accepted(conclude(api, owner, clinic, "Keep the phone line", kept, key=link))
    assert conclude(api, owner, clinic, "Twice the same", kept, kept).status_code == 422
    assert conclude(api, owner, clinic, "Nothing behind it").status_code == 422
    change(api, owner, clinic, panel, "withdrawn")
    # A lost response is answered again with the same record, also after the source fell; other content under the key is refused.
    assert observe(api, owner, clinic, panel, **body).json() == kept
    assert conclude(api, owner, clinic, "Keep the phone line", kept, key=link).json() == said
    assert observe(api, owner, clinic, panel, **{**body, "fresh_days": 31}).status_code == 409
    assert conclude(api, owner, clinic, "Close the phone line", kept, key=link).status_code == 409
    assert len(listed(api, owner, clinic, "observations")) == len(listed(api, owner, clinic, "conclusions")) == 1


def test_scope_roles_and_the_visibility_of_the_source(api):
    names = "HotelDesk", "Elsewhere", "HotelEditor", "HotelViewer", "HotelLeaver", "HotelBuyer"
    owner, outsider, editor, viewer, leaver, buyer = [account(api, name) for name in names]
    hotel, bakery = scope(api, owner, "Hotel"), scope(api, owner, "Bakery")
    base = "/api/tenants/" + owner["tenant"]
    for actor, role in ((editor, "editor"), (viewer, "viewer"), (leaver, "viewer")):
        invite_member(api, base, owner["headers"], actor["headers"], email=actor["email"], role=role)
    customer = hotel.split("/clients/")[1].split("/")[0]
    invite_member(api, base, owner["headers"], buyer["headers"], email=buyer["email"], role="client_viewer", client_id=customer)
    panel = source(api, owner, hotel, "panel", ["Guests book two nights"])
    notes = source(api, owner, hotel, "notes", [PRIVATE], visibility="restricted")
    seen = accepted(observe(api, editor, hotel, panel))
    secret = accepted(observe(api, owner, hotel, notes))
    said = accepted(conclude(api, editor, hotel, "Offer a two-night rate", seen))
    hidden = accepted(conclude(api, owner, hotel, "Deliver before seven", seen, secret))

    for actor in (outsider, buyer):
        for name in ("observations", "conclusions"):
            assert api.get(f"{desk(hotel)}/{name}", headers=actor["headers"]).status_code == 404
        assert observe(api, actor, hotel, panel).status_code == 404
        assert conclude(api, actor, hotel, "Taken from outside", seen).status_code == 404
    assert observe(api, viewer, hotel, panel).status_code == 404
    assert conclude(api, viewer, hotel, "A reader writes", seen).status_code == 404
    # Another customer of the tenant, and another brand of this customer: neither the source nor the observation can be used or read there.
    sister = f"{base}/clients/{customer}/brands/{create(api, base + '/brands', owner, {'client_id': customer, 'name': 'Hostel'})['id']}/knowledge"
    for place in (bakery, sister):
        assert observe(api, owner, place, panel).status_code == 404
        assert conclude(api, owner, place, "Borrowed evidence", seen).status_code == 404
        assert listed(api, owner, place, "observations") == listed(api, owner, place, "conclusions") == {}
    # A reader who left the company reads nothing any more.
    former = f"{base}/members/{leaver['id']}/client-scope"
    assert set(listed(api, leaver, hotel, "conclusions")) == {said["id"]}
    api.put(former, headers=owner["headers"], json={"client_id": customer}).raise_for_status()
    api.delete(former, headers=owner["headers"]).raise_for_status()
    assert api.get(desk(hotel) + "/conclusions", headers=leaver["headers"]).status_code == 404
    # A restricted source stays with the approvers, and so does everything that cites it.
    assert observe(api, editor, hotel, notes).status_code == 404
    assert conclude(api, editor, hotel, "Guess the notes", secret).status_code == 404
    assert conclude(api, editor, hotel, "Guess the notes", seen, secret).status_code == 404
    # An open document about an item that only the approvers may see is as closed as that item.
    launch = source(api, owner, hotel, "launch", ["Guests ask about the unannounced spa"], product="restricted")
    assert observe(api, editor, hotel, launch).status_code == 404
    accepted(observe(api, owner, hotel, launch))
    for actor in (editor, viewer):
        assert set(listed(api, actor, hotel, "observations")) == {seen["id"]}
        assert set(listed(api, actor, hotel, "conclusions")) == {said["id"]}
        assert PRIVATE not in api.get(desk(hotel) + "/conclusions", headers=actor["headers"]).text
    assert set(listed(api, owner, hotel, "conclusions")) == {said["id"], hidden["id"]}


def test_a_long_list_says_that_more_remains(api):
    owner = account(api, "FarmDesk")
    farm = scope(api, owner, "Orchard")
    panel = source(api, owner, farm, "panel", ["Buyers sort by size", "Buyers sort by colour", "Buyers sort by price"])
    made = [accepted(observe(api, owner, farm, panel, f"row {n}"))["id"] for n in (1, 2, 3)]
    pages = [accepted(api.get(f"{desk(farm)}/observations?limit=2&offset={start}", headers=owner["headers"])) for start in (0, 2)]
    assert [len(page["items"]) for page in pages] == [2, 1] and [page["more"] for page in pages] == [True, False]
    assert accepted(api.get(f"{desk(farm)}/observations?limit=3", headers=owner["headers"]))["more"] is False
    assert sorted(item["id"] for page in pages for item in page["items"]) == sorted(made)


def test_time_alone_ages_an_observation_and_expires_its_source(api, monkeypatch):
    owner = account(api, "BookDesk")
    shop = scope(api, owner, "Book shop")
    panel = source(api, owner, shop, "panel", ["Readers buy on Sunday"])
    seen = accepted(observe(api, owner, shop, panel, observed_at=days_ago(3), fresh_days=30))
    accepted(conclude(api, owner, shop, "Open on Sunday", seen))

    def on(moment):
        monkeypatch.setattr("app.knowledge_store.Store.now", lambda store: moment)
        (item,) = listed(api, owner, shop, "conclusions").values()
        return item["state"], [reason["issue"] for reason in item["reasons"]]

    end = datetime.fromisoformat(seen["observed_at"]) + timedelta(days=30)
    assert on(end - timedelta(microseconds=1)) == ("supported", [])
    assert on(end) == ("needs_review", ["stale"])
    assert on(datetime(2099, 1, 1, tzinfo=timezone.utc)) == ("unsupported", ["source_expired", "stale"])
