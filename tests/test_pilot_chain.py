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


def _ordered(pending=False, **limits):
    from scripts.pilot_budget import attach_demo_order

    record = attach_demo_order(demo_record(rework=True), pending=pending)
    order = record["order"]
    order["terms"].update(limits)
    for receipt in order["approvals"].values():
        receipt["terms"].update(limits)
    for edition in record["editions"]:
        edition["estimate"]["terms"].update(limits)
    if pending:
        record["plan"]["terms"].update(limits)
    return record


@pytest.mark.parametrize("field,value", [
    ("order_revision", True), ("limit_minutes", False), ("limit_minutes", 27.0), ("limit_minutes", 0),
    ("limit_minutes", 91), ("limit_vnd", True), ("limit_vnd", -1), ("limit_vnd", "30000"),
    ("expires_at", "2026-12-01T10:20:00+07:00"), ("expires_at", "2026-12-01T12:00:00"),
    ("workflow", "WF-03"), ("tenant_id", "other"), ("rfq_revision", 3.0),
    ("order_digest", "b" * 64), ("source_revision", "other"), ("run_id", "other"), ("document_id", "other"),
])
def test_work_order_requires_the_approved_scope_and_window(field, value):
    _assert_incomplete(_ordered(**{field: value}))


@pytest.mark.parametrize("fault", ["missing", "revoked", "late", "actor", "same_owner", "evidence", "replay",
                                   "cap", "creator", "role", "estimate", "no_order", "parent", "revision", "early"])
def test_approvals_and_estimates_bind_to_exact_work_and_independent_actors(fault):
    record = _ordered()
    order = record["order"]
    owner = order["approvals"]["project"]
    last = record["editions"][1]
    if fault == "missing":
        del order["approvals"]["source"]
    elif fault == "revoked":
        order["state"] = "revoked"
    elif fault == "late":
        owner["at"] = "2026-12-01T01:56:00Z"
    elif fault == "actor":
        owner["actor"] = "DEMO-EDITOR"
    elif fault == "same_owner":
        owner["actor"] = order["approvals"]["source"]["actor"]
    elif fault == "evidence":
        del last["costs"][0]["evidence_id"]
    elif fault == "replay":
        owner["id"] = last["use"]["evidence_id"]
    elif fault == "cap":
        owner["terms"]["limit_vnd"] += 1
    elif fault == "creator":
        last["estimate"]["actor"] = "demo-sales"
    elif fault == "role":
        owner["role"] = "business"
    elif fault == "estimate":
        del last["estimate"]
    elif fault == "no_order":
        del record["order"]
    elif fault == "parent":
        last["estimate"]["parent"] = None
    elif fault == "revision":
        last["estimate"]["revision"] += 1
    else:
        last["estimate"]["at"] = "2026-12-01T09:19:59+07:00"
    _assert_incomplete(record)


@pytest.mark.parametrize("minutes,vnd,state", [(27, 28500, "exhausted"), (27, 30000, "exhausted"),
                                               (28, 28500, "exhausted"), (26, 28500, "blocked"),
                                               (27, 28499, "blocked"), (30, 30000, "within_limit")])
def test_caps_include_all_returns_and_charges_but_not_wait(minutes, vnd, state):
    result = assess_chain(_ordered(limit_minutes=minutes, limit_vnd=vnd), require_order=True)
    assert result["complete"] and result["saved_minutes"] == 8
    budget = result["budget"]
    assert budget["status"] == state
    assert budget["balances"][0] == dict(revision=1, remaining_minutes=minutes - 8, remaining_vnd=vnd - 8500)
    assert budget["remaining_minutes"] == minutes - 27 and budget["remaining_vnd"] == vnd - 28500
    assert bool(budget["issues"]) == (state == "blocked")


def test_overrun_keeps_real_balance_and_earlier_estimate_violation():
    record = _ordered()
    record["editions"][0]["estimate"]["work_minutes"] = 31
    costs = record["editions"][1]["costs"]
    costs.append(dict(costs[0], id="extra", evidence_id="bill", work_minutes=1,
                      human_cost_vnd=0, compute_cost_vnd=0, provider_cost_vnd=1501))
    budget = assess_chain(record)["budget"]
    assert budget["remaining_vnd"] == -1 and budget["remaining_minutes"] == 2
    assert budget["issues"] == ["editions.1.estimated_work", "editions.2.actual_cost"]


@pytest.mark.parametrize("field,value", [("work_minutes", 23), ("total_cost_vnd", 21501), (None, None)])
def test_pending_rework_estimates_are_never_billed(field, value):
    record = _ordered(pending=True)
    if field:
        record["plan"][field] = value
    result = assess_chain(record, check_plan=True)
    assert not result["complete"] and result["saved_minutes"] is None
    assert result["work_minutes"] == 8 and result["total_cost_vnd"] == 8500
    assert result["budget"]["status"] == ("blocked" if field else "within_limit")
    assert result["budget"]["pending"]["revision"] == 2
    assert assess_chain(record)["errors"] == ["plan"]


@pytest.mark.parametrize("key,value", [("revision", 1), ("actor", "demo-qa"), ("actor", "demo-sales"),
                                       ("parent", None), ("work_minutes", True), ("total_cost_vnd", -1),
                                       ("at", "2026-12-01T05:00:00Z"), ("at", "2026-12-01T02:19:59Z")])
def test_pending_work_requires_a_valid_new_revision(key, value):
    record = _ordered(pending=True)
    record["plan"][key] = value
    result = assess_chain(record, check_plan=True)
    assert result["errors"] and "budget" not in result and result["total_cost_vnd"] is None


def test_no_plan_after_completion_or_no_budget_left():
    record = _ordered()
    record["plan"] = _ordered(True)["plan"]
    assert assess_chain(record, check_plan=True)["errors"]
    record = _ordered(True, limit_vnd=8500)
    record["plan"]["total_cost_vnd"] = 0
    assert assess_chain(record, check_plan=True)["budget"]["issues"] == ["plan.exhausted"]
    assert assess_chain(demo_record(), require_order=True)["errors"] == ["order"]


def test_preflight_before_first_version_checks_sources_and_no_usage():
    from scripts.pilot_budget import attach_demo_order

    record = attach_demo_order(_from_sources(), pending=True)
    result = assess_chain(record, check_plan=True, require_sources=True)
    from scripts.pilot_report import render_report
    assert result["budget"]["status"] == "within_limit" and result["editions"] == []
    assert result["guides_checked"] == 0 and "Chưa có bản Guide" in render_report(result)
    assert result["saved_minutes"] is None and result["work_minutes"] == result["total_cost_vnd"] == 0
    record["sources"]["sales"]["value"]["last_event_at"] = "2026-12-01T01:56:00Z"
    assert assess_chain(record, check_plan=True)["errors"] == ["sources.sales"]


def test_order_checks_rfq_before_work_even_when_handoff_is_later():
    from scripts.pilot_budget import attach_demo_order
    from scripts.pilot_report import render_report

    record = attach_demo_order(_from_sources())
    result = assess_chain(record, require_order=True, require_sources=True)
    assert result["guides_checked"] == 1 and "Đã đối chiếu bản ghi Guide" in render_report(result)
    record["sources"]["sales"]["value"]["last_event_at"] = "2026-12-01T01:56:00Z"
    assert assess_chain(record)["errors"] == ["sources.sales"]


def test_rework_report_keeps_prior_estimate_violation_visible():
    from scripts.pilot_report import render_report

    record = _ordered(True)
    record["editions"][0]["estimate"]["total_cost_vnd"] = 30001
    html = render_report(assess_chain(record, check_plan=True))
    assert "Tạm dừng · Bản 1 · Dự toán vượt ngân sách" in html


def test_budget_cli_distinguishes_overrun_and_invalid_evidence(monkeypatch, capsys):
    from io import StringIO
    from scripts.pilot_chain import main

    for flags, record, rc, expected in [
        (["--require-order"], _ordered(limit_vnd=28499), 1, "Vượt ngân sách"),
        (["--require-order"], _ordered(limit_minutes=27), 0, "Đã chạm hạn mức"),
        (["--check-plan"], _ordered(True), 0, "Dự toán bản 2"),
        (["--check-plan"], _ordered(True, limit_minutes=26), 1, "Vượt công"),
        (["--require-order"], demo_record(), 1, "Chưa đủ dữ liệu"),
    ]:
        monkeypatch.setattr("sys.argv", ["pilot_chain", *flags, "--html"])
        monkeypatch.setattr("sys.stdin", StringIO(json.dumps(record)))
        assert main() == rc
        output = capsys.readouterr().out
        assert expected in output and "demo-" not in output and "approval-" not in output
        if "order" not in record:
            assert "20.000" not in output


def _qa_record(before_sales=True):
    from scripts.pilot_budget import attach_demo_order
    from scripts.pilot_chain import guide_reference
    from scripts.pilot_qa import attach_demo_forms, demo_sources

    record = demo_sources(demo_record(rework=True), guide_reference)
    return attach_demo_forms(attach_demo_order(record), before_sales=before_sales)


def test_candidate_checked_before_sales_is_neither_used_nor_billed():
    record = _qa_record()
    result = assess_chain(record, check_handoff=True)
    assert result["handoff_ready"] and result["qa_passed"] and result["guides_checked"] == 2
    assert not result["complete"] and result["saved_minutes"] is None
    assert result["total_cost_vnd"] == 8500 and result["budget"]["pending"]["total_cost_vnd"] == 20000
    assert [r["changes"] for r in result["qa_reviews"]] == [0, 1]
    assert result["qa_reviews"][1]["reader_scores"] == [None] * 8
    assert assess_chain(record)["errors"]
    record["editions"][-1]["estimate"]["work_minutes"] = 23
    result = assess_chain(record, check_handoff=True)
    assert result["qa_passed"] and not result["handoff_ready"] and result["budget"]["issues"] == ["plan.estimated_work"]


@pytest.mark.parametrize("fault", [
    "qa_form", "previous", "sales", "use", "handoff", "costs", "order", "sources", "source_edit", "stale",
    "reviewer", "receipt", "replay", "obligation_replay", "bad_parent", "deadline", "after_qa", "too_early",
    "mismatched_order", "wrong_field", "no_change", "prior_digest", "saves", "minutes", "locale", "rubric",
])
def test_handoff_fails_closed_for_every_edition(fault):
    record = _qa_record()
    first, last = record["editions"]
    form = last["qa_form"]
    if fault in ("order", "sources"):
        del record[fault]
    elif fault == "qa_form":
        del last["qa_form"]
    elif fault == "previous":
        del first["qa_form"]
    elif fault in ("sales", "use", "handoff", "costs"):
        last[fault] = None
    elif fault == "source_edit":
        record["sources"]["guides"][-1]["guide"]["title"] = "private-modified"
    elif fault == "stale":
        last["qa_form"] = deepcopy(first["qa_form"])
    elif fault == "reviewer":
        form["reviewer"] = last["qa"]["creator"]
    elif fault == "receipt":
        form["version"]["revision"] = 2.0
    elif fault == "replay":
        form["criteria"]["cta"]["evidence_id"] = first["qa_form"]["criteria"]["cta"]["evidence_id"]
    elif fault == "obligation_replay":
        form["checks"]["obligations"] = first["qa_form"]["checks"]["obligations"]
    elif fault == "bad_parent":
        first["handoff"]["parent"] = first["qa"]["id"]
    elif fault == "deadline":
        form["at"] = record["order"]["terms"]["expires_at"]
    elif fault == "after_qa":
        first["qa_form"]["at"] = "2026-12-01T02:02:01Z"
    elif fault == "too_early":
        form["at"] = "2026-12-01T02:59:59Z"
    elif fault == "mismatched_order":
        form["version"]["order_digest"] = "e" * 64
    elif fault == "wrong_field":
        form["edits"]["changes"][0]["field"] = "cta"
    elif fault == "no_change":
        form["edits"]["changes"].clear()
    elif fault == "prior_digest":
        form["edits"]["from_digest"] = "b" * 64
    elif fault == "saves":
        form["edits"]["saves"] = True
    elif fault == "minutes":
        form["minutes"]["qa"] = -1
    else:
        form[fault] = "private-invalid"
    result = assess_chain(record, check_handoff=True)
    assert not result["handoff_ready"] and result["saved_minutes"] is None
    assert "private-" not in json.dumps(result)


@pytest.mark.parametrize("criterion", ["context", "sequence", "accuracy", "qualifiers", "audience", "cta", "display", "traceability"])
@pytest.mark.parametrize("value", [None, 0, True, 1.0, 3, -1])
def test_no_missing_or_invalid_qa_score_is_compensated(criterion, value):
    record = _qa_record()
    record["editions"][0]["qa_form"]["criteria"][criterion]["qa"] = value
    result = assess_chain(record, check_handoff=True)
    assert not result["handoff_ready"] and not result["qa_passed"]


def _fault(code, form):
    return dict(code=code, field="steps", source="P1", excerpt="private-quote", expected="private-a",
                observed="private-b", verifier=form["reviewer"])


@pytest.mark.parametrize("fault", ["fact", "steps", "qualifier", "cta", "source", "disclosure", "unsafe"])
def test_critical_findings_override_perfect_scores_and_do_not_disclose_text(fault):
    from scripts.pilot_report import render_report

    record = _qa_record()
    form = record["editions"][0]["qa_form"]
    form["findings"].append(_fault(fault, form))
    result = assess_chain(record, check_handoff=True)
    html = render_report(result)
    assert not result["handoff_ready"] and result["qa_reviews"][0]["issues"] == ["critical"]
    assert "Tạm giữ · Bản 1" in html and result["qa_reviews"][0]["hard_failures"] == [fault]
    if fault == "qualifier":
        assert "Sai điều kiện áp dụng" in html
    assert "private-" not in html + json.dumps(result) and "demo-" not in html


@pytest.mark.parametrize("fault", ["source", "cta", "obligations", "hold", "revise", "rejected"])
def test_explicit_signoff_and_all_obligations_required(fault):
    record = _qa_record()
    form = record["editions"][1]["qa_form"]
    if fault in ("source", "cta"):
        form["checks"][fault] = 1
    elif fault == "obligations":
        form["checks"]["obligations"].clear()
    else:
        form["decision"] = fault
    assert not assess_chain(record, check_handoff=True)["handoff_ready"]


@pytest.mark.parametrize("fault", ["earlier", "late", "actor", "zero", "duration", "estimate", "valid"])
def test_reader_is_separate_from_qa_and_must_follow_studio_approval(fault):
    record = _qa_record()
    edition = record["editions"][1]
    form = edition["qa_form"]
    form["at"] = "2026-12-01T10:30:00+07:00"
    form["criteria"]["context"].update(qa=1, reader=0)
    reader = form["reader"] = dict(actor="private-reader", observer="private-observer", start="2026-12-01T03:00:00Z",
                                   end="2026-12-01T03:10:00Z", read_minutes=3, task_minutes=4, wait_minutes=1,
                                   completed=False, reason="private-reason")
    if fault == "earlier":
        reader["start"] = "2026-12-01T02:59:59Z"
    elif fault == "late":
        reader["end"] = "2026-12-01T03:30:01Z"
    elif fault == "actor":
        reader["observer"] = "DEMO-QA"
    elif fault == "zero":
        reader.update(read_minutes=0, task_minutes=0, completed=True)
    elif fault == "duration":
        reader["read_minutes"] = 6
    elif fault == "estimate":
        edition["estimate"]["work_minutes"] = 10
    result = assess_chain(record, check_handoff=True)
    assert result["handoff_ready"] == (fault == "valid")
    assert "private-" not in json.dumps(result)
    if fault == "valid":
        assert result["qa_reviews"][-1]["reader_scores"][0] == 0
        assert result["qa_reviews"][-1]["scores"][0] == 1


def test_qa_post_use_review_cannot_erase_rejected_evidence_or_claim_savings():
    from scripts.pilot_report import render_report

    record = _qa_record(False)
    result = assess_chain(record, require_qa=True)
    assert result["qa_passed"] and result["complete"] and result["saved_minutes"] == 8
    record["editions"][0]["qa_form"]["decision"] = "hold"
    result = assess_chain(record)
    assert not result["qa_passed"] and result["saved_minutes"] is None and result["total_cost_vnd"] == 28500
    assert "Hậu kiểm QA không đạt" in render_report(result)
    del record["editions"][0]["qa_form"]
    assert assess_chain(record)["errors"]
    assert assess_chain(_ordered(), require_qa=True)["errors"]


def test_cli_qa_modes_and_legacy_sources(monkeypatch, capsys):
    from io import StringIO
    from scripts.pilot_chain import main

    for flags in (["--check-handoff"], ["--require-qa"], ["--check-plan", "--require-qa"]):
        monkeypatch.setattr("sys.argv", ["pilot_chain", "--example", *flags])
        assert main() == 0
        data = capsys.readouterr().out
        monkeypatch.setattr("sys.argv", ["pilot_chain", *flags, "--html"])
        monkeypatch.setattr("sys.stdin", StringIO(data))
        assert main() == 0 and "QA bản 1" in capsys.readouterr().out
        bad = json.loads(data)
        bad["editions"][0]["qa_form"]["decision"] = "hold"
        monkeypatch.setattr("sys.stdin", StringIO(json.dumps(bad)))
        assert main() == 1 and "Tạm giữ" in capsys.readouterr().out
    monkeypatch.setattr("sys.argv", ["pilot_chain", "--html"])
    monkeypatch.setattr("sys.stdin", StringIO(json.dumps(_from_sources())))
    assert main() == 0 and "Đã đối chiếu bản ghi Guide" in capsys.readouterr().out


def _repair_record(before_sales=True):
    from scripts.pilot_repair import attach_demo_repair

    return attach_demo_repair(_qa_record(before_sales))


def _bind_repair_forms(record):
    from scripts.pilot_repair import form_digest

    old, new = record["editions"]
    old["repair_order"]["form_digest"] = form_digest(old["qa_form"])
    new["recheck"]["form_digest"] = form_digest(new["qa_form"])
    new["recheck"]["order_digest"] = form_digest(old["repair_order"])


def test_verified_repair_retains_the_hold_and_charges_it_once():
    from scripts.pilot_report import render_report

    record = _repair_record()
    original = deepcopy(record)
    before = assess_chain(record, check_handoff=True)
    assert record == original and before["handoff_ready"] and not before["complete"]
    assert before["repairs"][0]["status"] == "verified"
    assert before["qa_reviews"][0]["resolved_by"] == 2
    assert before["qa_reviews"][0]["decision"] == "hold" and "critical" in before["qa_reviews"][0]["issues"]
    assert before["editions"][0]["state"] == "held" and before["total_cost_vnd"] == 8500
    assert before["budget"]["remaining_vnd"] == 21500 and before["saved_minutes"] is None
    html = render_report(before)
    assert "Có thể bàn giao" in html and "QA giữ trước Sales" in html and "Đã duyệt lại" in html
    assert "demo-" not in html + json.dumps(before)
    after = assess_chain(_repair_record(False), require_qa=True)
    assert after["qa_passed"] and after["complete"] and after["total_cost_vnd"] == 28500
    assert after["saved_minutes"] == 8


@pytest.mark.parametrize("fault", ["wrong_field", "no_change", "incorrect_quote", "old_expected",
                                   "new_hold", "over_budget", "missing", "expired", "duplicate_id", "false_approval"])
def test_repair_cannot_be_closed_by_an_unrelated_edit_or_claim(fault):
    record = _repair_record()
    old, new = record["editions"]
    issue = old["qa_form"]["findings"][0]
    line = new["recheck"]["resolutions"][0]
    if fault == "wrong_field":
        issue["field"] = line["field"] = "cta"
    elif fault == "no_change":
        issue["field"] = line["field"] = "limitations"
        new["qa_form"]["edits"]["changes"].append(dict(field="limitations", revision=2, reason="fake", kind="edit"))
    elif fault == "incorrect_quote":
        issue["observed"] = "private-not-original"
    elif fault == "old_expected":
        issue["expected"] = "thẻ mục lục"
    elif fault == "new_hold":
        new["qa_form"]["decision"] = "hold"
    elif fault == "over_budget":
        new["estimate"]["total_cost_vnd"] = 21501
    elif fault == "expired":
        new["recheck"]["at"] = record["order"]["terms"]["expires_at"]
    elif fault == "duplicate_id":
        new["recheck"]["id"] = old["costs"][0]["id"]
    elif fault == "false_approval":
        old["qa_form"]["decision"] = "approved"
    _bind_repair_forms(record)
    if fault == "missing":
        del new["recheck"]
    result = assess_chain(record, check_handoff=True)
    assert not result["handoff_ready"] and result["saved_minutes"] is None


@pytest.mark.parametrize("code", ["source", "disclosure", "unsafe"])
def test_ordinary_repair_cannot_clear_an_incident(code):
    record = _repair_record()
    record["editions"][0]["qa_form"]["findings"][0]["code"] = code
    _bind_repair_forms(record)
    result = assess_chain(record, check_handoff=True)
    assert not result["handoff_ready"] and result["errors"] == ["escalate"]


def test_two_findings_of_same_kind_require_separate_evidence():
    record = _repair_record()
    old, new = record["editions"]
    findings = old["qa_form"]["findings"]
    findings.append(dict(findings[0], observed="Túi thẻ", expected="Cách xếp"))
    _bind_repair_forms(record)
    partial = assess_chain(record, check_handoff=True)
    assert not partial["handoff_ready"]
    assert [r["verified"] for r in partial["repairs"][0]["findings"]] == [True, False]
    rows = new["recheck"]["resolutions"]
    rows.append(dict(rows[0], finding=2))
    assert not assess_chain(record, check_handoff=True)["handoff_ready"]
    rows[-1]["evidence_id"] = "private-another"
    assert assess_chain(record, check_handoff=True)["handoff_ready"]


def test_sales_receipt_must_follow_reapproval_not_just_new_qa():
    record = _repair_record(False)
    new = record["editions"][-1]
    new["handoff"]["parent"] = new["qa_form"]["id"]
    assert assess_chain(record)["errors"]
    new["handoff"]["parent"] = new["recheck"]["id"]
    new["recheck"]["at"] = "2026-12-01T10:02:01+07:00"
    assert assess_chain(record)["errors"]


def test_repair_plan_is_separate_from_qa_clearance(monkeypatch, capsys):
    from io import StringIO
    from scripts.pilot_chain import main

    for mode in ("--check-plan", "--check-handoff", "--require-qa"):
        monkeypatch.setattr("sys.argv", ["pilot_chain", "--example-repair", mode])
        assert main() == 0
        data = capsys.readouterr().out
        monkeypatch.setattr("sys.argv", ["pilot_chain", mode])
        monkeypatch.setattr("sys.stdin", StringIO(data))
        assert main() == 0
        result = json.loads(capsys.readouterr().out)
        if mode == "--check-plan":
            assert result["repair_plan_ready"] and not result["qa_passed"] and not result["handoff_ready"]
            assert result["repairs"][0]["status"] == "planned" and result["total_cost_vnd"] == 8500
            record = json.loads(data)
            record["plan"]["work_minutes"] = 23
            assert not assess_chain(record, check_plan=True)["repair_plan_ready"]
        else:
            assert result["qa_passed"] and result["repairs"][0]["status"] == "verified"


@pytest.mark.parametrize("stage", ["repair_order", "recheck"])
@pytest.mark.parametrize("fault", ["early", "late", "no_zone", "scope", "actor", "replay", "parent", "decision"])
def test_repair_receipts_bind_authority_scope_and_event_window(stage, fault):
    record = _repair_record()
    held, revised = record["editions"]
    order = stage == "repair_order"
    event = (held if order else revised)[stage]
    if fault == "early":
        prior = held["qa_form"] if order else revised["qa_form"]
        event["at"] = (datetime.fromisoformat(prior["at"]) - timedelta(seconds=1)).isoformat()
    elif fault == "late":
        event["at"] = revised["qa"]["at"] if order else record["order"]["terms"]["expires_at"]
    elif fault == "no_zone":
        event["at"] = datetime.fromisoformat(event["at"]).replace(tzinfo=None).isoformat()
    elif fault == "scope":
        event["version"] = dict(event["version"], campaign_id="private-other")
    elif fault == "actor":
        event["actor"] = revised["qa"]["creator"]
    elif fault == "replay":
        event["id"] = held["qa"]["id"]
    elif fault == "parent":
        event["parent"] = held["qa"]["id"]
    else:
        event["decision"] = "rejected"
    assert not assess_chain(record, check_handoff=True)["handoff_ready"]


@pytest.mark.parametrize("key", ["handoff", "sales", "use"])
def test_qa_hold_cannot_retroactively_validate_sales(key):
    record = _repair_record()
    record["editions"][0][key] = _qa_record(False)["editions"][1][key]
    assert not assess_chain(record, check_handoff=True)["handoff_ready"]


@pytest.mark.parametrize("fault", [
    "wrong_order", "old_form", "new_form", "wrong_revision", "typed_revision", "missing", "duplicate",
    "unknown_finding", "bool_finding", "other_field", "unverified", "receipt_replay", "evidence_replay",
])
def test_recheck_requires_all_original_findings_with_fresh_evidence(fault):
    record = _repair_record()
    held, revised = record["editions"]
    check = revised["recheck"]
    rows = check["resolutions"]
    row = rows[0]
    if fault == "wrong_order":
        check["order_id"] = record["order"]["terms"]["id"]
    elif fault == "old_form":
        held["qa_form"]["findings"][0]["observed"] = "private-altered"
    elif fault == "new_form":
        revised["qa_form"]["reason"] = "private-altered"
    elif fault == "wrong_revision":
        held["repair_order"]["next_revision"] = revised["guide"]["revision"] + 1
    elif fault == "typed_revision":
        held["repair_order"]["next_revision"] = float(revised["guide"]["revision"])
    elif fault == "missing":
        rows.clear()
    elif fault == "duplicate":
        rows.append(dict(row, evidence_id="private-second"))
    elif fault == "unknown_finding":
        row["finding"] = len(held["qa_form"]["findings"]) + 1
    elif fault == "bool_finding":
        row["finding"] = True
    elif fault == "other_field":
        row["field"] = "cta"
    elif fault == "unverified":
        row["decision"] = "pending"
    elif fault == "receipt_replay":
        row["evidence_id"] = check["id"]
    else:
        row["evidence_id"] = held["qa_form"]["criteria"]["accuracy"]["evidence_id"]
    result = assess_chain(record, check_handoff=True)
    assert not result["handoff_ready"] and "private-" not in json.dumps(result)


@pytest.mark.parametrize("issue", ["source", "obligations", "cta", "score", "missing", "timing", "stale_order", "retained"])
def test_repair_never_waives_unrelated_issues_or_reuses_an_old_authorization(issue):
    from scripts.pilot_repair import form_digest

    record = _repair_record()
    old, new = record["editions"]
    form = old["qa_form"]
    if issue in ("source", "cta"):
        form["checks"][issue] = False
    elif issue == "obligations":
        form["checks"]["obligations"] = {}
    elif issue in ("score", "missing"):
        form["criteria"]["sequence"]["qa"] = 0 if issue == "score" else None
    elif issue == "timing":
        form["minutes"]["qa"] = 10
    elif issue == "retained":
        form["findings"][0]["observed"] = "thẻ mục lục"
    else:
        form["reason"] = "changed after approval"
        old["repair_order"]["form_digest"] = form_digest(form)
    if issue != "stale_order":
        _bind_repair_forms(record)
    result = assess_chain(record, check_handoff=True)
    assert not result["handoff_ready"] and not result["qa_passed"]


def test_repair_verified_findings_do_not_override_a_reviewer_hold():
    from scripts.pilot_report import render_report

    record = _repair_record()
    record["editions"][1]["recheck"]["decision"] = "hold"
    result = assess_chain(record, check_handoff=True)
    assert not result["handoff_ready"] and result["repairs"][0]["status"] == "waiting"
    assert "Chờ duyệt lại" in render_report(result)


def _multi_record():
    from scripts.pilot_multi import multi_demo

    record = multi_demo(_repair_record(False))
    for key in ("handoff", "sales", "use", "costs"):
        del record["editions"][-1][key]
    return record


def _bind_multi(record):
    from scripts.pilot_repair import form_digest

    for held, revised in zip(record["editions"], record["editions"][1:]):
        order, check = held["repair_order"], revised["recheck"]
        order["form_digest"] = form_digest(held["qa_form"])
        if "recheck" in held:
            order["recheck_digest"] = form_digest(held["recheck"])
        check.update(order_digest=form_digest(order), form_digest=form_digest(revised["qa_form"]))


def test_successive_holds_only_close_as_a_block_after_final_approval():
    from scripts.pilot_multi import multi_demo

    record = _multi_record()
    result = assess_chain(record, check_handoff=True)
    assert result["handoff_ready"] and result["total_cost_vnd"] == 14500
    assert [r["status"] for r in result["repairs"]] == ["continued", "verified"]
    assert [r.get("resolved_by") for r in result["qa_reviews"]] == [3, 3, None]
    record["editions"][-1]["recheck"]["decision"] = "hold"
    blocked = assess_chain(record, check_handoff=True)
    assert blocked["handoff_ready"] is False and not any("resolved_by" in r for r in blocked["qa_reviews"])
    paid = assess_chain(multi_demo(_repair_record(False)), require_qa=True)
    assert paid["qa_passed"] and paid["total_cost_vnd"] == 26500 and paid["work_minutes"] == 26
    assert paid["budget"]["remaining_vnd"] == 3500
    record["plan"] = record["editions"].pop()["estimate"]
    record["sources"]["guides"].pop()
    plan = assess_chain(record, check_plan=True)
    assert plan["repair_plan_ready"] and not plan["qa_passed"] and plan["total_cost_vnd"] == 14500
    record["plan"]["total_cost_vnd"] = 15501
    assert not assess_chain(record, check_plan=True)["repair_plan_ready"]


@pytest.mark.parametrize("fault", ["none", "lost", "redirect", "bool", "waived", "duplicate", "changed", "new_source", "excerpt", "already_fixed", "wrong_field", "false_fix"])
def test_pending_finding_must_follow_the_same_failure_one_to_one(fault):
    record = _multi_record()
    first, middle, last = record["editions"]
    issues = first["qa_form"]["findings"]
    issues.append(deepcopy(middle["qa_form"]["findings"][0]))
    answers = middle["recheck"]["resolutions"]
    answers.append(dict(finding=2, decision="pending", carry_to=1, field="cta", evidence_id="carry-2"))
    if fault == "lost":
        answers.pop()
    elif fault == "redirect":
        answers[-1]["carry_to"] = 2
    elif fault == "bool":
        answers[-1]["carry_to"] = True
    elif fault == "waived":
        middle["recheck"]["decision"] = "approved"
    elif fault == "duplicate":
        issues.append(deepcopy(issues[-1]))
        answers.append(dict(answers[-1], finding=3, evidence_id="carry-3"))
    elif fault == "changed":
        issues[-1]["expected"] = "Khác"
    elif fault == "new_source":
        issues[-1]["source"] = "P2"
    elif fault == "excerpt":
        issues[-1]["excerpt"] = "Khác"
    elif fault == "already_fixed":
        issues[-1]["expected"] = middle["qa_form"]["findings"][0]["expected"] = "Bàn giao túi"
    elif fault == "wrong_field":
        answers[-1]["field"] = "title"
    elif fault == "false_fix":
        answers[-1]["decision"] = "verified"
        del answers[-1]["carry_to"]
    _bind_multi(record)
    result = assess_chain(record, check_handoff=True)
    if fault == "none":
        assert result["handoff_ready"] and result["repairs"][0]["findings"][1]["carry_to"] == 1
    else:
        assert result["errors"] and not result.get("handoff_ready")


def test_later_approval_cannot_erase_a_regression_on_an_earlier_field():
    from app.product_guide_runtime import preview
    from app.revision_qa import content_digest

    record = _multi_record()
    last = record["editions"][-1]
    view = record["sources"]["guides"][-1]
    last["qa_form"]["edits"]["changes"].append(dict(field="title", kind="clarify", reason="Đổi tiêu đề", revision=3))
    view["guide"]["title"] = "Túi thẻ mục lục"
    rendered = preview(view["guide"])
    digest = content_digest(rendered["title"], rendered["body"])
    view["content_digest"] = last["guide"]["content_digest"] = digest
    for key in ("qa", "qa_form", "recheck"):
        last[key]["version"]["content_digest"] = digest
    _bind_multi(record)
    assert assess_chain(record, check_handoff=True)["errors"] == ["regression"]


@pytest.mark.parametrize("fault", [
    "missing_check", "missing_digest", "wrong_digest", "stale_check", "check_actor",
    "check_before_qa", "check_after_costs", "order_actor", "order_before_costs", "order_after_estimate",
    "wrong_order", "final_replay", "final_actor", "final_before_qa", "final_expired",
])
def test_second_hold_requires_fresh_recheck_and_authorized_next_order(fault):
    from scripts.pilot_repair import form_digest

    record = _multi_record()
    first, middle, last = record["editions"]
    check, order, final = middle["recheck"], middle["repair_order"], last["recheck"]

    def offset(receipt, seconds):
        return (datetime.fromisoformat(receipt["at"]) + timedelta(seconds=seconds)).isoformat()

    if fault == "missing_check":
        del middle["recheck"]
    elif fault == "missing_digest":
        del order["recheck_digest"]
    elif fault == "wrong_digest":
        order["recheck_digest"] = form_digest(middle["qa_form"])
    elif fault == "stale_check":
        check["id"] = "private-replaced"
        for line in middle["costs"]:
            line["parent"] = check["id"]
        order["parent"] = check["id"]
    elif fault == "check_actor":
        check["actor"] = middle["qa"]["creator"]
    elif fault == "check_before_qa":
        check["at"] = offset(middle["qa_form"], -1)
    elif fault == "check_after_costs":
        check["at"] = offset(middle["costs"][0], 1)
    elif fault == "order_actor":
        order["actor"] = middle["qa"]["reviewer"]
    elif fault == "order_before_costs":
        order["at"] = offset(middle["costs"][-1], -1)
    elif fault == "order_after_estimate":
        order["at"] = offset(last["estimate"], 1)
    elif fault == "wrong_order":
        final["order_id"] = first["repair_order"]["id"]
    elif fault == "final_replay":
        final["id"] = check["id"]
    elif fault == "final_actor":
        final["actor"] = last["qa"]["creator"]
    elif fault == "final_before_qa":
        final["at"] = offset(last["qa_form"], -1)
    else:
        final["at"] = record["order"]["terms"]["expires_at"]
    # Keep downstream digests consistent so the actor and clock cases test those rules.
    if fault in ("check_actor", "check_before_qa", "check_after_costs"):
        order["recheck_digest"] = form_digest(check)
    final["order_digest"] = form_digest(order)
    result = assess_chain(record, check_handoff=True)
    assert not result.get("handoff_ready") and "private-" not in json.dumps(result)


@pytest.mark.parametrize("fault", [
    "absent", "empty", "duplicate", "receipt_replay", "basis_replay", "missing_basis",
    "wrong_parent", "wrong_version", "missing_amount", "over_minutes", "over_vnd",
])
def test_second_hold_never_drops_replays_or_waives_costs(fault):
    record = _multi_record()
    first, middle, last = record["editions"]
    line = middle["costs"][0]
    if fault == "absent":
        del middle["costs"]
    elif fault == "empty":
        middle["costs"].clear()
    elif fault == "duplicate":
        middle["costs"].insert(0, deepcopy(line))
    elif fault == "receipt_replay":
        line["id"] = first["costs"][0]["id"]
    elif fault == "basis_replay":
        line["evidence_id"] = first["costs"][0]["evidence_id"]
    elif fault == "missing_basis":
        del line["evidence_id"]
    elif fault == "wrong_parent":
        line["parent"] = first["qa_form"]["id"]
    elif fault == "wrong_version":
        line["version"] = deepcopy(first["costs"][0]["version"])
    elif fault == "missing_amount":
        del line["provider_cost_vnd"]
    elif fault == "over_minutes":
        last["estimate"]["work_minutes"] = record["order"]["terms"]["limit_minutes"] - sum(
            c["work_minutes"] for item in (first, middle) for c in item["costs"]
        ) + 1
    else:
        last["estimate"]["total_cost_vnd"] = record["order"]["terms"]["limit_vnd"] - sum(
            c[k] for item in (first, middle) for c in item["costs"]
            for k in ("human_cost_vnd", "compute_cost_vnd", "provider_cost_vnd")
        ) + 1
    result = assess_chain(record, check_handoff=True)
    assert not result.get("handoff_ready")
    if fault in ("over_minutes", "over_vnd"):
        assert not result["errors"] and result["budget"]["issues"]
    else:
        assert result["errors"] and result["total_cost_vnd"] is None


def _returned_after_multi_hold(regression):
    from app.product_guide_runtime import preview
    from app.revision_qa import content_digest
    from scripts.pilot_chain import guide_reference
    from scripts.pilot_multi import multi_demo

    record = multi_demo(_repair_record(False))
    third = record["editions"][-1]
    fourth = deepcopy(third)
    del fourth["recheck"], third["use"]
    third["sales"].update(decision="returned", reason="Nêu rõ người nhận ca")
    third["estimate"].update(work_minutes=5, total_cost_vnd=5000)
    third["costs"][0].update(parent=third["sales"]["id"], work_minutes=5, human_cost_vnd=4000)

    views = record["sources"]["guides"]
    view = deepcopy(views[-1])
    view["guide"]["audience"] = "Nhân viên quầy mẫu nhận ca"
    fields = ["audience"]
    if regression:
        view["guide"][regression] = views[0]["guide"][regression]
        fields.append(regression)
    rendered = preview(view["guide"])
    view.update(revision=4, qa_receipt="qa-4", order_review_receipt="qa-4",
                content_digest=content_digest(rendered["title"], rendered["body"]))
    fourth["guide"] = guide_reference(view)
    version = record["scope"] | fourth["guide"]

    def later(event):
        return (datetime.fromisoformat(event["at"]) + timedelta(minutes=30)).isoformat()

    parent = third["sales"]["id"]
    estimate = fourth["estimate"]
    estimate.update(id="estimate-4", revision=4, parent=parent, at=later(estimate),
                    work_minutes=6, total_cost_vnd=6000)
    for stage in ("qa", "qa_form", "handoff", "sales", "use", "cost"):
        event = _receipt(fourth, stage)
        event.update(id=f"{stage}-4", parent=parent, at=later(event), version=version.copy())
        parent = event["id"]
    form = fourth["qa_form"]
    form["started_at"] = estimate["at"]
    form["checks"]["obligations"]["purpose.1"] = "brief-4"
    for key, item in form["criteria"].items():
        item["evidence_id"] = f"item-4-{key}"
    changes = [dict(field=field, kind="clarify", reason="Sửa theo phản hồi", revision=4) for field in fields]
    form["edits"].update(from_revision=3, from_digest=third["guide"]["content_digest"], changes=changes)
    fourth["sales"]["reason"] = "Đã nêu rõ người nhận ca"
    fourth["use"]["evidence_id"] = "observed-4"
    fourth["costs"][0].update(evidence_id="basis-4", work_minutes=6, human_cost_vnd=5000)
    views.append(view)
    record["editions"].append(fourth)
    return record


@pytest.mark.parametrize("regression", [None, "title", "cta"])
def test_sales_return_preserves_all_verified_repairs_through_use(regression):
    record = _returned_after_multi_hold(regression)
    paid = assess_chain(record, require_qa=True)
    for key in ("handoff", "sales", "use", "costs"):
        del record["editions"][-1][key]
    candidate = assess_chain(record, check_handoff=True)
    if regression:
        for result in (candidate, paid):
            assert result["errors"] == ["regression"]
            assert result["qa_passed"] is False and result["saved_minutes"] is None
        assert candidate["handoff_ready"] is False
        return
    assert candidate["handoff_ready"] and candidate["total_cost_vnd"] == 19500
    assert candidate["saved_minutes"] is None
    assert paid["complete"] and paid["qa_passed"] and not paid["budget"]["issues"]
    assert [r["state"] for r in paid["editions"]] == ["held", "held", "returned", "used"]
    assert [r.get("resolved_by") for r in paid["qa_reviews"]] == [3, 3, None, None]
    assert paid["total_cost_vnd"] == 25500 and paid["budget"]["remaining_vnd"] == 4500
    assert paid["work_minutes"] == 25 and paid["saved_minutes"] == 10


def _ledger_record():
    from scripts.pilot_chain import MEASURES
    from scripts.pilot_ledger import attach_demo_ledger
    from scripts.pilot_multi import multi_demo

    return attach_demo_ledger(multi_demo(_repair_record(False)), MEASURES)


@pytest.mark.parametrize("mode", ["--require-qa", "--check-plan", "--check-handoff"])
def test_ledger06_cli_uses_only_incurred_charges(monkeypatch, capsys, mode):
    from io import StringIO
    from scripts.pilot_chain import main

    monkeypatch.setattr("sys.argv", ["pilot_chain", "--example-multi", "--require-ledger", mode])
    assert main() == 0
    data = json.loads(capsys.readouterr().out)
    data["ledger06"]["lines"].reverse()
    monkeypatch.setattr("sys.argv", ["pilot_chain", "--require-ledger", mode])
    monkeypatch.setattr("sys.stdin", StringIO(json.dumps(data)))
    assert main() == 0
    result = json.loads(capsys.readouterr().out)
    used = mode == "--require-qa"
    assert result["ledger06"] == dict(lines=3 if used else 2, workbook_checked=False, held_vnd=14500,
                                      returned_vnd=0, used_vnd=12000 if used else 0)
    assert result["total_cost_vnd"] == (26500 if used else 14500)
    assert result["saved_minutes"] == (9 if used else None)
    assert result["handoff_ready"] is (True if mode == "--check-handoff" else None)
    data["ledger06"]["lines"].pop()
    assert assess_chain(data, check_plan=mode == "--check-plan", check_handoff=mode == "--check-handoff")["errors"]
    monkeypatch.setattr("sys.stdin", StringIO(json.dumps(data)))
    assert main() == 1
    blocked = json.loads(capsys.readouterr().out)
    assert blocked["errors"] == ["ledger06.missing"]
    assert not blocked.get("repair_plan_ready") and not blocked.get("handoff_ready")


def test_ledger06_checks_each_cost_line_and_keeps_a_sales_return():
    from scripts.pilot_chain import MEASURES
    from scripts.pilot_ledger import attach_demo_ledger

    record = _returned_after_multi_hold(None)
    edition = record["editions"][-1]
    charge = edition["costs"][0]
    extra = deepcopy(charge)
    extra.update(id="more-4", evidence_id="basis-extra", human_cost_vnd=1000, work_minutes=1,
                 wait_minutes=0, compute_cost_vnd=0)
    charge.update(human_cost_vnd=4000, work_minutes=5)
    edition["costs"].append(extra)
    attach_demo_ledger(record, MEASURES)
    record["ledger06"]["summary"].update(B7=25, F15_F24=22000, E29=3500, B8=25500)
    result = assess_chain(record, require_ledger=True)
    assert result["errors"] == []
    assert result["ledger06"] == dict(lines=5, workbook_checked=False, held_vnd=14500, returned_vnd=5000, used_vnd=6000)
    a, b = record["ledger06"]["lines"][-2:]
    a["work_minutes"] += 1
    b["work_minutes"] -= 1
    assert assess_chain(record)["errors"] == ["ledger06.work_minutes"]


def test_ledger06_cannot_clear_qa_and_hides_discrepancies():
    from scripts.pilot_report import render_report

    record = _ledger_record()
    record["editions"][-1]["recheck"]["decision"] = "hold"
    result = assess_chain(record)
    assert result["ledger06"]["lines"] == 3 and not result["qa_passed"] and result["saved_minutes"] is None
    record["ledger06"]["summary"]["B3"] = "private-<script>"
    result = assess_chain(record)
    html = render_report(result)
    assert "Tạm giữ · Sổ 06" in html and "private-" not in html and "26.500" not in html
    assert result["total_cost_vnd"] is None and result["saved_minutes"] is None


def test_ledger06_workbook_is_additional_not_a_substitute(monkeypatch):
    from scripts import pilot_sheet

    record = _basis_record()
    assert assess_chain(record, workbook=pilot_sheet.TEMPLATE)["errors"] == ["ledger06.workbook"]
    cells = _workbook06_cells(monkeypatch, record)
    assert assess_chain(record, workbook="demo.xlsx")["ledger06"]["workbook_checked"] is True
    cells["E29"] += 1
    assert assess_chain(record, workbook="demo.xlsx")["errors"] == ["ledger06.workbook"]
    del record["ledger06"]
    assert assess_chain(record, workbook="demo.xlsx")["errors"] == ["ledger06.order"]


def _assert_ledger_blocked(record):
    result = assess_chain(record, require_ledger=True)
    assert result["errors"]
    assert result["total_cost_vnd"] is None and result["saved_minutes"] is None
    assert "private-" not in json.dumps(result).casefold()


@pytest.mark.parametrize("fault", [
    "missing_ledger", "dropped_hold", "extra_copy", "replaced_by_copy", "swapped_ids",
    "swapped_versions", "wrong_parent", "wrong_scope", "wrong_basis", "missing_zero",
    "revision_bool", "minutes_float", "cost_bool", "wait_string", "wait_delta",
    "human_between_versions", "work_between_versions", "compute_to_provider",
])
def test_ledger06_matches_every_receipt_even_with_unchanged_totals(fault):
    record = _ledger_record()
    ledger = record["ledger06"] = deepcopy(record["ledger06"])
    lines = ledger["lines"]
    first, middle, last = lines
    if fault == "missing_ledger":
        del record["ledger06"]
    elif fault == "dropped_hold":
        lines.pop(1)
    elif fault == "extra_copy":
        lines.append(deepcopy(middle))
    elif fault == "replaced_by_copy":
        lines[1] = deepcopy(first)
    elif fault == "swapped_ids":
        first["cost_id"], middle["cost_id"] = middle["cost_id"], first["cost_id"]
    elif fault == "swapped_versions":
        middle["version"], last["version"] = last["version"], middle["version"]
    elif fault == "wrong_parent":
        middle["parent"] = first["parent"]
    elif fault == "wrong_scope":
        middle["version"]["tenant_id"] = "private-tenant"
    elif fault == "wrong_basis":
        last["evidence_id"] = "private-other-basis"
    elif fault == "missing_zero":
        del middle["provider_cost_vnd"]
    elif fault == "revision_bool":
        first["version"]["revision"] = True
    elif fault == "minutes_float":
        middle["work_minutes"] = float(middle["work_minutes"])
    elif fault == "cost_bool":
        middle["provider_cost_vnd"] = False
    elif fault == "wait_string":
        first["wait_minutes"] = str(first["wait_minutes"])
    elif fault == "wait_delta":
        last["wait_minutes"] += 1
    elif fault == "human_between_versions":
        first["human_cost_vnd"] -= 1
        middle["human_cost_vnd"] += 1
    elif fault == "work_between_versions":
        last["work_minutes"] -= 1
        middle["work_minutes"] += 1
    elif fault == "compute_to_provider":
        middle["compute_cost_vnd"] -= 1
        middle["provider_cost_vnd"] += 1
    _assert_ledger_blocked(record)


@pytest.mark.parametrize("cell", ["B3", "B5", "B6", "B7", "F15_F24", "E29", "B8", "missing", "float", "offset"])
def test_ledger06_checks_summary_independently_of_matching_receipts(cell):
    record = _ledger_record()
    summary = record["ledger06"]["summary"]
    if cell == "B3":
        summary[cell] = "private-other-job"
    elif cell == "missing":
        del summary["E29"]
    elif cell == "float":
        summary["B8"] = float(summary["B8"])
    elif cell == "offset":
        summary["F15_F24"] -= 1
        summary["E29"] += 1
    else:
        summary[cell] += 1
    _assert_ledger_blocked(record)


@pytest.mark.parametrize("key,value", [
    ("id", "private-other-order"), ("order_revision", True),
    ("order_revision", 2), ("limit_minutes", 31), ("limit_vnd", 30001),
])
def test_ledger06_requires_the_same_approved_terms(key, value):
    record = _ledger_record()
    ledger = record["ledger06"]
    ledger["terms"] = dict(ledger["terms"], **{key: value})
    if key in ("limit_minutes", "limit_vnd"):
        ledger["summary"]["B5" if key == "limit_minutes" else "B6"] = value
    _assert_ledger_blocked(record)


@pytest.mark.parametrize("missing", [False, True])
def test_ledger06_locates_receipt_by_id_even_when_sorted_differently(missing):
    from scripts.pilot_report import render_report

    record = _ledger_record()
    lines = record["ledger06"]["lines"]
    lines.reverse()
    if missing:
        lines.pop(0)
    else:
        lines[0]["human_cost_vnd"] -= 1
        lines[1]["human_cost_vnd"] += 1
    result = assess_chain(record)
    assert result["ledger_location"] == dict(revision=3, line=None if missing else 1)
    html = render_report(result)
    assert ("Bản 3 · Thiếu" if missing else "Bản 3 · Dòng 1 · Kiểm phí nhân công") in html
    assert "26.500" not in html and "demo-" not in html


def _basis_record():
    from scripts.pilot_basis import attach_demo_basis

    return attach_demo_basis(_ledger_record())


@pytest.mark.parametrize("mode", ["--require-qa", "--check-plan", "--check-handoff"])
def test_basis06_cli_keeps_estimates_out_and_links_active_receipts(monkeypatch, capsys, mode):
    from io import StringIO
    from scripts.pilot_chain import main

    monkeypatch.setattr("sys.argv", ["pilot_chain", "--example-multi", "--require-basis", mode])
    assert main() == 0
    data = json.loads(capsys.readouterr().out)
    monkeypatch.setattr("sys.argv", ["pilot_chain", "--require-basis", mode])
    monkeypatch.setattr("sys.stdin", StringIO(json.dumps(data)))
    assert main() == 0
    result = json.loads(capsys.readouterr().out)
    expected = [{"revision": i, "cells": [address, "G29"]} for i, address in enumerate(["G17", "G21", "G22"], 1)]
    assert result["ledger06"]["basis"] == (expected if mode == "--require-qa" else expected[:2])
    rows = data["ledger06"]["rows"]
    rows["G29"]["basis_id"] = rows["G17"]["basis_id"].upper()
    monkeypatch.setattr("sys.stdin", StringIO(json.dumps(data)))
    monkeypatch.setattr("sys.argv", ["pilot_chain", mode])
    assert main() == 1  # Declared rows always opt in, even without the switch.
    blocked = json.loads(capsys.readouterr().out)
    assert blocked["errors"] == ["ledger06.basis"] and blocked["basis_cell"] == "G29"
    assert not blocked.get("handoff_ready") and not blocked.get("repair_plan_ready")
    assert blocked["saved_minutes"] is None and blocked["total_cost_vnd"] is None


def test_basis06_zero_receipt_needs_a_single_explicit_link():
    record = _basis_record()
    edition = record["editions"][-1]
    extra = deepcopy(edition["costs"][0])
    extra.update(id="extra-3", evidence_id="extra-basis", work_minutes=0, wait_minutes=0, human_cost_vnd=0,
                 compute_cost_vnd=0, provider_cost_vnd=0)
    edition["costs"].append(extra)
    ledger = record["ledger06"]
    ledger["lines"].append(dict(ledger["lines"][-1], cost_id=extra["id"], evidence_id=extra["evidence_id"],
                                work_minutes=0, wait_minutes=0, human_cost_vnd=0, compute_cost_vnd=0, provider_cost_vnd=0))
    assert assess_chain(record)["errors"] == ["ledger06.allocation"]
    ledger["rows"]["G24"]["minutes"]["extra-basis"] = 0
    result = assess_chain(record)
    assert not result["errors"] and result["ledger06"]["basis"][-1]["cells"] == ["G22", "G24", "G29"]
    ledger["rows"]["G23"]["minutes"]["extra-basis"] = 0
    assert assess_chain(record)["errors"] == ["ledger06.basis"]


def test_basis06_allows_shared_rows_and_split_receipts_in_any_order():
    record = _basis_record()
    ledger = record["ledger06"]
    rows = ledger["rows"]
    first, second, last = ledger["lines"]
    a, b = first["evidence_id"], second["evidence_id"]
    # The second receipt earns 1,000 on the shared row and 4,000 on its own row.
    rows["G17"]["minutes"] = {a: 8, b: 1}
    rows["G21"].update(minutes={b: 5}, rate_vnd=48000)
    # A provider-only receipt and a mixed receipt each appear exactly once in G29.
    for index, line, provider in ((0, first, 500), (2, last, 400)):
        for source in (record["editions"][index]["costs"][0], line):
            source["compute_cost_vnd"] -= provider
            source["provider_cost_vnd"] += provider
    rows["G29"]["receipts"].reverse()
    ledger["lines"].reverse()
    ledger["rows"] = dict(reversed(list(rows.items())))
    result = assess_chain(record, require_basis=True)
    assert result["errors"] == [] and result["complete"]
    assert (result["work_minutes"], result["total_cost_vnd"], result["saved_minutes"]) == (26, 26500, 9)
    assert result["ledger06"]["workbook_checked"] is False
    output = json.dumps(result)
    assert all(row["basis_id"] not in output for row in rows.values())
    assert all(line["evidence_id"] not in output for line in ledger["lines"])


def test_basis06_accumulates_fractional_labor_per_receipt_before_comparison():
    record = _basis_record()
    ledger = record["ledger06"]
    first = ledger["lines"][0]
    key = first["evidence_id"]
    # 7 * 59999 + 1 * 59947 = 60 * 7999. The implied hourly rate is 59992.5.
    ledger["rows"]["G17"].update(minutes={key: 7}, rate_vnd=59999)
    ledger["rows"]["G24"].update(minutes={key: 1}, rate_vnd=59947)
    first["human_cost_vnd"] = record["editions"][0]["costs"][0]["human_cost_vnd"] = 7999
    ledger["summary"].update(F15_F24=23999, B8=26499)
    result = assess_chain(record, require_basis=True)
    assert result["errors"] == []
    assert (result["work_minutes"], result["human_cost_vnd"], result["total_cost_vnd"]) == (26, 23999, 26499)


@pytest.mark.parametrize("fault", [
    "absent", "missing_zero", "missing_allocation", "extra_row", "extra_field", "reused_basis",
    "blank_basis", "bool_rate", "negative_rate", "float_minutes", "bool_minutes", "unknown_receipt",
    "cost_id", "swap", "shift_minutes", "shift_vnd", "shift_fraction", "direct_missing",
    "direct_duplicate", "direct_unknown", "direct_wrong_type", "direct_zero", "private_rate",
])
def test_basis06_rejects_unbound_or_misallocated_rows_without_disclosing_inputs(fault):
    from scripts.pilot_report import render_report

    record = _basis_record()
    ledger = record["ledger06"]
    rows = ledger["rows"]
    first, second, _ = ledger["lines"]
    a, b = first["evidence_id"], second["evidence_id"]
    left, right = rows["G17"], rows["G21"]
    direct = rows["G29"]["receipts"]
    if fault == "absent":
        del ledger["rows"]
    elif fault == "missing_zero":
        del rows["G27"]
    elif fault == "missing_allocation":
        del rows["G35"]
    elif fault == "extra_row":
        rows["G25"] = dict(basis_id="private-unknown")
    elif fault == "extra_field":
        rows["G31"]["notes"] = "private-note"
    elif fault == "reused_basis":
        rows["G35"]["basis_id"] = left["basis_id"]
    elif fault == "blank_basis":
        rows["G15"]["basis_id"] = " "
    elif fault == "bool_rate":
        rows["G15"]["rate_vnd"] = False
    elif fault == "negative_rate":
        rows["G15"]["rate_vnd"] = -1
    elif fault == "float_minutes":
        left["minutes"] = {a: 8.0}
    elif fault == "bool_minutes":
        left["minutes"] = {a: 7}
        rows["G24"].update(minutes={a: True}, rate_vnd=60000)
    elif fault == "unknown_receipt":
        left["minutes"] = {"private-unrelated": 8}
    elif fault == "cost_id":
        left["minutes"] = {first["cost_id"]: 8}
    elif fault == "swap":
        left["minutes"], right["minutes"] = {b: 8}, {a: 6}
    elif fault == "shift_minutes":
        # Preserve each receipt's labor cost and total minutes across the workbook.
        left.update(minutes={a: 10}, rate_vnd=48000)
        right.update(minutes={b: 4}, rate_vnd=75000)
    elif fault in ("shift_vnd", "shift_fraction"):
        # Transfer 2 VND or 0.4 VND between receipts without changing total labor.
        left["rate_vnd"] += 15 if fault == "shift_vnd" else 3
        right["rate_vnd"] -= 20 if fault == "shift_vnd" else 4
    elif fault == "direct_missing":
        direct.pop()
    elif fault == "direct_duplicate":
        direct.append(direct[0])
    elif fault == "direct_unknown":
        direct[0] = "private-unrelated"
    elif fault == "direct_wrong_type":
        rows["G29"]["receipts"] = dict.fromkeys(direct)
    elif fault == "direct_zero":
        # Keep the direct total unchanged while leaving a zero-cost receipt in G29.
        for index, line, delta in ((0, first, -500), (1, second, 500)):
            record["editions"][index]["costs"][0]["compute_cost_vnd"] += delta
            line["compute_cost_vnd"] += delta
    elif fault == "private_rate":
        left["rate_vnd"] = 98765431
    result = assess_chain(record, require_basis=True)
    assert result["errors"] and all(error.startswith("ledger06.") for error in result["errors"])
    assert not result["complete"] and not result["qa_passed"]
    assert result["total_cost_vnd"] is None and result["saved_minutes"] is None
    output = json.dumps(result) + render_report(result)
    assert all(value not in output for value in ("private-", "98765431", "98.765.431", "26.500", a, b))


def _workbook06_cells(monkeypatch, record):
    """Keep the reference template and all validation. Substitute only the filled copy."""
    from scripts import pilot_sheet

    ledger = record["ledger06"]
    cells = {key: ledger["summary"][key] for key in ("B3", "B5", "B6", "E29")}
    cells.update(A35="private-asset", B35=0, C35=0, D35="private-no-allocation",
                 E27=0, E28=0, E30=0, E31=0)
    for address, row in ledger["rows"].items():
        cells[address] = row["basis_id"]
        if "minutes" in row:
            cells["C" + address[1:]] = sum(row["minutes"].values())
            cells["D" + address[1:]] = row["rate_vnd"]

    load = pilot_sheet._load
    template = []

    def load_copy(path):
        if not template:
            assert path == pilot_sheet.TEMPLATE
            template.append(load(path))
            return template[0]
        assert path.name == "demo.xlsx"
        reference, formulas = template.pop()
        return reference | cells, formulas.copy()

    monkeypatch.setattr(pilot_sheet, "_load", load_copy)
    return cells


def test_workbook06_accepts_exact_fractional_split(monkeypatch):
    record = _basis_record()
    rows = record["ledger06"]["rows"]
    # Each row has fractional VND. The same receipt still totals exactly 8,000 VND.
    evidence, = rows["G17"]["minutes"]
    rows["G15"].update(minutes={evidence: 1}, rate_vnd=60007)
    rows["G17"].update(minutes={evidence: 7}, rate_vnd=59999)
    _workbook06_cells(monkeypatch, record)
    result = assess_chain(record, workbook="demo.xlsx")
    assert result["errors"] == [] and result["ledger06"]["workbook_checked"] is True
    assert result["work_minutes"] == 26 and result["total_cost_vnd"] == 26500


@pytest.mark.parametrize("fault", [
    "none", "unknown", "duplicate", "swap", "zero", "direct", "allocation",
    "minutes", "rates", "swap_inputs", "fraction_transfer", "missing_rows", "missing_row",
])
def test_workbook06_checks_basis_even_with_identical_totals(monkeypatch, fault):
    from scripts.pilot_report import render_report

    record = _basis_record()
    ledger = record["ledger06"]
    cells = _workbook06_cells(monkeypatch, record)
    if fault == "unknown":
        cells["G17"] = "private-unknown"
    elif fault == "duplicate":
        cells["G17"] = cells["G21"]
    elif fault == "swap":
        cells["G17"], cells["G21"] = cells["G21"], cells["G17"]
    elif fault in ("zero", "direct", "allocation"):
        cells[{"zero": "G27", "direct": "G29", "allocation": "G35"}[fault]] = "private-replacement"
    elif fault == "minutes":
        cells.update(C17=7, C21=5, C22=14)
    elif fault == "rates":
        cells.update(D17=60015, D21=49980)
    elif fault == "swap_inputs":
        cells.update(C17=6, D17=50000, C21=8, D21=60000)
    elif fault == "fraction_transfer":
        # Move 24/60 VND between receipts in both sources. Rounding would hide it.
        cells.update(D17=60003, D21=49996)
        ledger["rows"]["G17"]["rate_vnd"] = cells["D17"]
        ledger["rows"]["G21"]["rate_vnd"] = cells["D21"]
    elif fault == "missing_rows":
        del ledger["rows"]
    elif fault == "missing_row":
        del ledger["rows"]["G15"]
    assert sum(cells[f"C{i}"] for i in range(15, 25)) == 26
    assert sum(cells[f"C{i}"] * cells[f"D{i}"] for i in range(15, 25)) == 24000 * 60
    result = assess_chain(record, workbook="demo.xlsx")
    if fault == "none":
        assert result["errors"] == [] and result["ledger06"]["workbook_checked"] is True
        return
    assert result["errors"] and all(code.startswith("ledger06.") for code in result["errors"])
    assert result["total_cost_vnd"] is None and result["saved_minutes"] is None
    assert result["qa_passed"] is False and "ledger06" not in result
    html = render_report(result)
    output = json.dumps(result, ensure_ascii=False) + html
    assert "private-" not in output and "26.500" not in html
    for line in ledger["lines"]:
        assert line["evidence_id"] not in output and line["cost_id"] not in output


@pytest.mark.parametrize("field", ["B3", "B6", "E29"])
def test_basis06_rejects_summary_inputs_that_cannot_fit_sheet(field):
    from scripts.pilot_basis import reconcile_basis

    ledger = _basis_record()["ledger06"]
    ledger["summary"][field] = "a" * 257 if field == "B3" else 10**15
    with pytest.raises(ValueError, match="ledger06.summary"):
        reconcile_basis(ledger)


def test_basis06_duplicate_code_reports_only_the_fixed_address():
    from scripts.pilot_report import render_report

    record = _basis_record()
    rows = record["ledger06"]["rows"]
    rows["G17"]["basis_id"] = "private-<script>"
    rows["G35"]["basis_id"] = "PRIVATE-<SCRIPT>"
    result = assess_chain(record)
    assert result["basis_cell"] == "G35"
    html = render_report(result)
    assert "Ô G35" in html and "private-" not in html.lower() and "26.500" not in html
