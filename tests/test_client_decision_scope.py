"""Matrix row 2: a client's reviewer cannot decide for another client inside the same tenant.

The reviewer holds decide rights for the first client of an agency tenant. A second client of the same tenant has
its own shared record. Reading it, commenting on it and deciding it are refused and nothing is recorded; on
PostgreSQL a raw insert by the same person is refused by the row policy too. The reviewer still decides the
record of their own client."""

from contextlib import closing
from datetime import timedelta
from uuid import uuid4

from agency_fixtures import create
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.access import set_context
from app.database import get_db
from app.main import app
from app.models import utcnow
from app.security import sign_actor
from test_review_lifecycle import delivery as delivery  # noqa: F401
from test_review_lifecycle import event

INSERT = """INSERT INTO review_entries (id, tenant_id, review_id, digest, actor_id, kind, note, request_key)
            VALUES (:id, :tenant, :review, :digest, :actor, :kind, '', :key)"""


def bind_of():
    """The database the API of this test arm writes to."""
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            return next(sessions).get_bind()
    from app.database import engine
    return engine


def recorded(bind, owner, review):
    """Rows written for one shared record, read as the owner."""
    with Session(bind) as db:
        set_context(db, actor=owner["id"], tenant=owner["tenant"])
        return db.scalar(text("SELECT count(*) FROM review_entries WHERE review_id=:id"), {"id": review["id"]})


def raw_entry(bind, who, tenant, review, kind):
    """One row written as `who` outside the API; the SQLSTATE of a refusal, or None when it was accepted."""
    try:
        with Session(bind) as db, db.begin():
            set_context(db, actor=who["id"], tenant=tenant)
            sign_actor(db, who["id"])
            db.execute(text(INSERT), {"id": str(uuid4()), "tenant": tenant, "review": review["id"], "digest": review["digest"], "actor": who["id"], "kind": kind, "key": uuid4().hex})
    except DBAPIError as refused:
        return refused.orig.sqlstate
    return None


def test_client_reviewer_cannot_decide_for_another_client(api, delivery):
    owner, base, ((_, _), (_, second)), editor, reviewer, _, _, share, grant = delivery
    bind = bind_of()
    assert grant(reviewer).status_code == 200
    own = share()
    # A second client of the same agency tenant gets its own approved document and shared record.
    campaign = sorted(second["campaigns"])[0]
    draft = create(api, base + "/deliverables", editor, {"campaign_id": campaign, "title": "Handout for the other client", "content": {"client_preview": "Other copy", "internal_prompt": "private-canary"}})
    path = base + "/deliverables/" + draft["id"]
    assert api.post(path + "/submit", headers=editor["headers"]).status_code == 200
    report = api.get(path, headers=owner["headers"]).json()["qa_evidence"]
    approved = api.post(path + "/review", headers=owner["headers"], json={"decision": "approved", "note": "private-qa", "expected_content_digest": report["content_digest"], "expected_qa_revision": report["qa_revision"]})
    assert approved.status_code == 200
    other = create(api, path + "/share", owner, {"expires_at": (utcnow() + timedelta(hours=3)).isoformat()})
    # Through the API: reading, commenting on and deciding the other client's record are refused.
    for kind in ("approved", "rejected", "changes_requested", "comment"):
        assert event(api, base, reviewer, other, kind).status_code == 404, kind
    url = base + "/reviews/" + other["id"]
    assert api.get(url, headers=reviewer["headers"]).status_code == 404
    listed = {item["id"] for item in api.get(base + "/reviews", headers=reviewer["headers"]).json()}
    assert listed == {own["id"]}
    assert recorded(bind, owner, other) == 0
    assert api.get(url, headers=owner["headers"]).json()["status"] == "pending"
    if bind.dialect.name == "postgresql":
        # Outside the API (row policies exist on PostgreSQL only): a raw decision by the same person is refused too,
        # while the same statement on the record of their own client is accepted.
        assert raw_entry(bind, reviewer, owner["tenant"], other, "approved") == "42501"
        assert raw_entry(bind, reviewer, owner["tenant"], own, "comment") is None
        assert (recorded(bind, owner, other), recorded(bind, owner, own)) == (0, 1)
    # Control: the reviewer decides the record of their own client.
    assert event(api, base, reviewer, own, "approved").status_code == 200
    decided = api.get(base + "/reviews/" + own["id"], headers=owner["headers"]).json()
    assert decided["status"] == "approved" and [e["kind"] for e in decided["history"] if e["kind"] != "comment"] == ["approved"]
