"""Synthetic WF-06 observations exercise readiness only."""

import json

from scripts.pilot_evidence import assess


def observation():
    return dict(
        workflow="WF-06", source_revision="private-source", artifact_revision="private-v2",
        creator="private-author", reviewer="private-checker", recipient="private-reader",
        reviewed_revision="private-v2", used_revision="private-v2", use_confirmed=True,
        manual_minutes=30, work_minutes=12, human_cost_vnd=8000, compute_cost_vnd=400, provider_cost_vnd=25,
    )


def test_complete_observation_reports_totals_without_echoing_inputs():
    record = observation()
    result = assess(dict(record, notes="private-note"))
    assert result == assess(record)
    assert result["complete"] is True and result["missing"] == []
    assert result["saved_minutes"] == 18 and result["total_cost_vnd"] == 8425
    assert "private-" not in json.dumps(result).lower()
    result = assess(dict(record, work_minutes=0, human_cost_vnd=0, compute_cost_vnd=0, provider_cost_vnd=0))
    assert result["complete"] is True and result["saved_minutes"] == 30 and result["total_cost_vnd"] == 0


def test_missing_evidence_self_review_and_unconfirmed_or_stale_use():
    record = observation()
    assert "reviewer" in assess(dict(record, reviewer="private-author\u200b"))["missing"]
    assert "source_revision" in assess(dict(record, source_revision="\u200b"))["missing"]
    empty = assess({})
    assert empty["complete"] is False and empty["missing"] == sorted(record)
    assert empty["saved_minutes"] is None and empty["total_cost_vnd"] is None
    invalid = dict(workflow="WF-07", source_revision=" ", reviewer=" PRIVATE-Author ", recipient=42,
                   reviewed_revision="private-v1", used_revision="private-v3", use_confirmed=1)
    result = assess(dict(record, **invalid, work_minutes=35))
    assert result["complete"] is False and result["missing"] == sorted(invalid)
    assert result["saved_minutes"] == -5 and result["total_cost_vnd"] == 8425
    assert "private-" not in json.dumps(result).lower()


def test_invalid_numbers_suppress_only_the_affected_total():
    record = observation()
    for field in ("manual_minutes", "work_minutes", "human_cost_vnd", "compute_cost_vnd", "provider_cost_vnd"):
        for value in (-1, True, False, 1.5, "9", None, *([0] if field == "manual_minutes" else [])):
            result = assess(dict(record, **{field: value}))
            assert result["complete"] is False and result["missing"] == [field], (field, value)
            if field.endswith("_minutes"):
                assert result["saved_minutes"] is None and result["total_cost_vnd"] == 8425
            else:
                assert result["saved_minutes"] == 18 and result["total_cost_vnd"] is None

def test_cli_rejects_duplicate_fields_and_does_not_echo(monkeypatch, capsys):
    from io import StringIO
    from scripts.pilot_evidence import main

    for record, expected in [('{"workflow":"private-note","workflow":"WF-06"}', 2), ("[]", 2), ('{"a":NaN}', 2), ('{"b":Infinity}', 2),
                             ("{}", 1), (json.dumps(observation()), 0)]:
        monkeypatch.setattr("sys.stdin", StringIO(record))
        assert main() == expected
        output = capsys.readouterr()
        assert "private-" not in output.out + output.err
