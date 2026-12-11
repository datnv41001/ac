"""The stability summary: counts and rates come from the saved facts, a failed run is kept, and agreement is measured."""

from scripts.strategy_stability import OPEN_OUTCOME, request_digests, summarise

SKILL = "c3_skills_strategy"
OTHER = "c3_skills_research"


def call(skill, prompt, value, seconds, **changes):
    body = {"messages": [{"role": "user", "content": prompt}], "response_format": {"json_schema": {"name": skill, "schema": {}}}, "temperature": 0.2}
    return {"attempt_id": f"{skill}-{prompt}-{value}", "skill": skill, "input_tokens": 500, "output_tokens": 40, "reported": True, "seconds": seconds,
            "raw_output": {"field": value}, **request_digests(body), **changes}


def returned(number, calls, issues=(), outcomes=(), editorial=(), staff_fields=4):
    return {"number": number, "runtime_s": 60.0 + number, "attempts": list(calls),
            "run": {"id": f"run-{number}", "state": "awaiting_qa", "deliverable_id": f"doc-{number}", "checkpoint_count": len(calls)},
            "studio": {"quality_issues": list(issues), "groups": {}}, "findings": [{"field": "title", "outcome": outcome} for outcome in outcomes],
            "editorial_fields": list(editorial), "staff_fields": staff_fields}


def failed():
    """A run that never produced a document: its one call was refused and its facts are still on disk."""
    return {"number": 9, "runtime_s": 1.0, "attempts": [call(SKILL, "same brief", None, 1.25, reported=False, raw_output=None, error="gateway refused")],
            "run": {"id": "run-9", "state": "failed", "deliverable_id": None}}


def test_counts_rates_and_cost_come_from_the_saved_runs_and_a_failed_run_stays_in_them():
    runs = [returned(1, [call(OTHER, "same brief", "a", 10.0), call(SKILL, "same brief", "x", 20.0)]),
            returned(2, [call(OTHER, "same brief", "a", 12.0), call(SKILL, "same brief", "y", 30.0)]), failed()]
    summary = summarise(runs)
    assert (summary["runs"], summary["completed"], summary["completion_rate"], summary["states"]) == (3, 2, 0.667, {"awaiting_qa": 2, "failed": 1})
    assert (summary["attempts"], summary["failed_attempts"]) == (5, 1)
    assert (summary["tokens"]["in"], summary["tokens"]["out"]) == (2500, 200)
    assert summary["tokens"]["per_run"] == [{"number": 1, "in": 1000, "out": 80}, {"number": 2, "in": 1000, "out": 80}, {"number": 9, "in": 500, "out": 40}]
    assert summary["latency_s"]["per_call"] == {"n": 5, "min": 1.25, "mean": 14.65, "max": 30.0}
    assert summary["latency_s"]["per_skill"][SKILL] == {"n": 3, "min": 1.25, "mean": 17.083, "max": 30.0}
    assert summary["latency_s"]["per_run"] == {"n": 3, "min": 1.0, "mean": 41.333, "max": 62.0}
    assert summary["model_values_in_preview"] == 0


def test_review_block_counts_what_the_product_would_not_pass_untouched():
    clean = returned(1, [call(SKILL, "b", "x", 9.0)], outcomes=("verified", "editorial"), editorial=["strategy.rationale"], staff_fields=11)
    blocked = returned(2, [call(SKILL, "b", "y", 9.0)], issues=[{"group": "measurement", "field": "test_hypothesis", "reason": "repetition"}],
                       outcomes=("verified", OPEN_OUTCOME, OPEN_OUTCOME), staff_fields=11)
    review = summarise([clean, blocked])["review"]
    assert (review["needs_edit"], review["needs_edit_rate"], review["runs_with_open_findings"]) == (1, 0.5, [2])
    assert (review["quality_issues"], review["quality_issue_reasons"]) == (1, {"repetition": 1})
    assert review["findings_by_outcome"] == {"editorial": 1, "unresolved": 2, "verified": 2}
    assert review["fields_equal_to_studio_suggestion"] == {"1": 1, "2": 0} and review["staff_fields"] == [11]
    # Nothing completed, so there is no document to judge: the rate is unknown, not zero.
    assert summarise([failed()])["review"]["needs_edit_rate"] is None and summarise([failed()])["completion_rate"] == 0.0
    assert summarise([])["completion_rate"] is None


def test_agreement_separates_the_brief_the_settings_and_the_model_text():
    def agreement(*runs):
        return summarise(list(runs))["agreement"]

    same_input = agreement(returned(1, [call(SKILL, "same brief", "x", 1.0)]), returned(2, [call(SKILL, "same brief", "y", 1.0)]))
    assert same_input["same_input_in_every_run"] and not same_input["identical_returns"]
    assert same_input["input_versions"] == same_input["request_versions"] == {SKILL: 1} and same_input["distinct_values"] == {SKILL + ".field": 2}
    other_prompt = agreement(returned(1, [call(SKILL, "same brief", "x", 1.0)]), returned(2, [call(SKILL, "other brief", "y", 1.0)]))
    assert not other_prompt["same_input_in_every_run"] and other_prompt["input_versions"] == {SKILL: 2}
    same_text = agreement(returned(1, [call(SKILL, "same brief", "x", 1.0)]), returned(2, [call(SKILL, "same brief", "x", 1.0)]))
    assert same_text["identical_returns"] and same_text["same_in_every_run"] == [SKILL + ".field"]
    # One completed run agrees with nothing, and a failed run adds no field to compare.
    single = agreement(returned(1, [call(SKILL, "same brief", "x", 1.0)]), failed())
    assert not single["same_input_in_every_run"] and not single["identical_returns"] and single["fields"] == 1


def test_request_digests_separate_the_messages_from_schema_and_settings():
    base = {"messages": [{"role": "user", "content": "brief"}], "response_format": {"json_schema": {"name": "s", "schema": {"a": 1}}}, "temperature": 0.2}
    same_prompt_new_schema = {**base, "response_format": {"json_schema": {"name": "s", "schema": {"a": 2}}}}
    new_prompt = {**base, "messages": [{"role": "user", "content": "another brief"}]}
    digests = [request_digests(body) for body in (base, same_prompt_new_schema, new_prompt)]
    assert digests[0]["input_digest"] == digests[1]["input_digest"] != digests[2]["input_digest"]
    assert len({digest["request_digest"] for digest in digests}) == 3 and request_digests(base) == digests[0]
