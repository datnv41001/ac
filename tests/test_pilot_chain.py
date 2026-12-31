"""Synthetic WF-06 chains must withhold both totals when evidence breaks."""

import json
from copy import deepcopy
from datetime import datetime, timedelta

import pytest

from scripts.pilot_chain import assess_chain, demo_record


def _assert_incomplete(record):
    result = assess_chain(record)
    assert result["complete"] is False
    assert result["errors"]
    assert result["total_cost_vnd"] is None
    assert result["saved_minutes"] is None
    assert "private-" not in json.dumps(result).casefold()


def _receipt(edition, stage):
    return edition["costs"][0] if stage == "cost" else edition[stage]


@pytest.mark.parametrize("stage", ["guide", "qa", "handoff", "sales", "use", "costs"])
def test_missing_receipt_blocks_totals(stage):
    record = demo_record()
    del record["editions"][0][stage]
    _assert_incomplete(record)


@pytest.mark.parametrize("stage", ["qa", "handoff", "sales", "use", "cost"])
@pytest.mark.parametrize("field", ["case_id", "rfq_id", "document_id", "revision", "content_digest"])
def test_receipt_must_match_the_entire_guide_version(stage, field):
    record = demo_record()
    receipt = _receipt(record["editions"][0], stage)
    version = receipt["version"].copy()
    old = version[field]
    if field == "content_digest":
        version[field] = old[:-1] + ("1" if old.endswith("0") else "0")
    elif isinstance(old, int):
        version[field] = old + 1
    else:
        version[field] = "private-old-version"
    receipt["version"] = version
    _assert_incomplete(record)


@pytest.mark.parametrize("stage,field", [
    ("qa", "reviewer"), ("handoff", "recipient"), ("sales", "actor"), ("use", "actor"),
])
def test_self_review_or_wrong_recipient_blocks_totals(stage, field):
    record = demo_record()
    receipt = record["editions"][0][stage]
    receipt[field] = receipt["creator"] if stage == "qa" else "private-other-recipient"
    _assert_incomplete(record)


@pytest.mark.parametrize("previous,stage", [
    ("qa", "handoff"), ("handoff", "sales"), ("sales", "use"), ("use", "cost"),
])
def test_receipt_cannot_predate_its_parent(previous, stage):
    record = demo_record()
    edition = record["editions"][0]
    parent_time = datetime.fromisoformat(edition[previous]["at"])
    _receipt(edition, stage)["at"] = (parent_time - timedelta(seconds=1)).isoformat()
    _assert_incomplete(record)


@pytest.mark.parametrize("stage,field,value", [
    ("sales", "reason", " "),
    ("use", "action", "accepted"),
    ("use", "action", ""),
    ("use", "evidence_id", ""),
    ("use", "parent", "private-old-sales"),
    ("cost", "parent", "private-old-use"),
])
def test_acceptance_requires_separate_use_and_linked_costs(stage, field, value):
    record = demo_record()
    edition = record["editions"][0]
    assert edition["sales"]["decision"] == "accepted"
    _receipt(edition, stage)[field] = value
    _assert_incomplete(record)


@pytest.mark.parametrize("mutation", [
    "replay", "reused_id", "empty", "work_minutes", "human_cost_vnd", "compute_cost_vnd", "provider_cost_vnd",
])
def test_costs_must_be_present_unique_and_numeric(mutation):
    record = demo_record()
    costs = record["editions"][0]["costs"]
    if mutation == "replay":
        costs.append(deepcopy(costs[0]))
    elif mutation == "reused_id":
        costs[0]["id"] = record["editions"][0]["sales"]["id"]
    elif mutation == "empty":
        costs.clear()
    else:
        costs[0][mutation] = True
    _assert_incomplete(record)


def test_rework_totals_exclude_wait_and_include_all_cost_lines():
    record = demo_record(rework=True)
    result = assess_chain(record)
    assert result["complete"] and not result["sources_checked"]
    assert [(r["state"], r["total_cost_vnd"]) for r in result["editions"]] == [("returned", 8500), ("used", 20000)]
    assert result["total_cost_vnd"] == 28500 and result["saved_minutes"] == 8 and result["wait_minutes"] == 5
    rows = record["editions"][-1]["costs"]
    rows.append(dict(rows[0], id="retry", work_minutes=10, wait_minutes=0, human_cost_vnd=300, compute_cost_vnd=0))
    result = assess_chain(record)
    assert result["saved_minutes"] == -2 and result["total_cost_vnd"] == 28800
    assert "demo-" not in json.dumps(result)


@pytest.mark.parametrize("fault", ["parent", "role", "withdrawn", "mixed", "scope", "clock", "invisible", "duplicate", "source"])
def test_rework_must_preserve_origin_and_keep_the_previous_return(fault):
    record = demo_record(rework=True)
    first, last = record["editions"]
    if fault == "parent":
        last["qa"]["parent"] = None
    elif fault == "role":
        last["qa"]["creator"] = first["qa"]["reviewer"]
    elif fault == "withdrawn":
        first["sales"]["decision"] = "withdrawn"
    elif fault == "mixed":
        last["guide"]["run_id"] = "other-run"
        for k in ("qa", "handoff", "sales", "use", "cost"):
            _receipt(last, k)["version"]["run_id"] = "other-run"
    elif fault == "scope":
        last["qa"]["version"]["rfq_revision"] = float(record["scope"]["rfq_revision"])
    elif fault == "clock":
        last["qa"]["at"] = "2026-12-01T11:00:00+12:00"
    elif fault == "invisible":
        last["qa"]["reviewer"] = last["qa"]["creator"] + "\u034f"
    elif fault == "duplicate":
        last["use"]["evidence_id"] = first["costs"][0]["id"]
    else:
        last["costs"][0]["version"]["source_revision"] = "P1-v1"
    _assert_incomplete(record)


def _from_sources():
    from app.knowledge_store import canonical, digest
    from app.product_guide_runtime import EDITION, preview
    from app.revision_qa import content_digest
    from scripts.pilot_chain import guide_reference

    rows = [dict(id="purpose.1", field="purpose", text="private-test")]
    order = dict(obligations=rows, digest=digest(canonical(rows)))
    guide = dict(version=EDITION, choices={"layout": "numbered"}, title="Guide", audience="Demo",
                 use_case="Counter", steps=["Step"], limitations=[], wording="Step", cta="Demo",
                 source_map={"steps": ["P1"]}, locale="en-US")
    rendered = preview(guide)
    view = dict(status="approved", revision=2, run_id="demo-run", document_id="demo-guide",
                content_digest=content_digest(rendered["title"], rendered["body"]), guide=guide,
                qa_receipt="qa-2", order_review_receipt="qa-2", work_order=order,
                guide_review=dict(order_digest=order["digest"], sequence="ordered", obligations={"purpose.1": "met"}))
    receipt = dict(id="demo-acceptance", campaign_id="demo-campaign", plan_id="demo-plan",
                   actor="demo-sales", entity="leads", entity_id="demo-rfq", kind="sales",
                   desk_role="sales_recipient", step="accept", value=dict(
                       id="demo-rfq", plan_id="demo-plan", revision=3, state="accepted", assignee_id="demo-sales",
                       feedback=[dict(actor="demo-sales", step="accept", text="private-note")],
                       sales_accepted=True, missing=[], last_event_at="2026-12-01T01:50:00Z"))
    return dict(demo_record(reference=guide_reference(view)), sources=dict(guides=[view], sales=receipt))


def test_checked_sources_do_not_disclose_their_payload():
    record = _from_sources()
    result = assess_chain(record, require_sources=True)
    assert result["complete"] and result["sources_checked"]
    assert "private-" not in json.dumps(result)
    del record["sources"]
    assert not assess_chain(record, require_sources=True)["complete"]


@pytest.mark.parametrize("fault", ["approval", "guide", "review", "version", "campaign", "receipt", "date", "plan", "wrong_sales"])
def test_internal_consistency_cannot_replace_independent_sources(fault):
    record = _from_sources()
    view, event = record["sources"]["guides"][0], record["sources"]["sales"]
    if fault == "approval":
        view["status"] = "rejected"
    elif fault == "guide":
        view["guide"]["steps"][0] = "Edited"
    elif fault == "review":
        view["guide_review"]["obligations"]["purpose.1"] = "missing"
    elif fault == "version":
        view["revision"] += 1
    elif fault == "campaign":
        event["campaign_id"] = "sibling"
    elif fault == "receipt":
        event["id"] = "other"
    elif fault == "date":
        event["value"]["last_event_at"] = "2026-12-01T09:00:00Z"
    elif fault == "plan":
        event["value"]["plan_id"] = "other"
    else:
        event["actor"] = "private-not-assigned"
    _assert_incomplete(record)


def test_pilot_chain_cli_redacts_outputs_and_refuses_duplicates(capsys, monkeypatch):
    from io import StringIO
    from scripts.pilot_chain import main

    for flags, body, code in [
        (["--example"], "", 0),
        ([], '{"synthetic":true,"synthetic":false}', 2),
        (["--require-sources"], json.dumps(demo_record()), 1),
        (["--html"], json.dumps({"synthetic": False}), 1),
        (["--html", "--require-sources"], json.dumps(_from_sources()), 0),
    ]:
        monkeypatch.setattr("sys.argv", ["pilot_chain", *flags])
        monkeypatch.setattr("sys.stdin", StringIO(body))
        assert main() == code
        output = capsys.readouterr()
        assert "private-" not in output.out + output.err
        if "--html" in flags:
            assert "demo-" not in output.out
            assert ("Đã đối chiếu" in output.out) == (code == 0)
            assert ("20.000 đ" in output.out) == (code == 0)
