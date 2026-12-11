"""What a commissioned Strategy run leaves for staff and for the customer before any review.

Continues browser_strategy_model_return.py. The worker's document is opened in Marketing Studio and in the
customer's review list: the specialist text sits in the staff bundle, nothing reaches the customer before
independent QA, and sharing is refused. Editing, signoff, QA and sharing are the next steps of AD-02.
"""
import json
import os
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from agency_fixtures import account
from app import c3_assets
from browser_strategy_model_return import ROOT, PlanLab, drive, model_facts
from browser_strategy_provenance import campaign_with_waiting_document, commission_path, production, save, studio
from browser_workspace_journey import setup_approved_plan
from knowledge_fixtures import accepted

GROUPS = {"research", "strategy", "measurement"}


@pytest.mark.skipif(not os.getenv("AMC_LOCAL_MODEL_URL"), reason="needs the pinned local model at AMC_LOCAL_MODEL_URL")
@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_unreviewed_strategy_document_stays_with_staff(api):
    url, model = model_facts()
    owner, author, recipient = [account(api, name) for name in ("MocStudio", "BienTap", "NguoiGiao")]
    base = "/api/tenants/" + owner["tenant"]
    client_row, brand = studio(api, base, owner, author, recipient, "Nội thất Mộc")
    hanoi, hand_made = campaign_with_waiting_document(api, base, owner, author, brand, recipient, "Phòng thu Hà Nội")
    _, same_title = campaign_with_waiting_document(api, base, owner, author, brand, recipient, "Phòng họp Đà Nẵng")
    release = json.loads((ROOT / "catalog" / "research-strategy-v3.json").read_text(encoding="utf-8"))
    accepted(api.put(base + "/operations/budget", headers=owner["headers"], json={"capacity": 2, "ceiling": 100_000, "enabled": True}))
    accepted(api.put(base + "/workforce/registry/" + hanoi["id"], headers=owner["headers"], json={"action": "activate", "workflow": c3_assets.RESEARCH, "skills": release["required"]}))
    active, approval, pending = setup_approved_plan(api, base, owner, recipient, client_row["id"], brand["id"], hanoi)
    folder = Path(os.environ["AMC_STRATEGY_QA_EVIDENCE"]) if os.getenv("AMC_STRATEGY_QA_EVIDENCE") else None
    attempts = []
    lab = PlanLab(api, os.environ["AMC_MIGRATION_DSN"], (owner["tenant"], client_row["id"], brand["id"], hanoi["id"], author["id"]))
    try:
        lab.config = replace(lab.config, model=os.getenv("AMC_WORKFORCE_MODEL", "amc-local"), url=url)
        response = api.post(commission_path(base, hanoi, active), headers=owner["headers"])
        assert response.is_success, response.text()
        queued = response.json()
        lab.runs = [queued["id"]]
        drive(lab, queued["id"], attempts)
    finally:
        lab.close()
    run = next(item for item in production(api, owner, base, hanoi, active)["runs"] if item["id"] == queued["id"])
    assert run["state"] == "awaiting_qa" and run["deliverable_id"], (run["state"], run["last_error"])
    path = base + "/deliverables/" + run["deliverable_id"]
    document = accepted(api.get(path, headers=owner["headers"]))
    view = accepted(api.get(path + "/studio", headers=author["headers"]))
    digest = document["qa_evidence"]["content_digest"]
    body = document["content"]["client_preview"]
    model_values = sorted({value for attempt in attempts for value in (attempt.get("raw_output") or {}).values() if isinstance(value, str) and value})

    def customer_sees():
        return accepted(api.get(base + "/reviews", headers=recipient["headers"]))

    # Save first: the state after the run is what the next step, editing and signoff, is planned from.
    save(folder, "after-run.json", {
        "model": model, "run": {key: run[key] for key in ("id", "state", "deliverable_id", "checkpoint_count", "last_error")},
        "plan": {key: active[key] for key in ("id", "revision", "digest", "status", "objective", "target_outcome", "duration_days")},
        "pending_plan": {key: pending[key] for key in ("id", "revision", "status", "duration_days")},
        "document": {"id": document["id"], "title": document["title"], "status": document["status"], "qa_revision": document["qa_revision"],
                     "content_digest": digest, "content_keys": sorted(document["content"]), "body": body},
        "studio": {key: view[key] for key in ("mode", "status", "revision", "workflow", "delivery_version", "groups", "asset_digests", "approvals",
                                              "quality_issues", "strategy_handoff_available")},
        "findings": [{key: row.get(key) for key in ("id", "field", "outcome")} for row in view["findings"]],
        "model_values_in_preview": [value for value in model_values if value in body],
        "attempts": attempts,
    })

    # The specialist text is staff material in a bundle that nobody has signed; no customer edition exists yet.
    assert (view["mode"], view["status"], view["revision"]) == ("saved", "submitted", document["qa_revision"])
    assert set(view["groups"]) == GROUPS and view["approvals"] == {} and view["delivery_version"] is None
    # Before independent QA nothing is shared: the customer's list is empty and sharing is refused.
    assert customer_sees() == []
    terms = {"expected_qa_revision": document["qa_revision"], "expected_content_digest": digest}
    refused = api.post(path + "/share", headers=owner["headers"], json=terms | {"expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()})
    save(folder, "share-before-qa.json", {"http": refused.status_code, "response": refused.json(), **terms})
    assert refused.status_code == 409, refused.text()
    assert customer_sees() == [] and accepted(api.get(base + "/reviews", headers=owner["headers"])) == []
    # The two same-title documents still wait for QA.
    waiting = {name: accepted(api.get(base + "/deliverables/" + doc["id"], headers=owner["headers"]))["status"]
               for name, doc in (("hand_made_same_campaign", hand_made), ("same_title_other_campaign", same_title))}
    assert set(waiting.values()) == {"submitted"}
