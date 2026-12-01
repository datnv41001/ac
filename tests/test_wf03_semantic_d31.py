from copy import deepcopy
import json
from unittest.mock import patch

from fastapi import HTTPException
import pytest

from scripts import wf03_semantic_d31 as candidate
from test_wf03_semantic_d3 import CASES, mint, reader, reference
from c3_fixtures import withdraw
from knowledge_fixtures import accepted


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("case", CASES, ids=lambda c: c["brief"]["id"])
def test_minted_schema_and_only_supplied_citations(api, agency, case):
    snap, _, handles = mint(api, agency, case)
    ref = reference(case, handles)
    with reader(agency[0], snap) as (ws, brief):
        ticket, body = candidate.prepare(ws, snap["id"], snap["digest"], brief)
    sources = json.loads(body["messages"][1]["content"])["sources"]
    schema = body["response_format"]["json_schema"]["schema"]
    ids = schema["$defs"]["Citation"]["properties"]["handle"]["enum"]
    assert ids == [s["id"] for s in sources] and set(ids) == set(handles.values())
    with reader(agency[0], snap) as (ws, brief):
        out = candidate.accept_reference(ws, brief, ticket, ref)
        held = candidate.accept_reference(ws, brief, ticket, {"method": "HOLD", "citations": []})
    assert held["result"]["decision"] == "HOLD"
    assert held["result"]["hypotheses"] == held["result"]["evidence_relations"] == held["model_citations"] == []
    assert out["model_citations"] == ref["citations"]
    assert [{k: e[k] for k in ("handle", "quote", "relation", "predicate")} for e in out["result"]["evidence_relations"]] == ref["citations"]
    assert not out["result"]["handoff"]["execution_authorized"] and not out["result"]["measurement"]["execution_authorized"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_no_repair_and_fresh_acceptance(api, agency):
    case = CASES[1]
    snap, setup, handles = mint(api, agency, case)
    owner = agency[0]
    with reader(owner, snap) as (ws, brief):
        ticket, body = candidate.prepare(ws, snap["id"], snap["digest"], brief)
        ctx = json.loads(body["messages"][1]["content"])
        src = ctx["sources"][0]
        hold = {"method": "HOLD", "citations": [dict(handle=src["id"], quote=src["text"], relation="insufficient", predicate="fit_test")]}
        assert candidate.accept_reference(ws, brief, ticket, hold)["model_citations"] == hold["citations"]
        bad_quotes = [" ", src["text"] + "!", next(s["text"] for s in ctx["sources"] if s["id"] != src["id"])]
        qualified = next(line for s in ctx["sources"] for line in s["qualified_lines"] if line not in src["text"])
        for change in [dict(handle=ctx["buyer"]), dict(handle="foreign"), *(dict(quote=q) for q in [*bad_quotes, qualified])]:
            supplied = deepcopy(hold)
            supplied["citations"][0].update(change)
            before = deepcopy(supplied)
            with pytest.raises(ValueError):
                candidate.accept_reference(ws, brief, ticket, supplied)
            assert supplied == before
        with pytest.raises(ValueError, match="unsupported_method"):
            candidate.accept_reference(ws, brief, ticket, dict(method="input_vs_authority", citations=[]))
        sheet, release = candidate.d3.live(ws, snap["id"], snap["digest"], brief)
        for field in ("measurement", "handoff"):
            changed = deepcopy(sheet)
            changed[field]["execution_authorized"] = True
            with patch.object(candidate.d3, "live", return_value=(changed, release)), pytest.raises(ValueError, match="research_only_authority"):
                candidate.accept_reference(ws, brief, ticket, hold)
        with pytest.raises(HTTPException) as stale:
            candidate.prepare(ws, snap["id"], "0" * 64, brief)
        assert stale.value.status_code == 409
    other = agency[2][1][1]
    with reader(owner, snap, {"client_id": next(iter(other["clients"])), "brand_id": next(iter(other["brands"]))}) as (ws, brief):
        with pytest.raises(HTTPException) as foreign:
            candidate.accept_reference(ws, brief, ticket, hold)
        assert foreign.value.status_code == 404
    accepted(withdraw(api, owner, setup))
    with reader(owner, snap) as (ws, brief):
        with pytest.raises(HTTPException) as revoked:
            candidate.accept_reference(ws, brief, ticket, hold)
        assert revoked.value.status_code == 409


def test_schema_tracks_nonfixture_handles():
    sheet = dict(scope={"audience": "buyer"}, claims=[dict(handle=h, wording="observation", complete_lines=[]) for h in ["spec-71", "episode-9"]])
    release = dict(objective="objective", buyer_action="buyer action")
    schema = candidate.request(sheet, release)["response_format"]["json_schema"]["schema"]
    assert schema["$defs"]["Citation"]["properties"]["handle"]["enum"] == ["spec-71", "episode-9"]
    sheet["claims"].append(sheet["claims"][0])
    with pytest.raises(ValueError, match="invalid_manifest_handles"):
        candidate.request(sheet, release)
