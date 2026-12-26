"""MKT-19 · Budget & Optimization — «Tính burn và phần chưa đo. Yêu cầu duyệt lại khi đổi cap.» (AD-11, part one).

The burn of a plan is read through the sandbox view of the campaign it belongs to; the arithmetic is checked on a pure function so
that an executed action and an unmeasured unit are both covered without staging a whole production. The cap rule is reached by
starting a run directly against the brief an approved plan commissioned: on SQLite that route refuses earlier (dynamic planning
needs the PostgreSQL worker pool), so the sentence of the cap rule is asserted on the PostgreSQL arm only. With the matching cap
the request passes the cap rule and stops at the next precondition instead (the registry of the campaign, which this fixture
does not activate): the arm is read from the fixture's parameter, never from the process-wide engine.
"""
from uuid import uuid4

from agency_fixtures import account
from app import c3_assets
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted

CAP_SENTENCE = "Hạn mức sản xuất AI phải khớp với kế hoạch đã duyệt."


def _approved_plan(api, owner, customer, scope, **changes):
    """One approved landing-only plan of the first case (its brief pins a duration and a media ceiling), with the proposal changes applied."""
    cid = next(iter(scope["campaigns"]))
    campaigns = accepted(api.get("/api/tenants/" + owner["tenant"] + "/campaigns", headers=owner["headers"]))
    brand = next(c["brand_id"] for c in campaigns if c["id"] == cid)
    case = CASES[0] | {"campaign_limits": {"max_duration_days": 19, "max_media_budget_vnd": 987654}}
    snaps, _ = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), brand, cid, case, workflows=(c3_assets.LANDING,))
    path = "/api/tenants/" + owner["tenant"] + "/campaigns/" + cid
    draft = accepted(api.post(path + "/engine/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 0, "manifest_ids": [snaps[0]["id"]], "budget_vnd": 30000, "duration_days": 19, **changes}))
    accepted(api.post(path + "/engine/plans/" + draft["id"] + "/approve", headers=owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": draft["digest"]}))
    return path, draft, snaps[0]


def test_burn_and_the_unmeasured_share_are_reported_for_the_approved_plan(api, agency):
    owner, _, ((customer, scope), (other_customer, other_scope)) = agency
    path, plan, _ = _approved_plan(api, owner, customer, scope)
    sandbox = path + "/sandbox"
    view = accepted(api.get(sandbox, headers=owner["headers"]))
    burn, units = view["burn"], [u for u in view["work_units"] if u["plan_id"] == plan["id"]]
    assert (burn["plan_id"], burn["plan_digest"], burn["money"], burn["period"]) == (plan["id"], plan["digest"], "simulated_vnd", "plan_lifetime")
    assert (burn["cap_vnd"], burn["spent_vnd"], burn["committed_vnd"], burn["remaining_vnd"], burn["burn_ratio"]) == (30000, 0, 0, 30000, 0)
    # nothing is measured yet: the unmeasured share is counted and named, never guessed as a number
    assert burn["units"] == len(units) == len(plan["work_packages"]) and burn["unmeasured_units"] == len(units)
    assert burn["production_cost_vnd"] is None and burn["status"] == "unmeasured_production_cost"

    def send(kind, **fields):
        answer = api.post(sandbox + "/commands", headers=owner["headers"],
                          json={"kind": kind, "request_id": uuid4().hex, "plan_id": plan["id"], **fields})
        assert answer.status_code == 200, (kind, answer.status_code, answer.text[:400])
        return answer.json()

    # a closed unit cost without a verified meter is still unmeasured: a manual estimate does not certify an invoice
    send("labor", package_id="ad", phase="editing", seconds=60, allocated_cost_vnd=10, observation="Synthetic time allocation")
    send("close_unit_cost", package_id="ad", nonlabor_vnd=20, basis="Synthetic compute bill")
    after = accepted(api.get(sandbox, headers=owner["headers"]))["burn"]
    assert (after["unmeasured_units"], after["production_cost_vnd"], after["spent_vnd"], after["status"]) == (len(units), None, 0, "unmeasured_production_cost")
    # the burn belongs to its tenant: a client reader (of either client) and another tenant do not read it
    assert api.get(sandbox, headers=customer["headers"]).status_code == 404
    assert api.get(sandbox, headers=other_customer["headers"]).status_code == 404
    assert api.get(sandbox, headers=account(api, "AgencyB")["headers"]).status_code == 404
    other = "/api/tenants/" + owner["tenant"] + "/campaigns/" + next(iter(other_scope["campaigns"])) + "/sandbox"
    assert accepted(api.get(other, headers=owner["headers"]))["burn"] is None


def test_burn_counts_the_executed_spend_of_its_own_plan_and_never_divides_by_zero():
    from app.campaign_burn import summarize_burn

    plan = {"id": "p1", "digest": "d" * 64, "budget_vnd": 500}
    actions = [
        {"id": "done", "plan_id": "p1", "state": "executed", "cost_vnd": 120},
        {"id": "booked", "plan_id": "p1", "state": "authorized", "cost_vnd": 80},
        {"id": "failed", "plan_id": "p1", "state": "failed", "cost_vnd": 40},
        {"id": "open", "plan_id": "p1", "state": "scheduled", "cost_vnd": 999},
        {"id": "dropped", "plan_id": "p1", "state": "cancelled", "cost_vnd": 50},
        {"id": "previous", "plan_id": "p0", "state": "executed", "cost_vnd": 400},
    ]
    units = [{"plan_id": "p1", "id": "u1", "cost_coverage": {"verified_vnd": None}},
             {"plan_id": "p1", "id": "u2", "cost_coverage": {"verified_vnd": 30}},
             {"plan_id": "p0", "id": "u0", "cost_coverage": {"verified_vnd": 99}}]
    burn = summarize_burn(plan, actions, units)
    # spent = executed only; committed adds what is booked or failed; a scheduled or cancelled action costs nothing yet
    assert (burn["cap_vnd"], burn["spent_vnd"], burn["committed_vnd"], burn["remaining_vnd"]) == (500, 120, 240, -140)  # 400 went with the earlier plan
    assert burn["burn_ratio"] == 120 / 500 and (burn["units"], burn["unmeasured_units"]) == (2, 1)
    assert burn["production_cost_vnd"] is None and burn["status"] == "unmeasured_production_cost"
    measured = summarize_burn(plan, actions, units[1:])
    assert (measured["units"], measured["unmeasured_units"], measured["production_cost_vnd"], measured["status"]) == (1, 0, 30, "all_measured")
    zero = summarize_burn(plan | {"budget_vnd": 0}, actions, units)
    assert (zero["cap_vnd"], zero["burn_ratio"], zero["spent_vnd"], zero["committed_vnd"], zero["remaining_vnd"]) == (0, None, 120, 240, -640)
    assert summarize_burn(None, actions, units) is None


def test_a_run_with_another_ai_cap_needs_a_new_approved_plan(api, agency, request):
    owner, base, ((customer, scope), (other, _)) = agency
    path, plan, _ = _approved_plan(api, owner, customer, scope, ai_budget_microusd_per_run=7632)
    planner = path + "/engine/planner"
    ref = accepted(api.get(planner, headers=owner["headers"]))["active"]["manifests"]["landing"]
    run = base + "/workforce/briefs/" + ref["brief_id"] + "/run"
    terms = {"workflow": "dynamic-v1", "max_parallel_nodes": 1, "registry_workflow": ref["workflow"],
             "knowledge_manifest": {"id": ref["id"], "digest": ref["digest"]}}
    on_postgres = request.node.callspec.params["api"] == "postgres"  # the arm of the fixture, not the process-wide engine
    changed = api.post(run, headers=owner["headers"], json=terms | {"budget_microusd": 9999})
    assert changed.status_code == 409, changed.text[:300]
    if on_postgres:
        assert CAP_SENTENCE in changed.text
    else:
        assert "PostgreSQL worker pool" in changed.text and CAP_SENTENCE not in changed.text
    assert api.post(run, headers=other["headers"], json=terms | {"budget_microusd": 9999}).status_code in (403, 404)
    assert accepted(api.get(planner, headers=owner["headers"]))["active"]["ai_budget_microusd_per_run"] == 7632
    # the way to change the cap is a new revision carrying it; the old cap then no longer starts a run
    second = accepted(api.post(path + "/engine/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 1, "manifest_ids": [ref["id"]], "budget_vnd": 30000, "duration_days": 19, "ai_budget_microusd_per_run": 9999}))
    accepted(api.post(path + "/engine/plans/" + second["id"] + "/approve", headers=owner["headers"],
                      json={"key": uuid4().hex, "expected_digest": second["digest"]}))
    kept = api.post(run, headers=owner["headers"], json=terms | {"budget_microusd": 7632})
    assert kept.status_code == 409, kept.text[:300]
    if on_postgres:
        assert CAP_SENTENCE in kept.text
    same = api.post(run, headers=owner["headers"], json=terms | {"budget_microusd": 9999})
    assert CAP_SENTENCE not in same.text
    if on_postgres:
        # the cap rule is passed: the refusal that remains is the registry precondition, not the cap
        assert same.status_code == 409 and same.json() == {"detail": "Required workflow skills are unavailable"}, same.text[:300]
