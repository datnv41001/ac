"""A shared record names the approved campaign plan revision its commissioned run was produced from."""

from contextlib import closing
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from app import c3_assets, delivery
from app.access import set_context
from app.database import engine, get_db
from app.main import app
from app.models import User
from app.workforce_models import WorkforceRun


def test_shared_record_names_the_approved_plan_revision(api, agency):
    owner, base, ((customer, scoped), _) = agency
    cid = next(iter(scoped["campaigns"]))
    client_id = next(iter(scoped["clients"]))
    campaigns = accepted(api.get(base + "/campaigns", headers=owner["headers"]))
    brand = next(c["brand_id"] for c in campaigns if c["id"] == cid)
    snaps, _ = prepare_inputs(api, owner, customer, client_id, brand, cid, CASES[0], workflows=(c3_assets.RESEARCH,))
    path = base + "/campaigns/" + cid + "/engine"
    plan = accepted(api.post(path + "/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 0, "manifest_ids": [snaps[0]["id"]], "duration_days": 14,
        "budget_vnd": 50000, "target_outcome": CASES[0]["kpi"]}))
    accepted(api.post(path + "/plans/" + plan["id"] + "/approve", headers=owner["headers"], json={"key": uuid4().hex, "expected_digest": plan["digest"]}))
    planner = accepted(api.get(path + "/planner", headers=owner["headers"]))
    active, brief_id = planner["active"], next(c["brief_id"] for c in planner["choices"] if c["id"] == snaps[0]["id"])
    # SQLite cannot queue a commissioned run (the worker pool needs PostgreSQL), so the run row carries the
    # commission that the queue path stores; the plan itself was proposed and approved through the API.
    commission = {"plan_id": plan["id"], "revision": 1, "plan_digest": plan["digest"],
                  "target_outcome": CASES[0]["kpi"], "duration_days": 14}
    bind = engine
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            bind = next(sessions).get_bind()
    with Session(bind) as db:
        set_context(db, actor=owner["id"], tenant=owner["tenant"])
        user = db.get(User, owner["id"])
        run = WorkforceRun(tenant_id=owner["tenant"], client_id=client_id, brand_id=brand, campaign_id=cid, brief_id=brief_id,
                           plan=[], budget_microusd=10000, knowledge={"campaign_commission": commission})
        db.add(run)
        db.flush()
        # Exactly the public six fields travel with the document: budget, manifests and work packages stay with staff.
        block = delivery.plan_context(db, user, run)
        assert block == {"id": plan["id"], "revision": 1, "digest": plan["digest"], "objective": active["objective"],
                         "target_outcome": CASES[0]["kpi"], "duration_days": 14}
        assert set(block) == set(delivery.PLAN_FIELDS)
        # A commission that no longer points at the stored plan revision cannot be described to the customer.
        run.knowledge = {"campaign_commission": {**commission, "plan_digest": "0" * 64}}
        db.flush()
        with pytest.raises(HTTPException) as refused:
            delivery.plan_context(db, user, run)
        assert refused.value.status_code == 409
        run.knowledge = {"campaign_commission": {**commission, "revision": 2}}
        db.flush()
        with pytest.raises(HTTPException) as refused:
            delivery.plan_context(db, user, run)
        assert refused.value.status_code == 409
        # A document produced outside any approved plan carries no block.
        run.knowledge = {}
        db.flush()
        assert delivery.plan_context(db, user, run) is None
        db.rollback()
    # The staff planner lists the same revision and horizon that the block described.
    assert (active["revision"], active["duration_days"], active["target_outcome"]) == (1, 14, CASES[0]["kpi"])
