"""SAA-07 · Internal marketplace: «Ghim skill, duyệt nâng revision, rollback và phát lại fixture cũ.»

A campaign pins one released revision of a reviewed skill package. An editor proposes a newer revision with a recorded fixture, another
person with approval rights accepts it, and an approver can roll back to an earlier approved revision. The old fixture is replayed
through the API before the upgrade and after the rollback and must give the same result. Both parametrized databases walk the whole
flow; the pinned revision governs real runs on PostgreSQL only, because the workflow registry exists only there.
"""
import json
import os
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import psycopg
import pytest
from fastapi import HTTPException
from sqlalchemy import text

from agency_fixtures import account, create
from app import registry_adapters, skill_packages
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from migrations.runtime_bundle import APPROVAL, reviewed_runtime
from test_campaign_role_desk import change_fixture_membership
from test_dynamic_plan import node
from test_registry import PG, frozen_run, policy, pool as registry_pool_fixture, registry_brief

pool = registry_pool_fixture
CATALOG = Path(__file__).resolve().parents[1] / "catalog"

# A tile shop: a landing page for the first and for the sixth revision of the package.
TILES = {
    "sources": {"brand": "Glazed floor tiles made in Binh Duong.", "S1": "One box covers 1.44 m2. A quote needs the floor area."},
    "replies": {
        "director": {"nodes": [node("copy", "content"), node("meta", "seo", ["copy"])]},
        "content": {"headline": "Tiles for your floor plan", "body_copy": "One box covers 1.44 m2.", "call_to_action": "Request a quote",
                    "source_ids": ["S1", "brand"]},
        "seo": {"page_title": "Floor tiles by the box", "meta_description": "Check how much floor one box covers.",
                "search_intent": "Compare the coverage of floor tiles", "source_ids": ["S1"]},
    },
}
TILES_NEW = {
    "sources": TILES["sources"],
    "replies": {
        "director": {"primary_assignment": "Write buyer copy with the approved coverage.",
                     "secondary_assignment": "Write the search title from the approved copy."},
        "content": {"headline": "Choose coverage for your floor plan", "value_proposition": "Plan a quote using the area of your project.",
                    "benefit": "Compare the coverage per box with the area you need.",
                    "call_to_action": "Send your area and project location for a quote.", "source_ids": ["S1"]},
        "seo": {"page_title": "Tile box coverage for project quotes", "meta_description": "Check box coverage and supply the area you need for a quote.",
                "search_intent": "Compare tile box coverage before asking for a quote.", "source_ids": ["S1"]},
    },
}
# A dental clinic: a research and strategy draft for the second and the third revision of the other package.
CLINIC = {
    "sources": {"F1": "The clinic opens on Saturday morning. A first check takes 30 minutes."},
    "replies": {
        "director": {"primary_assignment": "Find what stops parents from booking a check.",
                     "secondary_assignment": "Recommend how to present the Saturday opening."},
        "research": {"research_question": "Why do parents delay the first check?", "market_analysis": "Parents ask about weekend hours.",
                     "icp_analysis": "Parents who work on weekdays.", "evidence_needed": "Count the questions about opening hours.", "source_ids": ["F1"]},
        "strategy": {"positioning": "The check that fits a Saturday morning", "recommendation": "Lead with the Saturday opening.",
                     "measurement_plan": "Count confirmed bookings each month.", "source_ids": ["F1"]},
    },
}
CLINIC_FIRST = {
    "sources": CLINIC["sources"],
    "replies": {
        "director": {"research_assignment": "Find what stops parents from booking a check.",
                     "strategy_assignment": "Recommend how to present the Saturday opening."},
        "research": {"observed_fact": "The clinic opens on Saturday morning.", "audience_hypothesis": "Parents who work on weekdays.",
                     "knowledge_gap": "Which opening hours parents ask for.", "source_ids": ["F1"]},
        "strategy": {"positioning": "The check that fits a Saturday morning", "proposed_channel": "The booking page", "success_metric": "Count of bookings",
                     "metric_kind": "count", "unit": "booking", "measurement_window": "One month", "measurement_method": "Count confirmed bookings",
                     "numerator": "Confirmed bookings", "denominator": "none", "proposed_target": "unknown", "baseline": "unknown",
                     "baseline_source": "unknown", "source_ids": ["F1"]},
    },
}
CLINIC_NEW = {
    "sources": CLINIC["sources"],
    "replies": {
        "director": CLINIC["replies"]["director"],
        "research": {"research_question": "Ask which opening hour stopped the parent from booking.", "evidence_needed": "Compare the call notes with the opening hours.",
                     "segment": "Parents planning a first check for a child.", "buyer_problem": "Find an opening hour outside working days.", "source_ids": ["F1"]},
        "strategy": {"positioning": "Lead with the Saturday opening for working parents.", "rationale": "It answers the question asked before booking.",
                     "channel_choice": "Test the opening hours before the booking form.", "test_hypothesis": "Showing the hours earlier may help parents book.",
                     "measurable_action": "Count each confirmed appointment once a month.",
                     "measurement_method": "Deduplicate by appointment ID and exclude canceled bookings.", "source_ids": ["F1"]},
    },
}


@pytest.fixture(autouse=True)
def installed(monkeypatch):
    """The released adapters of this build. A working tree without a recorded fingerprint opens none of them, so the digests recorded
    for earlier builds stand in; an adapter whose source changed still has another digest and stays closed."""
    if not reviewed_runtime():
        known = frozenset(d for entry in json.loads(APPROVAL.read_text(encoding="utf-8"))["fingerprints"].values() for d in entry["adapters"])
        monkeypatch.setattr(registry_adapters, "approved_adapter_digests", lambda: known)
    registry_adapters.runtimes.cache_clear()
    yield
    registry_adapters.runtimes.cache_clear()


def publish_catalog():
    """The releases that already ship in the catalog; an identical import changes nothing."""
    from migrations.apply import publish_registry
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as db:
        for name in ("landing-seo-v1", "landing-seo-v4", "landing-seo-v6", "research-strategy-v2", "research-strategy-v3"):
            publish_registry(db, json.loads((CATALOG / (name + ".json")).read_text(encoding="utf-8")))


class Desk:
    """One campaign, the people around it and the calls of the package routes."""

    def __init__(self, api, base, owner, campaign, package="landing-seo"):
        self.api, self.base, self.owner, self.campaign, self.package = api, base, owner, campaign, package
        self.key = 0

    def join(self, role):
        person = account(self.api, role.title())
        invite_member(self.api, self.base, self.owner["headers"], person["headers"], email=person["email"], role=role)
        return person

    def url(self, tail="", campaign=None):
        return f"{self.base}/campaigns/{campaign or self.campaign}/skill-packages{tail}"

    def view(self, actor=None):
        packages = accepted(self.api.get(self.url(), headers=(actor or self.owner)["headers"]))["packages"]
        return next(p for p in packages if p["package"] == self.package)

    def send(self, actor, verb, campaign=None, **body):
        self.key += 1
        return self.api.post(self.url(f"/{self.package}/{verb}", campaign), headers=actor["headers"],
                             json={"key": f"k{self.key}", "note": "Checked with the recorded case", **body})

    def propose(self, actor, version, fixture, revision, **change):
        released = next(r["release_digest"] for r in self.view()["releases"] if r["version"] == version)
        return self.send(actor, "proposals", **{"version": version, "release_digest": released, "fixture": fixture,
                                                "expected_revision": revision, **change})

    def upgrade(self, proposer, approver, version, fixture, revision):
        proposal = accepted(self.propose(proposer, version, fixture, revision))
        return accepted(self.send(approver, "approvals", proposal_id=proposal["id"], expected_revision=revision))

    def replay(self, actor=None):
        return self.api.get(self.url(f"/{self.package}/replay"), headers=(actor or self.owner)["headers"])


@pytest.fixture
def desk(api, agency):
    if type(api).__module__.startswith("httpx"):
        publish_catalog()
    owner, base, ((_, scope), _) = agency
    return Desk(api, base, owner, min(scope["campaigns"]))


@pytest.mark.parametrize("package,versions,old,new", [("landing-seo", (1, 6), TILES, TILES_NEW), ("research-strategy", (2, 3), CLINIC, CLINIC_NEW)])
def test_upgrade_rollback_and_replay_of_the_old_fixture(desk, package, versions, old, new):
    desk.package = package
    editor, admin = desk.join("editor"), desk.join("admin")
    assert desk.view()["pin"] is None and desk.replay().status_code == 404

    first = desk.upgrade(editor, admin, versions[0], old, 0)
    before = accepted(desk.replay(editor))
    assert (first["revision"], first["version"]) == (1, versions[0]) and before["same_result"] is True
    assert [o["skill"] for o in before["result"]["outputs"]] == [s for s in old["replies"] if s != "director"]
    assert before["result"]["outputs"][0]["output"]["source_ids"] == next(v for k, v in old["replies"].items() if k != "director")["source_ids"]

    second = desk.upgrade(editor, admin, versions[1], new, 1)
    upgraded = accepted(desk.replay())
    assert (second["revision"], upgraded["version"]) == (2, versions[1]) and upgraded["result"] != before["result"]

    back = desk.send(admin, "rollbacks", to_revision=1, expected_revision=2)
    assert accepted(back)["kind"] == "rollback" and back.json()["revision"] == 3
    after = accepted(desk.replay(editor))
    assert after["fixture"] == old and upgraded["fixture"] == new
    assert after["result"] == before["result"] and after["result_digest"] == before["result_digest"] and after["same_result"] is True
    view = desk.view(editor)
    assert view["pin"]["version"] == versions[0] and view["pin"]["release_digest"] == first["release_digest"]
    assert [(h["revision"], h["kind"], h["version"]) for h in view["history"]] == [
        (1, "approve", versions[0]), (2, "approve", versions[1]), (3, "rollback", versions[0])]
    # The same request gives the same answer and adds nothing; another request on the old state is refused.
    again = desk.api.post(desk.url(f"/{package}/rollbacks"), headers=admin["headers"], json=json.loads(back.request.content))
    assert again.json() == back.json() and len(desk.view()["history"]) == 3
    assert desk.send(admin, "rollbacks", to_revision=1, expected_revision=2).status_code == 409


def test_only_the_right_people_of_the_right_workspace_move_the_pin(desk, api, agency):
    owner, base, ((customer, scope), (other_customer, other)) = agency
    editor, admin, viewer = desk.join("editor"), desk.join("admin"), desk.join("viewer")
    stranger = account(api, "Elsewhere")
    proposal = accepted(desk.propose(editor, 1, TILES, 0))
    terms = {"proposal_id": proposal["id"], "expected_revision": 0}
    assert [p["id"] for p in desk.view(viewer)["open_proposals"]] == [proposal["id"]]
    for actor in (customer, other_customer, stranger):
        assert api.get(desk.url(), headers=actor["headers"]).status_code == 404 and desk.replay(actor).status_code == 404
    for actor in (customer, other_customer, stranger, viewer):
        assert desk.propose(actor, 1, TILES, 0).status_code in (403, 404)
    for actor in (customer, other_customer, stranger, viewer, editor):
        assert desk.send(actor, "approvals", **terms).status_code in (403, 404)
    # The proposal belongs to one campaign: no sister campaign of the brand, no other brand of the customer and no other customer can use it.
    brand = next(c["brand_id"] for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == desk.campaign)
    sister = create(api, base + "/campaigns", owner, {"brand_id": brand, "name": "Second shop", "brief": "Synthetic marketing brief", "objective": "Sell tiles"})
    for campaign in (sister["id"], max(scope["campaigns"]), min(other["campaigns"])):
        assert desk.send(admin, "approvals", campaign, **terms).status_code == 404
    # Approval rights do not allow a person to accept their own proposal.
    own = accepted(desk.propose(admin, 1, TILES, 0))
    assert desk.send(admin, "approvals", proposal_id=own["id"], expected_revision=0).status_code == 409
    accepted(desk.send(admin, "approvals", **terms))
    desk.upgrade(editor, admin, 6, TILES_NEW, 1)
    for actor in (customer, other_customer, stranger, viewer, editor):
        assert desk.send(actor, "rollbacks", to_revision=1, expected_revision=2).status_code in (403, 404)
    for campaign in (sister["id"], max(scope["campaigns"]), min(other["campaigns"])):
        assert desk.send(admin, "rollbacks", campaign, to_revision=1, expected_revision=0).status_code == 404
    assert [h["revision"] for h in desk.view()["history"]] == [1, 2]


def remove(api, tenant, person):
    """The test membership owner removes a synthetic member in a separate transaction."""
    statement, terms = "DELETE FROM memberships WHERE tenant_id={} AND user_id={}", (tenant, person["id"])
    if type(api).__module__.startswith("httpx"):
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as db:
            assert db.execute(statement.format("%s", "%s"), terms).rowcount == 1
        return
    from app.database import get_db
    session = api.app.dependency_overrides[get_db]()
    try:
        db = next(session)
        assert db.execute(text(statement.format(":t", ":u")), dict(zip("tu", terms))).rowcount == 1
        db.commit()
    finally:
        session.close()


def test_a_demoted_or_removed_member_loses_the_pin_at_once(desk, api):
    editor, admin, second = desk.join("editor"), desk.join("admin"), desk.join("admin")
    proposal = accepted(desk.propose(editor, 1, TILES, 0))
    terms = {"key": "accept", "note": "Checked", "proposal_id": proposal["id"], "expected_revision": 0}
    path = desk.url("/landing-seo/approvals")
    change_fixture_membership(api, desk.owner["tenant"], admin["id"], "editor")
    assert api.post(path, headers=admin["headers"], json=terms).status_code == 404
    accepted(api.post(path, headers=second["headers"], json=terms))
    remove(api, desk.owner["tenant"], second)
    # Not even the answer of an earlier request, and no reads.
    assert api.post(path, headers=second["headers"], json=terms).status_code == 404
    assert api.get(desk.url(), headers=second["headers"]).status_code == 404 and desk.replay(second).status_code == 404
    assert desk.view()["pin"]["actor"] == second["id"]


def test_stale_and_wrong_requests_change_nothing(desk):
    editor, admin = desk.join("editor"), desk.join("admin")
    late = accepted(desk.propose(editor, 1, TILES, 0))
    first = desk.upgrade(editor, admin, 1, TILES, 0)
    assert desk.send(admin, "approvals", proposal_id=late["id"], expected_revision=0).status_code == 409
    assert desk.send(admin, "approvals", proposal_id=late["id"], expected_revision=1).status_code == 409
    assert desk.propose(editor, 6, TILES_NEW, 0).status_code == 409  # a stale pin
    assert desk.propose(editor, 6, TILES_NEW, 1, release_digest="0" * 64).status_code == 409
    assert desk.propose(editor, 1, TILES, 1).status_code == 409  # no newer revision
    assert desk.send(editor, "proposals", version=99, release_digest="0" * 64, fixture=TILES_NEW, expected_revision=1).status_code == 404
    assert desk.propose(editor, 6, TILES, 1).status_code == 422  # the old replies do not fit the new contract
    broken = deepcopy(TILES_NEW)
    broken["replies"]["seo"]["source_ids"] = ["another-shop"]
    assert "seo: invalid_source" in desk.propose(editor, 6, broken, 1).text  # the refusal names the role to correct
    fields = next(r["skills"] for r in desk.view()["releases"] if r["version"] == 6)
    assert {role: set(v["reply_fields"]) for role, v in fields.items()} == {role: set(v) for role, v in TILES_NEW["replies"].items()}
    for change in ({"replies": {k: v for k, v in TILES_NEW["replies"].items() if k != "seo"}}, {"sources": {}}, {"sources": {"S1": "nul \x00"}}):
        assert desk.propose(editor, 6, {**TILES_NEW, **change}, 1).status_code == 422
    assert desk.send(admin, "rollbacks", to_revision=1, expected_revision=1).status_code == 409  # it is the pinned revision
    assert desk.send(admin, "rollbacks", to_revision=7, expected_revision=1).status_code == 404
    assert desk.view()["pin"] == {**first}
    # A rollback never leads back to the newer revision: that needs a new proposal and a second person.
    desk.upgrade(editor, admin, 6, TILES_NEW, 1)
    accepted(desk.send(admin, "rollbacks", to_revision=1, expected_revision=2))
    assert desk.send(admin, "rollbacks", to_revision=2, expected_revision=3).status_code == 409
    assert desk.upgrade(editor, admin, 6, TILES_NEW, 3)["revision"] == 4


def test_a_rollback_stops_when_the_old_fixture_or_its_adapters_changed(desk, monkeypatch):
    editor, admin = desk.join("editor"), desk.join("admin")
    desk.upgrade(editor, admin, 1, TILES, 0)
    desk.upgrade(editor, admin, 6, TILES_NEW, 1)
    with monkeypatch.context() as change:
        change.setattr(skill_packages, "quality", lambda output, sources: {"referenced_sources": 0})
        assert "recorded result" in desk.send(admin, "rollbacks", to_revision=1, expected_revision=2).text
        assert accepted(desk.replay())["same_result"] is False
    with monkeypatch.context() as change:
        change.setattr(registry_adapters, "approved_adapter_digests", frozenset)
        registry_adapters.runtimes.cache_clear()
        assert "not installed" in desk.send(admin, "rollbacks", to_revision=1, expected_revision=2).text
        assert not any(r["installed"] for r in desk.view()["releases"])
    registry_adapters.runtimes.cache_clear()
    assert desk.view()["pin"]["version"] == 6
    assert accepted(desk.send(admin, "rollbacks", to_revision=1, expected_revision=2))["version"] == 1


def test_a_direct_activation_cannot_bypass_the_pin(desk):
    editor, admin = desk.join("editor"), desk.join("admin")

    def activate(version):
        return desk.api.put(f"{desk.base}/workforce/registry/{desk.campaign}", headers=admin["headers"],
                            json={"workflow": f"WF-13/landing-seo-draft@{version}", "action": "activate", "skills": ["director", "content", "seo"]})

    assert "pins another revision" not in activate(6).text
    desk.upgrade(editor, admin, 1, TILES, 0)
    refused = activate(6)
    assert refused.status_code == 409 and "pins another revision" in refused.text
    assert "pins another revision" not in activate(1).text


@pytest.mark.parametrize("package,version,fixture", [
    ("landing-seo", 1, TILES), ("landing-seo", 4, TILES), ("landing-seo", 5, TILES_NEW), ("landing-seo", 6, TILES_NEW),
    ("research-strategy", 1, CLINIC_FIRST), ("research-strategy", 2, CLINIC), ("research-strategy", 3, CLINIC_NEW)])
def test_every_released_revision_can_replay_a_fixture(package, version, fixture):
    release = next((d, m) for d, m in skill_packages._catalog() if (m["workflow_id"], m["workflow_version"]) == (skill_packages.LINES[package], version))
    result = skill_packages.replay(release, fixture)
    assert [o["skill"] for o in result["outputs"]] == [s for s in fixture["replies"] if s != "director"]
    with pytest.raises(skill_packages.GatewayError):
        skill_packages.replay(release, {**fixture, "replies": {**fixture["replies"], "director": {"plan": "Do it"}}})


def test_the_pin_closes_every_other_grant_and_never_reopens_a_revoked_one():
    """The registry calls of a pin, against a recorded registry; the real one is walked on PostgreSQL below."""
    line, calls, required = "WF-13/landing-seo-draft@", [], ["director", "content", "seo"]
    grants = {(line + "6", "content"): "activate", (line + "6", "seo"): "disable", (line + "1", "research"): "activate", (line + "4", "seo"): "revoke",
              ("WF-03/research-strategy-draft@3", "research"): "activate"}
    db = SimpleNamespace(execute=lambda *_: [(*key, mode) for key, mode in grants.items()],
                         scalar=lambda _, terms: calls.append((terms["w"], terms["m"], terms["s"])) or True)
    store = SimpleNamespace(postgres=True, db=db, scope={"tenant_id": "t"})
    skill_packages._govern(store, "c", "landing-seo", 1, required)
    assert calls == [(line + "1", "disable", ["research"]), (line + "6", "disable", ["content"]), (line + "1", "activate", required)]
    with pytest.raises(HTTPException) as refused:
        skill_packages._govern(store, "c", "landing-seo", 4, required)
    assert refused.value.status_code == 409 and "revoked" in refused.value.detail and len(calls) == 3


@PG
def test_the_pin_governs_new_runs_and_the_old_fixture_runs_again_through_the_pool(pool):
    """The same recorded model replies travel through the real queue, worker mailbox and draft before the upgrade and after the rollback."""
    lab = pool
    publish_catalog()
    base, owner, _, _, campaign = lab.cases[0]
    desk = Desk(lab.api, base, owner, campaign)
    editor, admin = desk.join("editor"), desk.join("admin")

    def run():
        from app.pool_worker import report
        from test_diamond import take_node
        rid = frozen_run(lab)
        for skill in ("content", "seo"):
            worker, job = take_node(lab)
            assert job["run"] == rid and job["body"]["response_format"]["json_schema"]["name"] == skill
            assert report(worker.conn, job, [{**TILES["replies"][skill], "source_ids": ["S1"]}, 100, 20]) and lab.consume()
        info = lab.api.get(base + "/workforce/runs/" + rid, headers=owner["headers"]).json()
        assert info["state"] == "awaiting_qa"
        draft = lab.owner.execute("select title, content->>'client_preview' from deliverables where id=%s", (info["deliverable_id"],)).fetchone()
        return draft, info["registry"]["manifest_digest"], info["registry"]["plan_digest"], [c["output"] for c in info["checkpoints"]]

    def start(version):
        path, terms = registry_brief(lab)
        return lab.api.post(path, headers=owner["headers"], json={**terms, "registry_workflow": f"WF-13/landing-seo-draft@{version}"})

    policy(lab, "activate", skills=("director", "research", "strategy", "content", "seo")).raise_for_status()
    first = desk.upgrade(editor, admin, 1, TILES, 0)
    assert desk.view()["in_force"] is True  # the roles outside the fixture were closed
    before = run()
    desk.upgrade(editor, admin, 4, TILES, 1)
    assert desk.view()["in_force"] is True and start(1).status_code == 409 and policy(lab, "activate").status_code == 409
    accepted(desk.send(admin, "rollbacks", to_revision=1, expected_revision=2))
    assert desk.view()["in_force"] is True and start(4).status_code == 409
    after = run()
    assert after == before and after[1] == first["release_digest"]
    # A revoked revision is not a target of a rollback.
    desk.upgrade(editor, admin, 4, TILES, 3)
    policy(lab, "revoke").raise_for_status()
    assert "revoked" in desk.send(admin, "rollbacks", to_revision=1, expected_revision=4).text
    # Nor does a proposal that waited for approval reopen it.
    waiting = accepted(desk.propose(editor, 6, TILES_NEW, 4))
    lab.api.put(f"{base}/workforce/registry/{campaign}", headers=owner["headers"],
                json={"workflow": "WF-13/landing-seo-draft@6", "action": "revoke", "skills": ["seo"]}).raise_for_status()
    assert "revoked" in desk.send(admin, "approvals", proposal_id=waiting["id"], expected_revision=4).text
    assert desk.view()["pin"]["version"] == 4
