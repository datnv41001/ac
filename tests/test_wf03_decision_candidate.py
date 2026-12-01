"""Four locked archive regressions plus a synthetic, scoped live-manifest read."""

import json
from contextlib import contextmanager
from copy import deepcopy
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from scripts import wf03_decision_candidate as candidate
from app import c3_order_units
from app.knowledge_store import digest
from app.business_workspace import Workspace
from app.database import get_db
from app.knowledge_models import KnowledgeRevision, KnowledgeSnapshot
from app.main import app
from app.models import User
from app.workforce_models import WorkforceBrief
from c3_fixtures import withdraw
from knowledge_fixtures import accepted
from test_rs02_contract_alignment import CASES, inputs

METHODS = {"tile": "quantity", "delivery": "delivery", "counter": "demonstration", "check": "comparison"}


@pytest.mark.parametrize("case_id,method", METHODS.items())
def test_locked_terms_observation_hypotheses_and_measurement(case_id, method):
    artifact = candidate.from_locked_archive(case_id)
    projection = next(c["projection"] for c in json.loads(candidate.RS01_PACKETS.read_bytes()) if c["id"] == case_id)
    assert artifact["scope"]["briefed_action"] == projection["task_intent"]["buyer_action"]
    fact, observation = artifact["claims"]
    assert (fact["kind"], observation["kind"]) == ("fact", "observation")
    for claim, original in zip(artifact["claims"], projection["facts"], strict=True):
        assert claim["handle"] == claim["source"]["handle"] == original["id"]
        assert claim["complete_lines"] == [original["wording"], *original["qualifiers"]]
        assert claim["source"]["locator"].endswith(f"{case_id}/{original['id']}")
    research = artifact["research"]
    assert research["method"] == method
    assert {h["option"] for h in research["hypotheses"]} == {"explain_use", "explain_terms"}
    assert len({h["text"] for h in research["hypotheses"]}) == 2
    assert all(h["kind"] == "hypothesis" and h["context_handles"] == ["S1", "S2"] for h in research["hypotheses"])
    assert research["evidence_to_collect"]["channel"] == projection["channel"]
    assert len(research["switch_rule"]["if_both_episodes"]) == 2
    assert research["switch_rule"]["mixed_missing_or_out_of_scope"].startswith("hold")
    assert artifact["measurement"] == dict(status="archive_reference_only", contract=None, execution_authorized=False,
                                            legacy_fixture_definition=projection["measurement_contract"])
    assert artifact["handoff"]["execution_authorized"] is False
    candidate.verify_archive_copy(case_id, artifact)


@pytest.mark.parametrize("mutation", ["swapped_source", "missing_qualifier", "new_promise", "kpi", "promote_hypothesis", "scope"])
def test_reject_unbound_edits(mutation):
    artifact = candidate.from_locked_archive("delivery")
    claim = artifact["claims"][0]
    if mutation == "swapped_source":
        claim["source"] = deepcopy(artifact["claims"][1]["source"])
    if mutation == "missing_qualifier":
        claim["qualifiers"].pop()
    if mutation == "new_promise":
        claim["complete_lines"].append("Guaranteed arrival before noon.")
    if mutation == "kpi":
        artifact["measurement"].update(contract={"target": "100% delivery"}, execution_authorized=True)
    if mutation == "promote_hypothesis":
        artifact["research"]["hypotheses"][0]["kind"] = "fact"
    if mutation == "scope":
        artifact["scope"]["region"] = "Hanoi"
    with pytest.raises(ValueError, match="source-bound"):
        candidate.verify_archive_copy("delivery", artifact)


def test_reject_substituted_archive_and_unknown_case(monkeypatch):
    with pytest.raises(ValueError, match="Unknown"):
        candidate.from_locked_archive("unregistered-case")
    changed = candidate.RS01_PACKETS.read_bytes().replace(b"Whole cartons only", b"All cartons free")
    replacement = SimpleNamespace(read_bytes=lambda: changed)
    monkeypatch.setattr(candidate, "RS01_PACKETS", replacement)
    with pytest.raises(ValueError, match="locked"):
        candidate.from_locked_archive("tile")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("rs02_case", CASES, ids=lambda case: case["id"])
def test_real_scoped_manifest_and_withdrawn_source(api, agency, rs02_case):
    snapshots, setup = inputs(api, agency, rs02_case)
    snapshot = snapshots[0]
    owner = agency[0]

    def read(*, other_scope=None, expected_digest=snapshot["digest"]):
        with contextmanager(app.dependency_overrides[get_db])() as db:
            saved = db.get(KnowledgeSnapshot, snapshot["id"])
            user = db.get(User, owner["id"])
            path = dict(tenant_id=owner["tenant"], client_id=saved.client_id, brand_id=saved.brand_id)
            if other_scope:
                path.update(client_id=next(iter(other_scope["clients"])), brand_id=next(iter(other_scope["brands"])))
            workspace = Workspace(SimpleNamespace(path_params=path), user, db, write=False)
            return candidate.from_manifest(workspace, saved.id, expected_digest, db.get(WorkforceBrief, saved.brief_id))

    artifact = read()
    assert artifact["input"]["digest"] == snapshot["digest"]
    declared = snapshot["projection"]["facts"]
    assert [c["handle"] for c in artifact["claims"]] == [f["id"] for f in declared]
    with contextmanager(app.dependency_overrides[get_db])() as db:
        # Compare source identity and confidential locators against the fixture
        # records independently; the candidate only returns a locator digest.
        sources = {r["id"]: db.get(KnowledgeRevision, r["id"]) for r in setup["sources"]}
    for claim, fact in zip(artifact["claims"], declared, strict=True):
        origin = sources[claim["source"]["source_revision"]]
        entry = origin.data["entries"][0]
        assert claim["source"]["source_digest"] == origin.digest
        assert claim["source"]["locator_sha256"] == digest(entry["locator"])
        assert claim["wording"] == entry["assertion"]["wording"]
        assert claim["qualifiers"] == entry["assertion"]["qualifiers"]
        assert claim["complete_lines"] == c3_order_units.fact_lines(fact, snapshot["projection"])
        if fact.get("price"):
            rendered = " ".join(claim["complete_lines"])
            assert fact["price"]["currency"] == "VND" and "VND" in rendered
            assert str(rs02_case["amount"]) in rendered.replace(".", "").replace(",", "")
        for protected in (entry["locator"], entry["excerpt"], origin.data["publisher"], origin.data["document"]):
            assert protected not in json.dumps(artifact, ensure_ascii=False)
    assert any(rs02_case["qualifier"] in c["complete_lines"] for c in artifact["claims"])
    assert all(c["kind"] == "fact" for c in artifact["claims"])
    assert artifact["research"]["method"] == "vi_general_buying_decision"
    assert len(artifact["research"]["hypotheses"]) == 2
    measure = artifact["measurement"]
    expected = snapshot["projection"].get("measurement_contract")
    assert measure["contract"] == expected
    assert measure["status"] == ("approved_definition_only" if expected else "no_approved_primary")
    assert measure["execution_authorized"] is False
    with pytest.raises(HTTPException) as foreign:
        read(other_scope=agency[2][1][1])
    assert foreign.value.status_code == 404
    with pytest.raises(HTTPException) as stale:
        read(expected_digest="0" * 64)
    assert stale.value.status_code == 409
    accepted(withdraw(api, owner, setup))
    with pytest.raises(HTTPException) as exc:
        read()
    assert exc.value.status_code == 409
