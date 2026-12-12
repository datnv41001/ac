"""Matrix row 1: a user of another tenant cannot read, write or approve this tenant's resources.

The sweep names the resources earlier tests did not: knowledge, traces (audit events), action requests and their
receipts. Skills and secrets have no table of their own in the schema (the table list is read from the models),
so for them the sweep is the tenant path of the API."""

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from agency_fixtures import account
from app.access import set_context
from app.database import Base
from test_client_decision_scope import bind_of

KINDS = ("knowledge", "trace", "audit", "action", "receipt", "skill", "secret")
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
    for url in (base + "/actions", base + "/audit", knowledge + "/revisions", knowledge + "/claim-desk", knowledge + "/receipts/" + "0" * 36):
        assert api.get(url, headers=theirs).status_code == 404, url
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
