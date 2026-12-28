"""WF-06. Two identically named briefs must stay with their own requesters and work orders."""
import json
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from agency_fixtures import account
from app import c3_assets, c3_boundaries
from app.knowledge_models import KnowledgeSnapshot
from app.knowledge_store import Store
from app.models import User
from app.workforce_models import WorkforceRun
from campaign_planner_fixtures import CASES, prepare_inputs
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from test_registry import PG, pool as pool
from test_workforce import DATA, workforce as workforce

WORKFLOWS = {"strategy": c3_assets.RESEARCH, "landing": c3_assets.LANDING}
ORDERS = {"strategy": ("strategy", "Strategy", 7), "measurement": ("strategy", "Analytics", 7),
          "landing": ("landing", "Content", 14), "seo": ("landing", "SEO", 14)}


def commission_pair(api, owner, buyer, client, brand, cid):
    base = "/api/tenants/" + owner["tenant"]
    other = account(api, "LandingRequester")
    invite_member(api, base, owner["headers"], other["headers"], email=other["email"], role="client_viewer", client_id=client)
    kinds = list(WORKFLOWS)
    snapshots, _ = prepare_inputs(api, owner, buyer, client, brand, cid, CASES[0],
                                  workflows=tuple(WORKFLOWS[k] for k in kinds), recipients={c3_assets.LANDING: other})
    briefs = base + "/workforce/briefs"
    expected = {}
    for kind, person in (("strategy", buyer), ("landing", other)):
        visible = accepted(api.get(briefs, headers=person["headers"]))
        brief, = [b for b in visible if b["campaign_id"] == cid and b["title"] == CASES[0]["objective"]]
        assert brief["submitted"]
        snap = next(s for s in snapshots if s["workflow"] == WORKFLOWS[kind])
        expected[kind] = dict(id=snap["id"], digest=snap["digest"], brief_id=brief["id"], workflow=snap["workflow"])
        assert api.get(base + "/workforce/runs", headers=person["headers"]).status_code == 404
    for kind, wrong in (("landing", buyer), ("strategy", other)):
        submission = briefs + "/" + expected[kind]["brief_id"] + "/submission"
        assert api.put(submission, headers=wrong["headers"], json=DATA).status_code == 404

    root = base + "/campaigns/" + cid
    plans = root + "/engine/plans"
    draft = dict(key=uuid4().hex, expected_revision=0, budget_vnd=700000, duration_days=21,
                 manifest_ids=[s["id"] for s in reversed(snapshots)])
    headers = owner["headers"]
    proposal = accepted(api.post(plans, headers=headers, json=draft))
    assert accepted(api.post(plans, headers=headers, json=draft)) == proposal
    path = plans + "/" + proposal["id"]
    accepted(api.post(path + "/approve", headers=headers, json=dict(key=uuid4().hex, expected_digest=proposal["digest"])))
    plan = accepted(api.get(root + "/engine/planner", headers=headers))["active"]
    assert plan["manifests"] == expected
    assert len({ref["brief_id"] for ref in expected.values()}) == 2
    assert len({ref["id"] for ref in expected.values()}) == 2
    return root, path, plan, {"strategy": buyer, "landing": other}


def verify_pair(api, owner, pair, ids):
    root, path, plan, people = pair
    headers = owner["headers"]
    rows = accepted(api.get(path + "/production", headers=headers))["runs"]
    assert len(rows) == 2 and len(set(ids.values())) == 2
    receipts = {}
    for row in rows:
        key = row["kind"]
        assert row["id"] == ids[key] and row["manifest"] == plan["manifests"][key]
        assert row["commission"]["plan_digest"] == plan["digest"]
        ref = plan["manifests"][key]
        assert row["registry"]["workflow"] == ref["workflow"]
        assert (row["commission"]["manifest_id"], row["commission"]["manifest_digest"]) == (ref["id"], ref["digest"])
        visible = accepted(api.get(root.split("/campaigns/")[0] + "/workforce/briefs", headers=people[key]["headers"]))
        assert [b["id"] for b in visible if b["title"] == CASES[0]["objective"]] == [ref["brief_id"]]
        receipts[key] = row["queue_receipt"]
    assert all(receipts.values()) and len(set(receipts.values())) == 2
    units = accepted(api.get(root + "/sandbox", headers=headers))["work_units"]
    for slot, (kind, role, day) in ORDERS.items():
        package, = [p for p in plan["work_packages"] if p["id"] == slot]
        unit, = [u for u in units if u["package_id"] == slot and u["plan_id"] == plan["id"]]
        assert (package["role"], package["due_day"], unit["assigned_role"]) == (role, day, role)
        assert unit["manifest"] == plan["manifests"][kind]
        assert (unit["run_id"], unit["queue_receipt"]) == (ids[kind], receipts[kind])
    return receipts


def check_scope(api, pair, other_client, foreign_owner):
    root, path, plan, _ = pair
    base = root.split("/campaigns/")[0]
    visible = accepted(api.get(base + "/workforce/briefs", headers=other_client["headers"]))
    assert not {b["id"] for b in visible}.intersection(r["brief_id"] for r in plan["manifests"].values())
    for target in (root + "/sandbox", path + "/production"):
        assert api.get(target, headers=other_client["headers"]).status_code in (403, 404)
        foreign = target.replace(base, "/api/tenants/" + foreign_owner["tenant"])
        assert api.get(foreign, headers=foreign_owner["headers"]).status_code == 404


def sqlite_pair(api, workforce):
    owner, buyer, _, _, _, scope, engine, _ = workforce
    pair = commission_pair(api, owner, buyer, scope.client, scope.brand, scope.campaign)
    _, path, plan, _ = pair
    assert api.post(path + "/runs/landing", headers=owner["headers"]).status_code == 409
    # SQLite cannot queue dynamic workflows. Build only the two existing associations.
    ids = {}
    with Session(engine) as db:
        store = Store(db, db.get(User, owner["id"]), scope.tenant, scope.client, scope.brand, write=True)
        for kind in ("landing", "strategy"):
            ref = plan["manifests"][kind]
            source = db.get(KnowledgeSnapshot, ref["id"])
            run = WorkforceRun(**store.scope, campaign_id=scope.campaign, brief_id=source.brief_id,
                               plan=["director"], budget_microusd=0, state="queued",
                               knowledge={"title": CASES[0]["product"], "registry": {"workflow": ref["workflow"]},
                                          "campaign_commission": {"plan_digest": plan["digest"], "manifest_id": source.id,
                                                                  "manifest_digest": source.digest},
                                          "c3_manifest": {"id": source.id, "digest": source.digest}})
            db.add(run)
            db.flush()
            c3_boundaries.record(store, source, "queue", "queue:" + run.id,
                                 dict(run_id=run.id, manifest_digest=source.digest, campaign_plan_digest=plan["digest"]))
            ids[kind] = run.id
        db.commit()
    return pair, ids


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_same_title_swapped_manifest_cannot_credit_a_sibling(api, workforce):
    owner, *_, engine, _ = workforce
    pair, ids = sqlite_pair(api, workforce)
    receipts = verify_pair(api, owner, pair, ids)
    check_scope(api, pair, workforce[2], account(api, "ForeignOwner"))
    root, path, _, _ = pair
    with Session(engine) as db:
        run = db.get(WorkforceRun, ids["landing"])
        wrong = db.get(WorkforceRun, ids["strategy"]).knowledge["c3_manifest"]
        run.knowledge = run.knowledge | {"c3_manifest": wrong}
        db.commit()
    rows = accepted(api.get(path + "/production", headers=owner["headers"]))["runs"]
    assert [(r["id"], r["queue_receipt"]) for r in rows] == [(ids["strategy"], receipts["strategy"])]
    units = accepted(api.get(root + "/sandbox", headers=owner["headers"]))["work_units"]
    for unit in units:
        if unit["package_id"] in ("landing", "seo"):
            assert "run_id" not in unit and "queue_receipt" not in unit


@PG
@pytest.mark.parametrize("reverse", [False, True])
def test_same_title_queue_replays_keep_the_original_recipient_and_orders(pool, reverse):
    from migrations.apply import publish_registry
    api = pool.api
    base, owner, buyer, client, cid = pool.cases[0]
    headers = owner["headers"]
    campaigns = accepted(api.get(base + "/campaigns", headers=headers))
    brand = next(c["brand_id"] for c in campaigns if c["id"] == cid)
    for kind, name in (("strategy", "research-strategy-v3.json"), ("landing", "landing-seo-v6.json")):
        release = json.loads((Path(__file__).resolve().parents[1] / "catalog" / name).read_text(encoding="utf8"))
        publish_registry(pool.owner, release)
        accepted(api.put(base + "/workforce/registry/" + cid, headers=headers,
                         json=dict(action="activate", workflow=WORKFLOWS[kind], skills=release["required"])))
    pair = commission_pair(api, owner, buyer, client, brand, cid)
    _, path, plan, _ = pair
    kinds = ["landing", "strategy"] if reverse else ["strategy", "landing"]

    def queue(kind):
        return accepted(api.post(path + "/runs/" + kind, headers=headers))["id"]

    ids = {k: queue(k) for k in kinds}
    receipts = verify_pair(api, owner, pair, ids)
    for kind in reversed(kinds):
        ref = plan["manifests"][kind]
        wrong = plan["manifests"][next(k for k in kinds if k != kind)]
        terms = dict(workflow="dynamic-v1", max_parallel_nodes=1, budget_microusd=plan.get("ai_budget_microusd_per_run", 10000),
                     registry_workflow=ref["workflow"], knowledge_manifest={"id": wrong["id"], "digest": wrong["digest"]})
        response = api.post(base + "/workforce/briefs/" + ref["brief_id"] + "/run", headers=headers, json=terms)
        assert response.status_code == 409
        assert queue(kind) == ids[kind]
    assert verify_pair(api, owner, pair, ids) == receipts
    check_scope(api, pair, pool.cases[1][2], pool.y)
    runs = accepted(api.get(base + "/workforce/runs", headers=headers))
    assert {r["id"]: r["brief_id"] for r in runs if r["id"] in ids.values()} == {
        rid: plan["manifests"][k]["brief_id"] for k, rid in ids.items()}
