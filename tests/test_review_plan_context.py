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
from app.security import sign_actor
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
    commission = {"plan_id": plan["id"], "revision": 1, "plan_digest": plan["digest"],
                  "target_outcome": CASES[0]["kpi"], "duration_days": 14}
    bind = engine
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            bind = next(sessions).get_bind()
    with Session(bind) as db:
        # On PostgreSQL the session must look like the owner's authenticated request, as the share request does.
        set_context(db, actor=owner["id"], tenant=owner["tenant"])
        sign_actor(db, owner["id"])
        user = db.get(User, owner["id"])

        def produced_from(knowledge):
            # Never stored: the plan is proposed and approved through the API, and a stored run's knowledge is
            # immutable in PostgreSQL. The queue path writes exactly this commission onto the run.
            return WorkforceRun(tenant_id=owner["tenant"], client_id=client_id, brand_id=brand, campaign_id=cid, brief_id=brief_id, knowledge=knowledge)

        # Exactly the public six fields travel with the document: budget, manifests and work packages stay with staff.
        block = delivery.plan_context(db, user, produced_from({"campaign_commission": commission}))
        assert block == {"id": plan["id"], "revision": 1, "digest": plan["digest"], "objective": active["objective"],
                         "target_outcome": CASES[0]["kpi"], "duration_days": 14}
        assert set(block) == set(delivery.PLAN_FIELDS)
        # A commission that no longer points at the stored plan revision cannot be described to the customer.
        for changed in ({"plan_digest": "0" * 64}, {"revision": 2}, {"plan_id": "0" * 36}):
            with pytest.raises(HTTPException) as refused:
                delivery.plan_context(db, user, produced_from({"campaign_commission": commission | changed}))
            assert refused.value.status_code == 409
        # A document produced outside any approved plan carries no block.
        assert delivery.plan_context(db, user, produced_from({"registry": {"workflow": c3_assets.RESEARCH}})) is None
    # The staff planner lists the same revision and horizon that the block described.
    assert (active["revision"], active["duration_days"], active["target_outcome"]) == (1, 14, CASES[0]["kpi"])
