"""Matrix row 1: a user of another tenant cannot read, write or approve this tenant's resources.

The sweep names the resources earlier tests did not: knowledge, traces (audit events), action requests and their
receipts. Skills and secrets have no table of their own in the schema (the table list is read from the models),
so for them the sweep is the tenant path of the API."""

from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from agency_fixtures import account
from app.access import set_context
from app.database import Base
from knowledge_fixtures import accepted, revision
from test_business_workspace import post
from test_client_decision_scope import bind_of

KINDS = ("knowledge", "trace", "audit", "action", "receipt", "skill", "secret", "staff")
PROPOSAL = {"action_kind": "adjust_ads_budget", "payload": {"amount": 250, "currency": "USD"}}


def tenant_tables():
    """Tables that belong to a tenant and are named after one of the swept kinds."""
    return sorted(name for name, table in Base.metadata.tables.items() if "tenant_id" in table.c and any(kind in name for kind in KINDS))


def test_user_of_another_tenant_cannot_read_write_or_approve_this_tenants_resources(api, agency):
    owner, base, ((_, first), _) = agency
    campaign = sorted(first["campaigns"])[0]
    proposal = api.post(base + "/actions", headers=owner["headers"], json={**PROPOSAL, "campaign_id": campaign})
    assert proposal.status_code == 201, proposal.text
    action = proposal.json()["id"]
    ids_before = [item["id"] for item in api.get(base + "/actions", headers=owner["headers"]).json()]
    audit_before = [e["event"] for e in api.get(base + "/audit", headers=owner["headers"]).json()]
    outsider = account(api, "OtherTenant")
    theirs = outsider["headers"]
    knowledge = base + f"/clients/{next(iter(first['clients']))}/brands/{next(iter(first['brands']))}/knowledge"
    # Reading knowledge, traces, action requests and receipts of this tenant.
    for url in (base + "/actions", base + "/audit", base + "/staff", knowledge + "/revisions", knowledge + "/claim-desk", knowledge + "/receipts/" + "0" * 36):
        assert api.get(url, headers=theirs).status_code == 404, url
    # Naming themselves in a team they do not belong to.
    assert api.put(base + "/staff/me", headers=theirs, json={"name": "Outsider"}).status_code == 404
    # Writing into it and approving or executing its request.
    for url, body in ((base + "/actions", {**PROPOSAL, "campaign_id": campaign}), (base + f"/actions/{action}/review", {"decision": "approved"}), (base + f"/actions/{action}/execute", None)):
        assert api.post(url, headers=theirs, json=body).status_code == 404, url
    # Nothing of this tenant moved: same requests, same trace.
    assert [item["id"] for item in api.get(base + "/actions", headers=owner["headers"]).json()] == ids_before
    assert action in ids_before
    assert [e["event"] for e in api.get(base + "/audit", headers=owner["headers"]).json()] == audit_before
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        # At the database (row policies exist on PostgreSQL only): the other tenant's owner sees no row of these
        # tables, and a write of theirs leaves the request as it was.
        names = tenant_tables()
        assert {"knowledge_revisions", "audit_events", "action_requests"} <= set(names), names
        with Session(bind) as db:
            set_context(db, actor=owner["id"], tenant=owner["tenant"])
            own = {name: db.scalar(text(f'SELECT count(*) FROM "{name}" WHERE tenant_id=:t'), {"t": owner["tenant"]}) for name in names}
            before = db.scalar(text("SELECT to_jsonb(a) FROM action_requests a WHERE id=:id"), {"id": action})
        assert own["audit_events"] >= 1 and own["action_requests"] >= 1, own
        with Session(bind) as db:
            set_context(db, actor=outsider["id"], tenant=outsider["tenant"])
            seen = {name: db.scalar(text(f'SELECT count(*) FROM "{name}" WHERE tenant_id=:t'), {"t": owner["tenant"]}) for name in names}
        assert set(seen.values()) == {0}, seen
        with Session(bind) as db, db.begin():
            set_context(db, actor=outsider["id"], tenant=outsider["tenant"])
            try:
                db.execute(text("UPDATE action_requests SET status='approved' WHERE tenant_id=:t"), {"t": owner["tenant"]})
            except DBAPIError:
                pass  # Refused by a privilege or a policy: also fine, the row is compared below.
        with Session(bind) as db:
            set_context(db, actor=owner["id"], tenant=owner["tenant"])
            after = db.scalar(text("SELECT to_jsonb(a) FROM action_requests a WHERE id=:id"), {"id": action})
        assert after == before


def test_user_of_another_tenant_cannot_write_this_tenants_knowledge_with_a_valid_body(api, agency):
    owner, base, ((_, first), _) = agency
    scope = base + f"/clients/{next(iter(first['clients']))}/brands/{next(iter(first['brands']))}"
    knowledge, objectives = scope + "/knowledge", base + f"/clients/{next(iter(first['clients']))}/company-objectives"
    theirs = account(api, "OtherTenant")["headers"]
    pending = revision(api, owner, knowledge, "ceramic", "product", {"name": "Tile", "sku": "T"}, approve=False)
    objective = post(api, objectives, owner, name="More inquiries", owner="Sales", expected_revision=0)

    def writes():
        """Four write requests on this tenant's knowledge, each with a fresh command key."""
        return (
            ("new market revision", knowledge + "/revisions", {"key": uuid4().hex, "subject": "vn", "kind": "market", "expected_revision": 0, "visibility": "public", "data": {"name": "Vietnam", "locales": ["vi-VN"]}}),
            ("new product revision", knowledge + "/revisions", {"key": uuid4().hex, "subject": "tray", "kind": "product", "expected_revision": 0, "visibility": "public", "data": {"name": "Tray", "sku": "R"}}),
            ("decision on a revision", knowledge + f"/revisions/{pending['id']}/events", {"key": uuid4().hex, "expected_digest": pending["digest"], "expected_sequence": 0, "state": "approved", "reason": "Compared with synthetic approved facts"}),
            ("decision on an objective", objectives + f"/{objective['id']}/events", {"key": uuid4().hex, "expected_sequence": objective["sequence"], "expected_digest": objective["digest"], "state": "approved", "reason": "Synthetic decision"}),
        )

    def state():
        """What the tenant's owner sees: the new revisions by kind, the events of the two pending objects and the objectives."""
        lists = [accepted(api.get(knowledge + f"/revisions?kind={kind}", headers=owner["headers"])) for kind in ("market", "product")]
        return ([len(rows) for rows in lists],
                accepted(api.get(knowledge + f"/revisions/{pending['id']}/events", headers=owner["headers"])),
                accepted(api.get(objectives + f"/{objective['id']}/events", headers=owner["headers"])),
                [(row["subject"], row["revision"]) for row in accepted(api.get(objectives, headers=owner["headers"]))["items"]])

    before = state()
    refused = [(name, api.post(url, headers=theirs, json=body).status_code) for name, url, body in writes()]
    assert [code for _, code in refused] == [404] * len(refused), refused
    assert state() == before
    # Control: the tenant's own owner sends the same four requests and each is accepted.
    for _, url, body in writes():
        accepted(api.post(url, headers=owner["headers"], json=body))
    after = state()
    assert after[0] == [count + 1 for count in before[0]] and len(after[1]) == len(before[1]) + 1 and len(after[2]) == len(before[2]) + 1 and after[3] == before[3], after
