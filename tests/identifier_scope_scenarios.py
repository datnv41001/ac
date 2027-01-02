"""Short scenarios for the scope sweep: routes that no other test calls with success. Each is written as an ordinary test of one organisation;
tests/twin_sweep.py runs it as twins and adds the questions."""

from uuid import uuid4

import test_brand_memory as memory
import test_contracts as contracts
import test_influence_execution as influence
from agency_fixtures import account, create
from c3_task_fixtures import INTENT
from knowledge_fixtures import accepted, bundle, revision, scope
from test_quarter_strategy import LAB, Desk
from test_review_lifecycle import delivery  # noqa: F401


def reads(api, agency):
    owner, base, ((_, data), _) = agency
    client, campaign, brand = (next(iter(data[name])) for name in ("clients", "campaigns", "brands"))
    campaign = accepted(api.get(base + "/campaigns", headers=owner["headers"]))[0]
    brand, campaign = campaign["brand_id"], campaign["id"]
    client = next(row["client_id"] for row in accepted(api.get(base + "/brands", headers=owner["headers"])) if row["id"] == brand)
    shelf = base + f"/clients/{client}/brands/{brand}"
    for path in ("", "/tasks", "/business-desk/access", "/business-desk/grants"):
        accepted(api.get(base + f"/campaigns/{campaign}{path}", headers=owner["headers"]))
    accepted(api.post(base + f"/campaigns/{campaign}/execution-lab/replay", headers=owner["headers"]))
    for path in ("/operations", "/owner-overview", "/reviews", f"/workforce/registry/{campaign}"):
        accepted(api.get(base + path, headers=owner["headers"]))
    for path in ("/owner-overview", "/revision-rounds", "/translation-queue"):
        accepted(api.get(base + path, headers=owner["headers"], params={"client_id": client}))
    for path, chosen in (("/brief-options", {"slot": "product"}), ("/marketing/choices", {"kind": "brief"})):
        accepted(api.get(shelf + "/business-workspace" + path, headers=owner["headers"], params=chosen))
    for path in ("/icp", "/knowledge/claim-desk/qualifications"):
        accepted(api.get(shelf + path, headers=owner["headers"]))
    for path in ("/catalog/dictionary", "/catalog/items"):
        accepted(api.get(shelf + path, headers=owner["headers"], params={"kind": "product"}))


def invitations(api, agency):
    owner, base, ((reader, data), _) = agency
    client = sorted(data["clients"])[0]
    brands = {row["id"]: row["client_id"] for row in accepted(api.get(base + "/brands", headers=owner["headers"]))}
    campaign = next(row for row in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if brands[row["brand_id"]] == client)
    for right in ({"brand_id": campaign["brand_id"]}, {"brand_id": campaign["brand_id"], "campaign_id": campaign["id"]}):
        sent = accepted(api.post(base + "/invitations", headers=owner["headers"], json={
            "email": f"guest-{uuid4().hex}@example.com", "role": "client_viewer", "client_id": client} | right))
        accepted(api.put(base + f"/members/{reader['id']}/review-rights", headers=owner["headers"], json={"can_comment": True, "can_decide": False} | right))
    sent = accepted(api.post(base + f"/invitations/{sent['id']}/resend", headers=owner["headers"]))
    assert api.delete(base + f"/invitations/{sent['id']}", headers=owner["headers"]).status_code in (200, 204)


def receipts_of_a_shelf(api):
    """A card of the catalogue, read again through the key of the command that made it."""
    owner = account(api, "ShelfOwner")
    shelf, key = scope(api, owner, "Tiles").removesuffix("/knowledge") + "/catalog", uuid4().hex
    accepted(api.post(shelf + "/items", headers=owner["headers"], json={
        "key": key, "kind": "product", "code": "BL-37", "expected_revision": 0, "visibility": "internal", "data": {"name": "Blue tile"}}))
    accepted(api.get(shelf + "/commands/" + key, headers=owner["headers"]))


def commerce(api, agency):
    """One contract, one service, one quote, each opened by its own address."""
    owner, base, ((contact, data), _) = agency
    client = next(iter(data["clients"]))
    order = contracts.signed_sow(api, base, owner, contact, client)
    contract = create(api, base + contracts.CONTRACTS, owner, contracts.contract_body(order["id"]))
    accepted(api.get(f"{base}{contracts.CONTRACTS}/{contract['id']}", headers=owner["headers"]))
    accepted(api.post(base + f"/deliverables/{sorted(data['deliverables'])[0]}/assessment", headers=owner["headers"]))


def outreach(api, agency):
    """A brief for a brand, and the results of one prospect of it."""
    owner, base, ((contact, data), _) = agency
    client = next(iter(data["clients"]))
    brand = next(row["id"] for row in accepted(api.get(base + "/brands", headers=owner["headers"])) if row["client_id"] == client)
    create(api, base + influence.PATH, owner, {"client_id": client, "brand_id": brand, "title": "Brand launch", "request_key": influence.key("brief")})
    path, brief = influence.handed(api, base, owner, owner, contact, client)
    root = f"{path}/{brief['id']}"
    person = create(api, root + "/prospects", owner, influence.prospect())
    create(api, root + "/outcomes", owner, influence.outcome(prospect_id=person["id"]))
    accepted(api.get(root + "/outcomes", headers=owner["headers"], params={"prospect_id": person["id"]}))


def lessons(api):
    """A lesson corrected with the campaign that taught it, and with the source that proves it."""
    owner = account(api, "LessonOwner")
    path = scope(api, owner, "Roaster")
    taught = memory.campaign(api, owner, path, "Spring launch")
    source = bundle(api, owner, path)[2]
    item = accepted(memory.write(api, owner, path))
    accepted(memory.correct(api, owner, path, item, "Show the grind size", learned_in=taught["id"]))
    proved = {"type": "knowledge", "revision_id": source["id"], "digest": source["digest"]}
    item = accepted(memory.write(api, owner, path, "The box holds ten", source=proved))
    accepted(memory.correct(api, owner, path, item, "The box holds ten pieces", source=proved))


def quarter(api, agency):
    """A strategy of a quarter that serves an approved customer profile."""
    desk = Desk(api, agency)
    profile = revision(api, desk.owner, desk.path.removesuffix("/quarter-strategies") + "/knowledge", "schools", "icp",
                       {"name": "Schools", "description": "Teachers who buy for a laboratory", "basis": "hypothesis"})
    accepted(desk.propose(desk.owner, LAB, audience=profile["id"]))


def commission(api, agency):
    """The contact of a client says what the task is."""
    owner, base, ((contact, data), _) = agency
    brief = create(api, base + "/workforce/briefs", owner, {"campaign_id": sorted(data["campaigns"])[0], "recipient_id": contact["id"], "title": "What do we make?"})
    accepted(api.put(base + f"/workforce/briefs/{brief['id']}/task-submission", headers=contact["headers"], json=INTENT))


def opened_list(api, delivery):  # noqa: F811
    """The list of shared work, read on from one record of it."""
    owner, base, *_, share, _ = delivery
    accepted(api.get(base + "/reviews", headers=owner["headers"], params={"cursor": share()["id"]}))
