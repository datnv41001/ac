"""F1: one synthetic reference book. Each scenario starts from fresh inputs."""
import json
from collections import Counter
from pathlib import Path

import pytest

from agency_fixtures import account, make_client_data
from app import revops
from campaign_planner_fixtures import CASES
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from sales_order_fixtures import ApprovedOrders, quote_facts
from test_contact_sequences import Lifecycle
from test_lead_desk import Desk
from test_period_report import ZERO, approved
from test_spend_lock import sandbox_sender


@pytest.fixture
def reference():
    data = json.loads(Path(__file__).with_name("fixtures").joinpath("reference_ledger.json").read_text(encoding="utf-8"))
    assert data["synthetic"] is True
    return data


def source_state(data, plan_id):
    """Expand the compact request ranges. The manual order API has no session input."""
    at = data["sold_at"]
    state = {"actions": {}, "sessions": {}, "leads": {}}
    for channel, spec in data["channels"].items():
        state["actions"][channel] = dict(plan_id=plan_id, executed_at=at, state="executed", cost_vnd=spec["cost_vnd"])
        for i in range(1, spec["requests"] + 1):
            ref = f"{channel}-{i:02}"
            session = f"visit-{ref}"
            state["sessions"][session] = dict(plan_id=plan_id, occurred_at=at, action_id=channel)
            state["leads"][ref] = dict(plan_id=plan_id, occurred_at=at, session_id=session)
    return state


def sell(api, owner, customer, scope, campaign, data, orders):
    root, plan = approved(api, owner, customer, {**scope, "campaigns": {campaign}}, CASES[0], fact_list=quote_facts(CASES[0]))
    sales = ApprovedOrders(api, root, owner, plan)
    send = sandbox_sender(api, root, plan)
    for ref, amount in orders.items():
        send("rfq", owner, rfq_id=ref, product_id=plan["product_id"], unit=plan["selling_unit"], quantity="500",
             location="Factory", required_date="2025-02-28", contact_purpose="quote_request", occurred_at=data["sold_at"])
        common = dict(rfq_id=ref, occurred_at=data["sold_at"])
        send("sales", owner, **common, expected_revision=1, step="assign", assignee_id=owner["id"])
        send("sales", owner, **common, expected_revision=2, step="accept", reason="Stock available")
        sales.win(ref, amount, data["sold_at"])
        send("sales", owner, **common, expected_revision=6, step="confirm", amount_vnd=amount)
    return root + "/period-report", plan["id"], send


def read(api, path, owner, data):
    return api.get(path, headers=owner["headers"], params={key: data[key] for key in ("from_month", "to_month")})


def refund(send, owner, event, revision=7):
    return send("sales", owner, key=event["request_id"], rfq_id=event["rfq_id"], expected_revision=revision,
                step="refund", occurred_at=event["occurred_at"], amount_vnd=event["amount_vnd"], reason="Partial return")


@pytest.mark.parametrize("scenario", ["baseline", "lost_source", "replay", "distinct_refunds"])
def test_reference_book(api, agency, reference, scenario):
    owner, _, ((customer, scope), (outsider, _)) = agency
    path, plan, send = sell(api, owner, customer, scope, next(iter(scope["campaigns"])), reference, reference["orders_vnd"])
    assert read(api, path, outsider, reference).status_code == 404
    variants = reference["variants"]
    event = reference["refund"]
    if scenario == "distinct_refunds":
        receipts = [refund(send, owner, event | part, rev) for rev, part in enumerate(variants[scenario], 7)]
        assert len({r["id"] for r in receipts}) == 2
    else:
        receipts = [refund(send, owner, event)]
    report = accepted(read(api, path, owner, reference))
    if scenario == "replay":
        assert refund(send, owner, event | {"request_id": variants[scenario]}) == receipts[0]
        assert accepted(read(api, path, owner, reference))["periods"] == report["periods"]

    jan, feb = report["periods"]
    assert (jan["month"], feb["month"]) == ("2025-01", "2025-02")
    assert jan["figures"] == {**ZERO, "sales_vnd": 96_000_000, "net_vnd": 96_000_000}
    assert feb["figures"] == {**ZERO, "refunds_vnd": 24_000_000, "net_vnd": -24_000_000}
    assert len(jan["entries"]) == len(reference["orders_vnd"]) == 7
    assert {e["rfq_id"]: e["amount_vnd"] for e in jan["entries"]} == reference["orders_vnd"]
    assert sorted(e["amount_vnd"] for e in jan["entries"]) == [10_000_000] * 3 + [12_000_000] * 3 + [30_000_000]
    assert sorted(e["receipt_id"] for e in feb["entries"]) == sorted(r["id"] for r in receipts)
    assert [e["amount_vnd"] for e in feb["entries"]] == ([-12_000_000] * 2 if scenario == "distinct_refunds" else [-24_000_000])
    assert all(e["rfq_id"] == "A-01" and e["kind"] == "refund" for e in feb["entries"])
    assert jan["later_changes"]["refunds_vnd"] == 24_000_000
    cohort = [e for p in report["periods"] for e in p["entries"] if e["sale_month"] == jan["month"]]
    assert sum(e["amount_vnd"] for e in cohort) == report["net_vnd"] == 72_000_000

    state = source_state(reference, plan)
    assert Counter(revops.source_action(lead, state) for lead in state["leads"].values()) == {"A": 60, "B": 20}
    unknown = 0
    if scenario == "lost_source":
        lead = state["leads"][variants[scenario]]
        del state["sessions"][lead["session_id"]]["action_id"]
        unknown = 12_000_000
    totals = revops.by_source(state, jan["month"], cohort)
    assert totals["cost_vnd"] == 10_000_000
    assert totals["sources"] == [
        dict(action_id="A", cost_vnd=6_000_000, net_vnd=36_000_000),
        dict(action_id="B", cost_vnd=4_000_000, net_vnd=36_000_000 - unknown),
    ]
    assert totals["unattributed_entries"] == (1 if unknown else 0)
    assert totals["unattributed_vnd"] == unknown
    assert totals["attributed_vnd"] + unknown == report["net_vnd"]


def test_same_order_id_stays_in_its_brand_and_tenant(api, agency, reference):
    owner, base, ((customer, scope), (sibling, sibling_scope)) = agency
    # Each brand has its own client profile in the same agency.
    main, unused = sorted(scope["campaigns"])
    variant = reference["variants"]["same_order_id"]
    ref = variant["rfq_id"]
    amount = reference["orders_vnd"][ref]
    first, _, send = sell(api, owner, customer, scope, main, reference, {ref: amount})
    second, _, _ = sell(api, owner, sibling, sibling_scope, min(sibling_scope["campaigns"]), reference, {ref: variant["other_brand_vnd"]})
    foreign = account(api, "Other")
    foreign_base = "/api/tenants/" + foreign["tenant"]
    other = make_client_data(api, foreign_base, foreign, "Other")
    buyer = account(api, "Buyer")
    invite_member(api, foreign_base, foreign["headers"], buyer["headers"], email=buyer["email"],
                  role="client_viewer", client_id=next(iter(other["clients"])))
    third, _, _ = sell(api, foreign, buyer, other, next(iter(other["campaigns"])), reference, {ref: variant["other_tenant_vnd"]})
    refund(send, owner, reference["refund"])
    assert accepted(read(api, first, owner, reference))["net_vnd"] == 6_000_000
    assert accepted(read(api, second, owner, reference))["net_vnd"] == 170_000
    assert accepted(read(api, third, foreign, reference))["net_vnd"] == 290_000
    same_client = f"{base}/campaigns/{unused}/period-report"
    assert accepted(read(api, same_client, owner, reference))["net_vnd"] is None
    assert read(api, second, customer, reference).status_code == 404
    assert read(api, first, foreign, reference).status_code == 404
    assert read(api, third, owner, reference).status_code == 404


def test_withdraw_before_pending_step(api, reference):
    crm = Lifecycle(api)
    case = reference["variants"]["withdrawal"]
    contacts = [case["keep"], case["withdraw"]]
    for contact in contacts:
        accepted(crm.consent(contact))
    row = accepted(crm.draft(contacts))
    accepted(crm.decide(row))
    assert accepted(crm.step(row, 1))["recipients"] == contacts
    accepted(crm.leave(case["withdraw"]))
    step = accepted(crm.step(row, 2))
    assert step["sent"] is False and step["recipients"] == [case["keep"]]
    assert [(item["contact"], item["reason"]) for item in step["left_out"]] == [(case["withdraw"], "opted_out")]


def test_shared_phone_keeps_separate_requests_and_permissions(api, reference):
    desk = Desk(api)
    projects = reference["variants"]["shared_phone"]
    first, second = [accepted(desk.form(i, need=project)) for i, project in enumerate(projects)]
    assert first["lead_id"] == second["lead_id"] and second["matched_on"] == ["phone"]
    assert first["form_id"] != second["form_id"]
    lead = desk.lead(first["lead_id"])
    assert [form["contact"]["need"] for form in lead["forms"]] == projects
    assert [(c["form_id"], c["purpose"]) for c in lead["consents"]] == [
        (first["form_id"], "quote_request"), (second["form_id"], "newsletter")]


def test_repriced_scope_requires_new_signoff(api, reference):
    desk = Desk(api)
    case = reference["variants"]["repricing"]
    lead_id = accepted(desk.form())["lead_id"]
    original = desk.sow(price_amount=str(case["approved_vnd"]))
    accepted(desk.act(desk.lead(lead_id), "scope", {"sow_id": original["id"]}))
    accepted(desk.sign(original))
    assert desk.lead(lead_id)["scope"]["signed"]
    revised = desk.revise(original, str(case["revised_vnd"]))
    pending = desk.lead(lead_id)
    assert pending["state"] == "signoff_needed" and not pending["scope"]["signed"]
    assert pending["scope"]["signed_before"] and revised["revisions"][-1]["digest"] != original["revisions"][-1]["digest"]
    assert desk.open(pending, original).status_code == 409
    assert desk.open(pending, revised).status_code == 409
    accepted(desk.sign(revised))
    accepted(desk.open(desk.lead(lead_id), revised))
    assert desk.lead(lead_id)["onboarding"]["sow_revision"] == 2
