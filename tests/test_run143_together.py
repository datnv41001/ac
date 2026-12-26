"""The modules of run 143 used together: each walk passes one record through two or three of them, as the people of a campaign do.

Walks 2 and 4 run on both arms of the `api` fixture. Walks 1 and 3 need a finished worker run: SQLite seeds only that run, and the
PostgreSQL arm drives the real worker through the pool.
"""
from uuid import uuid4

import pytest
from starlette.routing import compile_path

from app import c3_assets, c3_order_units, c3_studio
from app.main import app
from campaign_planner_fixtures import CASES, facts, prepare_inputs
from knowledge_fixtures import accepted, call
from test_body_identifier_inventory import api_routes
from test_case_split import _ask, _per_sku, _questions
from test_channel_editions import commission, sqlite_channel
from test_claim_desk import reader
from test_claim_sheets import Desk
from test_discovery_brief import BAKERY, Sheet, ahead, read
from test_effect_preview import Gateway
from test_localization import _handover
from test_marketing_catalog import approve, save
from test_page_structured_data import BUNDLE, check, found, graph, page, shop as shop_fixture
from test_registry import PG, pool as registry_pool
from test_spend_lock import lock_spend
from test_studio_postgres import agency_draft
from test_workforce import workforce as workforce_fixture

shop, pool, workforce = shop_fixture, registry_pool, workforce_fixture


def steady(view):
    """The sandbox view without its suggestion, which carries the time of the read."""
    return {k: v for k, v in view.items() if k != "optimization"}


# 1. spend lock + preview + retarget
def a_free_action_moved_to_a_paid_placement(desk):
    plan = desk.plan
    made = accepted(desk.api.get(desk.root + "/engine/plans/" + plan["id"] + "/production", headers=desk.owner["headers"]))["assets"]
    paid = {"contract": "sandbox-capability/1", "mode": "manual", "group": "ad", "channel": "paid_media", "destination": "sandbox_ad_slot",
            "group_digest": next(a["digest"] for a in made if a["kind"] == "ad"), "action_type": "rehearse_placement"}

    from test_ad_accounts import named_account
    paying = named_account(desk.api, desk.root, desk.owner, desk.authorizer)

    def move(action, target):
        desk.send("retarget_action", action, target=target)
        row = desk.send("name_account", action, **paying)["value"]
        return {"target_digest": row["target"]["capability_digest"], "account_digest": row["ad_account"]["digest"]}

    def lock(revision):
        return lock_spend(desk.api, desk.root, plan, desk.owner, desk.authorizer, cap=0, revision=revision)["digest"]

    assert "spend_lock_digest" not in desk.authorized("move")["value"]  # free work needs no lock
    free = desk.preview("move")
    seen = move("move", paid)
    before = steady(desk.view())
    assert "Approve a spend lock" in desk.send("authorize", "move", by=desk.authorizer, code=409, **seen)["detail"]
    assert steady(desk.view()) == before
    first = lock(0)
    assert desk.send("authorize", "move", by=desk.authorizer, **seen)["value"]["spend_lock_digest"] == first
    desk.stopped("move", "target changed after the preview", preview_id=free["id"])  # the lock does not stand in for a preview
    shown = desk.preview("move")
    assert (shown["effect"]["destination"], shown["effect"]["external_writes"]) == ("sandbox_ad_slot", 0)
    # the lock changes between the preview and the click; a new preview alone does not open the way
    second = lock(1)
    assert second != first
    for preview in (shown, desk.preview("move")):
        desk.stopped("move", "spend lock changed", preview_id=preview["id"])
    desk.send("authorize", "move", by=desk.authorizer, **move("move", paid))
    now = desk.preview("move")
    done = desk.send("execute", "move", preview_id=now["id"])["value"]
    assert (done["state"], done["spend_lock_digest"], done["sandbox_output"]) == ("executed", second, now["effect"])
    # the way back: an action that is free again runs under no lock, and its receipt names none
    desk.authorized("back")
    desk.send("authorize", "back", by=desk.authorizer, **move("back", paid))
    desk.send("authorize", "back", by=desk.authorizer, **move("back", desk.target("landing")))
    lock(2)
    done = desk.send("execute", "back", preview_id=desk.preview("back")["id"])["value"]
    assert done["state"] == "executed" and "spend_lock_digest" not in done


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_a_free_action_moved_to_a_paid_placement_obeys_the_lock_and_the_preview(api, workforce, monkeypatch, case):
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, case)
    a_free_action_moved_to_a_paid_placement(Gateway(api, workforce[3], workforce[0], doc, snap, plan, editor))


@PG
def test_lock_and_preview_on_restricted_postgres(pool):
    base, owner, _, _, cid = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, before_queue=lambda snap, *_: plan.update(commission(pool.api, base, owner, cid, snap)))
    a_free_action_moved_to_a_paid_placement(Gateway(pool.api, base, owner, doc, snap, plan, reader(pool.api, owner, "editor")))


# 2. discovery brief + stop conditions + one approval
def test_one_approval_obeys_the_brief_and_the_stops_and_a_refusal_writes_nothing(api, agency):
    desk = Sheet(api, agency)
    [snap], _ = prepare_inputs(api, desk.owner, desk.customer, desk.client, desk.campaign["brand_id"], desk.campaign["id"], CASES[0],
                               workflows=(c3_assets.LANDING,))

    def post(path, code=200, **body):
        answer = api.post(desk.root + path, headers=desk.owner["headers"], json=body)
        assert answer.status_code == code, (answer.status_code, answer.text[:400])
        return answer.json()

    def get(path):
        return accepted(api.get(desk.root + path, headers=desk.owner["headers"]))

    def propose(revision, stops):
        return post("/engine/plans", 201, key=uuid4().hex, expected_revision=revision, manifest_ids=[snap["id"]], duration_days=12, budget_vnd=30000, stops=stops)

    def sign(plan, code=200, key=None):
        return post("/engine/plans/" + plan["id"] + "/approve", code, key=key or uuid4().hex, expected_digest=plan["digest"])

    def refused(plan, reason, key=None):
        before = steady(get("/sandbox")), get("/engine/planner"), read(desk)
        assert reason in sign(plan, 409, key)["detail"]
        assert (steady(get("/sandbox")), get("/engine/planner"), read(desk)) == before

    def landing(plan):
        return next(t for t in get("/engine/plans/" + plan["id"] + "/tasks")["tasks"] if t["id"] == "landing")

    key, first = uuid4().hex, propose(0, {"landing": {"max_effort_minutes": 10}})
    accepted(desk.answer(0, {"problem": BAKERY["problem"]}))
    refused(first, "usage_date", key)
    assert get("/sandbox")["receipts"] == [] and landing(first)["status"] == "proposed"
    ready = accepted(desk.answer(1, BAKERY | {"usage_date": ahead(30)}))
    refused(first, "An approver must confirm", key)
    accepted(desk.decide(ready))
    sign(first, key=key)  # the refused key was never used up
    assert (landing(first)["status"], landing(first)["stop"]["max_effort_minutes"]) == ("open", 10)
    post("/sandbox/commands", kind="labor", request_id=uuid4().hex, plan_id=first["id"], package_id="landing", phase="editing", seconds=600,
         observation="Synthetic editing time.")
    # the brief passes, the stop does not: this refusal comes after the work of the plan was commissioned, and takes it back
    spent = propose(1, {"landing": {"max_effort_minutes": 10}})
    refused(spent, "stop condition is already reached for landing")
    larger = propose(2, {"landing": {"max_effort_minutes": 20}})
    # the stop passes, the brief changed meanwhile: the plan in force keeps its tasks
    changed = accepted(desk.answer(2, {"proof": "Phiếu kiểm nghiệm"}))
    refused(larger, "An approver must confirm")
    assert landing(first)["reached"] == ["max_effort_minutes"]
    accepted(desk.decide(changed))
    sign(larger)
    assert (landing(larger)["status"], landing(larger)["effort_seconds"], landing(first)["status"]) == ("open", 600, "superseded")


# 3. approved text + claim sheet + translation
EN = ("Veneer face layer. For indoor use.\nReference price: 430,000 VND / 1 box, tax included. Minimum order: 1 box. Applies from 1 box. "
      "Quantity under review: 1 box. Confirm the quantity before ordering.")
STUDIO_EN = ("Compare the specifications and conditions of the Mộc acoustic wood panel before choosing.\n\nVeneer face layer. For indoor use.\n\n"
             + EN + "\n\nRequest a quote")


class PlainText(Desk):
    """A document edited as one text."""
    english = EN + "\nEvidence for reference: F1"

    def versions(self):
        text = "\n".join([*(" ".join(c3_order_units.fact_lines(f, self.snap["projection"])) for f in self.facts), self.layout])
        return text, text.splitlines()[0]


class StudioCopy(Desk):
    """A landing page of the worker: its copy changes only in Marketing Studio, and each group is signed before the whole is approved."""
    english = STUDIO_EN

    def versions(self):
        return {}, {"value_proposition": self.layout}

    def edit(self, changes):
        view = accepted(self.api.get(self.doc + "/studio", headers=self.editor["headers"]))
        groups = c3_studio.compose(self.snap["workflow"], self.snap["projection"])
        groups["copy"] |= changes
        self.saved = accepted(self.api.patch(self.doc + "/studio", headers=self.editor["headers"], json={"expected_revision": view["revision"], "groups": groups}))
        doc = accepted(self.api.post(self.doc + "/submit", headers=self.editor["headers"]))
        return {"expected_qa_revision": doc["qa_revision"], "expected_content_digest": doc["qa_evidence"]["content_digest"]}

    def review(self, terms):
        for group, digest in self.saved["asset_digests"].items():
            accepted(self.api.post(self.doc + "/studio/approvals", headers=self.owner["headers"], json={
                "group": group, "expected_revision": self.saved["revision"], "expected_asset_digest": digest, "note": "Examined against the approved facts"}))
        return super().review(terms)


def sales_and_translator_stand_on_one_revision(desk):
    sales, translator, path = desk.sales(), reader(desk.api, desk.owner, "admin"), desk.doc + "/localizations"
    projection = desk.snap["projection"]
    text, short = desk.versions()

    def translate(terms, code=201):
        answer = desk.api.post(path, headers=translator["headers"], json={
            "key": uuid4().hex, "manifest_id": desk.snap["id"], "expected_content_digest": terms["expected_content_digest"], "target_locale": "en-US",
            "title": "Mộc acoustic wood panel", "text": desk.english, "terms": [
                {"approved": projection["audience"]}, {"approved": "Dùng trong nhà.", "target": "For indoor use"},
                {"approved": "Xác nhận số lượng trước khi đặt.", "target": "Confirm the quantity before ordering"}]})
        assert answer.status_code == code, answer.text[:600]
        return answer.json()

    def stale(sheet, row):
        assert accepted(desk.get(sales, "/" + sheet["id"]))["status"] == "superseded"
        assert _handover(desk.api, path, desk.owner, row).status_code in (409, 412)

    terms = desk.edit(text)
    assert desk.issue(terms).status_code == 409
    translate(terms, 409)
    accepted(desk.review(terms))
    sheet, row = accepted(desk.issue(terms)), translate(terms)
    assert (row["state"], row["findings"]) == ("ready", [])
    assert (row["source"]["qa_revision"], row["source"]["digest"]) == (sheet["qa_revision"], sheet["content_digest"]) == tuple(terms.values())
    # the text changes: at once, after its own approval, and also when the old words come back under a new revision
    shorter = desk.edit(short)
    stale(sheet, row)
    accepted(desk.review(shorter))
    stale(sheet, row)
    assert desk.issue(terms).status_code == 412
    translate(terms, 412)
    again = desk.edit(text)
    assert again["expected_content_digest"] == terms["expected_content_digest"] and again != terms
    accepted(desk.review(again))
    stale(sheet, row)
    sheet, row = accepted(desk.issue(again)), translate(again)
    package = accepted(_handover(desk.api, path, desk.owner, row))
    assert package["source_digest"] == accepted(desk.get(sales, "/" + sheet["id"]))["content_digest"] and package["text"] == desk.english


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("kind", [PlainText, StudioCopy])
def test_sales_and_translator_see_the_same_revision_and_lose_it_together(api, workforce, monkeypatch, kind):
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    sales_and_translator_stand_on_one_revision(kind(api, workforce[0], editor, workforce[3], plan["campaign_id"], doc.split("/")[-1], None, snap))


@PG
def test_sheet_and_translation_on_restricted_postgres(pool):
    base, owner, _, _, cid = pool.cases[0]
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=facts(CASES[0]))
    sales_and_translator_stand_on_one_revision(StudioCopy(pool.api, owner, reader(pool.api, owner, "editor"), base, cid, doc.split("/")[-1], None, snap))


# 4. case composition + page check on the same catalog masters
def test_the_set_on_the_page_and_the_case_that_is_split_are_one_catalog_record(api, shop):
    owner, root = shop
    knowledge = root.removesuffix("/catalog") + "/knowledge"
    held = {i["code"]: i for kind in ("product", "variant") for i in accepted(api.get(root + "/items?kind=" + kind, headers=owner["headers"]))["items"]}
    declared = [(p["typeOfGood"].get("sku", "TILE-W"), p["amountOfThisGood"]) for p in BUNDLE["offers"]["includesObject"]]

    def compose(revision, lines):
        parts = [{held[code]["kind"]: held[code]["id"], "units": units} for code, units in lines]
        row = accepted(save(api, owner, root, "product", {"name": "Bộ phòng tắm", "composition": {"total_units": 7, "lines": parts}}, code="BATH",
                            expected_revision=revision))
        accepted(approve(api, owner, knowledge, row))
        return row

    def split(row, code=201):
        answer = _ask(api, owner, knowledge, (row["id"], "box", 3))
        assert answer.status_code == code, answer.text[:400]
        return answer.json()["lines"][0] if code == 201 else None

    def on_page():
        report = accepted(check(api, shop, page(graph())))
        return report, next(f for f in report["families"] if f["sku"] == "BATH")

    whole = compose(1, declared)
    line, (report, family) = split(whole), on_page()
    assert _per_sku(line) == {code: 3 * units for code, units in declared} and line["question"] is None
    assert report["verdict"] == "match" and family["components"] == sorted(_per_sku(line))
    # Catalog replaces the record: the split asks for the new revision, the page is still compared with the set
    partial = compose(2, [declared[0], (declared[1][0], None)])
    split(whole, 409)
    assert split(partial)["question"]["skus"] == ["TILE-W"] and on_page()[0]["verdict"] == "match"
    # a part that loses its approval stops both: no quantity is given for it, and the page may not name it as a component
    accepted(call(api, owner, knowledge, "/revisions/" + held["MIRROR"]["id"] + "/events", state="withdrawn", expected_digest=held["MIRROR"]["digest"],
                  expected_sequence=1, reason="Synthetic recall"))
    lost, (report, family) = split(partial), on_page()
    assert (lost["skus"], lost["question"]["reason"]) == ([], "component_not_current")
    assert ("MIRROR", "relation", "not_in_catalog", [], ["component of BATH"]) in found(report)
    assert (family["components"], family["unresolved"]) == (["TILE-W"], ["MIRROR"])
    assert [q["reason"] for q in _questions(api, owner, knowledge)] == ["component_not_current"]


def test_every_route_of_the_merged_product_answers_its_own_path():
    """No route is declared twice, and none is hidden behind an earlier one that takes the same words."""
    routes = [(method, path, compile_path(path)[0]) for route, path, _ in api_routes(app.routes) for method in route.methods]
    for method, path, _ in routes:
        example = "/".join("x7" if part.startswith("{") else part for part in path.split("/"))
        assert [p for m, p, regex in routes if m == method and regex.match(example)][0] == path
    assert len({(m, regex.pattern.replace("P<", "")) for m, _, regex in routes}) == len({(m, p) for m, p, _ in routes}) == len(routes)
