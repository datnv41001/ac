"""WF-22. Synthetic writer proofs and live lab denials are separate observations."""
from copy import deepcopy

import pytest
from agency_fixtures import account
from knowledge_fixtures import accepted, bundle, call
from test_knowledge_authorize_identifier_scope import campaign_target

from app.knowledge_store import digest
from scripts.restore_authority import check, checksum, drill, example
from scripts.restore_rehearsal import Blocked, advance, begin


def blocked(case, reason):
    report = check(**case)
    assert report["restore"] == report["preflight"] == "BLOCKED"
    assert report["reason"] == reason and report["isolation_required"] is True
    assert report["synthetic"] and not report["isolation_verified"]
    return report


def test_only_proven_silence_is_reviewable_and_never_reopens():
    case = example(quiet=True)
    baseline = deepcopy(case)
    report = check(**case)
    assert case == baseline
    assert report["preflight"] == "REVIEW_ONLY" and report["restore"] == "BLOCKED"
    assert report["isolation_required"] and not report["isolation_verified"]
    assert report["receipts"] == [] and report["affected"] == []
    case["proof"]["coverage"][0]["quiet"] = False
    case["reread"] = deepcopy(case["proof"])
    blocked(case, "UNCONFIRMED_SILENCE")


@pytest.mark.parametrize("part", ["snapshot", "target", "proof", "reread", "events"])
def test_missing_evidence_is_never_treated_as_silence(part):
    case = example(quiet=True)
    case[part] = None
    blocked(case, "MISSING_EVIDENCE")


@pytest.mark.parametrize("part", ["target", "coverage"])
@pytest.mark.parametrize("change", ["missing", "duplicate", "foreign"])
def test_incomplete_scope_inventory_is_blocked_even_for_a_silent_scope(part, change):
    case = example()
    rows = case["target"] if part == "target" else case["proof"]["coverage"]
    if change == "missing":
        rows.pop()
    elif change == "duplicate":
        rows.append(deepcopy(rows[-1]))
    else:
        (rows[-1] if part == "target" else rows[-1]["scope"])["client"] = "elsewhere"
    case["reread"] = deepcopy(case["proof"])
    blocked(case, "INVENTORY")


@pytest.mark.parametrize("position", [0, 1, 2])
def test_gap_after_snapshot_blocks_the_entire_target(position):
    case = example()
    case["events"].pop(position)
    assert "receipts" not in blocked(case, "GAP")


@pytest.mark.parametrize("key", ["tenant", "client", "brand", "campaign"])
def test_event_must_match_every_scope_dimension(key):
    case = example()
    case["events"][0]["scope"][key] = "private-value"
    assert "private-value" not in str(blocked(case, "EVENT_SCOPE"))


@pytest.mark.parametrize(("field", "value", "reason"), [
    ("issuer", "backup", "INVALID_EVIDENCE"), ("epoch", 2, "STREAM"), ("stream", "other", "STREAM"),
    ("position", True, "INVALID_EVIDENCE"), ("position", 100, "GAP"), ("before", 7, "REVISION"),
    ("after", 5, "REVISION"), ("object_id", "missing", "REVISION"), ("receipt", "f"*64, "RECEIPT"),
    ("operation", "approve", "INVALID_EVIDENCE"), ("extra", "raw", "INVALID_EVIDENCE"),
])
def test_reject_mismatched_or_unrecognized_event(field, value, reason):
    case = example()
    case["events"][0][field] = value
    blocked(case, reason)


def test_replay_is_idempotent_and_a_conflict_cancels_the_whole_projection():
    case = example()
    original = deepcopy(case)
    report = blocked(case, "WITHDRAWN")
    assert case == original
    assert report["affected"] == [{"index": 0, "kinds": ["mandate", "source"]}]
    assert len(set(report["receipts"])) == 3
    case["events"].extend(deepcopy(case["events"]))
    assert check(**case) == report
    case["events"][-1]["receipt"] = "f"*64
    assert "affected" not in blocked(case, "CONFLICT")


def test_valid_looking_replacement_is_still_bound_to_original_chain():
    case = example()
    event = case["events"][0]
    event["event_id"] = "new"
    event["receipt"] = checksum({k: v for k, v in event.items() if k != "receipt"})
    blocked(case, "CHAIN")


@pytest.mark.parametrize(("field", "value", "reason"), [
    ("count", 2, "GAP"), ("high", 99, "GAP"), ("start", 0, "STREAM"),
    ("epoch", 2, "STREAM"), ("chain", "0"*64, "CHAIN"),
])
def test_writer_must_cover_snapshot_through_cutover(field, value, reason):
    case = example()
    case["proof"]["coverage"][0][field] = value
    case["reread"] = deepcopy(case["proof"])
    blocked(case, reason)


def test_cutover_reread_detects_late_withdrawal_even_after_proven_silence():
    case = example(quiet=True)
    case["reread"] = example()["proof"]
    blocked(case, "CUTOVER_CHANGED")
    case["reread"] = deepcopy(case["proof"])
    case["reread"]["fence"] = "new-fence"
    blocked(case, "CUTOVER_CHANGED")


def test_snapshot_and_proof_are_not_interchangeable():
    case = example()
    case["snapshot"]["backup_id"] = "another"
    blocked(case, "ANCHOR")
    case = example()
    case["proof"]["issuer"] = "snapshot"
    blocked(case, "INVALID_EVIDENCE")


def test_campaigns_sharing_a_source_cannot_disagree_about_withdrawal():
    blocked(example(shared=True), "SHARED_DECISION")
    assert check(**example(quiet=True, shared=True))["preflight"] == "REVIEW_ONLY"


def test_reordered_and_twice_withdrawn_decisions_are_not_retries():
    case = example()
    first, second, last = case["events"]
    blocked(case | {"events": [second, first, last]}, "GAP")
    last.update(object_id=first["object_id"], before=first["after"], after=first["after"] + 1)
    blocked(case, "REVISION")


def test_operator_drill_reports_no_verified_isolation_or_reopening():
    reports = drill()
    evidence = drill(evidence=True)
    assert checksum(evidence["fixtures"]) == evidence["fixture_digest"]
    assert {name: check(**case) for name, case in evidence["fixtures"].items()} == evidence["reports"] == reports
    assert {k: v["reason"] for k, v in reports.items()} == {
        "missing_writer": "MISSING_EVIDENCE", "missing_scope": "INVENTORY", "unconfirmed": "UNCONFIRMED_SILENCE",
        "shared": "SHARED_DECISION", "gap": "GAP", "late": "CUTOVER_CHANGED", "withdrawals": "WITHDRAWN", "control": "PROVEN_SILENCE",
    }
    assert all(row["restore"] == "BLOCKED" and row["synthetic"] and not row["isolation_verified"] for row in reports.values())


def test_restore_cannot_reuse_authority_after_source_withdrawal(api, tmp_path):
    owner, path, source, claim, _ = bundle(api)
    target = campaign_target(api, owner, path)
    outsider = account(api, "OtherAgency")
    snap = accepted(call(api, owner, path, "/previews", claims=[claim["id"]], target=target))
    url = path + "/snapshots/" + snap["id"]
    runs = "/api/tenants/" + owner["tenant"] + "/workforce/runs"
    terms = dict(operation="queue", target=target, snapshot_id=snap["id"], digest=snap["digest"])
    assert accepted(api.get(runs, headers=owner["headers"])) == []
    assert accepted(api.get(url, headers=owner["headers"]))["current_authority_issue"] is None
    assert api.get(url, headers=outsider["headers"]).status_code == 404
    assert call(api, outsider, path, "/authorize", **terms).status_code == 404

    tenant, client, brand = path.split("/")[3:8:2]
    scope = dict(tenant=tenant, client=client, brand=brand, campaign=target["campaign_id"])
    inputs = dict(scope=scope, backup_digest=snap["digest"], source_id=source["id"])
    quiet = example(quiet=True, **inputs)
    checkpoint = tmp_path / "paused.sqlite"
    paused = begin(checkpoint, quiet)
    before = accepted(api.get(path + "/revisions/" + source["id"], headers=owner["headers"]))
    assert (before["state"], before["sequence"]) == ("approved", 1)
    revoked = accepted(call(
        api, owner, path, f"/revisions/{source['id']}/events",
        state="withdrawn", expected_sequence=1, expected_digest=source["digest"],
        reason="Synthetic withdrawal after recovery point",
    ))
    assert (revoked["state"], revoked["sequence"]) == ("withdrawn", 2)
    history = accepted(api.get(path + "/revisions/" + source["id"] + "/events", headers=owner["headers"]))
    assert [(row["sequence"], row["state"]) for row in history] == [(1, "approved"), (2, "withdrawn")]
    # Model only this withdrawal. Neither API response is an independent writer.
    case = example(**inputs)
    with pytest.raises(Blocked, match="CUTOVER_CHANGED"):
        advance(checkpoint, quiet | {"reread": case["proof"]}, paused)
    with pytest.raises(Blocked, match="BINDING"):
        advance(checkpoint, case, paused)
    # A fresh drill for the new manifest, never a change of the old checkpoint.
    separate = tmp_path / "withdrawal.sqlite"
    applied = advance(separate, case, begin(separate, case))
    assert applied.receipts == (case["events"][0]["receipt"],)
    event = case["events"][0]
    assert event["object_id"] == revoked["id"] == source["id"]
    assert revoked["digest"] == before["digest"] == source["digest"]
    assert (event["before"], event["after"]) == (before["sequence"], revoked["sequence"])
    blocked(case | {"proof": None}, "MISSING_EVIDENCE")
    blocked(case | {"target": []}, "INVENTORY")
    gap = blocked(case | {"events": []}, "GAP")
    assert blocked(case, "WITHDRAWN")["affected"] == [{"index": 0, "kinds": ["source"]}]

    # Exercise the operator procedure with a safe reason alone. No automatic resolution.
    incidents = f"/api/tenants/{tenant}/support/incidents"
    headers = owner["headers"]
    ticket = accepted(api.post(incidents, headers=headers, json=dict(
        request_key=snap["id"], client_id=client, brand_id=brand, kind="access", severity="p1",
        title="Recovery remains isolated", detail=gap["reason"],
    )))
    incident = incidents + "/" + ticket["id"]
    assigned = accepted(api.post(incident + "/owner", headers=headers, json={"owner_id": owner["id"]}))
    assert assigned["owner_id"] == owner["id"] and assigned["detail"] == "GAP"
    assert api.get(incident, headers=outsider["headers"]).status_code == 404
    accepted(api.post(incident + "/acknowledge", headers=headers))
    accepted(api.post(incident + "/conditions", headers=headers, json={"requirement": "Verify independent withdrawal history"}))
    assert api.post(incident + "/resolution", headers=headers).status_code == 409
    assert accepted(api.get(incident, headers=headers))["status"] == "acknowledged"

    old = accepted(api.get(url, headers=owner["headers"]))
    assert old["canonical"] == snap["canonical"]
    assert digest(old["canonical"]) == old["digest"] == snap["digest"]
    assert old["current_authority_issue"] == "Revision lacks current approved authority"
    denied = call(api, owner, path, "/authorize", **terms)
    assert denied.status_code == 409 and denied.json()["detail"] == old["current_authority_issue"]
    assert accepted(api.get(runs, headers=owner["headers"])) == []
