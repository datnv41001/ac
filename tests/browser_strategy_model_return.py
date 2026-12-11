"""Produce the first Strategy document of the approved plan on the pinned local model.

Continues browser_strategy_provenance.py: the same approved plan is commissioned through the API, then
restricted pool workers execute the run against the loopback model. The first return is kept whether or
not the document can be used; quality and stability are measured elsewhere (AD-25).
"""
import hashlib
import json
import os
from dataclasses import replace
from pathlib import Path
from time import monotonic, sleep
from urllib.parse import urlsplit

import httpx
import psycopg
import pytest
from sqlalchemy import create_engine

from agency_fixtures import account
from app import c3_assets
from app.pool_worker import report
from app.workforce_gateway import GatewayError, infer
from browser_strategy_provenance import PLAN, campaign_with_waiting_document, commission_path, production, save, studio
from browser_workspace_journey import setup_approved_plan
from knowledge_fixtures import accepted
from pool_lab import Lab, Worker
from scripts.fetch_workforce_model import DIGEST
from scripts.provision_pool import route
from scripts.strategy_stability import request_digests

ROOT = Path(__file__).resolve().parents[1]
RUN = ("id", "state", "deliverable_id", "checkpoint_count", "budget_microusd", "reserved_microusd", "last_error", "journal")


class PlanLab(Lab):
    """Pool logins for one commissioned run; the plan's own campaign is the only routed scope."""

    def __init__(self, api, dsn, scope):
        self.scope = scope
        super().__init__(api, dsn, workflow="dynamic-v1")

    def setup(self, api):
        _, dispatch_dsn = self.login("amc_dispatch")
        self.bind = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(dispatch_dsn))
        for _ in range(2):
            _, worker_dsn = self.login("amc_pool_worker")
            self.workers.append(Worker(psycopg.connect(worker_dsn, autocommit=True)))
        tenant, client, brand, campaign, editor = self.scope
        for worker, _ in self.logins[1:]:
            route(self.owner, worker, tenant, client, brand, campaign, editor)

    def seed(self, label, admin):
        return None

    def close(self):
        self.release_connections()


def model_facts():
    """The model must be the pinned loopback server; return what a reader needs to tell them apart."""
    url = os.environ["AMC_LOCAL_MODEL_URL"].rstrip("/")
    assert urlsplit(url).hostname in {"127.0.0.1", "localhost", "::1"} and url.endswith("/v1"), url
    with httpx.Client(trust_env=False) as probe:
        props = probe.get(url[:-3] + "/props").json()
    with Path(os.environ.get("AMC_EVAL_MODEL_FILE", ROOT / "models" / "workforce.gguf")).open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    assert digest == DIGEST, digest
    return url, {"provider": "llama.cpp loopback", "model_sha256": digest, "build": props.get("build_info")}


def drive(lab, run_id, attempts, call=infer):
    """Take, infer and report until the run leaves the queue; every attempt is kept, failed or not.

    ``call`` is the gateway's inference; a measuring journey may pass its own to keep the server's account of the call.
    """
    deadline = monotonic() + 300
    while monotonic() < deadline and lab.states()[0] in ("queued", "running"):
        if lab.consume() or lab.dispatch():
            continue
        job = None
        for worker in lab.workers:
            job = worker.take()
            if job:
                break
        if not job:
            sleep(0.1)
            continue
        assert job["run"] == run_id
        entry = {"attempt_id": job["id"], "skill": job["body"]["response_format"]["json_schema"]["name"], "messages": job["body"]["messages"],
                 **request_digests(job["body"])}
        started = monotonic()
        try:
            result = call(lab.config, job["body"])
            output, inputs, outputs = result[:3]
            entry.update(input_tokens=inputs, output_tokens=outputs, raw_output=output, reported=True)
            if len(result) > 3:
                entry["server"] = result[3]
            assert report(worker.conn, job, [output, inputs, outputs])
        except GatewayError as exc:
            entry["error"] = str(exc)
            if exc.usage:
                entry.update(input_tokens=exc.usage[1], output_tokens=exc.usage[2])
            assert report(worker.conn, job, result=exc.usage, error=str(exc))
        entry["seconds"] = round(monotonic() - started, 3)
        attempts.append(entry)


@pytest.mark.skipif(not os.getenv("AMC_LOCAL_MODEL_URL"), reason="needs the pinned local model at AMC_LOCAL_MODEL_URL")
@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_commissioned_strategy_run_produces_its_first_document_on_the_local_model(api):
    url, model = model_facts()
    owner, author, recipient = [account(api, name) for name in ("MocStudio", "BienTap", "NguoiGiao")]
    base = "/api/tenants/" + owner["tenant"]
    client_row, brand = studio(api, base, owner, author, recipient, "Nội thất Mộc")
    hanoi, hand_made = campaign_with_waiting_document(api, base, owner, author, brand, recipient, "Phòng thu Hà Nội")
    release = json.loads((ROOT / "catalog" / "research-strategy-v3.json").read_text(encoding="utf-8"))
    accepted(api.put(base + "/operations/budget", headers=owner["headers"], json={"capacity": 2, "ceiling": 100_000, "enabled": True}))
    accepted(api.put(base + "/workforce/registry/" + hanoi["id"], headers=owner["headers"], json={"action": "activate", "workflow": c3_assets.RESEARCH, "skills": release["required"]}))
    published = next(row for row in accepted(api.get(base + "/workforce/registry/" + hanoi["id"], headers=owner["headers"])) if row["workflow"] == c3_assets.RESEARCH)
    active, approval, _ = setup_approved_plan(api, base, owner, recipient, client_row["id"], brand["id"], hanoi)
    ref = active["manifests"]["strategy"]
    folder = Path(os.environ["AMC_STRATEGY_MODEL_EVIDENCE"]) if os.getenv("AMC_STRATEGY_MODEL_EVIDENCE") else None
    save(folder, "approved-before-commission.json", {
        "model": model, "approved_plan": {key: active[key] for key in PLAN}, "brief_id": ref["brief_id"], "manifest": ref,
        "approval": {key: approval[key] for key in ("id", "campaign_id", "revision", "digest", "status")},
        "registry": {"manifest_digest": published["manifest_digest"]}, "hand_made_same_campaign": hand_made["id"],
    })
    started = monotonic()
    attempts = []
    lab = PlanLab(api, os.environ["AMC_MIGRATION_DSN"], (owner["tenant"], client_row["id"], brand["id"], hanoi["id"], author["id"]))
    try:
        lab.config = replace(lab.config, model=os.getenv("AMC_WORKFORCE_MODEL", "amc-local"), url=url)
        response = api.post(commission_path(base, hanoi, active), headers=owner["headers"])
        assert response.is_success, response.text()
        queued = response.json()
        before = production(api, owner, base, hanoi, active)
        commissioned = next(run for run in before["runs"] if run["id"] == queued["id"])
        save(folder, "queue-response.json", {"http": response.status_code, "response": queued, "run": {key: commissioned[key] for key in RUN}})
        lab.runs = [queued["id"]]
        drive(lab, queued["id"], attempts)
        after = production(api, owner, base, hanoi, active)
        row = lab.owner.execute("select state,deliverable_id,checkpoints from workforce_runs where id=%s", (queued["id"],)).fetchone()
    finally:
        lab.close()
    run = next(item for item in after["runs"] if item["id"] == queued["id"])
    document = accepted(api.get(base + "/deliverables/" + run["deliverable_id"], headers=owner["headers"])) if run["deliverable_id"] else None
    save(folder, "first-return.json", {
        "model": model, "runtime_s": round(monotonic() - started, 3), "run": {key: run[key] for key in RUN},
        "commission": run["commission"], "queue_receipt": run["queue_receipt"],
        "registry": {key: run["registry"].get(key) for key in ("workflow", "manifest_digest")},
        "attempts": attempts, "db_readback": {"state": row[0], "deliverable_id": row[1], "checkpoints": row[2]},
        "document": None if document is None else {
            "id": document["id"], "title": document["title"], "status": document["status"], "qa_revision": document["qa_revision"],
            "digest": document["qa_evidence"]["content_digest"], "body": document["content"]["client_preview"],
        },
    })
    # Save first: a failed run keeps its first return and the reason for the next attempt.
    assert (run["state"], run["deliverable_id"]) == ("awaiting_qa", row[1]) and run["deliverable_id"], (run["state"], run["last_error"])
    assert run["checkpoint_count"] >= 1 and len(row[2]) == run["checkpoint_count"]
    assert any(entry.get("input_tokens") for entry in run["journal"]), run["journal"]
    assert run["commission"] == commissioned["commission"] and run["manifest"] == commissioned["manifest"] == ref
    assert (run["commission"]["plan_id"], run["commission"]["revision"], run["commission"]["plan_digest"]) == (active["id"], active["revision"], active["digest"])
    assert (run["commission"]["manifest_digest"], run["registry"]["manifest_digest"]) == (ref["digest"], published["manifest_digest"])
    # The document itself waits for QA under the deliverable lifecycle name "submitted".
    assert document["status"] == "submitted" and document["qa_revision"] == 1
