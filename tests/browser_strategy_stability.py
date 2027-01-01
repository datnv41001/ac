"""Measure the Strategy workflow on one brief content: several first returns, each kept as it came.

Continues browser_strategy_model_return.py with the same brief text in every run. The product ties one run to one
brief (a repeat request returns the existing run), so each run gets its own copy of the brief, and the requests sent
to the model are hashed to show how far the inputs agree. Nothing is rerun for a better result. The test is a
measuring instrument: green means the measurement is sound; the measured numbers are in the summary file.
"""
import json
import os
from dataclasses import replace
from pathlib import Path
from time import monotonic

import pytest
from agency_fixtures import account
from app import c3_assets
from browser_strategy_model_return import RUN, PlanLab, model_facts
from strategy_measurement import drive, output_values
from browser_strategy_provenance import campaign_with_waiting_document, commission_path, production, save, studio
from browser_workspace_journey import setup_approved_plan
from knowledge_fixtures import accepted
from scripts.strategy_stability import summarise

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ("research", "strategy", "measurement")
BRIEF = ("id", "revision", "digest", "objective", "target_outcome", "duration_days")


def one_return(api, url, model, number, folder):
    """One commissioned run on a fresh copy of the brief; its facts are saved whether or not the run completed."""
    facts = {"number": number, "model": model, "attempts": []}
    started, lab = monotonic(), None
    try:
        owner, author, recipient = [account(api, name) for name in ("MocStudio", "BienTap", "NguoiGiao")]
        base = "/api/tenants/" + owner["tenant"]
        client_row, brand = studio(api, base, owner, author, recipient, "Nội thất Mộc")
        hanoi, _ = campaign_with_waiting_document(api, base, owner, author, brand, recipient, "Phòng thu Hà Nội")
        release = json.loads((ROOT / "catalog" / "research-strategy-v3.json").read_text(encoding="utf-8"))
        accepted(api.put(base + "/operations/budget", headers=owner["headers"], json={"capacity": 2, "ceiling": 100_000, "enabled": True}))
        accepted(api.put(base + "/workforce/registry/" + hanoi["id"], headers=owner["headers"], json={"action": "activate", "workflow": c3_assets.RESEARCH, "skills": release["required"]}))
        active, _, _ = setup_approved_plan(api, base, owner, recipient, client_row["id"], brand["id"], hanoi)
        ref = active["manifests"]["strategy"]
        facts["brief"] = {key: active[key] for key in BRIEF} | {"brief_id": ref["brief_id"], "manifest_digest": ref["digest"]}
        lab = PlanLab(api, os.environ["AMC_MIGRATION_DSN"], (owner["tenant"], client_row["id"], brand["id"], hanoi["id"], author["id"]))
        lab.config = replace(lab.config, model=os.getenv("AMC_WORKFORCE_MODEL", "amc-local"), url=url)
        response = api.post(commission_path(base, hanoi, active), headers=owner["headers"])
        facts["queue_http"] = response.status_code
        assert response.is_success, response.text()
        queued = response.json()
        lab.runs = [queued["id"]]
        drive(lab, queued["id"], facts["attempts"])
        run = next((item for item in production(api, owner, base, hanoi, active)["runs"] if item["id"] == queued["id"]), None)
        facts["run"] = None if run is None else {key: run.get(key) for key in RUN} | {"commission": run.get("commission")}
        if run and run["deliverable_id"]:
            path = base + "/deliverables/" + run["deliverable_id"]
            document = accepted(api.get(path, headers=owner["headers"]))
            view = accepted(api.get(path + "/studio", headers=author["headers"]))
            body = document["content"]["client_preview"]
            facts["document"] = {"id": document["id"], "title": document["title"], "status": document["status"], "qa_revision": document["qa_revision"],
                                 "digest": document["qa_evidence"]["content_digest"]}
            facts["studio"] = {"quality_issues": view["quality_issues"], "groups": {group: view["groups"][group] for group in GROUPS}}
            facts["findings"] = [{key: row.get(key) for key in ("field", "outcome")} for row in view["findings"]]
            # What the product would pass untouched, and whether any model text reached the customer preview.
            facts["editorial_fields"] = sorted(f"{group}.{field}" for group in GROUPS for field in view["groups"][group]
                                               if view["groups"][group][field] == view["suggestions"][group][field])
            facts["staff_fields"] = sum(len(view["groups"][group]) for group in GROUPS)
            facts["model_values_in_preview"] = sorted({value for attempt in facts["attempts"] for value in output_values(attempt)
                                                       if isinstance(value, str) and value in body})
    except Exception as error:
        facts["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        if lab is not None:
            lab.close()
        facts["runtime_s"] = round(monotonic() - started, 3)
        save(folder, f"run-{number}.json", facts)
    return facts


@pytest.mark.skipif(not os.getenv("AMC_LOCAL_MODEL_URL") or not os.getenv("AMC_STRATEGY_STABILITY_EVIDENCE"),
                    reason="needs the pinned local model at AMC_LOCAL_MODEL_URL and a folder at AMC_STRATEGY_STABILITY_EVIDENCE")
@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_repeated_strategy_runs_on_one_brief_are_measured(api):
    url, model = model_facts()
    first, last = (int(part) for part in os.environ.get("AMC_STRATEGY_STABILITY_RUNS", "1-3").split("-"))
    folder = Path(os.environ["AMC_STRATEGY_STABILITY_EVIDENCE"])
    for number in range(first, last + 1):
        one_return(api, url, model, number, folder)
    # The summary is computed from the files on disk, which is all a later reader has.
    runs = [json.loads((folder / f"run-{number}.json").read_text(encoding="utf-8")) for number in range(first, last + 1)]
    save(folder, f"summary-{first}-{last}.json", summarise(runs))
    # Measurement integrity, not the measured outcome: a completed run is bound to its own approved brief, and
    # every call carries the digests of what was sent to the model.
    for run in runs:
        assert all(attempt.get("input_digest") and attempt.get("request_digest") for attempt in run["attempts"]), run["number"]
        if run.get("run") and run["run"].get("state") == "awaiting_qa":
            commission, brief = run["run"]["commission"], run["brief"]
            assert (commission["plan_id"], commission["revision"], commission["plan_digest"], commission["manifest_digest"]) == (
                brief["id"], brief["revision"], brief["digest"], brief["manifest_digest"]), run["number"]
