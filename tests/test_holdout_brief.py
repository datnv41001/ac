"""Evaluation briefs reach the Strategy journey without losing their content, and the benchmark totals stay plain counts."""

from holdout_brief import brief_case

from scripts.strategy_stability import aggregate, gate, summarise

HOLDOUT = {
    "id": "seller-01", "persona": "seller", "workflow": "WF-03",
    "company": "Lá Phố", "brand": "Lá Phố", "product": "Túi vải hai quai SEH-101", "sku": "SEH-101", "market": "Việt Nam", "locale": "vi-VN", "region": "Huế",
    "channel": "trang sản phẩm", "audience": "Khách mua lẻ tại Huế", "objective": "Giúp khách mua lẻ đặt túi đựng sách tại Huế", "cta": "Đặt túi theo mẫu",
    "kpi": "Yêu cầu đã xác nhận cho SEH-101", "kpi_unit": "yêu cầu", "kpi_window": "21 ngày", "kpi_method": "Đếm một lần mỗi yêu cầu được xác nhận.",
    "hypotheses": ["Khách có thể cần xác nhận mẫu vải nâu trước khi quyết định."],
    "facts": [
        {"id": "scope-card", "wording": "Túi vải hai quai SEH-101 có lựa chọn mẫu vải nâu.", "qualifiers": "Chỉ áp dụng tại Huế."},
        {"id": "commercial-card", "category": "price", "wording": "Giá 97.000 VND/chiếc.", "qualifiers": "Chỉ áp dụng tại Huế cho mẫu vải nâu.", "quantity": "1",
         "price": {"amount_minor": 97000, "currency": "VND", "unit": "piece", "basis_quantity": "1", "moq": "1", "tier_min": "1", "tier_max": None, "tax": "included",
                   "conditions": ["Chỉ áp dụng tại Huế cho mẫu vải nâu."]}},
    ],
}


def test_a_holdout_brief_keeps_its_content_in_the_case_shape():
    case = brief_case(HOLDOUT)
    assert case["buyer_action"] == "purchase"  # the holdout names no action; its channel does
    assert {key: case[key] for key in ("company", "product", "sku", "audience", "objective", "kpi", "cta", "market", "locale", "region", "channel", "hypotheses", "kpi_method", "kpi_unit", "kpi_window")} == {
        key: HOLDOUT[key] for key in ("company", "product", "sku", "audience", "objective", "kpi", "cta", "market", "locale", "region", "channel", "hypotheses", "kpi_method", "kpi_unit", "kpi_window")}
    description, price = case["facts"]
    assert (description["wording"], description["qualifiers"]) == (HOLDOUT["facts"][0]["wording"], [HOLDOUT["facts"][0]["qualifiers"]])
    assert (price["category"], price["wording"], price["qualifiers"], price["quantity"]) == ("price", HOLDOUT["facts"][1]["wording"], [HOLDOUT["facts"][1]["qualifiers"]], "1")
    assert price["price"] == {key: value for key, value in HOLDOUT["facts"][1]["price"].items() if value is not None}


def test_a_frozen_brief_keeps_its_own_buyer_action():
    frozen = HOLDOUT | {"id": "v2-01", "channel": "web", "buyer_action": "sample_request"}
    assert brief_case(frozen)["buyer_action"] == "sample_request"


def _run(number, **changes):
    """One saved first return with the keys summarise() reads."""
    attempt = {"skill": "c3_skills_director", "input_digest": "a" * 64, "request_digest": "b" * 64, "input_tokens": 10, "output_tokens": 3, "seconds": 1.0, "reported": True,
               "raw_output": {"primary_assignment": "one"}}
    return {"number": number, "attempts": [attempt], "run": {"state": "awaiting_qa", "deliverable_id": "d"}, "studio": {"quality_issues": []}, "findings": [],
            "editorial_fields": [], "staff_fields": 11, "runtime_s": 2.0, "model_values_in_preview": [], **changes}


def test_aggregate_counts_briefs_and_runs_without_a_composite_score():
    result = aggregate([summarise([_run(1), _run(2)]), summarise([_run(1)])])
    assert (result["briefs"], result["runs"], result["completed"], result["completion_rate"]) == (2, 3, 3, 1.0)
    assert (result["briefs_with_one_input_version"], result["briefs_with_identical_returns"]) == (1, 1)  # a single run cannot show agreement
    assert (result["attempts"], result["failed_attempts"], result["needs_edit"], result["needs_edit_rate"]) == (3, 0, 0, 0.0)
    assert (result["tokens"]["in"], result["tokens"]["out"]) == (30, 9)
    assert result["tokens"]["per_run"] == {"in": {"n": 3, "min": 10, "mean": 10.0, "max": 10}, "out": {"n": 3, "min": 3, "mean": 3.0, "max": 3}}
    assert result["latency_s"]["per_call"] == {"n": 3, "min": 1.0, "mean": 1.0, "max": 1.0}
    assert result["latency_s"]["per_run"] == {"n": 3, "min": 2.0, "mean": 2.0, "max": 2.0}
    assert (result["quality_issue_reasons"], result["findings_by_outcome"]) == ({}, {})


LISTED = [{"id": "F1", "category": "description"}, {"id": "F2", "category": "price"}]


def _three_roles(number, strategy_input="c", text="one"):
    roles = [("c3_skills_director", "a", "one"), ("c3_skills_research", "b", text), ("c3_skills_strategy", strategy_input, "one")]
    return _run(number, attempts=[{"skill": skill, "input_digest": digest, "request_digest": digest, "input_tokens": 1, "output_tokens": 1, "seconds": 1.0,
                                   "reported": True, "raw_output": {"field": value}} for skill, digest, value in roles])


def test_the_gate_says_its_sentence_and_prints_the_returns_beside_it():
    same = summarise([_three_roles(1), _three_roles(2)]), [LISTED, LISTED]
    assert gate({"x": same}) | {"briefs": None} == {"briefs": None, "passed": True, "identical_returns": True}
    other_text = summarise([_three_roles(1), _three_roles(2, text="two")]), [LISTED, LISTED]
    result = gate({"x": same, "y": other_text})
    assert (result["passed"], result["identical_returns"]) == (True, False)  # the sentence is about inputs only


def test_the_gate_fails_on_a_second_input_a_swapped_fact_a_missing_role_or_nothing_measured():
    swapped = list(reversed(LISTED))
    runs = [_three_roles(1), _three_roles(2)]
    for summary, projections in (
        (summarise([_three_roles(1), _three_roles(2, strategy_input="d")]), [LISTED, LISTED]),
        (summarise(runs), [LISTED, swapped]),
        (summarise(runs), []),
        (summarise([_run(1), _run(2)]), [LISTED, LISTED]),  # the director alone is not all three roles
        (summarise([_three_roles(1)]), [LISTED]),  # one run cannot show agreement
    ):
        assert gate({"x": (summary, projections)})["passed"] is False
    assert gate({})["passed"] is False
