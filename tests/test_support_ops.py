"""Module SAA-09 (AD-57, part one): help center articles, support tickets with sequential replies (including hidden staff_only notes)
and idempotent escalation into AD-06 incidents.

Staff of a tenant read all articles, tickets and replies; a client contact reads only published client_visible articles (with
published_at IS NOT NULL) and only their own client's tickets with public replies. PostgreSQL enforces the same rules via RLS and
BEFORE UPDATE triggers (including explicit rejection of wanted='nobody' transitions); SQLite mirrors the non-role rules in GUARDS."""

from contextlib import closing, contextmanager
import os
from uuid import uuid4

import psycopg
import pytest
from agency_fixtures import account, create, invite_member
from sqlalchemy import create_engine, event, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app.access import set_context
from app.database import engine, get_db, prepare_database
from app.main import app
from app.models import AuditEvent
from app.security import sign_actor
from migrations.support_contract import support_installed

ARTICLES = "/support/articles"
TICKETS = "/support/tickets"
INCIDENTS = "/support/incidents"


def bind_of():
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            return next(sessions).get_bind()
    return engine


def staff(api, base, owner, label, role):
    member = account(api, label)
    invite_member(api, base, owner["headers"], member["headers"], email=member["email"], role=role)
    return member


def article_body(**changes):
    body = {
        "slug": f"guide-{uuid4().hex[:8]}",
        "category": "onboarding",
        "title": "How to review a deliverable",
        "body": "Open the review tab, check every claim, then confirm or request changes.",
        "audience": "client_visible",
    }
    return body | changes


def ticket_body(**changes):
    body = {
        "request_key": uuid4().hex,
        "title": "Cannot export the monthly report",
        "detail": "Clicking export returns an empty dialog on my account.",
        "priority": "normal",
    }
    return body | changes


def reply_body(**changes):
    body = {"request_key": uuid4().hex, "body": "Checking your account settings now.", "visibility": "public"}
    return body | changes


def audit_of(subject_id):
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return sorted(monitor.execute("SELECT event, user_id FROM audit_events WHERE subject_id=%s", (subject_id,)).fetchall())
    with Session(bind) as db:
        return sorted((ev, actor) for ev, actor in db.execute(select(AuditEvent.event, AuditEvent.user_id).where(AuditEvent.subject_id == subject_id)))


def raw_exec(bind, who, tenant, sql_text, params):
    """Execute one raw SQL statement as `who` inside `tenant`; return SQLSTATE on DBAPIError or None if accepted."""
    try:
        with Session(bind) as db, db.begin():
            set_context(db, actor=who["id"], tenant=tenant)
            sign_actor(db, who["id"])
            db.execute(text(sql_text), params)
    except DBAPIError as error:
        return getattr(error.orig, "sqlstate", None) or str(error.orig)
    return None


def test_help_center_draft_publish_archive_and_client_visibility(api, agency):
    owner, base, ((alice, _), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    viewer = staff(api, base, owner, "Viewer", "viewer")
    path = base + ARTICLES

    # Whitespace-only fields are rejected with 422.
    for bad in ({"title": "   "}, {"body": "\t \n"}, {"category": "  "}, {"slug": "   "}, {"slug": "Bad_Slug!"}):
        assert api.post(path, headers=editor["headers"], json=article_body(**bad)).status_code == 422, bad

    # Viewer and client cannot create articles.
    assert api.post(path, headers=viewer["headers"], json=article_body()).status_code == 404
    assert api.post(path, headers=alice["headers"], json=article_body()).status_code == 404

    # 1. Create a client_visible draft: staff (including viewer) see it; client_viewer sees nothing.
    body = article_body(slug="deliverable-review-guide")
    created = api.post(path, headers=editor["headers"], json=body)
    assert created.status_code == 201, created.text
    art = created.json()
    assert (art["state"], art["version"], art["published_at"], art["archived_at"]) == ("draft", 1, None, None)
    url = f"{path}/{art['id']}"

    assert api.post(path, headers=editor["headers"], json=body).status_code == 409
    assert api.get(url, headers=viewer["headers"]).status_code == 200
    assert api.get(url, headers=alice["headers"]).status_code == 404
    assert api.get(path, headers=alice["headers"]).json() == []

    # 2. Optimistic version check on update; viewer cannot update/publish/archive.
    upd = {"category": "reviews", "title": "How to review deliverables", "body": "Updated guide text.", "audience": "client_visible", "expected_version": 9}
    assert api.put(url, headers=editor["headers"], json=upd).status_code == 409
    assert api.put(url, headers=viewer["headers"], json=upd | {"expected_version": 1}).status_code == 404
    changed = api.put(url, headers=editor["headers"], json=upd | {"expected_version": 1})
    assert changed.status_code == 200 and changed.json()["version"] == 2 and changed.json()["category"] == "reviews"

    # 3. Publish: now client_viewer sees it (and can filter by category / q).
    assert api.post(url + "/publish", headers=viewer["headers"]).status_code == 404
    pub = api.post(url + "/publish", headers=editor["headers"])
    assert pub.status_code == 200 and pub.json()["state"] == "published" and pub.json()["published_at"] is not None and pub.json()["version"] == 3
    assert api.post(url + "/publish", headers=editor["headers"]).status_code == 409
    assert [row["id"] for row in api.get(path, headers=alice["headers"]).json()] == [art["id"]]
    assert [row["id"] for row in api.get(path + "?category=reviews&q=Updated", headers=alice["headers"]).json()] == [art["id"]]
    assert api.get(path + "?q=nonexistent-term", headers=alice["headers"]).json() == []
    assert api.get(url, headers=alice["headers"]).status_code == 200

    # 4. Published staff_only article stays invisible to client_viewer.
    internal = create(api, path, editor, article_body(slug="internal-runbook", audience="staff_only"))
    assert api.post(f"{path}/{internal['id']}/publish", headers=editor["headers"]).status_code == 200
    assert api.get(f"{path}/{internal['id']}", headers=alice["headers"]).status_code == 404
    assert [row["id"] for row in api.get(path, headers=alice["headers"]).json()] == [art["id"]]

    # 5. A client_visible draft archived WITHOUT publishing stays hidden from client_viewer and is final.
    unpub = create(api, path, editor, article_body(slug="never-published", audience="client_visible"))
    arch_unpub = api.post(f"{path}/{unpub['id']}/archive", headers=editor["headers"])
    assert arch_unpub.status_code == 200 and arch_unpub.json()["state"] == "archived" and arch_unpub.json()["published_at"] is None
    assert api.get(f"{path}/{unpub['id']}", headers=alice["headers"]).status_code == 404
    assert [row["id"] for row in api.get(path, headers=alice["headers"]).json()] == [art["id"]]
    assert api.post(f"{path}/{unpub['id']}/publish", headers=editor["headers"]).status_code == 409
    assert api.put(f"{path}/{unpub['id']}", headers=editor["headers"], json=upd | {"expected_version": 2}).status_code == 409

    # 6. Archiving the published article hides it from client_viewer while preserving published_at for staff.
    arch_pub = api.post(url + "/archive", headers=editor["headers"])
    assert arch_pub.status_code == 200 and arch_pub.json()["state"] == "archived" and arch_pub.json()["published_at"] is not None
    assert api.get(url, headers=alice["headers"]).status_code == 404
    assert api.get(path, headers=alice["headers"]).json() == []
    assert api.post(url + "/archive", headers=editor["headers"]).status_code == 409
    assert len(api.get(path, headers=viewer["headers"]).json()) == 3


def test_support_ticket_lifecycle_internal_notes_reopen_close_and_escalation(api, agency):
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "SupportAgent", "editor")
    viewer = staff(api, base, owner, "SupportViewer", "viewer")
    stranger = account(api, "Outside")
    tpath, ipath = base + TICKETS, base + INCIDENTS
    client_a = next(iter(a["clients"]))

    # Whitespace-only ticket rejected 422; viewer cannot open a ticket.
    for bad in ({"title": "  "}, {"detail": "\n\t "}):
        assert api.post(tpath, headers=alice["headers"], json=ticket_body(**bad)).status_code == 422, bad
    assert api.post(tpath, headers=viewer["headers"], json=ticket_body()).status_code == 403

    # 1. Client opens ticket (idempotent on same key; 409 on mismatched body).
    tb = ticket_body()
    created = api.post(tpath, headers=alice["headers"], json=tb)
    assert created.status_code == 201, created.text
    ticket = created.json()
    assert (ticket["status"], ticket["client_id"], ticket["reporter_id"], ticket["assignee_id"], ticket["escalated_incident_id"]) == (
        "open", client_a, alice["id"], None, None)
    again = api.post(tpath, headers=alice["headers"], json=tb)
    assert again.status_code == 201 and again.json()["id"] == ticket["id"]
    assert api.post(tpath, headers=alice["headers"], json=tb | {"title": "Different issue"}).status_code == 409
    turl = f"{tpath}/{ticket['id']}"

    # 2. Assign to staff only; start ticket.
    for refused in (stranger["id"], alice["id"], viewer["id"], str(uuid4())):
        assert api.post(turl + "/assign", headers=editor["headers"], json={"assignee_id": refused}).status_code == 404, refused
    assert api.post(turl + "/assign", headers=alice["headers"], json={"assignee_id": editor["id"]}).status_code == 404
    assigned = api.post(turl + "/assign", headers=editor["headers"], json={"assignee_id": editor["id"]})
    assert assigned.status_code == 200 and assigned.json()["assignee_id"] == editor["id"]

    # Cannot close directly from open.
    assert api.post(turl + "/close", headers=editor["headers"]).status_code == 409
    started = api.post(turl + "/start", headers=editor["headers"])
    assert started.status_code == 200 and started.json()["status"] == "in_progress"
    assert api.post(turl + "/start", headers=editor["headers"]).status_code == 409

    # 3. Replies: staff_only note hidden from client, visible to viewer & editor; client cannot post staff_only; whitespace 422.
    assert api.post(turl + "/replies", headers=editor["headers"], json=reply_body(body="   ")).status_code == 422
    assert api.post(turl + "/replies", headers=viewer["headers"], json=reply_body()).status_code == 403
    assert api.post(turl + "/replies", headers=alice["headers"], json=reply_body(visibility="staff_only")).status_code == 403

    r1 = api.post(turl + "/replies", headers=editor["headers"], json=reply_body(body="Internal check: cache stale", visibility="staff_only"))
    assert r1.status_code == 201 and r1.json()["seq"] == 1 and r1.json()["visibility"] == "staff_only"
    assert api.get(turl, headers=alice["headers"]).json()["replies"] == []
    assert [r["seq"] for r in api.get(turl, headers=viewer["headers"]).json()["replies"]] == [1]

    r2 = api.post(turl + "/replies", headers=editor["headers"], json=reply_body(body="We refreshed your export cache.", visibility="public"))
    assert r2.status_code == 201 and r2.json()["seq"] == 2
    assert [r["seq"] for r in api.get(turl, headers=alice["headers"]).json()["replies"]] == [2]

    rb = reply_body(body="Thanks, testing now.", visibility="public")
    r3 = api.post(turl + "/replies", headers=alice["headers"], json=rb)
    assert r3.status_code == 201 and r3.json()["seq"] == 3
    assert api.post(turl + "/replies", headers=alice["headers"], json=rb).json()["id"] == r3.json()["id"]
    assert api.post(turl + "/replies", headers=alice["headers"], json=rb | {"body": "Changed reply"}).status_code == 409
    assert [r["seq"] for r in api.get(turl, headers=alice["headers"]).json()["replies"]] == [2, 3]
    assert [r["seq"] for r in api.get(turl, headers=editor["headers"]).json()["replies"]] == [1, 2, 3]

    # 4. Resolve -> client reopens -> resolve -> close -> closed is final.
    assert api.post(turl + "/resolve", headers=alice["headers"]).status_code == 404
    resolved = api.post(turl + "/resolve", headers=editor["headers"])
    assert resolved.status_code == 200 and resolved.json()["status"] == "resolved" and resolved.json()["resolved_at"] is not None

    assert api.post(turl + "/reopen", headers=viewer["headers"]).status_code == 403
    reopened = api.post(turl + "/reopen", headers=alice["headers"])
    assert reopened.status_code == 200 and reopened.json()["status"] == "in_progress" and reopened.json()["resolved_at"] is None

    assert api.post(turl + "/resolve", headers=editor["headers"]).status_code == 200
    assert api.post(turl + "/close", headers=alice["headers"]).status_code == 404
    closed = api.post(turl + "/close", headers=editor["headers"])
    assert closed.status_code == 200 and closed.json()["status"] == "closed" and closed.json()["closed_at"] is not None

    # Closed ticket refuses all further writes.
    assert api.post(turl + "/assign", headers=editor["headers"], json={"assignee_id": owner["id"]}).status_code == 409
    assert api.post(turl + "/replies", headers=editor["headers"], json=reply_body()).status_code == 409
    assert api.post(turl + "/replies", headers=alice["headers"], json=reply_body()).status_code == 409
    assert api.post(turl + "/reopen", headers=alice["headers"]).status_code == 409
    assert api.post(turl + "/reopen", headers=editor["headers"]).status_code == 409
    assert api.post(turl + "/close", headers=editor["headers"]).status_code == 409
    assert api.post(turl + "/escalate", headers=editor["headers"], json={"kind": "outage", "severity": "p1"}).status_code == 409

    # 5. Escalation of an open ticket to an AD-06 incident (idempotent across staff; 409 on different params; 404 for client).
    t2 = create(api, tpath, alice, ticket_body(title="Checkout down since morning", priority="high"))
    t2url = f"{tpath}/{t2['id']}"
    assert api.post(t2url + "/escalate", headers=alice["headers"], json={"kind": "outage", "severity": "p1"}).status_code == 404
    esc = api.post(t2url + "/escalate", headers=editor["headers"], json={"kind": "outage", "severity": "p1"})
    assert esc.status_code == 201, esc.text
    inc = esc.json()["incident"]
    assert esc.json()["ticket"]["escalated_incident_id"] == inc["id"]
    assert (inc["client_id"], inc["kind"], inc["severity"], inc["status"]) == (client_a, "outage", "p1", "open")
    # Replay by same staff and by another staff returns same incident.
    esc_again = api.post(t2url + "/escalate", headers=owner["headers"], json={"kind": "outage", "severity": "p1"})
    assert esc_again.status_code == 200 and esc_again.json()["incident"]["id"] == inc["id"]
    assert api.post(t2url + "/escalate", headers=owner["headers"], json={"kind": "security", "severity": "p1"}).status_code == 409
    # Incident is visible on AD-06 endpoint to owner and alice.
    assert api.get(f"{ipath}/{inc['id']}", headers=owner["headers"]).status_code == 200
    assert api.get(f"{ipath}/{inc['id']}", headers=alice["headers"]).status_code == 200


def test_cross_tenant_and_cross_client_isolation_and_raw_sql_rls_and_triggers(api, agency):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = staff(api, base, owner, "IsoEditor", "editor")
    stranger = account(api, "OtherTenant")
    s_base = f"/api/tenants/{stranger['tenant']}"
    apath, tpath = base + ARTICLES, base + TICKETS
    client_a, client_b = next(iter(a["clients"])), next(iter(b["clients"]))

    # Seed articles: (1) published client_visible, (2) draft client_visible, (3) published staff_only, (4) archived never-published draft.
    a_pub = create(api, apath, editor, article_body(slug="pub-client", audience="client_visible"))
    assert api.post(f"{apath}/{a_pub['id']}/publish", headers=editor["headers"]).status_code == 200
    a_draft = create(api, apath, editor, article_body(slug="draft-client", audience="client_visible"))
    a_staff = create(api, apath, editor, article_body(slug="pub-staff", audience="staff_only"))
    assert api.post(f"{apath}/{a_staff['id']}/publish", headers=editor["headers"]).status_code == 200
    a_arch = create(api, apath, editor, article_body(slug="arch-draft", audience="client_visible"))
    assert api.post(f"{apath}/{a_arch['id']}/archive", headers=editor["headers"]).status_code == 200

    # Seed ticket for client_a with one staff_only reply and one public reply.
    t_a = create(api, tpath, alice, ticket_body())
    turl = f"{tpath}/{t_a['id']}"
    assert api.post(turl + "/replies", headers=editor["headers"], json=reply_body(body="Secret staff note", visibility="staff_only")).status_code == 201
    assert api.post(turl + "/replies", headers=editor["headers"], json=reply_body(body="Public reply", visibility="public")).status_code == 201

    # Cross-tenant (stranger) sends every read/write TWICE -> 404, nothing recorded.
    for _ in range(2):
        assert api.get(apath, headers=stranger["headers"]).status_code == 404
        assert api.get(f"{apath}/{a_pub['id']}", headers=stranger["headers"]).status_code == 404
        assert api.post(f"{apath}/{a_draft['id']}/publish", headers=stranger["headers"]).status_code == 404
        assert api.post(f"{apath}/{a_pub['id']}/archive", headers=stranger["headers"]).status_code == 404
        assert api.get(tpath, headers=stranger["headers"]).status_code == 404
        assert api.get(turl, headers=stranger["headers"]).status_code == 404
        assert api.post(turl + "/assign", headers=stranger["headers"], json={"assignee_id": stranger["id"]}).status_code == 404
        assert api.post(turl + "/replies", headers=stranger["headers"], json=reply_body()).status_code == 404
        assert api.post(turl + "/start", headers=stranger["headers"]).status_code == 404
        assert api.post(turl + "/resolve", headers=stranger["headers"]).status_code == 404
        assert api.post(turl + "/reopen", headers=stranger["headers"]).status_code == 404
        assert api.post(turl + "/close", headers=stranger["headers"]).status_code == 404
        assert api.post(turl + "/escalate", headers=stranger["headers"], json={"kind": "quality", "severity": "p2"}).status_code == 404
        assert api.post(s_base + TICKETS, headers=stranger["headers"], json=ticket_body(client_id=client_a)).status_code == 404
    assert api.get(s_base + TICKETS, headers=stranger["headers"]).json() == []

    # Cross-client (bob in same tenant) sends every ticket read/write TWICE -> 404, nothing recorded.
    for _ in range(2):
        assert api.get(turl, headers=bob["headers"]).status_code == 404
        assert api.get(tpath, headers=bob["headers"]).json() == []
        assert api.post(tpath, headers=bob["headers"], json=ticket_body(client_id=client_a)).status_code == 404
        assert api.post(turl + "/replies", headers=bob["headers"], json=reply_body()).status_code == 404
        assert api.post(turl + "/reopen", headers=bob["headers"]).status_code == 404
        assert api.post(turl + "/assign", headers=bob["headers"], json={"assignee_id": editor["id"]}).status_code == 404

    # Positive controls: alice & owner see exact expected state; bob CAN open own ticket for client_b.
    assert len(api.get(turl, headers=owner["headers"]).json()["replies"]) == 2
    assert len(api.get(turl, headers=alice["headers"]).json()["replies"]) == 1
    assert create(api, tpath, bob, ticket_body(client_id=client_b))["client_id"] == client_b

    bind = bind_of()
    if bind.dialect.name != "postgresql":
        return

    # PostgreSQL raw-SQL RLS read checks:
    # 1) alice reads ONLY published client_visible article with published_at IS NOT NULL; owner reads all 4.
    with Session(bind) as db:
        set_context(db, actor=alice["id"], tenant=owner["tenant"])
        sign_actor(db, alice["id"])
        alice_articles = [r[0] for r in db.execute(text("SELECT id FROM support_articles")).all()]
        alice_replies = [r[0] for r in db.execute(text("SELECT visibility FROM support_ticket_replies WHERE ticket_id=:tid"), {"tid": t_a["id"]}).all()]
        alice_tickets = [r[0] for r in db.execute(text("SELECT id FROM support_tickets")).all()]
    assert alice_articles == [a_pub["id"]]
    assert alice_replies == ["public"]
    assert alice_tickets == [t_a["id"]]

    with Session(bind) as db:
        set_context(db, actor=owner["id"], tenant=owner["tenant"])
        sign_actor(db, owner["id"])
        owner_articles = {r[0] for r in db.execute(text("SELECT id FROM support_articles")).all()}
        owner_replies = sorted(r[0] for r in db.execute(text("SELECT visibility FROM support_ticket_replies WHERE ticket_id=:tid"), {"tid": t_a["id"]}).all())
    assert {a_pub["id"], a_draft["id"], a_staff["id"], a_arch["id"]}.issubset(owner_articles)
    assert owner_replies == ["public", "staff_only"]

    # 2) Raw-SQL INSERT refusals + positive controls.
    ins_ticket = """INSERT INTO support_tickets (id, tenant_id, client_id, reporter_id, request_key, request_digest, priority, status, title, detail, created_at, updated_at)
                    VALUES (:id, :tenant, :client, :reporter, :rk, :rd, 'normal', 'open', 'Raw', 'Raw body', clock_timestamp(), clock_timestamp())"""
    ins_reply = """INSERT INTO support_ticket_replies (id, tenant_id, ticket_id, seq, author_id, visibility, body, request_key, request_digest, created_at)
                   VALUES (:id, :tenant, :tid, :seq, :author, :vis, 'Raw reply', :rk, :rd, clock_timestamp())"""
    assert raw_exec(bind, stranger, owner["tenant"], ins_ticket,
                    {"id": str(uuid4()), "tenant": owner["tenant"], "client": client_a, "reporter": stranger["id"], "rk": uuid4().hex, "rd": "a" * 64}) == "42501"
    assert raw_exec(bind, bob, owner["tenant"], ins_ticket,
                    {"id": str(uuid4()), "tenant": owner["tenant"], "client": client_a, "reporter": bob["id"], "rk": uuid4().hex, "rd": "a" * 64}) == "42501"
    assert raw_exec(bind, alice, owner["tenant"], ins_reply,
                    {"id": str(uuid4()), "tenant": owner["tenant"], "tid": t_a["id"], "seq": 9, "author": alice["id"], "vis": "staff_only", "rk": uuid4().hex, "rd": "a" * 64}) == "42501"
    assert raw_exec(bind, bob, owner["tenant"], ins_reply,
                    {"id": str(uuid4()), "tenant": owner["tenant"], "tid": t_a["id"], "seq": 10, "author": bob["id"], "vis": "public", "rk": uuid4().hex, "rd": "a" * 64}) == "42501"
    # Positive controls for raw INSERT: alice posts public reply on own ticket; stranger opens ticket in own tenant.
    assert raw_exec(bind, alice, owner["tenant"], ins_reply,
                    {"id": str(uuid4()), "tenant": owner["tenant"], "tid": t_a["id"], "seq": 11, "author": alice["id"], "vis": "public", "rk": uuid4().hex, "rd": "a" * 64}) is None
    assert raw_exec(bind, stranger, stranger["tenant"], ins_ticket,
                    {"id": str(uuid4()), "tenant": stranger["tenant"], "client": None, "reporter": stranger["id"], "rk": uuid4().hex, "rd": "a" * 64}) is None

    # 3) Raw-SQL BEFORE UPDATE triggers: wanted='nobody' transitions MUST raise 42501.
    assert raw_exec(bind, editor, owner["tenant"],
                    "UPDATE support_articles SET state='draft', version=version+1, updated_by=:u, updated_at=clock_timestamp() WHERE id=:id",
                    {"u": editor["id"], "id": a_pub["id"]}) == "42501"
    assert raw_exec(bind, editor, owner["tenant"],
                    "UPDATE support_articles SET state='published', published_at=clock_timestamp(), version=version+1, updated_by=:u, updated_at=clock_timestamp() WHERE id=:id",
                    {"u": editor["id"], "id": a_arch["id"]}) == "42501"
    assert raw_exec(bind, editor, owner["tenant"],
                    "UPDATE support_tickets SET status='closed', closed_at=clock_timestamp(), updated_at=clock_timestamp() WHERE id=:id",
                    {"id": t_a["id"]}) == "42501"
    assert api.post(turl + "/start", headers=editor["headers"]).status_code == 200
    assert raw_exec(bind, editor, owner["tenant"],
                    "UPDATE support_tickets SET status='open', updated_at=clock_timestamp() WHERE id=:id",
                    {"id": t_a["id"]}) == "42501"
    assert api.post(turl + "/resolve", headers=editor["headers"]).status_code == 200
    assert raw_exec(bind, alice, owner["tenant"],
                    "UPDATE support_tickets SET status='closed', closed_at=clock_timestamp(), updated_at=clock_timestamp() WHERE id=:id",
                    {"id": t_a["id"]}) == "42501"
    assert api.post(turl + "/close", headers=editor["headers"]).status_code == 200
    assert raw_exec(bind, editor, owner["tenant"],
                    "UPDATE support_tickets SET status='in_progress', resolved_at=NULL, closed_at=NULL, updated_at=clock_timestamp() WHERE id=:id",
                    {"id": t_a["id"]}) == "42501"
    # Replies are append-only (no UPDATE/DELETE grant for amc_runtime).
    assert raw_exec(bind, editor, owner["tenant"], "UPDATE support_ticket_replies SET body='Tampered' WHERE ticket_id=:id", {"id": t_a["id"]}) == "42501"
    assert raw_exec(bind, editor, owner["tenant"], "DELETE FROM support_ticket_replies WHERE ticket_id=:id", {"id": t_a["id"]}) == "42501"


def test_audit_trail_leaves_one_event_per_staff_write_and_none_for_client_writes(api, agency):
    owner, base, ((alice, _), (_, _)) = agency
    editor = staff(api, base, owner, "AuditEditor", "editor")
    apath, tpath = base + ARTICLES, base + TICKETS

    # Articles: 4 staff writes -> 4 audit events.
    art = create(api, apath, editor, article_body(slug="audit-guide"))
    aurl = f"{apath}/{art['id']}"
    assert api.put(aurl, headers=editor["headers"], json={
        "category": "ops", "title": "Updated audit guide", "body": "Body v2", "audience": "client_visible", "expected_version": 1}).status_code == 200
    assert api.post(aurl + "/publish", headers=editor["headers"]).status_code == 200
    assert api.post(aurl + "/archive", headers=editor["headers"]).status_code == 200
    assert audit_of(art["id"]) == sorted([
        ("support.article_created", editor["id"]),
        ("support.article_updated", editor["id"]),
        ("support.article_published", editor["id"]),
        ("support.article_archived", editor["id"]),
    ])

    # Client ticket writes leave 0 audit events; staff writes leave 1 each.
    t1 = create(api, tpath, alice, ticket_body())
    t1url = f"{tpath}/{t1['id']}"
    assert api.post(t1url + "/replies", headers=alice["headers"], json=reply_body()).status_code == 201
    assert audit_of(t1["id"]) == []

    assert api.post(t1url + "/assign", headers=editor["headers"], json={"assignee_id": editor["id"]}).status_code == 200
    assert api.post(t1url + "/start", headers=editor["headers"]).status_code == 200
    assert api.post(t1url + "/replies", headers=editor["headers"], json=reply_body(visibility="staff_only")).status_code == 201
    assert api.post(t1url + "/resolve", headers=editor["headers"]).status_code == 200
    assert api.post(t1url + "/reopen", headers=alice["headers"]).status_code == 200
    assert api.post(t1url + "/resolve", headers=editor["headers"]).status_code == 200
    assert api.post(t1url + "/close", headers=editor["headers"]).status_code == 200
    assert audit_of(t1["id"]) == sorted([
        ("support.ticket_assigned", editor["id"]),
        ("support.ticket_started", editor["id"]),
        ("support.ticket_replied", editor["id"]),
        ("support.ticket_resolved", editor["id"]),
        ("support.ticket_resolved", editor["id"]),
        ("support.ticket_closed", editor["id"]),
    ])

    # Positive control: staff-created ticket + escalation leaves 1 ticket_created, 1 ticket_escalated, and 1 incident_reported.
    t2 = create(api, tpath, editor, ticket_body(title="Staff opened ticket"))
    esc = api.post(f"{tpath}/{t2['id']}/escalate", headers=owner["headers"], json={"kind": "quality", "severity": "p2"})
    assert esc.status_code == 201
    assert audit_of(t2["id"]) == sorted([
        ("support.ticket_created", editor["id"]),
        ("support.ticket_escalated", owner["id"]),
    ])
    assert audit_of(esc.json()["incident"]["id"]) == [("support.incident_reported", owner["id"])]


def test_rival_insertions_and_sqlite_guards_on_every_except_branch(api, agency, monkeypatch):
    import app.support_ops as ops

    owner, base, ((alice, a), (_, _)) = agency
    client_a = next(iter(a["clients"]))
    editor = staff(api, base, owner, "RaceEditor", "editor")
    apath, tpath = base + ARTICLES, base + TICKETS
    bind = bind_of()
    real_clock = ops.clock

    def run_with_rival(rival_fn, call_fn):
        queue = [rival_fn]

        def racing_clock(db):
            if queue:
                queue.pop(0)()
            return real_clock(db)

        monkeypatch.setattr(ops, "clock", racing_clock)
        try:
            return call_fn()
        finally:
            monkeypatch.setattr(ops, "clock", real_clock)

    def run_with_flush_error(exc_factory, call_fn):
        fired = [False]

        def fail_once(session, flush_context, instances):
            if not fired[0]:
                fired[0] = True
                raise exc_factory()

        event.listen(Session, "before_flush", fail_once)
        try:
            return call_fn()
        finally:
            event.remove(Session, "before_flush", fail_once)

    if bind.dialect.name == "postgresql":
        # Real PostgreSQL rival writes on a second connection between lookup and insert/flush:
        # 1. Rival article with same slug -> 409.
        slug = f"race-slug-{uuid4().hex[:6]}"
        def rival_article():
            with Session(bind) as s, s.begin():
                set_context(s, actor=owner["id"], tenant=owner["tenant"])
                sign_actor(s, owner["id"])
                s.execute(text("""INSERT INTO support_articles
                    (id, tenant_id, slug, category, title, body, audience, state, version, author_id, updated_by, created_at, updated_at)
                    VALUES (:id, :t, :slug, 'ops', 'Rival', 'Rival body', 'client_visible', 'draft', 1, :u, :u, clock_timestamp(), clock_timestamp())"""),
                    {"id": str(uuid4()), "t": owner["tenant"], "slug": slug, "u": owner["id"]})
        assert run_with_rival(rival_article, lambda: api.post(apath, headers=editor["headers"], json=article_body(slug=slug))).status_code == 409

        # 2. Rival ticket with same request_key -> 409.
        rk_t = uuid4().hex
        def rival_ticket():
            with Session(bind) as s, s.begin():
                set_context(s, actor=alice["id"], tenant=owner["tenant"])
                sign_actor(s, alice["id"])
                s.execute(text("""INSERT INTO support_tickets
                    (id, tenant_id, client_id, reporter_id, request_key, request_digest, priority, status, title, detail, created_at, updated_at)
                    VALUES (:id, :t, :c, :u, :rk, :rd, 'normal', 'open', 'Rival', 'Rival', clock_timestamp(), clock_timestamp())"""),
                    {"id": str(uuid4()), "t": owner["tenant"], "c": client_a, "u": alice["id"], "rk": rk_t, "rd": "b" * 64})
        assert run_with_rival(rival_ticket, lambda: api.post(tpath, headers=alice["headers"], json=ticket_body(request_key=rk_t))).status_code == 409

        # 3. Rival reply on same ticket with same seq=1 -> 409 (and MUST NOT hang on FK FOR KEY SHARE!).
        t_race = create(api, tpath, alice, ticket_body(title="Reply race ticket"))
        def rival_reply():
            with Session(bind) as s, s.begin():
                set_context(s, actor=owner["id"], tenant=owner["tenant"])
                sign_actor(s, owner["id"])
                s.execute(text("""INSERT INTO support_ticket_replies
                    (id, tenant_id, ticket_id, seq, author_id, visibility, body, request_key, request_digest, created_at)
                    VALUES (:id, :t, :tid, 1, :u, 'public', 'Rival first reply', :rk, :rd, clock_timestamp())"""),
                    {"id": str(uuid4()), "t": owner["tenant"], "tid": t_race["id"], "u": owner["id"], "rk": uuid4().hex, "rd": "c" * 64})
        assert run_with_rival(rival_reply, lambda: api.post(f"{tpath}/{t_race['id']}/replies", headers=alice["headers"], json=reply_body())).status_code == 409

        # 4. Rival closes resolved ticket before client reopen flushes -> 409 (DBAPIError caught).
        assert api.post(f"{tpath}/{t_race['id']}/resolve", headers=editor["headers"]).status_code == 200
        def rival_close():
            with Session(bind) as s, s.begin():
                set_context(s, actor=owner["id"], tenant=owner["tenant"])
                sign_actor(s, owner["id"])
                s.execute(text("UPDATE support_tickets SET status='closed', closed_at=clock_timestamp(), updated_at=clock_timestamp() WHERE id=:id"),
                          {"id": t_race["id"]})
        assert run_with_rival(rival_close, lambda: api.post(f"{tpath}/{t_race['id']}/reopen", headers=alice["headers"])).status_code == 409

        # 5. Rival escalates ticket (inserts incident with request_key='ticket:'+id) before staff escalate flushes -> 409.
        t_esc = create(api, tpath, alice, ticket_body(title="Escalate race ticket"))
        def rival_escalate():
            with Session(bind) as s, s.begin():
                set_context(s, actor=editor["id"], tenant=owner["tenant"])
                sign_actor(s, editor["id"])
                s.execute(text("""INSERT INTO support_incidents
                    (id, tenant_id, client_id, reporter_id, request_key, request_digest, kind, severity, status, title, detail, sla, created_at)
                    VALUES (:id, :t, :cid, :u, :rk, :rd, 'quality', 'p2', 'open', 'Rival inc', 'Rival', '{"policy":"sandbox-sla/1"}'::jsonb, clock_timestamp())"""),
                    {"id": str(uuid4()), "t": owner["tenant"], "cid": t_esc["client_id"], "u": editor["id"], "rk": f"ticket:{t_esc['id']}", "rd": "d" * 64})
        assert run_with_rival(rival_escalate, lambda: api.post(f"{tpath}/{t_esc['id']}/escalate", headers=editor["headers"], json={"kind": "quality", "severity": "p2"})).status_code == 409
    else:
        # SQLite arm: verify every except branch via before_flush IntegrityError/DBAPIError injection + direct SQLite GUARDS.
        assert run_with_flush_error(lambda: IntegrityError("ins", {}, Exception("dup")),
                                    lambda: api.post(apath, headers=editor["headers"], json=article_body())).status_code == 409
        assert run_with_flush_error(lambda: IntegrityError("ins", {}, Exception("dup")),
                                    lambda: api.post(tpath, headers=alice["headers"], json=ticket_body())).status_code == 409
        t_sq = create(api, tpath, alice, ticket_body(title="SQLite guard ticket"))
        assert run_with_flush_error(lambda: IntegrityError("ins", {}, Exception("dup")),
                                    lambda: api.post(f"{tpath}/{t_sq['id']}/replies", headers=alice["headers"], json=reply_body())).status_code == 409
        assert api.post(f"{tpath}/{t_sq['id']}/resolve", headers=editor["headers"]).status_code == 200
        assert run_with_flush_error(lambda: DBAPIError("upd", {}, Exception("closed")),
                                    lambda: api.post(f"{tpath}/{t_sq['id']}/reopen", headers=alice["headers"])).status_code == 409
        assert run_with_flush_error(lambda: IntegrityError("ins", {}, Exception("dup")),
                                    lambda: api.post(f"{tpath}/{t_sq['id']}/escalate", headers=editor["headers"], json={"kind": "quality", "severity": "p2"})).status_code == 409

        # Direct SQLite GUARDS check: disallowed transitions and append-only replies abort.
        a_sq = create(api, apath, editor, article_body(slug="sq-guard"))
        assert api.post(f"{apath}/{a_sq['id']}/publish", headers=editor["headers"]).status_code == 200
        with pytest.raises(DBAPIError):
            with Session(bind) as s, s.begin():
                s.execute(text("UPDATE support_articles SET state='draft', version=version+1 WHERE id=:id"), {"id": a_sq["id"]})
        assert api.post(f"{tpath}/{t_sq['id']}/close", headers=editor["headers"]).status_code == 200
        with pytest.raises(DBAPIError):
            with Session(bind) as s, s.begin():
                s.execute(text("UPDATE support_tickets SET status='in_progress' WHERE id=:id"), {"id": t_sq["id"]})
        t_r = create(api, tpath, alice, ticket_body(title="Reply guard"))
        assert api.post(f"{tpath}/{t_r['id']}/replies", headers=alice["headers"], json=reply_body()).status_code == 201
        with pytest.raises(DBAPIError):
            with Session(bind) as s, s.begin():
                s.execute(text("UPDATE support_ticket_replies SET body='Tampered' WHERE ticket_id=:id"), {"id": t_r["id"]})
        with pytest.raises(DBAPIError):
            with Session(bind) as s, s.begin():
                s.execute(text("DELETE FROM support_ticket_replies WHERE ticket_id=:id"), {"id": t_r["id"]})


class SameConnection:
    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_support_desk_v2_line():
    """With the support desk line installed whole (versions 1 to 3) the API starts; without its version table, or with a
    missing version 3 or an unknown version 4, the same startup check refuses."""
    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test")
            assert support_installed(owner)
            for statement in ("DROP TABLE amc_acl.support_versions", "DELETE FROM amc_acl.support_versions WHERE version = 3",
                              "INSERT INTO amc_acl.support_versions VALUES (4)"):
                owner.rollback()
                owner.begin()
                owner.execute(text(statement))
                assert not support_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the support desk"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
                assert support_installed(owner)
        prepare_database(engine)
    finally:
        admin.dispose()
