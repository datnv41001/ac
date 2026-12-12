"""Row 3 of the negative test matrix for the campaign business desk: a decision body names only records of its own campaign.

Role permission, another campaign in the path and an assignee who is not eligible are covered by
``tests/test_campaign_role_desk.py``. This one puts real records of another customer's campaign of the same tenant,
and that campaign's plan, into the body of a decision on this campaign."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app import c3_assets
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from test_campaign_appointments import service_campaign
from test_claim_desk import reader


def second_customer_plan(api, base, actor, customer, scope):
    """The same approved plan with a secondary RFQ that ``service_campaign`` makes for the first customer."""
    cid = next(iter(scope["campaigns"]))
    brand = next(c["brand_id"] for c in accepted(api.get(base + "/campaigns", headers=actor["headers"])) if c["id"] == cid)
    [snap], _ = prepare_inputs(api, actor, customer, next(iter(scope["clients"])), brand, cid, CASES[1], workflows=(c3_assets.LANDING,))
    root = base + "/campaigns/" + cid
    plan = accepted(api.post(root + "/engine/plans", headers=actor["headers"], json={
        "key": uuid4().hex, "expected_revision": 0, "manifest_ids": [snap["id"]], "duration_days": 14, "budget_vnd": 50000, "secondary_rfq": True}))
    accepted(api.post(root + "/engine/plans/" + plan["id"] + "/approve", headers=actor["headers"],
                      json={"key": uuid4().hex, "expected_digest": plan["digest"]}))
    return root, plan


def test_decision_cannot_name_a_record_or_plan_of_another_campaign(api, agency):
    owner, root, plan, other, _ = service_campaign(api, agency, secondary=True)
    base, other_scope = agency[1], agency[2][1][1]
    other_root, other_plan = second_customer_plan(api, base, owner, other, other_scope)
    assert other_plan["id"] != plan["id"]
    then = datetime.now(timezone.utc) - timedelta(days=1)

    def when(hour):
        return (then + timedelta(hours=hour)).isoformat()

    def intake(campaign, kind, plan_id, product, **payload):
        return api.post(campaign + "/sandbox/commands", headers=owner["headers"],
                        json={"kind": kind, "request_id": uuid4().hex, "plan_id": plan_id, "product_id": product, **payload})

    def appointment(ident):
        return {"contract": "service-appointment/1", "appointment_id": ident, "unit": "machine", "quantity": "1",
                "service_scope": "Inspect a synthetic pump", "location": "Synthetic only", "requested_for": when(3),
                "contact_purpose": "appointment_request", "occurred_at": when(0)}

    def quote(ident):
        return {"rfq_id": ident, "unit": "machine", "quantity": "2", "location": "Synthetic sales site",
                "required_date": then.date().isoformat(), "contact_purpose": "quote_request", "occurred_at": when(0)}

    for campaign, own, plan_id, product in ((root, "service-01", plan["id"], plan["product_id"]),
                                            (other_root, "other-apt-01", other_plan["id"], other_plan["product_id"])):
        accepted(intake(campaign, "appointment", plan_id, product, **appointment(own)))
        accepted(intake(campaign, "rfq", plan_id, product, **quote("sales-01" if own == "service-01" else "other-rfq-01")))
    desk = root + "/business-desk"
    operator, sales = reader(api, owner, "viewer"), reader(api, owner, "viewer")
    for actor, role in ((operator, "marketing_operator"), (sales, "sales_recipient"), (operator, "reviewer")):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "key": uuid4().hex, "subject": actor["id"], "role": role, "enabled": True, "expected_revision": 0}))

    def decide(key, kind, **fields):
        return api.post(desk + "/marketing_operator/decisions", headers=operator["headers"],
                        json={"kind": kind, "request_id": key, **fields})

    def note(key, ident, plan_id, revision=1):
        return api.post(desk + "/reviewer/decisions", headers=operator["headers"], json={
            "kind": "review_feedback", "request_id": key, "entity": "appointments", "entity_id": ident,
            "plan_id": plan_id, "expected_revision": revision, "note": "Synthetic assessment"})

    def confirm(key, ident, plan_id):
        return decide(key, "appointment_decision", appointment_id=ident, plan_id=plan_id, step="confirm",
                      expected_revision=1, occurred_at=when(1), confirmed_for=when(3))

    def assign(key, ident, plan_id):
        return decide(key, "sales", rfq_id=ident, plan_id=plan_id, step="assign", expected_revision=1,
                      occurred_at=when(1), assignee_id=sales["id"])

    def sandbox(campaign):
        # The optimization block is computed per read, with a new id; the rest is recorded state.
        return {name: value for name, value in accepted(api.get(campaign + "/sandbox", headers=owner["headers"])).items()
                if name != "optimization"}

    foreign_before = sandbox(other_root)
    # The record exists, but in another customer's campaign of the same tenant.
    assert confirm("foreign-appointment", "other-apt-01", plan["id"]).status_code == 404
    assert assign("foreign-quote", "other-rfq-01", plan["id"]).status_code == 404
    # The record is this campaign's; the plan named with it is not, or does not exist.
    assert confirm("foreign-plan", "service-01", other_plan["id"]).status_code == 404
    assert confirm("unknown-plan", "service-01", uuid4().hex).status_code == 404
    assert note("foreign-note", "other-apt-01", plan["id"]).status_code == 404
    assert sandbox(other_root) == foreign_before
    inbox = accepted(api.get(desk + "/marketing_operator/inbox", headers=operator["headers"]))
    assert sorted((x["entity"], x["value"]["id"], x["value"]["revision"]) for x in inbox["items"]) == [
        ("appointments", "service-01", 1), ("leads", "sales-01", 1)]
    assert inbox["feedback"] == [] and accepted(api.get(desk + "/reviewer/inbox", headers=operator["headers"]))["feedback"] == []
    # A refused request left nothing under its id: the same id is then accepted for a decision of this campaign.
    assert accepted(confirm("foreign-appointment", "service-01", plan["id"]))["value"]["revision"] == 2
    assert accepted(assign("foreign-quote", "sales-01", plan["id"]))["value"]["revision"] == 2
    assert accepted(note("foreign-note", "service-01", plan["id"], 2))["reviewed_revision"] == 2
