"""MKT-07 · Content & Editorial: «Editor sửa lời. QA và Sales lần được từng claim về revision.»

An editor corrects the text, an independent approver approves the revision, and the Sales recipient of the campaign traces every
claim of it to the exact claim revision, the same one the QA report names. The ids and digests Sales reads are compared with what the
knowledge API and the QA report return for the same revisions, never with values of the fixture.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app import c3_marketing, registry
from app.knowledge_contracts import price_wording
from app.models import Deliverable
from app.workforce_models import WorkforceRun
from agency_fixtures import account, create
from c3_fixtures import capture, prepared, withdraw
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, revision
from test_c3_authority import doc_and_decision, run_workers, setup_pool
from test_claim_desk import reader
from test_registry import PG, pool as registry_pool
from test_workforce import DATA, workforce as workforce_fixture

workforce = workforce_fixture
pool = registry_pool


def priced(amount, unit, moq):
    price = dict(amount_minor=amount, currency="VND", unit=unit, basis_quantity="1", moq=moq, tier_min=moq, tier_max=None, tax="included", conditions=[])
    return {"wording": price_wording(price), "category": "price", "price": price, "quantity": moq, "qualifiers": []}


INTERIOR = {"facts": [{"wording": "Matte surface", "qualifiers": ["Indoor use only"]}, priced(210000, "m²", "50")]}
COFFEE = {
    "company": "Nhà rang Đồi Gió", "brand": "Cà phê Đồi Gió", "product": "Cà phê hạt rang mộc", "sku": "CF-1", "audience": "Quán cà phê độc lập",
    "objective": "Tăng yêu cầu gửi mẫu thử", "facts": [{"wording": "Hạt rang mộc", "qualifiers": ["Đóng túi trong ngày rang"]}, priced(185000, "kg", "20")],
}


@pytest.fixture(params=[INTERIOR, COFFEE], ids=["interior", "coffee"])
def lab(api, workforce, monkeypatch, request):
    """SQLite has no registry publisher: only the worker's association of run and document is seeded, everything else is the API."""
    owner, buyer, other, base, root, scope, engine, brief = workforce
    if engine.dialect.name != "sqlite":
        pytest.skip("test_published_claim_sheet runs the real registry worker on PostgreSQL")
    approved = {"workflow": c3_marketing.LANDING, "manifest_digest": "e" * 64}
    monkeypatch.setattr(registry, "pin", lambda *args: approved)
    accepted(api.put(root + "/briefs/" + brief["id"] + "/submission", headers=buyer["headers"], json=DATA))
    data = prepared(api, owner, base, scope.client, scope.brand, scope.campaign, brief["id"], case=request.param)
    snap = capture(api, owner, data)
    editor = reader(api, owner, "editor")
    with Session(engine) as db:
        doc = Deliverable(tenant_id=owner["tenant"], campaign_id=scope.campaign, title="Draft", content={}, created_by=editor["id"])
        db.add(doc)
        db.flush()
        did = doc.id
        db.add(WorkforceRun(
            tenant_id=owner["tenant"], client_id=scope.client, brand_id=scope.brand, campaign_id=scope.campaign, brief_id=brief["id"],
            deliverable_id=did, plan=[], budget_microusd=0,
            knowledge={"title": "Draft", "registry": approved, "c3_projection": snap["projection"], "sources": {}, "c3_manifest": {"id": snap["id"], "digest": snap["digest"]}}))
        db.commit()
    return Desk(api, owner, editor, base, scope.campaign, did, data, snap), buyer, other


class Desk:
    """The steps the staff take, each through the API."""

    def __init__(self, api, owner, editor, base, campaign, did, data, snap):
        self.api, self.owner, self.editor, self.base, self.did, self.data, self.snap = api, owner, editor, base, did, data, snap
        self.doc, self.campaign = base + "/deliverables/" + did, base + "/campaigns/" + campaign
        self.sheets = self.campaign + "/claim-sheets"
        self.facts = snap["projection"]["facts"]
        self.layout = "Căn cứ tham khảo: " + self.facts[0]["id"]  # a line of the template, no claim
        self.body = "\n".join([*(c3_marketing.fact_line(f) for f in self.facts), self.layout])

    def edit(self, text):
        accepted(self.api.patch(self.doc + "/draft", headers=self.editor["headers"], json={"title": self.snap["projection"]["product"], "client_preview": text}))
        doc = accepted(self.api.post(self.doc + "/submit", headers=self.editor["headers"]))
        return {"expected_qa_revision": doc["qa_revision"], "expected_content_digest": doc["qa_evidence"]["content_digest"]}

    def review(self, terms):
        return self.api.post(self.doc + "/review", headers=self.owner["headers"], json=terms | {"decision": "approved", "note": "Examined this revision"})

    def issue(self, terms, who=None, path=None, **changes):
        body = {"key": uuid4().hex, "deliverable_id": self.did, **terms} | changes
        return self.api.post(path or self.sheets, headers=(who or self.owner)["headers"], json=body)

    def grant(self, who, path=None, enabled=True, revision=0, role="sales_recipient"):
        return accepted(self.api.post((path or self.campaign) + "/business-desk/grants", headers=self.owner["headers"], json={
            "key": uuid4().hex, "subject": who["id"], "role": role, "enabled": enabled, "expected_revision": revision}))

    def sales(self):
        who = reader(self.api, self.owner, "viewer")
        self.grant(who)
        return who

    def get(self, who, suffix="", path=None):
        return self.api.get((path or self.sheets) + suffix, headers=who["headers"])

    def record(self, rid):
        """A revision as the approver opens it in the knowledge store."""
        return accepted(self.api.get(self.data["path"] + "/revisions/" + rid, headers=self.owner["headers"]))

    def opened(self, who, rid):
        """A claim as staff open it on the claim desk."""
        return accepted(self.api.get(self.data["path"] + "/claim-desk/" + rid, headers=who["headers"]))


def walk(desk):
    """Correct the text, approve it, hand it to Sales and trace every claim. Returns the Sales member, the terms and the sheet."""
    sales = desk.sales()
    wrong = desk.edit(desk.body + "\nGiảm giá 25% cho mọi đơn.")
    assert desk.review(wrong).status_code == 409
    assert desk.issue(wrong).status_code == 409 and accepted(desk.get(sales)) == []
    terms = desk.edit(desk.body)
    assert desk.issue(wrong).status_code == 412
    refused = desk.issue(terms)  # corrected, not approved yet
    assert refused.status_code == 409 and "approved by independent QA" in refused.text
    accepted(desk.review(terms))
    # the same words under another revision number are not the revision the approver names
    assert desk.issue(terms, expected_qa_revision=terms["expected_qa_revision"] - 1).status_code == 412
    issued = accepted(desk.issue(terms))
    assert [(r["id"], r["status"], r["qa_revision"]) for r in accepted(desk.get(sales))] == [(issued["id"], "current", terms["expected_qa_revision"])]
    response = desk.get(sales, "/" + issued["id"])
    sheet = accepted(response)
    assert (sheet["status"], sheet["content_digest"], sheet["approved_by"]) == ("current", terms["expected_content_digest"], desk.owner["id"])
    # nothing of the approved text is missing: each line is a claim or is named as a line without a claim
    lines = [c["text"] for c in sheet["claims"] if c["field"] == "client_preview"] + sheet["other_lines"]
    assert sorted(lines) == sorted(desk.body.splitlines()) and sheet["other_lines"] == [desk.layout]
    qa = accepted(desk.api.get(desk.doc + "/content-evidence", headers=desk.owner["headers"]))["references"]
    traced = [e for c in sheet["claims"] for e in c["evidence"] if e["claim"]]
    assert [e["claim"]["wording"] for e in traced] == [f["wording"] for f in desk.facts]
    assert [e["claim"]["qualifiers"] for e in traced] == [f["qualifiers"] for f in desk.facts]
    for entry in traced:
        # Sales and QA stand on the same claim revision; from there the approver reaches the source revision
        opened, reference = desk.opened(sales, entry["claim"]["id"]), qa[entry["handle"]]
        claim, source = opened["claim"], desk.record(reference["source_revision"])
        assert (reference["claim_revision"], reference["source_digest"]) == (claim["id"], source["digest"])
        assert [entry["claim"][k] for k in ("id", "kind", "revision", "digest")] == [claim[k] for k in ("id", "kind", "revision", "digest")]
        assert opened["public_wording"]["wording"] == entry["claim"]["wording"] and entry["in_force"]
        assert desk.opened(desk.owner, claim["id"])["evidence"]["source"]["id"] == source["id"]
        # as on the claim desk, no handle of a restricted source reaches staff without approval rights
        assert entry["source"] == {"kind": "source", "revision": source["revision"], "restricted": True}
        assert source["id"] not in response.text and source["digest"] not in response.text
    title = next(c for c in sheet["claims"] if c["field"] == "title")
    product = desk.record(qa["PRODUCT"]["source_revision"])
    assert title["text"] == product["data"]["name"] and title["evidence"] == [{
        "handle": "PRODUCT", "claim": None, "in_force": True,
        "source": {"id": product["id"], "kind": "product", "revision": product["revision"], "digest": product["digest"], "restricted": False}}]
    assert "PRIVATE_SYNTHETIC" not in response.text and "private locator" not in response.text
    return sales, terms, sheet


def withdrawn_source(desk, sales, sheet, terms):
    """The trace stays, its claim is marked as no longer in force, and the text cannot be handed over again."""
    accepted(withdraw(desk.api, desk.owner, desk.data))
    withdrawn = accepted(desk.api.get(desk.doc + "/content-evidence", headers=desk.owner["headers"]))["references"]
    withdrawn = next(h for h, r in withdrawn.items() if r["source_revision"] == desk.data["sources"][0]["id"])
    after = accepted(desk.get(sales, "/" + sheet["id"]))
    assert [(e["handle"] == withdrawn, e["in_force"]) for c in after["claims"] for e in c["evidence"] if e["claim"]] == [(True, False), (False, True)]
    assert desk.issue(terms).status_code == 409


def test_sales_traces_every_claim_of_the_approved_text_to_its_revision(lab):
    desk, _, _ = lab
    sales, terms, sheet = walk(desk)
    key = uuid4().hex
    first = accepted(desk.issue(terms, key=key))
    assert first["id"] != sheet["id"]
    # the text goes to the customer and is edited again: the sheet of the published revision stays readable and says so
    expiry = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    shared = accepted(desk.api.post(desk.doc + "/share", headers=desk.owner["headers"], json=terms | {"expires_at": expiry}))
    published = accepted(desk.issue(terms))
    assert (published["status"], published["content_digest"]) == ("current", shared["digest"])
    later = desk.edit(desk.body.splitlines()[0])
    old = accepted(desk.get(sales, "/" + sheet["id"]))
    assert old["status"] == "superseded" and old["claims"] == sheet["claims"]
    assert desk.issue(terms).status_code == 412
    assert accepted(desk.issue(terms, key=key))["id"] == first["id"]  # a replay is answered from the record
    assert desk.issue(later, key=key).status_code == 409
    accepted(desk.review(later))
    newest = accepted(desk.issue(later))
    rows = accepted(desk.get(sales))
    assert rows[0]["id"] == newest["id"] and [r["status"] for r in rows] == ["current"] + ["superseded"] * 3
    withdrawn_source(desk, sales, sheet, later)


def test_a_paraphrase_leads_to_the_claim_a_qualified_reviewer_chose(lab):
    desk, _, _ = lab
    sales, qa, fact = desk.sales(), reader(desk.api, desk.owner, "admin"), desk.facts[0]
    mandate = revision(desk.api, desk.owner, desk.data["path"], "content-mandate", "qualification", {
        "approver_id": qa["id"], "category": "unclassified", "basis": "Synthetic product reviewer", "valid_until": "2099-01-01T00:00:00Z"}, visibility="restricted")
    copy = f"[{fact['id']}] Our own words for this sample — {fact['qualifiers'][0]}"
    terms = desk.edit(copy)
    report = accepted(desk.api.get(desk.doc + "/content-evidence", headers=qa["headers"]))
    row = next(r for r in report["statements"] if r["outcome"] == "unresolved")
    assert desk.issue(terms).status_code == 409
    accepted(desk.api.post(desk.doc + "/content-evidence/resolutions", headers=qa["headers"], json=terms | {
        "handle": fact["id"], "statement_id": row["id"], "qualification_revision": mandate["id"], "reason": "Compared the paraphrase with the signed declaration."}))
    accepted(desk.review(terms))
    sheet = accepted(desk.get(sales, "/" + accepted(desk.issue(terms))["id"]))
    line = next(c for c in sheet["claims"] if c["field"] == "client_preview")
    assert (line["text"], line["outcome"]) == (copy, "reviewed")
    claim = line["evidence"][0]["claim"]
    assert (claim["wording"], claim["qualifiers"]) == (fact["wording"], fact["qualifiers"])
    assert claim["digest"] == desk.opened(sales, claim["id"])["claim"]["digest"]


def refusals(desk, sales, terms, sheet, outsiders, elsewhere):
    """`elsewhere` is the campaign of another customer of the same tenant."""
    editor, viewer = desk.editor, reader(desk.api, desk.owner, "viewer")
    desk.grant(viewer, role="service_assignee")  # another role of the campaign does not open the sheets
    for who in (editor, viewer, *outsiders):
        assert desk.get(who).status_code == 404 and desk.get(who, "/" + sheet["id"]).status_code == 404
    for who in (editor, viewer, sales, *outsiders):
        assert desk.issue(terms, who=who).status_code == 404
    # who may not hand a text over does not learn whether the revision they name is the current one
    assert desk.issue(terms, who=editor, expected_qa_revision=99).status_code == 404
    # the Sales role of one campaign opens no other campaign, and no campaign shows or issues the sheet of another one
    rows = accepted(desk.api.get(desk.base + "/campaigns", headers=desk.owner["headers"]))
    brand = next(c["brand_id"] for c in rows if desk.campaign.endswith(c["id"]))
    client = next(b["client_id"] for b in accepted(desk.api.get(desk.base + "/brands", headers=desk.owner["headers"])) if b["id"] == brand)
    sibling = desk.base + "/campaigns/" + create(desk.api, desk.base + "/campaigns", desk.owner, {
        "brand_id": brand, "name": "Sibling campaign", "brief": "Synthetic brief of the same brand", "objective": "Collect trial requests"})["id"]
    assert accepted(desk.get(desk.owner, path=sibling + "/claim-sheets")) == []
    assert desk.get(desk.owner, "/" + sheet["id"], path=sibling + "/claim-sheets").status_code == 404
    assert desk.issue(terms, path=sibling + "/claim-sheets").status_code == 404
    path = elsewhere + "/claim-sheets"
    assert desk.get(sales, path=path).status_code == 404
    desk.grant(viewer, path=elsewhere)
    assert accepted(desk.get(viewer, path=path)) == [] and desk.get(viewer).status_code == 404
    for who in (viewer, desk.owner):
        assert desk.get(who, "/" + sheet["id"], path=path).status_code == 404
    assert desk.issue(terms, path=path).status_code == 404
    assert desk.issue(terms, deliverable_id=str(uuid4())).status_code == 404
    # an approver reads it; the withdrawn role closes at once
    assert accepted(desk.get(desk.owner, "/" + sheet["id"]))["id"] == sheet["id"]
    desk.grant(sales, enabled=False, revision=1)
    assert desk.get(sales).status_code == 404 and desk.get(sales, "/" + sheet["id"]).status_code == 404
    # a Sales member who becomes a customer contact, leaves and is invited again does not get the old role back
    leaver = desk.sales()
    assert accepted(desk.get(leaver, "/" + sheet["id"]))["id"] == sheet["id"]
    scope = desk.base + "/members/" + leaver["id"] + "/client-scope"
    accepted(desk.api.put(scope, headers=desk.owner["headers"], json={"client_id": client}))
    assert desk.get(leaver, "/" + sheet["id"]).status_code == 404
    assert desk.api.delete(scope, headers=desk.owner["headers"]).status_code == 204
    assert desk.get(leaver, "/" + sheet["id"]).status_code == 404
    invite_member(desk.api, desk.base, desk.owner["headers"], leaver["headers"], email=leaver["email"], role="viewer")
    assert desk.get(leaver).status_code == 404 and desk.get(leaver, "/" + sheet["id"]).status_code == 404


def test_only_the_sales_recipient_of_the_campaign_and_an_approver_read_it(lab):
    desk, buyer, other = lab
    sales, terms, sheet = walk(desk)
    client = create(desk.api, desk.base + "/clients", desk.owner, {"name": "Second customer"})["id"]
    brand = create(desk.api, desk.base + "/brands", desk.owner, {"client_id": client, "name": "Second brand"})["id"]
    campaign = create(desk.api, desk.base + "/campaigns", desk.owner, {
        "brand_id": brand, "name": "Second campaign", "brief": "Synthetic brief of another customer", "objective": "Collect trial requests"})["id"]
    refusals(desk, sales, terms, sheet, (buyer, other, account(desk.api, "OtherCompany")), desk.base + "/campaigns/" + campaign)


@pytest.mark.parametrize("lab", [COFFEE], indirect=True, ids=["coffee"])
def test_no_sheet_rests_on_a_restricted_product_market_or_claim(lab):
    """`in_force` reads the id of a claim, a product or a market, and a restricted row gives none (`pin`). None of them gets into a text:
    the brief refuses the product, the manifest the market and the claim. Only the source behind a claim is ever restricted."""
    desk, _, _ = lab
    data, params = desk.data, desk.data["params"]

    def hidden(subject, rid):
        row = desk.record(rid)
        return revision(desk.api, desk.owner, data["path"], subject, row["kind"], row["data"], visibility="restricted")["id"]

    def brief(product):
        return desk.api.post(data["ui"] + "/briefs", headers=desk.owner["headers"], json={
            "key": uuid4().hex, "title": "Internal brief", "expected_revision": 1, "expected_company_revision": 1,
            "selections": data["selections"] | {"product": product}})

    def manifest(**changes):
        return desk.api.post(data["marketing"] + "/manifests", headers=desk.owner["headers"], json=params | {"key": uuid4().hex} | changes)

    accepted(brief(data["selections"]["product"]))
    accepted(manifest())
    assert brief(hidden("hidden-product", data["selections"]["product"])).status_code == 422
    market = manifest(market=hidden("hidden-market", params["market"]))
    price = hidden("hidden-claim", params["claims"][1])
    claim = manifest(claims=[params["claims"][0], price])
    assert market.status_code == 409 and "allowed kind or visibility" in market.text
    assert claim.status_code == 409 and "Only approved public wording" in claim.text


@PG
def test_published_claim_sheet(pool):
    """PostgreSQL: the real registry worker writes the run, and row security hides the manifest and the sources from Sales."""
    path, terms, data, snap = setup_pool(pool, case=COFFEE)
    base, owner, buyer, _, campaign = pool.cases[0]
    rid = accepted(pool.api.post(path, headers=owner["headers"], json=terms))["id"]
    run_workers(pool, rid, c3_marketing.LANDING)
    doc, _ = doc_and_decision(pool, base, owner, rid)
    desk = Desk(pool.api, owner, reader(pool.api, owner, "editor"), base, campaign, doc.split("/")[-1], data, snap)
    sales, approved, sheet = walk(desk)
    withdrawn_source(desk, sales, sheet, approved)
    refusals(desk, sales, approved, sheet, (buyer, pool.cases[1][2], pool.cases[2][1]), base + "/campaigns/" + pool.cases[1][4])
