from copy import deepcopy
import json

import pytest

from app import measurement_integrity
from scripts import wf03_strategy_decisions as decisions
from mi03_study import DATA


def sheet(method=None, reason="unsupported_task_evidence_combination"):
    claims = [dict(handle=k, wording="Nguồn " + k, qualifiers=["Phạm vi " + k],
                   source={"source_revision": k + "-v1"}) for k in ("a", "b", "c", "p")]
    return {"claims": claims, "measurement": {"contract": None}, "analysis": {"method": method, "reason": reason,
            "hypotheses": [], "question": None}, "studio": {"research": {}, "strategy": {}, "measurement": {}}}


def render(row, action="rfq", signal="price_comparison", boundary="scope_limit", change=None):
    context = {"references": dict(term="a", episode="b", counter="c", price="p"),
               "role_note": "Bộ phận sử dụng lập phiếu. Mua hàng xác nhận phạm vi.", "cta": "Gửi nhu cầu cụ thể."}
    brief = {"objective": "So sánh hai phương án", "audience": "Người mua", "requirements": [context["cta"]],
             "cta": "Yêu cầu báo giá", "buyer_action": action}
    card = {"observation": {"handle": "b", "code": signal, "focus": "điều kiện sử dụng"},
            "condition": {"handle": "a", "code": boundary}}
    if change:
        change(context, card)
    decisions._compose(row, brief, card, context, "vi-VN")
    return row


@pytest.mark.parametrize("action,signal,boundary,method", [
    ("rfq", "test_condition", "technical_check", "use_case_vs_fit_test"),
    ("rfq", "price_comparison", "scope_limit", "comparable_cost_vs_flexibility"),
    ("appointment", "operation_change", "decision_owner", "operation_vs_permission"),
])
def test_method_uses_coded_buying_constraint(action, signal, boundary, method):
    row = render(sheet(), action, signal, boundary)
    analysis = row["analysis"]
    assert analysis["method"] == method and len(analysis["switch"]) == 2
    assert all(h["kind"] == "hypothesis" and h["context"] for h in analysis["hypotheses"])
    assert all(route["editor_action"] in row["studio"]["strategy"]["execution"] for route in analysis["switch"])
    assert row["studio"]["measurement"]["measurement_method"] == decisions.NO_PRIMARY
    assert row["studio"]["measurement"]["measurable_action"] == "Gửi nhu cầu cụ thể."


@pytest.mark.parametrize("reason", ["missing_observation_coding", "unbound_episode_or_qualifier", "coding_or_input_revision_changed"])
def test_bad_binding_cannot_select_a_new_method(reason):
    row = render(sheet(reason=reason))
    assert row["analysis"]["status"] == "HOLD" and not row["analysis"]["hypotheses"]
    for term in ("phiếu gốc", "người giữ bước", "Tiếp tục khi", "Mua hàng"):
        assert term in row["analysis"]["otherwise"]


@pytest.mark.parametrize("change", [
    lambda c, a: c["references"].update(counter="a"),
    lambda c, a: a["condition"].update(handle="c"),
    lambda c, a: c.update(cta="Xuất bản ngay"),
])
def test_refuse_unbound_editor_input(change):
    with pytest.raises(ValueError):
        render(sheet(), change=change)


def test_approved_contract_keeps_all_terms():
    r = sheet()
    contract = measurement_integrity.terms(dict(business_outcome="appointment.completed_per_confirmed",
                                                version="appointment-measurement/1", owner_role="sales_operations", window_days=12))
    contract.update(id="approved", revision=7, digest="fixed")
    r["measurement"].update(contract=deepcopy(contract), status="approved_definition_only", execution_authorized=False)
    render(r)
    assert r["measurement"]["contract"] == contract
    assert r["studio"]["measurement"]["measurement_method"] == measurement_integrity.statement(contract, "vi-VN")


def test_registered_price_revisions_preserve_remaining_terms():
    rows = json.loads((DATA / "known-briefs.json").read_bytes())
    selected = {r["fixture"]["id"]: r for r in rows if r["revision"] == 2}
    assert len(rows) == 12 and set(selected) == {"HO05", "HO06", "HO09", "HO10"}
    for key, amount in zip(("HO05", "HO06", "HO09", "HO10"), (390000, 280000, 510000, 240000), strict=True):
        item = selected[key]
        price, = [s for s in item["fixture"]["source_records"] if s["source_id"] == "P1"]
        assert item["previous_price"]["unit"] == "service"
        assert price == {**item["previous_price"], "unit": "visit"}
        assert price["amount_minor"] == amount and price["currency"] == "VND"

