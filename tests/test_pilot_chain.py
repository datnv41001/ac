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
