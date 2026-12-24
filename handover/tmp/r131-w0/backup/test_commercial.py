"""Commercial (module AGY-03): the acceptance signal, isolation between tenants and clients, the audit trail and the startup
check. On PostgreSQL the tests run against the lab database of the migration publisher (AMC_TEST_PG=1)."""
from contextlib import closing, contextmanager
from decimal import Decimal
import os
from uuid import uuid4

import psycopg
import pytest
from agency_fixtures import account, create
from agency_fixtures import invite_member
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app.access import set_context
from app.commercial import POLICY, digest_of, minor_units, shown
from app.database import engine, get_db, prepare_database
from app.main import app
from app.models import AuditEvent
from app.security import sign_actor
from migrations.commercial_contract import commercial_installed

PATH = "/commercial/sows"
RAW_SIGNOFF = """INSERT INTO sow_signoffs (id, tenant_id, sow_id, revision, digest, signer_id, created_at)
            VALUES (:id, :tenant, :sow, :revision, :digest, :signer, CURRENT_TIMESTAMP)"""
RAW_REVISION = """INSERT INTO sow_revisions (id, tenant_id, sow_id, revision, price_minor, currency, scope, reason, digest, author_id, created_at)
            VALUES (:id, :tenant, :sow, :revision, 9900, 'USD', 'Written outside the API', 'Raw revision', :digest, :author, CURRENT_TIMESTAMP)"""


def bind_of():
    """The database the API of this test arm writes to."""
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            return next(sessions).get_bind()
    from app.database import engine
    return engine


def staff(api, base, owner, label, role):
    """An account that accepted an invitation of the owner's tenant with an internal role."""
    member = account(api, label)
    invite_member(api, base, owner["headers"], member["headers"], email=member["email"], role=role)
    return member


def terms(**changes):
    return {"scope": "Landing page and two variants for the spring launch", "price_amount": "12000000", "currency": "VND"} | changes


def draft(**changes):
    """The body that writes a statement of work with its first revision."""
    return terms(client_id=None, title="Spring launch landing page", request_key=uuid4().hex) | changes


def refused(response, status, word):
    assert response.status_code == status, (response.status_code, response.text)
    assert word in response.json()["detail"].lower(), response.json()["detail"]


def test_money_and_digest_are_written_the_same_way_every_time():
    """Pure functions: the price becomes minor units without a float, it is shown with two decimals, and a digest depends on
    every term it is made of and on nothing else."""
    assert (minor_units(Decimal("12000000")), minor_units(Decimal("0.03")), minor_units(Decimal("999.99")), shown(1200000000), shown(3), shown(0)) == (
        1200000000, 3, 99999, "12000000.00", "0.03", "0.00")
    document = type("Row", (), {"tenant_id": "t", "client_id": "c", "title": "Spring launch"})()
    digest = digest_of(document, 2, 12000000, "VND", "Landing page")
    assert len(digest) == 64 and digest == digest_of(document, 2, 12000000, "VND", "Landing page")
    # The number of the revision, the price, the scope, the currency, the tenant, the client and the title each change the digest.
    assert len({digest, digest_of(document, 3, 12000000, "VND", "Landing page"), digest_of(document, 2, 12000001, "VND", "Landing page"),
                digest_of(document, 2, 12000000, "VND", "Landing page and a variant"), digest_of(document, 2, 12000000, "USD", "Landing page"),
                digest_of(type("Row", (), {"tenant_id": "other", "client_id": "c", "title": "Spring launch"})(), 2, 12000000, "VND", "Landing page"),
                digest_of(type("Row", (), {"tenant_id": "t", "client_id": "d", "title": "Spring launch"})(), 2, 12000000, "VND", "Landing page"),
                digest_of(type("Row", (), {"tenant_id": "t", "client_id": "c", "title": "Summer launch"})(), 2, 12000000, "VND", "Landing page")}) == 8


def test_a_price_or_scope_change_forces_a_new_signoff_of_the_current_revision(api, agency):
    """The acceptance signal of AGY-03: a change of price or scope makes a new revision, and the sign-off must name the
    revision that is current."""
    owner, base, ((alice, a), (_, _)) = agency
    path, client_a = base + PATH, next(iter(a["clients"]))
    # 1. A staff member writes a statement of work for one client; its first revision is revision 1, and it is not in force.
    body = draft(client_id=client_a)
    created = api.post(path, headers=owner["headers"], json=body)
    assert created.status_code == 201, created.text
    sow, url = created.json(), base + PATH
    first = sow["revisions"][0]
    assert (sow["current_revision"], sow["effective"], sow["client_id"], sow["author_id"], sow["policy"]) == (1, False, client_a, owner["id"], POLICY)
    assert (first["revision"], first["state"], first["valid"], first["price_amount"], first["currency"], first["signed_by"], first["reason"]) == (
        1, "current", False, "12000000.00", "VND", None, None)
    assert first["digest"] == digest_of(type("Row", (), {"tenant_id": owner["tenant"], "client_id": client_a, "title": body["title"]})(), 1, minor_units(Decimal(body["price_amount"])), body["currency"], body["scope"])
    # The same request sent again gives the same statement of work; the same key with other terms is a conflict.
    again = api.post(path, headers=owner["headers"], json=body)
    assert again.status_code == 201 and again.json()["id"] == sow["id"]
    refused(api.post(path, headers=owner["headers"], json=body | {"price_amount": "13000000"}), 409, "request key")
    # 2. The client contact signs the revision they read, by its number and its digest: the statement of work is in force.
    signed = api.post(url + "/" + sow["id"] + "/signoffs", headers=alice["headers"], json={"revision": 1, "digest": first["digest"]})
    assert signed.status_code == 201, signed.text
    assert (signed.json()["effective"], signed.json()["revisions"][0]["signed_by"], signed.json()["revisions"][0]["valid"]) == (True, alice["id"], True)
    # 3. The price changes: revision 2 is current, the sign-off of revision 1 is superseded, nothing is in force.
    repriced = api.post(url + "/" + sow["id"] + "/revisions", headers=owner["headers"],
                        json=terms(base_revision=1, price_amount="13500000", reason="The client asked for a third variant"))
    assert repriced.status_code == 201, repriced.text
    changed = repriced.json()
    assert (changed["current_revision"], changed["effective"], [row["state"] for row in changed["revisions"]]) == (2, False, ["superseded", "current"])
    assert (changed["revisions"][0]["signed_by"], changed["revisions"][0]["valid"], changed["revisions"][1]["signed_by"], changed["revisions"][1]["reason"]) == (
        alice["id"], False, None, "The client asked for a third variant")
    assert [row["price_amount"] for row in changed["revisions"]] == ["12000000.00", "13500000.00"]
    # 4. A sign-off of the old number, or with the digest of the revision the contact read before the change, is refused.
    url = url + "/" + sow["id"]
    for stale in ({"revision": 1, "digest": first["digest"]}, {"revision": 2, "digest": first["digest"]}):
        refused(api.post(url + "/signoffs", headers=alice["headers"], json=stale), 409, "revision")
    read = api.get(url, headers=alice["headers"]).json()
    assert read["effective"] is False and read["revisions"][1]["digest"] != first["digest"]
    second = api.post(url + "/signoffs", headers=alice["headers"], json={"revision": 2, "digest": read["revisions"][1]["digest"]})
    assert second.status_code == 201 and second.json()["effective"] is True
    # 5. The scope changes: revision 3 is current and the statement of work is out of force again until it is signed.
    rescoped = api.post(url + "/revisions", headers=owner["headers"],
                        json=terms(base_revision=2, scope="Landing page, two variants and a thank-you page", reason="Scope agreed on the call"))
    assert rescoped.status_code == 201, rescoped.text
    assert (rescoped.json()["current_revision"], rescoped.json()["effective"], [(row["revision"], row["state"], row["valid"]) for row in rescoped.json()["revisions"]]) == (
        3, False, [(1, "superseded", False), (2, "superseded", False), (3, "current", False)])
    # A change that is based on a revision that is no longer current, or that changes nothing, writes no revision.
    refused(api.post(url + "/revisions", headers=owner["headers"], json=terms(base_revision=2, reason="Too late")), 409, "changed")
    refused(api.post(url + "/revisions", headers=owner["headers"],
                     json=terms(base_revision=3, scope="Landing page, two variants and a thank-you page", reason="The same terms again")), 422, "neither")
    assert api.get(url, headers=alice["headers"]).json()["current_revision"] == 3


def test_only_this_tenant_and_this_client_see_change_or_sign_a_statement_of_work(api, agency):
    owner, base, ((alice, a), (bob, b)) = agency
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    stranger = account(api, "Elsewhere")
    other = "/api/tenants/" + stranger["tenant"] + PATH
    path = base + PATH
    client_a, client_b = next(iter(a["clients"])), next(iter(b["clients"]))
    mine = create(api, path, owner, draft(client_id=client_a))
    url = path + "/" + mine["id"]
    sign = {"revision": 1, "digest": mine["revisions"][0]["digest"]}
    # Another tenant: every read and write is refused twice, as for an id that exists nowhere, and nothing is recorded.
    for _ in range(2):
        assert api.get(url, headers=stranger["headers"]).status_code == 404
        assert api.post(url + "/revisions", headers=stranger["headers"], json=terms(base_revision=1, reason="From outside")).status_code == 404
        assert api.post(url + "/signoffs", headers=stranger["headers"], json=sign).status_code == 404
        assert api.post(other, headers=stranger["headers"], json=draft(client_id=client_a)).status_code == 404
    assert api.get(other, headers=stranger["headers"]).json() == []
    # The contact of the other client in the same tenant: not in the list, not readable, and ids of the first client are refused.
    assert api.get(url, headers=bob["headers"]).status_code == 404
    assert api.get(path, headers=bob["headers"]).json() == []
    assert api.post(path, headers=bob["headers"], json=draft(client_id=client_b)).status_code == 404
    for change in ({"revision": 1, "digest": mine["revisions"][0]["digest"]}, {"revision": 1, "digest": uuid4().hex + uuid4().hex}):
        assert api.post(url + "/signoffs", headers=bob["headers"], json=change).status_code == 404
    # Staff cannot sign, a reader cannot write, and a client id of nowhere is not found.
    for member in (owner, editor, viewer):
        refused(api.post(url + "/signoffs", headers=member["headers"], json=sign), 403, "contact")
    assert api.post(url + "/revisions", headers=viewer["headers"], json=terms(base_revision=1, reason="Read only")).status_code == 404
    assert api.post(path, headers=viewer["headers"], json=draft(client_id=client_a)).status_code == 404
    assert api.post(path, headers=alice["headers"], json=draft(client_id=client_a)).status_code == 404
    assert api.post(path, headers=owner["headers"], json=draft(client_id=str(uuid4()))).status_code == 404
    assert api.post(path, headers=owner["headers"], json=draft(price_amount="-5")).status_code == 422
    assert api.post(path, headers=owner["headers"], json=draft(currency="vnd")).status_code == 422
    # Nothing was recorded; the staff and the first client's contact still read one revision without a sign-off.
    for member in (owner, editor, viewer, alice):
        seen = api.get(url, headers=member["headers"])
        assert seen.status_code == 200 and (seen.json()["current_revision"], seen.json()["effective"]) == (1, False)
    assert [item["id"] for item in api.get(path, headers=alice["headers"]).json()] == [mine["id"]]
    # The control: the contact of the client signs, and the same sign-off sent again gives the same record.
    signed = api.post(url + "/signoffs", headers=alice["headers"], json=sign)
    assert signed.status_code == 201 and signed.json()["effective"] is True
    twice = api.post(url + "/signoffs", headers=alice["headers"], json=sign)
    assert twice.status_code == 201 and twice.json()["revisions"][0]["signed_at"] == signed.json()["revisions"][0]["signed_at"]
    changed = api.post(url + "/revisions", headers=editor["headers"], json=terms(base_revision=1, price_amount="9900000", reason="Discount agreed"))
    assert changed.status_code == 201 and changed.json()["revisions"][0]["valid"] is False
    assert api.post(url + "/signoffs", headers=alice["headers"], json=sign).status_code == 409
    if bind_of().dialect.name == "sqlite":
        # SQLite has no row policies and no actor: its triggers keep the two rules that need neither. A sign-off of a revision
        # that is not current, and a revision that does not follow the current one, are refused outside the API.
        with Session(bind_of()) as db:
            for statement, values, message in ((RAW_SIGNOFF, {"revision": 2, "digest": uuid4().hex + uuid4().hex, "signer": alice["id"]}, "Sign the current revision"),
                                               (RAW_REVISION, {"revision": 7, "digest": uuid4().hex + uuid4().hex, "author": owner["id"]}, "follows the current one")):
                values = {"id": str(uuid4()), "tenant": owner["tenant"], "sow": mine["id"]} | values
                with pytest.raises(DBAPIError, match=message):
                    db.execute(text(statement), values)
                db.rollback()
            assert db.execute(text("SELECT count(*) FROM sow_revisions WHERE sow_id=:id"), {"id": mine["id"]}).scalar() == 2
            assert db.execute(text("SELECT count(*) FROM sow_signoffs WHERE sow_id=:id"), {"id": mine["id"]}).scalar() == 1
        return
    # Outside the API (row policies exist on PostgreSQL only): a raw sign-off by the stranger and by the other client's
    # contact is refused for this statement of work, and so is one that names a revision that is no longer current, while the
    # same statement inside their own scope is accepted.
    bind = bind_of()
    current = api.get(url, headers=alice["headers"]).json()["revisions"][1]["digest"]
    assert raw_signoff(bind, stranger, owner["tenant"], mine["id"], 2, current, stranger["id"]) == "42501"
    assert raw_signoff(bind, bob, owner["tenant"], mine["id"], 2, current, bob["id"]) == "42501"
    assert raw_signoff(bind, alice, owner["tenant"], mine["id"], 1, mine["revisions"][0]["digest"], alice["id"]) == "42501"
    assert raw_signoff(bind, alice, owner["tenant"], mine["id"], 2, uuid4().hex + uuid4().hex, alice["id"]) == "42501"
    assert raw_signoff(bind, alice, owner["tenant"], mine["id"], 2, current, alice["id"]) is None
    assert raw_signoff(bind, stranger, stranger["tenant"], mine["id"], 1, current, stranger["id"]) == "42501"
    # A raw revision by the stranger is refused; one by staff that does not follow the current revision is refused too.
    digest = uuid4().hex + uuid4().hex
    assert raw_revision(bind, stranger, owner["tenant"], mine["id"], 4, digest, stranger["id"]) == "42501"
    assert raw_revision(bind, editor, owner["tenant"], mine["id"], 4, digest, editor["id"]) == "42501"
    assert raw_revision(bind, editor, owner["tenant"], mine["id"], 3, digest, editor["id"]) is None
    # The pointer cannot jump: a raw move to a revision number that does not stand in the table is refused.
    with Session(bind) as db:
        set_context(db, actor=editor["id"], tenant=owner["tenant"])
        sign_actor(db, editor["id"])
        with pytest.raises(DBAPIError) as jump:
            db.execute(text("UPDATE sow_documents SET current_revision = 5 WHERE id=:id"), {"id": mine["id"]})
        assert jump.value.orig.sqlstate == "42501"
        db.rollback()
    with Session(bind) as db:
        set_context(db, actor=owner["id"], tenant=owner["tenant"])
        sign_actor(db, owner["id"])
        # Three revisions stand in the table (the third was written outside the API), the pointer still names the second, and
        # two sign-offs stand: the first revision through the API, the second one written raw inside the signer's own scope.
        assert db.execute(text("SELECT current_revision FROM sow_documents WHERE id=:id"), {"id": mine["id"]}).scalar() == 2
        assert db.execute(text("SELECT count(*) FROM sow_revisions WHERE sow_id=:id"), {"id": mine["id"]}).scalar() == 3
        assert db.execute(text("SELECT revision FROM sow_signoffs WHERE sow_id=:id ORDER BY revision"), {"id": mine["id"]}).scalars().all() == [1, 2]

def test_the_pointer_moves_only_to_the_next_revision_the_actor_wrote(api, agency):
    """The author clause of the trigger `sow_pointer` (migrations/commercial/001_sow.sql lines 59-64, threat T-03 of
    `docs/AMC-THREAT-MODEL-STAGE3.md`, part one of AD-61): a raw SQL move of the revision pointer of a statement of work to
    an EXISTING revision written by ANOTHER actor is refused with sqlstate 42501, and the same move by the actor who wrote
    that revision is accepted. «A revision written by another actor» is built so that every other condition of the trigger
    holds and only the author clause can refuse: the editor of this tenant writes the next revision as a raw INSERT (the
    insert policy of a revision takes any staff author and does not move the pointer), and the move names exactly that
    revision. The red proof on a copy of the trigger without the author clause confirms the refusal comes from it. A jump to
    a revision that does not exist is refused in both arms. SQLite has no actor (no roles and no current_setting), so the
    author clause cannot be checked on this branch: its guard keeps only the rule that needs no actor, and what this arm
    asserts is the guard's own refusal of a jump to a revision that does not exist."""
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    path, client_a = base + PATH, next(iter(a["clients"]))
    # The owner writes the statement of work (revision 1 is theirs); the editor writes revision 2 through the API, whose
    # route moves the pointer together with the revision itself.
    mine = create(api, path, owner, draft(client_id=client_a))
    url = path + "/" + mine["id"]
    second = create(api, url + "/revisions", editor, terms(base_revision=1, price_amount="13500000", reason="The editor rescope"))
    assert (second["current_revision"], second["revisions"][-1]["author_id"]) == (2, editor["id"])
    if bind_of().dialect.name == "sqlite":
        # SQLite has no actor: the guard refuses a jump to a revision that does not exist, and nothing else about the move.
        with Session(bind_of()) as db:
            with pytest.raises(DBAPIError, match="which must exist"):
                db.execute(text("UPDATE sow_documents SET current_revision = 9 WHERE id = :id"), {"id": mine["id"]})
            db.rollback()
        return
    bind = bind_of()
    # The editor writes revision 3 as a raw INSERT: the database accepts it (any staff author of the next revision) and it
    # leaves the pointer at revision 2, so the next step of the pointer is 3 and revision 3 exists.
    assert raw_revision(bind, editor, owner["tenant"], mine["id"], 3, uuid4().hex + uuid4().hex, editor["id"]) is None
    with Session(bind) as db:
        set_context(db, actor=editor["id"], tenant=owner["tenant"])
        sign_actor(db, editor["id"])
        assert db.scalar(text("SELECT current_revision FROM sow_documents WHERE id = :id"), {"id": mine["id"]}) == 2
        db.rollback()
    # The control: the same raw move by the actor who wrote revision 3 is accepted (each raw statement is rolled back).
    assert raw_pointer(bind, editor, owner["tenant"], mine["id"], 3) is None
    # The guard of the pointer step: a jump to a revision that does not exist is refused.
    assert raw_pointer(bind, editor, owner["tenant"], mine["id"], 9) == "42501"
    # The author clause: revision 3 exists and follows revision 2, but the editor wrote it, so the move by the owner is refused.
    assert raw_pointer(bind, owner, owner["tenant"], mine["id"], 3) == "42501"
    assert api.get(url, headers=owner["headers"]).json()["current_revision"] == 2


def test_a_client_of_another_tenant_named_in_the_body_cannot_receive_a_statement_of_work(api, agency):
    """Matrix row 3, the create route and its one identifier field: a `client_id` of another tenant in the body is refused as
    a client of nowhere and nothing is recorded, in both directions. `tests/test_body_identifier_inventory.py` pins this
    route for this sweep. The composite foreign key (tenant, client) repeats the rule in the database."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    stranger = account(api, "Elsewhere")
    other = "/api/tenants/" + stranger["tenant"] + PATH
    foreign = create(api, "/api/tenants/" + stranger["tenant"] + "/clients", stranger, {"name": "Client Elsewhere"})
    path, client_a, client_b = base + PATH, next(iter(a["clients"])), next(iter(b["clients"]))
    # A staff member of this tenant names the client of the other tenant: refused twice, nothing is recorded.
    for _ in range(2):
        assert api.post(path, headers=owner["headers"], json=draft(client_id=foreign["id"])).status_code == 404
        assert api.post(path, headers=editor["headers"], json=draft(client_id=foreign["id"])).status_code == 404
    assert api.get(path, headers=owner["headers"]).json() == []
    # The owner of the other tenant names a client of this tenant in their own tenant: refused twice, nothing is recorded there.
    for client in (client_a, client_b):
        assert api.post(other, headers=stranger["headers"], json=draft(client_id=client)).status_code == 404
    assert api.get(other, headers=stranger["headers"]).json() == []
    # The control: the same request with a client of the caller's tenant is accepted, by the owner and by an editor for
    # either client of the tenant; each client's contact reads the statements of that client only.
    mine = create(api, path, owner, draft(client_id=client_a))
    theirs = create(api, path, editor, draft(client_id=client_b, title="Autumn campaign"))
    assert (mine["client_id"], theirs["client_id"], theirs["author_id"]) == (client_a, client_b, editor["id"])
    assert [item["id"] for item in api.get(path, headers=alice["headers"]).json()] == [mine["id"]]
    assert [item["id"] for item in api.get(path, headers=bob["headers"]).json()] == [theirs["id"]]
    assert sorted(item["id"] for item in api.get(path, headers=editor["headers"]).json()) == sorted([mine["id"], theirs["id"]])




RAW_POINTER = "UPDATE sow_documents SET current_revision = :revision WHERE id = :id"


def raw_pointer(bind, who, tenant, sow, revision):
    """The SQLSTATE of a raw move of the revision pointer outside the API, or None when the database accepted it."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            db.execute(text(RAW_POINTER), {"id": sow, "revision": revision})
            db.rollback()
        except DBAPIError as error:
            db.rollback()
            return error.orig.sqlstate
    return None


def raw_signoff(bind, who, tenant, sow, revision, digest, signer):
    """The SQLSTATE of a raw sign-off outside the API, or None when the database accepted it."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            db.execute(text(RAW_SIGNOFF), {"id": str(uuid4()), "tenant": tenant, "sow": sow, "revision": revision, "digest": digest, "signer": signer})
            db.commit()
        except DBAPIError as error:
            db.rollback()
            return error.orig.sqlstate
    return None


def raw_revision(bind, who, tenant, sow, revision, digest, author):
    """The SQLSTATE of a raw revision outside the API, or None when the database accepted it."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            db.execute(text(RAW_REVISION), {"id": str(uuid4()), "tenant": tenant, "sow": sow, "revision": revision, "digest": digest, "author": author})
            db.commit()
        except DBAPIError as error:
            db.rollback()
            return error.orig.sqlstate
    return None


def audit_of(sow_id):
    """Every audit event about one statement of work as (event, actor), sorted. On PostgreSQL it is read through the migration
    owner, whose read is not narrowed by a row policy; on SQLite through the database of this test arm."""
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return sorted(monitor.execute("SELECT event, user_id FROM audit_events WHERE subject_id=%s", (sow_id,)).fetchall())
    with Session(bind) as db:
        return sorted((event, actor) for event, actor in db.execute(select(AuditEvent.event, AuditEvent.user_id).where(AuditEvent.subject_id == sow_id)))


def test_every_staff_write_leaves_one_audit_event_and_a_client_signoff_leaves_none(api, agency):
    """Criterion 3 of the sandbox stage: each write by a staff member leaves one audit event that names the statement of work
    and the actor. A sign-off by a client contact leaves none, because the audit trail takes staff roles only; it stands in
    the table of sign-offs instead. The statement of work written by an editor is the control that shows the lookup reads
    what was written."""
    owner, base, ((alice, a), (_, _)) = agency
    editor = staff(api, base, owner, "Editor", "editor")
    first = create(api, base + PATH, owner, draft(client_id=next(iter(a["clients"]))))
    assert audit_of(first["id"]) == [("commercial.sow_created", owner["id"])]
    url = base + PATH + "/" + first["id"]
    signed = api.post(url + "/signoffs", headers=alice["headers"], json={"revision": 1, "digest": first["revisions"][0]["digest"]})
    assert signed.status_code == 201, signed.text
    changed = api.post(url + "/revisions", headers=owner["headers"], json=terms(base_revision=1, price_amount="12500000", reason="Price corrected"))
    assert changed.status_code == 201, changed.text
    assert audit_of(first["id"]) == [("commercial.sow_created", owner["id"]), ("commercial.sow_revised", owner["id"])]
    second = create(api, base + PATH, editor, draft(client_id=next(iter(a["clients"])), title="Written by an editor"))
    assert audit_of(second["id"]) == [("commercial.sow_created", editor["id"])]
    assert api.post(base + PATH + "/" + second["id"] + "/revisions", headers=owner["headers"],
                    json=terms(base_revision=1, scope="Landing page with a booking form", reason="Scope extended")).status_code == 201
    assert audit_of(second["id"]) == [("commercial.sow_created", editor["id"]), ("commercial.sow_revised", owner["id"])]


class SameConnection:
    """A bind whose only connection is the one the test holds, so startup reads the uncommitted partial state."""

    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_commercial_line():
    """With the commercial line installed whole the API starts; without its version table, or with another version, the
    same startup check refuses. Each partial state exists only inside one transaction of the migration owner, which is
    rolled back, and the check runs there as the unprivileged login the API uses."""
    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test")
            assert commercial_installed(owner)
            for statement in ("DROP TABLE amc_acl.commercial_versions", "UPDATE amc_acl.commercial_versions SET version = 2",
                              "INSERT INTO amc_acl.commercial_versions VALUES (2)"):
                owner.rollback()
                owner.begin()
                owner.execute(text(statement))
                assert not commercial_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the commercial module"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
                assert commercial_installed(owner)
        prepare_database(engine)
    finally:
        admin.dispose()
