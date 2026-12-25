"""SAA-03: one person who belongs to two workspaces switches between them inside one session, as the workspace menu does.

The session belongs to the person: GET /api/me offers the workspaces and every later path names the chosen one. The person holds
rights in both, so each refusal below comes from the owner of the brand or source, not from a missing membership."""

from uuid import uuid4

import pytest

from agency_fixtures import account, create
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, call, revision, scope

TEXTILE = dict(brand="Linen house", product="Linen sheet", publisher="Textile laboratory", fact="Washable at 60 degrees")
DENTAL = dict(brand="Dental clinic", product="Whitening visit", publisher="Clinic protocol board", fact="One visit takes 45 minutes")


def source_data(api, actor, path, facts):
    product = revision(api, actor, path, "offer", "product", {"name": facts["product"], "sku": "S-1"})
    market = revision(api, actor, path, "vn", "market", {"name": "Vietnam", "locales": ["vi-VN"]})
    placement = dict(product=product["id"], variant=None, market=market["id"], locale="vi-VN", channel="web", region="HN")
    assertion = dict(placement=placement, category="description", wording=facts["fact"], qualifiers=[])
    return dict(publisher=facts["publisher"], document="Fact sheet", valid_until="2099-01-01T00:00:00Z",
                entries=[dict(locator="row 1", excerpt=facts["fact"], assertion=assertion)])


def get(api, person, url):
    response = api.get(url, headers=person["headers"])
    assert response.status_code == 200, (url, response.text)
    return response.json()


def switch(api, person, tenant):
    """Choose a workspace the way the menu does, then load its brands and the sources of every brand."""
    [choice] = [m for m in get(api, person, "/api/me")["tenants"] if m["tenant_id"] == tenant]
    base = "/api/tenants/" + tenant
    seen = {"role": choice["role"], "clients": {c["id"] for c in get(api, person, base + "/clients")}, "brands": {}, "sources": {}}
    for brand in get(api, person, base + "/brands"):
        assert brand["tenant_id"] == tenant
        seen["brands"][brand["id"]] = brand["name"]
        path = f"{base}/clients/{brand['client_id']}/brands/{brand['id']}/knowledge"
        for row in get(api, person, path + "/revisions?kind=source"):
            seen["sources"][row["id"]] = get(api, person, f"{path}/revisions/{row['id']}")["data"]["publisher"]
    return seen


def current_session(api, person):
    [sid] = [s["id"] for s in get(api, person, "/api/me/sessions") if s["current"]]
    return sid


@pytest.fixture
def two(api):
    """The person owns a textile workspace and is an editor in the dental workspace of somebody else."""
    person, host = account(api, "TextileOwn"), account(api, "DentalAgency")
    invite_member(api, "/api/tenants/" + host["tenant"], host["headers"], person["headers"], email=person["email"], role="editor")
    sides = []
    for owner, facts in ((person, TEXTILE), (host, DENTAL)):
        path = scope(api, owner, facts["brand"])
        data = source_data(api, owner, path, facts)
        row = revision(api, owner, path, "fact-sheet", "source", data, approve=False)
        sides.append(dict(tenant=owner["tenant"], path=path, client=path.split("/")[5], brand=path.split("/")[7], source=row, data=data, facts=facts))
    return person, host, *sides


def test_switch_changes_sources_and_brands_to_the_right_owner_in_one_session(api, two):
    person, host, own, other = two
    session = current_session(api, person)
    for side, role in ((own, "owner"), (other, "editor"), (own, "owner"), (other, "editor")):
        assert switch(api, person, side["tenant"]) == {
            "role": role, "clients": {side["client"]}, "brands": {side["brand"]: side["facts"]["brand"]},
            "sources": {side["source"]["id"]: side["facts"]["publisher"]}}
    assert current_session(api, person) == session
    # The owner of the second workspace gains nothing in the first one.
    assert [m["tenant_id"] for m in get(api, host, "/api/me")["tenants"]] == [other["tenant"]]
    for url in ("/api/tenants/" + own["tenant"] + "/brands", own["path"] + "/revisions/" + own["source"]["id"]):
        assert api.get(url, headers=host["headers"]).status_code == 404


def test_after_the_switch_nothing_of_the_previous_workspace_opens_or_can_be_used(api, two):
    person, _, own, other = two
    for here, there in ((own, other), (other, own)):
        before = switch(api, person, there["tenant"])
        base = "/api/tenants/" + here["tenant"]
        foreign = f"{base}/clients/{there['client']}/brands/{there['brand']}/knowledge"
        mixed = f"{base}/clients/{here['client']}/brands/{there['brand']}/knowledge"
        stray = f"{here['path']}/revisions/{there['source']['id']}"
        for url in (foreign + "/revisions?kind=source", mixed + "/revisions?kind=source", stray, stray + "/events", stray + "/impact"):
            assert api.get(url, headers=person["headers"]).status_code == 404, url
        # The refusal does not tell that the source exists elsewhere.
        unknown = api.get(f"{here['path']}/revisions/{uuid4()}", headers=person["headers"])
        refused = api.get(stray, headers=person["headers"])
        assert (refused.status_code, refused.json()) == (unknown.status_code, unknown.json())
        for url, body in ((base + "/brands", {"client_id": there["client"], "name": "Misfiled"}),
                          (base + "/campaigns", {"brand_id": there["brand"], "name": "Misfiled", "brief": "Synthetic brief text", "objective": "Must not start"})):
            assert api.post(url, headers=person["headers"], json=body).status_code == 404, url
        draft = dict(subject="stray", kind="guidelines", expected_revision=0, visibility="internal", data={"guidance": "Misfiled"})
        for path in (foreign, mixed):
            assert call(api, person, path, "/revisions", **draft).status_code == 404, path
        # A source may not rest on the product and market of the other workspace either.
        borrowed = call(api, person, here["path"], "/revisions", subject="borrowed", kind="source", expected_revision=0, visibility="public", data=there["data"])
        assert borrowed.status_code == 404, borrowed.text
        assert switch(api, person, there["tenant"]) == before


def test_work_and_rights_follow_the_chosen_workspace(api, two):
    person, host, own, other = two
    # The same request key in both workspaces makes two records, and each replays its own answer.
    body = dict(key=uuid4().hex, subject="tone", kind="guidelines", expected_revision=0, visibility="internal", data={"guidance": "Short sentences"})
    rows = [accepted(call(api, person, side["path"], "/revisions", **body)) for side in (own, other)]
    assert rows[0]["id"] != rows[1]["id"]
    assert [accepted(call(api, person, side["path"], "/revisions", **body)) for side in (own, other)] == rows
    # A restricted source is for approvers: the person reads the own one, not the one where the person is an editor.
    private = [revision(api, actor, side["path"], "supplier-terms", "source", side["data"], visibility="restricted", approve=False)["id"]
               for actor, side in ((person, own), (host, other))]
    assert private[0] in switch(api, person, own["tenant"])["sources"]
    assert private[1] not in switch(api, person, other["tenant"])["sources"]
    assert private[1] in switch(api, host, other["tenant"])["sources"]
    assert api.get(f"{other['path']}/revisions/{private[1]}", headers=person["headers"]).status_code == 404
    # An owner approves in the own workspace; the same person is an editor in the other one and may not,
    # nor may the right of the own workspace be used on a source of the other one.
    verdict = dict(expected_sequence=0, state="approved", reason="Compared with the fact sheet")
    lent = call(api, person, own["path"], f"/revisions/{other['source']['id']}/events", expected_digest=other["source"]["digest"], **verdict)
    assert lent.status_code == 404
    codes = []
    for side in (own, other):
        event = f"/revisions/{side['source']['id']}/events"
        codes.append(call(api, person, side["path"], event, expected_digest=side["source"]["digest"], **verdict).status_code)
    assert codes == [200, 404]
    assert [get(api, person, f"{side['path']}/revisions/{side['source']['id']}")["state"] for side in (own, other)] == ["approved", "draft"]
    stale = call(api, person, own["path"], f"/revisions/{own['source']['id']}/events", expected_digest=own["source"]["digest"], **verdict)
    assert stale.status_code == 409
    # A brand made after the switch belongs to the chosen workspace, and only its trace names it.
    made = create(api, f"/api/tenants/{other['tenant']}/brands", person, {"client_id": other["client"], "name": "Clinic for children"})
    assert made["id"] in switch(api, person, other["tenant"])["brands"]
    assert made["id"] not in switch(api, person, own["tenant"])["brands"]
    traces = [{e["subject_id"] for e in get(api, reader, f"/api/tenants/{side['tenant']}/audit")} for reader, side in ((host, other), (person, own))]
    assert made["id"] in traces[0] and made["id"] not in traces[1]
    # The journal is for approvers too: the editor may not open it in the other workspace.
    assert api.get(f"/api/tenants/{other['tenant']}/audit", headers=person["headers"]).status_code == 404


def test_a_client_reader_switches_and_a_withdrawn_workspace_leaves_the_open_session(api, two):
    _, host, _, other = two
    reader = account(api, "Bakery")
    bakery = scope(api, reader, "Bakery")
    base = "/api/tenants/" + other["tenant"]
    neighbour = scope(api, host, "Second customer").split("/")[5]
    invite_member(api, base, host["headers"], reader["headers"], email=reader["email"], role="client_viewer", client_id=other["client"])
    session, home = current_session(api, reader), switch(api, reader, reader["tenant"])
    assert home["role"] == "owner" and set(home["brands"]) == {bakery.split("/")[7]}
    # As a customer the reader sees the own customer record alone: no neighbour, no internal brand record, no source.
    assert switch(api, reader, other["tenant"]) == {"role": "client_viewer", "clients": {other["client"]}, "brands": {}, "sources": {}}
    assert neighbour in switch(api, host, other["tenant"])["clients"]
    assert api.get(other["path"] + "/revisions?kind=source", headers=reader["headers"]).status_code == 404
    assert api.delete(f"{base}/members/{reader['id']}/client-scope", headers=host["headers"]).status_code == 204
    assert [m["tenant_id"] for m in get(api, reader, "/api/me")["tenants"]] == [reader["tenant"]]
    assert api.get(base + "/clients", headers=reader["headers"]).status_code == 404
    assert switch(api, reader, reader["tenant"]) == home and current_session(api, reader) == session
