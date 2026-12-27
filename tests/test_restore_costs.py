"""WF-22. Balances are necessary but cannot establish either history or authority."""
from copy import deepcopy

import pytest

from scripts.restore_authority import checksum, example
from scripts.restore_rehearsal import expected_point
from scripts.restore_costs import audit, drill, fixture, inventory_digest


def pin_fixture(data):
    data["inventory"] = inventory_digest(data["binding"], data["runs"], data["attempts"])


def rejected(data, reason):
    result = audit(**data)
    assert result == {
        "synthetic": True, "restore": "BLOCKED", "isolation_verified": False, "costs": "BLOCKED", "reason": reason,
    }


def test_costs_are_independent_of_reopening():
    data = fixture()
    original = deepcopy(data)
    result = audit(**data)
    assert original == data
    assert result["costs"] == "PENDING" and result["restore"] == "BLOCKED"
    assert result["held"] == 700 and result["spent"] == 31 and result["pending"] == 1
    assert result["rows"] == 3 and result["binding"] == data["binding"]
    data["attempts"][0]["reserved"] = 0
    data["ledger"][0]["held"] = 0
    data["runs"][0]["exposure"] = 31
    pin_fixture(data)
    pending = audit(**data)
    assert pending["pending"] == 1 and pending["costs"] == "PENDING" and pending["held"] == 0


def test_receipt_replay_after_refund_does_not_resurrect_spend():
    data = fixture(settled=True)
    result = audit(**data)
    assert result["costs"] == "MATCHED" and result["restore"] == "BLOCKED"
    assert (result["held"], result["spent"], result["pending"], result["rows"]) == (0, 31, 0, 5)
    receipts = data["attempts"][0]["receipts"]
    receipts.extend(deepcopy(receipts))
    assert audit(**data) == result
    receipts.append({"ref": "bill", "amount": 99})
    rejected(data, "RECEIPT_CONFLICT")


def test_same_receipt_cannot_pay_a_second_attempt_in_the_tenant():
    data = fixture(settled=True)
    data["attempts"][1]["receipts"].append({"ref": "bill", "amount": 350})
    rejected(data, "RECEIPT_CONFLICT")


def test_receipt_replaces_measured_usage_by_delta_not_by_addition():
    data = fixture(settled=True)
    data["attempts"][1]["receipts"].append({"ref": "correction", "amount": 18})
    correction = data["ledger"][2] | dict(event="receipt", held=0, spent=-13, ref="correction", absolute=18)
    data["ledger"].append(correction)
    data["runs"][0]["exposure"] = 18
    pin_fixture(data)
    assert audit(**data)["spent"] == 18
    correction["spent"] = 18
    rejected(data, "LEDGER_MISMATCH")


def test_unsent_releases_only_its_reservation_and_cannot_be_billed():
    data = fixture()
    data["attempts"][0]["sent"] = False
    data["ledger"].append(data["ledger"][0] | dict(event="unsent", held=-700))
    data["runs"][0]["exposure"] = 31
    pin_fixture(data)
    assert audit(**data)["costs"] == "MATCHED"
    data["attempts"][0]["receipts"] = [{"ref": "unexpected", "amount": 0}]
    rejected(data, "UNSENT")
    data["attempts"][0]["receipts"] = []
    data["attempts"][0]["usage"] = data["attempts"][1]["usage"]
    rejected(data, "UNSENT")


@pytest.mark.parametrize(("key", "value"), [
    ("tenant", "foreign"), ("month", "2026-11-01"), ("run", "foreign"), ("attempt", "unknown"),
    ("held", -1), ("spent", 12), ("ref", "unexpected"), ("absolute", 0),
])
def test_postings_must_match_each_dimension_and_delta(key, value):
    data = fixture()
    data["ledger"][2][key] = value
    rejected(data, "LEDGER_MISMATCH")


@pytest.mark.parametrize("action", ["duplicate_usage", "missing_hold", "order", "balanced_error", "duplicate_bill"])
def test_totals_or_duplicate_delivery_do_not_justify_corrupt_bookings(action):
    data = fixture(settled=True)
    lines = data["ledger"]
    if action == "duplicate_usage":
        lines.append(lines[2])
    elif action == "duplicate_bill":
        lines.append(lines[3])
    elif action == "missing_hold":
        lines.pop(1)
    elif action == "order":
        lines[3], lines[4] = lines[4], lines[3]
    else:
        lines[1]["held"] += 1
        lines[2]["held"] -= 1
    rejected(data, "LEDGER_MISMATCH")


@pytest.mark.parametrize("part", ["runs", "attempts"])
def test_missing_or_duplicated_inventory_is_not_accepted(part):
    data = fixture()
    data[part].append(deepcopy(data[part][0]))
    rejected(data, "INVENTORY")
    data[part].clear()
    rejected(data, "INVALID_COST_EVIDENCE")


def test_mismatched_run_exposure_or_wrong_scope_is_blocked():
    data = fixture()
    data["runs"][0]["exposure"] -= 1
    rejected(data, "EXPOSURE")
    data = fixture()
    data["runs"][0]["scope"]["campaign"] = "outside"
    rejected(data, "INVENTORY")
    data = fixture()
    data["attempts"][0]["run"] = "unknown"
    rejected(data, "INVENTORY")


@pytest.mark.parametrize(("key", "value"), [
    ("reserved", True), ("month", "2026-13-01"), ("month", "2026-12-02"), ("sent", 1), ("reserved", -1),
    ("receipts", [{"ref": "wrong", "amount": 100_000_000_000_001}]), ("usage", {"inputs": 1}),
])
def test_reject_noncanonical_cost_evidence(key, value):
    data = fixture()
    data["attempts"][0][key] = value
    rejected(data, "INVALID_COST_EVIDENCE")


def test_must_be_closed_and_price_at_original_rates():
    data = fixture()
    data["attempts"][0]["closed"] = False
    rejected(data, "OPEN_ATTEMPT")
    data = fixture()
    data["attempts"][1]["usage"]["input_rate"] += 1_000_000
    rejected(data, "LEDGER_MISMATCH")


def test_matching_money_cannot_override_stale_authority_or_checkpoint():
    data = fixture(settled=True)
    data["case"]["reread"]["fence"] = "changed"
    rejected(data, "CUTOVER_CHANGED")
    data["case"]["proof"]["fence"] = "changed"
    rejected(data, "BINDING")
    data = fixture()
    data["case"]["events"].pop()
    rejected(data, "GAP")


def test_drill_reports_only_synthetic_evidence_and_never_reopens():
    reports = drill()
    assert {k: v["costs"] for k, v in reports.items()} == {
        "unknown": "PENDING", "refunded": "MATCHED", "duplicate_usage": "BLOCKED",
        "omitted": "BLOCKED", "conflict": "BLOCKED", "lost_hold": "BLOCKED", "late": "BLOCKED",
    }
    assert all(r["restore"] == "BLOCKED" and r["synthetic"] and not r["isolation_verified"] for r in reports.values())


def test_zero_net_attempt_or_refund_cannot_disappear_even_if_totals_match():
    data = fixture(settled=True)
    data["attempts"].pop(0)
    data["ledger"] = data["ledger"][1:3]
    rejected(data, "INVENTORY")
    data = fixture(settled=True)
    data["runs"][0]["scope"] = data["case"]["target"][1]
    rejected(data, "INVENTORY")


def test_measured_usage_cannot_exceed_reservation_but_a_real_invoice_can():
    data = fixture()
    data["attempts"][1]["reserved"] = 1
    data["ledger"][1]["held"], data["ledger"][2]["held"] = 1, -1
    pin_fixture(data)
    rejected(data, "USAGE_OVER_HOLD")
    data = fixture(settled=True)
    ref = "A " * 79 + "AB"
    data["attempts"][0]["receipts"] = [dict(ref=ref, amount=3000)]
    data["ledger"].pop()
    data["ledger"][3].update(ref=ref, spent=3000, absolute=3000)
    data["runs"][0]["exposure"] = 3031
    pin_fixture(data)
    assert audit(**data)["spent"] == 3031


def test_equal_price_does_not_hide_a_change_of_usage():
    data = fixture()
    data["attempts"][1]["usage"].update(inputs=8, outputs=11)
    rejected(data, "INVENTORY")


def test_same_reference_in_another_tenant_keeps_independent_runs_and_balances():
    case = example(quiet=True)
    points = case["snapshot"]["points"]
    points[1]["scope"]["tenant"] = "elsewhere"
    case["target"] = [p["scope"].copy() for p in points]
    proof = case["proof"]
    proof["anchor"] = checksum(case["snapshot"])
    for row, point in zip(proof["coverage"], points, strict=True):
        row.update(scope=point["scope"].copy(), chain=checksum([proof["anchor"], point]))
    case["reread"] = deepcopy(proof)
    data = dict(case=case, binding=expected_point(case).binding, ledger=[], attempts=[], runs=[])
    for i, scope in enumerate(case["target"]):
        key = dict(run=f"run-{i}", attempt=f"attempt-{i}", tenant=scope["tenant"], month="2026-12-01")
        amount = 10 + i
        data["runs"].append(dict(scope=scope, run=key["run"], exposure=amount))
        data["attempts"].append(dict(**key, reserved=700, sent=True, closed=True, usage=None, receipts=[dict(ref="same", amount=amount)]))
        data["ledger"].extend([
            dict(**key, event="hold", held=700, spent=0),
            dict(**key, event="receipt", held=-700, spent=amount, ref="same", absolute=amount),
        ])
    pin_fixture(data)
    assert audit(**data)["spent"] == 21
    data["runs"][0]["exposure"], data["runs"][1]["exposure"] = 11, 10
    rejected(data, "EXPOSURE")
