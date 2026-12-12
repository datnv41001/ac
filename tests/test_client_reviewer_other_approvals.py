"""Matrix row 2 on the approval paths other than the shared record: a client's reviewer cannot decide anywhere in the tenant.

The reviewer holds comment and decide rights for the first client of an agency tenant. The second client of the same tenant has
a proposed campaign plan, a knowledge revision, a company objective and an action request awaiting a decision. Deciding each of
the four is refused and nothing is recorded; staff decide the same four objects with the same bodies."""

from uuid import uuid4

from agency_fixtures import account, create
from campaign_planner_fixtures import CASES, prepare_inputs
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, revision
from app import c3_assets
from test_business_workspace import post

PROPOSAL = {"action_kind": "adjust_ads_budget", "payload": {"amount": 250, "currency": "USD"}}


def test_client_reviewer_cannot_decide_on_the_other_approval_paths(api, agency):
    owner, base, readers = agency
    reviewer, second_admin = account(api, "DecisionReviewer"), account(api, "DecisionAdmin")
    invite_member(api, base, owner["headers"], reviewer["headers"], email=reviewer["email"], role="client_viewer", client_id=next(iter(readers[0][1]["clients"])))
    invite_member(api, base, owner["headers"], second_admin["headers"], email=second_admin["email"], role="admin")
    assert api.put(base + f"/members/{reviewer['id']}/review-rights", headers=owner["headers"], json={"can_comment": True, "can_decide": True}).status_code == 200
    # The second client's objects, each awaiting a decision.
    customer, scoped = readers[1]
    campaign = sorted(scoped["campaigns"])[0]
    client = next(iter(scoped["clients"]))
    brand = next(c["brand_id"] for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == campaign)
    snaps, _ = prepare_inputs(api, owner, customer, client, brand, campaign, CASES[0], workflows=(c3_assets.RESEARCH,))
    engine = base + "/campaigns/" + campaign + "/engine"
    plan = accepted(api.post(engine + "/plans", headers=owner["headers"], json={"key": uuid4().hex, "expected_revision": 0, "manifest_ids": [snaps[0]["id"]], "duration_days": 14, "budget_vnd": 50000, "target_outcome": CASES[0]["kpi"]}))
    scope = base + f"/clients/{client}/brands/{brand}"
    knowledge, objectives = scope + "/knowledge", base + f"/clients/{client}/company-objectives"
    pending = revision(api, owner, knowledge, "ceramic", "product", {"name": "Tile", "sku": "T"}, approve=False)
    objective = post(api, objectives, owner, name="More inquiries", owner="Sales", expected_revision=0)
    action = create(api, base + "/actions", second_admin, {**PROPOSAL, "campaign_id": campaign})

    def decisions():
        """The four decision requests, each with a fresh command key."""
        return (
            ("campaign plan", engine + "/plans/" + plan["id"] + "/approve", {"key": uuid4().hex, "expected_digest": plan["digest"]}),
            ("knowledge revision", knowledge + f"/revisions/{pending['id']}/events", {"key": uuid4().hex, "expected_digest": pending["digest"], "expected_sequence": 0, "state": "approved", "reason": "Compared with synthetic approved facts"}),
            ("company objective", objectives + f"/{objective['id']}/events", {"key": uuid4().hex, "expected_sequence": objective["sequence"], "expected_digest": objective["digest"], "state": "approved", "reason": "Synthetic decision"}),
            ("action request", base + f"/actions/{action['id']}/review", {"decision": "approved", "note": "Synthetic review"}),
        )

    def state():
        """What the four objects show the staff: proposals waiting, no event, the request still proposed."""
        return (accepted(api.get(engine + "/planner", headers=owner["headers"])),
                accepted(api.get(knowledge + f"/revisions/{pending['id']}/events", headers=owner["headers"])),
                accepted(api.get(objectives + f"/{objective['id']}/events", headers=owner["headers"])),
                next(item["state"] for item in accepted(api.get(base + "/actions", headers=owner["headers"])) if item["id"] == action["id"]))

    before = state()
    refused = [(name, api.post(url, headers=reviewer["headers"], json=body).status_code) for name, url, body in decisions()]
    # 404 on every path: a role below the required one is answered like a tenant that does not exist.
    assert [code for _, code in refused] == [404] * len(refused), refused
    assert state() == before
    # Control: staff decide the same four objects with the same bodies.
    for _, url, body in decisions():
        accepted(api.post(url, headers=owner["headers"], json=body))
    after = state()
    assert after[0]["active"]["id"] == plan["id"] and len(after[1]) == len(before[1]) + 1 and len(after[2]) == len(before[2]) + 1 and after[3] == "approved", after
