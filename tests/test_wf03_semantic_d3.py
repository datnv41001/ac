"""Open development regression. Authored replies exercise ingestion; they are not model observations."""

from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException
import pytest

from app.business_workspace import Workspace
from app.database import get_db
from app.knowledge_models import KnowledgeSnapshot
from app.main import app
from app.models import User
from app.workforce_models import WorkforceBrief
from scripts import wf03_semantic_adapter as d3, wf03_semantic_evidence as evidence, wf03_shadow
import campaign_planner_fixtures as planner
from c3_fixtures import withdraw
from knowledge_fixtures import accepted
from test_rs02_contract_alignment import inputs


DATA = Path(__file__).resolve().parents[1] / "docs/evaluation/mi-sprint04"
CASES = json.loads((DATA / "open-regression.json").read_bytes())
# Codex reference answers specified independently from the predicate matcher and fixture coding.
# The deliberately conservative reference abstains when Vietnamese wording lacks a second checkable premise.
REFERENCE = {
    "SC01": ("HOLD", []),
    "SC02": ("input_vs_authority", [("S2", "missing_input"), ("S3", "awaiting_approval")]),
    "SC03": ("operation_vs_permission", [("S2", "operation_step"), ("S3", "awaiting_approval")]),
    "SC04": ("HOLD", []),
    "SC05": ("input_vs_authority", [("S2", "missing_input"), ("S3", "awaiting_approval")]),
    "SC06": ("HOLD", []),
    "SC07": ("comparable_cost_vs_flexibility", [("S2", "compare_quotes"), ("S3", "variable_demand")]),
    "SC08": ("HOLD", []),
}


def mint(api, agency, case):
    brief = case["brief"]
    sources = {s["source_id"]: s for s in case["sources"]}
    facts = planner.facts(brief)
    assert facts[1]["price"] == {k: v for k, v in sources["P1"].items() if k not in ("source_id", "kind")}
    assert facts[0] == {k: sources["S1"][k] for k in ("wording", "qualifiers")}
    facts.extend({k: sources[s][k] for k in ("wording", "qualifiers")} for s in ("S2", "S3"))
    with patch.object(planner, "facts", return_value=facts):
        (snap,), setup = inputs(api, agency, brief)
    handles = {
        s: f["id"] for s, src in sources.items() for f in snap["projection"]["facts"] if (s == "P1" and f.get("price")) or f["wording"] == src.get("wording")
    }
    assert len(set(handles.values())) == 4
    return snap, setup, handles


@contextmanager
def reader(owner, snap, override=None):
    with contextmanager(app.dependency_overrides[get_db])() as db:
        saved = db.get(KnowledgeSnapshot, snap["id"])
        path = {"tenant_id": owner["tenant"], "client_id": saved.client_id, "brand_id": saved.brand_id, **(override or {})}
        ws = Workspace(SimpleNamespace(path_params=path), db.get(User, owner["id"]), db, write=False)
        yield ws, db.get(WorkforceBrief, saved.brief_id)


def coded(case, tag, sheet, handles):
    t = case["external_cards"][tag]
    if t is None:
        return None, None
    a, b = t["observation"], t["condition"]
    card = wf03_shadow.study_card(sheet, handles[a["source_id"]], a["focus"], a["code"], handles[b["source_id"]], b["qualifier"], b["code"])
    return card, wf03_shadow.fingerprint(card)


def reference(case, handles):
    selected, links = REFERENCE[case["brief"]["id"]]
    by_id = {s["source_id"]: s for s in case["sources"]}
    cites = []
    for key, pred in links:
        quote = by_id[key]["wording"].rstrip(".").split(" nhưng ")[-1]
        cites.append(dict(handle=handles[key], quote=quote, predicate=pred, relation="supports"))
    return {"method": selected, "citations": cites}


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("case", CASES, ids=lambda c: c["brief"]["id"])
def test_known_reference(api, agency, case):
    key = case["brief"]["id"]
    snap, _, handles = mint(api, agency, case)
    outputs = {}
    with reader(agency[0], snap) as (ws, brief):
        sheet, _ = d3.live(ws, snap["id"], snap["digest"], brief)
    ref = reference(case, handles)
    for tag in ("B", "A", "C1", "C2"):
        card, lock = coded(case, tag, sheet, handles)
        with reader(agency[0], snap) as (ws, brief):
            if tag == "C1":
                with pytest.raises(ValueError, match="invalid citation"):
                    d3.prepare(ws, snap["id"], snap["digest"], brief, card, lock)
                continue
            ticket, body = d3.prepare(ws, snap["id"], snap["digest"], brief, card, lock)
        with reader(agency[0], snap) as (ws, brief):
            outputs[tag] = d3.accept_replay(ws, brief, ticket, ref, card)
        if tag == "B":
            baseline_body = body
        assert body == baseline_body
    result = outputs["B"]["result"]
    assert result == outputs["A"]["result"] == outputs["C2"]["result"]
    assert outputs["C2"]["coding"] == "semantic_mismatch"
    assert result["method"] == (None if ref["method"] == "HOLD" else ref["method"])
    assert result["measurement"] == sheet["measurement"] and not result["measurement"]["execution_authorized"]
    assert not result["handoff"]["execution_authorized"] and all(x["usage"]["model_calls"] == 0 for x in outputs.values())
    assert case["brief"]["cta"] in result["strategy"]["cta"]
    assert {c["kind"] for c in result["observations"]} == {"observation"}
    assert all(line in result["strategy"]["terms"] for c in result["facts"] + result["unclassified_sources"] for line in c["complete_lines"])
    assert all(
        line in json.loads(body["messages"][1]["content"])["sources"][i]["qualified_lines"]
        for i, c in enumerate(sheet["claims"])
        for line in c["complete_lines"]
    )
    if result["method"]:
        assert len(result["strategy"]["options"]) == len(result["hypotheses"]) == 2
    if directory := os.environ.get("AMC_D3_REPLAY_DIR"):
        doc = dict(
            case=key,
            reference=ref,
            arms={k: o["coding"] for k, o in outputs.items()} | {"C1": "blocked_before_request"},
            request=body,
            estimate=d3.reservation(body),
            output=outputs["B"],
        )
        (Path(directory) / (key + ".json")).write_bytes((json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode())


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_acceptance_rechecks_revocation_scope_and_schema(api, agency):
    case = CASES[4]
    snap, setup, handles = mint(api, agency, case)
    ref = reference(case, handles)
    with reader(agency[0], snap) as (ws, b):
        ticket, _ = d3.prepare(ws, snap["id"], snap["digest"], b)
        with pytest.raises(HTTPException) as stale:
            d3.prepare(ws, snap["id"], "0" * 64, b)
        assert stale.value.status_code == 409
        for bad in ("{broken", dict(ref, confidence=1), dict(ref, citations=[])):
            with pytest.raises(ValueError):
                d3.accept_replay(ws, b, ticket, bad)
        for delta in (dict(handle="foreign-source"), dict(predicate="compare_quotes"), dict(relation="contradicts")):
            bad = deepcopy(ref)
            bad["citations"][0].update(delta)
            with pytest.raises(ValueError):
                d3.accept_replay(ws, b, ticket, bad)
    other = agency[2][1][1]
    with reader(agency[0], snap, {"client_id": next(iter(other["clients"])), "brand_id": next(iter(other["brands"]))}) as (ws, b):
        with pytest.raises(HTTPException) as foreign:
            d3.accept_replay(ws, b, ticket, ref)
        assert foreign.value.status_code == 404
    accepted(withdraw(api, agency[0], setup))
    with reader(agency[0], snap) as (ws, b):
        with pytest.raises(HTTPException) as revoked:
            d3.accept_replay(ws, b, ticket, ref)
        assert revoked.value.status_code == 409


def test_conflicting_observation_and_negated_price_signal():
    def obs(handle, text):
        return {"handle": handle, "source": {"source_revision": handle + "-r1"}, "wording": text}

    claims = [
        obs("x", "Một phiếu ghi bỏ trống kích thước; đã điền đủ kích thước."),
        obs("y", "Một ghi chú khác đang chờ duyệt."),
        obs("z", "Một ghi chú không so giá hai báo giá."),
    ]
    edges = evidence.relations(claims)
    assert evidence.decide(edges) == (None, "conflicting_evidence")
    assert all(e["predicate"] != "compare_quotes" for e in edges)


def test_replay_settlement_never_claims_real_usage():
    body = {"max_tokens": 512}
    for outcome in ("accepted", "invalid_output", "revoked"):
        for missing in (None, [], "12", (True, 1), (1, 513)):
            assert d3.replay_gateway_receipt(body, missing, outcome)["settlement"] == "retain_hold"
        receipt = d3.replay_gateway_receipt(body, (110, 12), outcome)
        assert receipt["settlement"] == "reconcile_verified_usage_once"
        assert receipt["real_calls"] == receipt["ledger_entries"] == receipt["simulated_cost_microusd"] == 0
