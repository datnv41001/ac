"""AGY-07 · Service Finance — «Đối soát phí dịch vụ, rework và khoản chưa đo theo khách.» (AD-11, part two).

The service produced for a customer is the commissioned work of the customer's campaigns. Its reconciliation statement is read per
customer through one route: the priced labor (production and rework kept apart), the amounts verified by the signed cost meter and
the part that is still unmeasured, per campaign and in total. Rework is a labor phase like the others; a labor entry drops the
unit's closed cost and its verified meter (the rule that already held), so rework puts the unit back into the unmeasured amount.
Sales amounts are never part of this statement. Both parametrized databases walk the whole flow.
"""
import hashlib
import hmac
from uuid import uuid4

from agency_fixtures import account
from app import c3_assets
from app.knowledge_store import canonical
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from test_claim_desk import reader

LINES = [{"category": c, "allocation_id": "synthetic-" + c, "amount_vnd": i} for i, c in enumerate(("model", "compute", "tools", "human"))]
NO_REWORK = {"entries": 0, "seconds": 0, "allocated_vnd": None, "packages": []}


def _approved(api, owner, customer, client_id, campaign):
    """One approved landing-only service plan of the second case in a campaign of the customer."""
    [snap], _ = prepare_inputs(api, owner, customer, client_id, campaign["brand_id"], campaign["id"], CASES[1], workflows=(c3_assets.LANDING,))
    root = "/api/tenants/" + owner["tenant"] + "/campaigns/" + campaign["id"]
    plan = accepted(api.post(root + "/engine/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 0, "manifest_ids": [snap["id"]], "duration_days": 14, "budget_vnd": 50000}))
    accepted(api.post(root + "/engine/plans/" + plan["id"] + "/approve", headers=owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": plan["digest"]}))
    return root, plan


def test_service_cost_rework_and_the_unmeasured_amount_are_reconciled_per_customer(api, agency, monkeypatch):
    owner, base, ((customer, scope), (other_customer, other_scope)) = agency
    client, other_client = next(iter(scope["clients"])), next(iter(other_scope["clients"]))
    mine = sorted((c for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] in scope["campaigns"]),
                  key=lambda c: c["id"])
    first_root, first = _approved(api, owner, customer, client, mine[0])
    second_root = base + "/campaigns/" + mine[1]["id"]  # the other campaign of the same customer, left without a plan
    route = base + "/clients/" + client + "/service-finance"

    def send(kind, **fields):
        answer = api.post(first_root + "/sandbox/commands", headers=owner["headers"], json={
            "kind": kind, "request_id": uuid4().hex, "plan_id": first["id"], **fields})
        assert answer.status_code == 200, (kind, answer.status_code, answer.text[:400])
        return answer.json()

    def unit(package):
        return next(u for u in accepted(api.get(first_root + "/sandbox", headers=owner["headers"]))["work_units"]
                    if u["plan_id"] == first["id"] and u["package_id"] == package)

    def statement(path=None):
        return accepted(api.get(path or route, headers=owner["headers"]))

    def row(report, root):
        return next(c for c in report["campaigns"] if c["campaign_id"] == root.rsplit("/", 1)[1])

    # priced production work is still unmeasured until its cost is closed and the meter is verified
    send("labor", package_id="ad", phase="production", seconds=60, allocated_cost_vnd=10, observation="Synthetic time allocation")
    priced = row(statement(), first_root)
    assert (priced["work_units"], priced["allocated_vnd"], priced["production_vnd"], priced["rework"]) == (6, 10, 10, NO_REWORK)
    assert (priced["unpriced_labor_entries"], priced["closed_statements"], priced["verified_vnd"], priced["unmeasured"]["units"]) == (0, 0, None, 6)
    send("close_unit_cost", package_id="ad", nonlabor_vnd=0, basis="Synthetic time study")
    key = uuid4().hex + uuid4().hex
    monkeypatch.setenv("AMC_SANDBOX_COST_METER_KEY", key)
    current = unit("ad")
    payload = {"contract": "campaign-cost-meter/1", "scope": current["scope"], "plan_id": first["id"], "unit_id": current["id"],
               "inventory_digest": current["cost_coverage"]["digest"], "lines": LINES}
    signature = hmac.new(key.encode(), canonical(payload).encode(), hashlib.sha256).hexdigest()
    send("verify_unit_cost", package_id="ad", inventory_digest=current["cost_coverage"]["digest"], lines=LINES, signature=signature)
    measured = row(statement(), first_root)
    assert (measured["verified_vnd"], measured["verified_units"], measured["unmeasured"]["units"], measured["closed_statements"]) == (6, 1, 5, 1)
    # rework is priced work of its own phase: it is reported apart and puts the unit back into the unmeasured amount
    send("labor", package_id="ad", phase="rework", seconds=30, allocated_cost_vnd=5, observation="Synthetic rework after a rejected draft")
    reworked = row(statement(), first_root)
    assert (reworked["allocated_vnd"], reworked["production_vnd"], reworked["rework"]) == (
        15, 10, {"entries": 1, "seconds": 30, "allocated_vnd": 5, "packages": ["ad"]})
    assert (reworked["verified_vnd"], reworked["verified_units"], reworked["unmeasured"]["units"]) == (None, 0, 6)
    # a second rework and one entry that is not priced yet: the statement keeps the three amounts apart
    send("labor", package_id="calendar", phase="rework", seconds=45, allocated_cost_vnd=20, observation="Synthetic calendar rework")
    send("labor", package_id="social", phase="editing", seconds=20, observation="Unpriced correction")
    send("labor", package_id="ad", phase="rework", seconds=10, observation="Synthetic second rework, not priced yet")
    report = statement()
    assert (report["synthetic"], report["tenant_id"], report["client_id"], report["money"]) == (True, owner["tenant"], client, "simulated_vnd")
    assert report["total"] == {"campaigns": 2, "work_units": 6, "allocated_vnd": 35, "production_vnd": 10, "rework_vnd": 25,
                               "rework_entries": 3, "rework_seconds": 85, "unpriced_labor_entries": 2, "verified_vnd": None, "unmeasured_units": 6}
    assert row(report, first_root)["rework"] == {"entries": 3, "seconds": 85, "allocated_vnd": 25, "packages": ["ad", "calendar"]}
    # the other campaign of the same customer has no commissioned work and adds nothing
    idle = row(report, second_root)
    assert (idle["work_units"], idle["allocated_vnd"], idle["rework"], idle["unmeasured"]["units"]) == (0, None, NO_REWORK, 0)
    # the statement is the customer's and the tenant's: the other customer has other campaigns, other readers read nothing
    theirs = statement(base + "/clients/" + other_client + "/service-finance")
    assert {c["campaign_id"] for c in theirs["campaigns"]} == other_scope["campaigns"]
    assert theirs["total"] == {"campaigns": 2, "work_units": 0, "allocated_vnd": None, "production_vnd": None, "rework_vnd": None,
                               "rework_entries": 0, "rework_seconds": 0, "unpriced_labor_entries": 0, "verified_vnd": None, "unmeasured_units": 0}
    assert api.get(route, headers=customer["headers"]).status_code == 404
    assert api.get(route, headers=other_customer["headers"]).status_code == 404
    assert api.get(route, headers=reader(api, owner, "editor")["headers"]).status_code == 404
    assert api.get(route, headers=account(api, "AgencyB")["headers"]).status_code == 404
    assert api.get(base + "/clients/" + uuid4().hex + "/service-finance", headers=owner["headers"]).status_code == 404
