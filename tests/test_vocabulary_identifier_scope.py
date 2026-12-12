"""Matrix row 3, identifiers that are names from a fixed vocabulary: a record of another scope named in such a field is refused before any lookup."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app import c3_assets
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from test_sandbox_command_scope import commission, lab


def proposal(snaps):
    return {"expected_revision": 0, "target_outcome": CASES[1]["kpi"], "budget_vnd": 30000, "duration_days": 30, "secondary_rfq": True, "manifest_ids": [s["id"] for s in snaps]}


def test_a_record_of_another_scope_is_not_a_vocabulary_value_and_is_refused_before_any_lookup(api):
    _, foreign = commission(api, *lab(api, "VocabOther"))
    owner, base, campaign, client, brand, viewer = lab(api, "VocabPlan")
    engine = base + "/campaigns/" + campaign + "/engine"
    snaps, _ = prepare_inputs(api, owner, viewer, client, brand, campaign, CASES[1], workflows=(c3_assets.LANDING,))
    # The other tenant's real plan id, named as an intake field of this tenant's plan: refused before any lookup; no plan is left behind.
    key = uuid4().hex
    refused = api.post(engine + "/plans", headers=owner["headers"], json=proposal(snaps) | {"key": key, "intake_fields": [{"id": foreign["id"]}]})
    assert refused.status_code == 422, refused.text[:200]
    state = api.get(engine + "/planner", headers=owner["headers"]).json()
    assert (state["active"], state["proposed"]) == (None, None)
    # Control: the same request id is free, and the field names the other tenant's plan lists are plain vocabulary: they build this tenant's own contract.
    names = [{"id": field["id"]} for field in foreign["intake_contract"]["fields"]]
    draft = accepted(api.post(engine + "/plans", headers=owner["headers"], json=proposal(snaps) | {"key": key, "intake_fields": names}))
    assert draft["intake_contract"]["selection"] == "plan" and [field["id"] for field in draft["intake_contract"]["fields"]] == [name["id"] for name in names]
    assert draft["id"] != foreign["id"]

    owner, base, campaign, client, brand, viewer = lab(api, "VocabSandbox")
    root, plan = commission(api, owner, base, campaign, client, brand, viewer)
    path = root + "/sandbox"
    now = datetime.now(timezone.utc)
    lead = {"rfq_id": "machine-quote", "product_id": plan["product_id"], "unit": "machine", "quantity": "2", "location": None,
            "required_date": (now.date() + timedelta(days=3)).isoformat(), "contact_purpose": "quote_request", "occurred_at": now.isoformat(),
            "details": {"schema_id": "service_v1", "service_scope": "Inspection", "equipment_type": "Industrial pump"}}
    # The other tenant's plan id, named as the details schema of this campaign's quote: refused before any lookup.
    key = "vocabulary-" + uuid4().hex
    refused = api.post(path + "/commands", headers=owner["headers"], json={"kind": "rfq", "request_id": key, "plan_id": plan["id"], **lead, "details": lead["details"] | {"schema_id": foreign["id"]}})
    assert refused.status_code == 422, refused.text[:200]
    # Control: the same request id is then accepted here as a new request.
    assert accepted(api.post(path + "/commands", headers=owner["headers"], json={"kind": "rfq", "request_id": key, "plan_id": plan["id"], **lead}))["id"]
