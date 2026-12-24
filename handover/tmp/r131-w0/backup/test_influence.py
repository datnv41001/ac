"""PR & Influence in the sandbox (module MKT-14): the acceptance signal, isolation between tenants and client contacts, the
audit trail and the startup check. On PostgreSQL the tests run against the lab database of the migration publisher
(AMC_TEST_PG=1). A communication brief of one client holds items of three kinds (image rights, a claim, a KOL statement); each
item carries numbered revisions; the contact of the client approves an item by revision and digest, for the current revision
only; the brief is handed over once every item is approved at its current revision."""
from contextlib import contextmanager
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

from app import influence
from app.access import set_context
from app.database import engine, get_db, prepare_database
from app.influence import POLICY
from app.main import app
from app.models import AuditEvent
from app.security import sign_actor
from migrations.influence_contract import influence_installed

PATH = "/influence/briefs"
TABLES = ("influence_briefs", "influence_items", "influence_item_revisions", "influence_approvals")
NOTHING = {"claim": 0, "image": 0, "statement": 0}
BRIEF = """INSERT INTO influence_briefs (id, tenant_id, client_id, brand_id, title, status, author_id, request_key, request_digest, created_at)
           VALUES (:id, :t, :client, NULL, 'Written outside the API', 'draft', :actor, :key, :digest, CURRENT_TIMESTAMP)"""
BRIEF_HANDED = """INSERT INTO influence_briefs (id, tenant_id, client_id, brand_id, title, status, author_id, request_key, request_digest, created_at,
                  handed_over_at, handed_over_by)
                  VALUES (:id, :t, :client, NULL, 'Written outside the API', 'handed_over', :actor, :key, :digest, CURRENT_TIMESTAMP,
                  CURRENT_TIMESTAMP, :actor)"""
ITEM = """INSERT INTO influence_items (id, tenant_id, brief_id, kind, author_id, current_revision, created_at)
          VALUES (:id, :t, :b, 'claim', :actor, :revision, CURRENT_TIMESTAMP)"""
REVISION = """INSERT INTO influence_item_revisions (id, tenant_id, item_id, revision, content, digest, author_id, created_at)
              VALUES (:id, :t, :i, :revision, 'Written outside the API', :digest, :actor, CURRENT_TIMESTAMP)"""
APPROVAL = """INSERT INTO influence_approvals (id, tenant_id, item_id, revision, digest, approver_id, created_at)
              VALUES (:id, :t, :i, :revision, :digest, :actor, CURRENT_TIMESTAMP)"""
HANDOVER = """UPDATE influence_briefs SET status = 'handed_over', handed_over_at = CURRENT_TIMESTAMP, handed_over_by = :actor
              WHERE id = :b"""
POINTER = "UPDATE influence_items SET current_revision = current_revision + 2 WHERE id = :i"
ITEM_POINTER = "UPDATE influence_items SET current_revision = :revision WHERE id = :i"


def bind_of():
    """The database the API of this test arm writes to."""
    if get_db in app.dependency_overrides:
        from contextlib import closing
        with closing(app.dependency_overrides[get_db]()) as sessions:
            return next(sessions).get_bind()
    from app.database import engine
    return engine


def staff(api, base, owner, label, role):
    """An account that accepted an invitation of the owner's tenant with an internal role."""
    member = account(api, label)
    invite_member(api, base, owner["headers"], member["headers"], email=member["email"], role=role)
    return member


def key(label):
    return f"{label}-{uuid4().hex}"


def item_of(view, kind):
    """The item of one kind in a view of the brief."""
    return next(row for row in view["items"] if row["kind"] == kind)


def refused(response, status, word):
    assert response.status_code == status, (response.status_code, response.text)
    assert word in response.json()["detail"].lower(), response.json()["detail"]


def audit_of(brief):
    """Every audit event about one brief as (event, actor), sorted. On PostgreSQL it is read through the migration owner,
    whose read is not narrowed by a row policy; on SQLite through the database of this test arm."""
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return sorted(monitor.execute("SELECT event, user_id FROM audit_events WHERE subject_id=%s", (brief,)).fetchall())
    with Session(bind) as db:
        return sorted((event, actor) for event, actor in db.execute(select(AuditEvent.event, AuditEvent.user_id).where(AuditEvent.subject_id == brief)))


def raw_sqlstate(bind, who, tenant, statement, names):
    """The SQLSTATE of one raw statement outside the API, run in a transaction of its own that is rolled back, or None when
    the database accepted it."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            db.execute(text(statement), names)
            db.rollback()
        except DBAPIError as error:
            db.rollback()
            return error.orig.sqlstate
    return None


def test_the_client_approves_rights_claims_and_statements_before_the_brief_is_handed_over(api, agency):
    """The acceptance signal of MKT-14: image rights, a claim and a KOL statement are approved by the contact of the client,
    each by the revision and the digest that are current, before the brief is handed over. A new revision makes the earlier
    approval stop counting; after the handover the brief does not change."""
    owner, base, ((alice, a), _) = agency
    path = base + PATH
    editor = staff(api, base, owner, "Editor", "editor")
    # 1. A brief with three items, each at its first revision, none approved: there is nothing to hand over yet.
    brief = create(api, path, editor, {"client_id": next(iter(a["clients"])), "title": "Spring launch", "request_key": key("brief")})
    mine = path + "/" + brief["id"]
    assert (brief["status"], brief["ready"], brief["items"], brief["waiting"], brief["policy"], brief["author_id"]) == (
        "draft", False, [], NOTHING, POLICY, editor["id"])
    refused(api.post(mine + "/handover", headers=editor["headers"]), 409, "nothing to hand over")
    texts = {"claim": "Removes 99% of stains in one wash", "image": "Portrait of the founder; 12 months; Vietnam only",
             "statement": "I have used it every day for a month"}
    added = [create(api, mine + "/items", editor, {"kind": kind, "content": content}) for kind, content in sorted(texts.items())]
    read = api.get(mine, headers=alice["headers"]).json()
    assert [(row["kind"], row["current_revision"], row["approved"], row["revisions"][0]["content"]) for row in read["items"]] == [
        (kind, 1, False, content) for kind, content in sorted(texts.items())]
    assert (read["waiting"], read["ready"]) == ({"claim": 1, "image": 1, "statement": 1}, False)
    items = {row["kind"]: row["id"] for row in read["items"]}

    def approvals(kind):
        return mine + f"/items/{items[kind]}/approvals"

    # 2. The image rights are approved by the contact of the client: the handover is still refused and nothing is written.
    approved = create(api, approvals("image"), alice, {"revision": 1, "digest": item_of(read, "image")["revisions"][0]["digest"]})
    assert (item_of(approved, "image")["approved"], [(row["revision"], row["approved_by"]) for row in item_of(approved, "image")["revisions"]],
            approved["waiting"], approved["ready"]) == (True, [(1, alice["id"])], {"claim": 1, "image": 0, "statement": 1}, False)
    refused(api.post(mine + "/handover", headers=editor["headers"]), 409, "wait for approval")
    assert api.get(mine, headers=editor["headers"]).json()["status"] == "draft"
    # 3. The editor revises the claim: revision 2 is current; the same text is no revision.
    revised = mine + f"/items/{items['claim']}/revisions"
    refused(api.post(revised, headers=editor["headers"], json={"base_revision": 1, "content": texts["claim"]}), 422, "changes nothing")
    claim = item_of(create(api, revised, editor, {"base_revision": 1, "content": "Removes 90% of stains in one wash"}), "claim")
    assert (claim["current_revision"], claim["approved"], [(row["revision"], row["state"], row["author_id"]) for row in claim["revisions"]]) == (
        2, False, [(1, "superseded", editor["id"]), (2, "current", editor["id"])])
    # 4. The client approves the claim: the old revision is refused, a wrong digest is refused; the current revision with its digest is taken.
    old, now = claim["revisions"]
    refused(api.post(approvals("claim"), headers=alice["headers"], json={"revision": old["revision"], "digest": old["digest"]}), 409, "current revision")
    refused(api.post(approvals("claim"), headers=alice["headers"], json={"revision": now["revision"], "digest": uuid4().hex + uuid4().hex}), 409, "digest")
    approved = create(api, approvals("claim"), alice, {"revision": now["revision"], "digest": now["digest"]})
    assert [(row["revision"], row["approved_by"]) for row in item_of(approved, "claim")["revisions"]] == [(1, None), (2, alice["id"])]
    # 5. The client approves the statement: every item is approved, so the brief is ready.
    approved = create(api, approvals("statement"), alice, {"revision": 1, "digest": item_of(approved, "statement")["revisions"][0]["digest"]})
    assert (approved["waiting"], approved["ready"], approved["status"], approved["handed_over_at"]) == (NOTHING, True, "draft", None)
    # 6. The editor revises the image rights: the approval of revision 1 stays recorded and stops counting.
    changed = create(api, mine + f"/items/{items['image']}/revisions", editor,
                     {"base_revision": 1, "content": "Portrait of the founder; 12 months; Vietnam and Thailand"})
    image = item_of(changed, "image")
    assert (image["current_revision"], image["approved"], [(row["revision"], row["approved_by"]) for row in image["revisions"]], changed["waiting"], changed["ready"]) == (
        2, False, [(1, alice["id"]), (2, None)], {"claim": 0, "image": 1, "statement": 0}, False)
    refused(api.post(mine + "/handover", headers=editor["headers"]), 409, "wait for approval")
    # 7. The client approves the current revision of the image rights; the editor hands the brief over.
    approved = create(api, approvals("image"), alice, {"revision": 2, "digest": image["revisions"][1]["digest"]})
    assert (approved["waiting"], approved["ready"], approved["status"]) == (NOTHING, True, "draft")
    # The acceptance signal: every item is approved at its current revision, so the handover is taken; it records the time and the actor.
    handed = api.post(mine + "/handover", headers=editor["headers"])
    assert handed.status_code == 200, handed.text
    final = handed.json()
    assert (final["status"], final["handed_over_by"], final["ready"], final["waiting"]) == ("handed_over", editor["id"], False, NOTHING)
    assert final["handed_over_at"].endswith("+00:00") and final["handed_over_at"] >= final["created_at"]
    # 8. After the handover the brief does not change: no new item, no revision, no second handover. An approval sent again gives
    # the same record and writes nothing.
    refused(api.post(mine + "/items", headers=editor["headers"], json={"kind": "claim", "content": "A late claim"}), 409, "handed over")
    refused(api.post(revised, headers=editor["headers"], json={"base_revision": 2, "content": "Removes 80% of stains in one wash"}), 409, "handed over")
    refused(api.post(mine + "/handover", headers=editor["headers"]), 409, "already handed over")
    assert item_of(create(api, approvals("claim"), alice, {"revision": now["revision"], "digest": now["digest"]}), "claim") == item_of(final, "claim")
    assert api.get(mine, headers=alice["headers"]).json() == final
    # 9. The client reads the brief again: three items, each approved at its current revision; five revisions with five digests.
    assert [(row["kind"], row["current_revision"], row["approved"], row["revisions"][-1]["approved_by"]) for row in final["items"]] == [
        ("claim", 2, True, alice["id"]), ("image", 2, True, alice["id"]), ("statement", 1, True, alice["id"])]
    digests = {row["digest"] for row in final["items"] for row in row["revisions"]}
    assert len(digests) == 5 and all(len(value) == 64 for value in digests)
    # The waiting counts moved one item at a time as the items were added.
    assert [view["waiting"] for view in added] == [{"claim": 1, "image": 0, "statement": 0}, {"claim": 1, "image": 1, "statement": 0},
                                                   {"claim": 1, "image": 1, "statement": 1}]
    assert influence.digest_of(type("Brief", (), {"tenant_id": owner["tenant"], "id": brief["id"]})(), "claim", 1, texts["claim"]) == old["digest"]


def test_the_item_pointer_moves_only_to_the_next_revision_the_actor_wrote(api, agency):
    """The author clause of the trigger `influence_item_step` (migrations/influence/001_briefs.sql lines 114-129, threat
    T-03 of `docs/AMC-THREAT-MODEL-STAGE3.md`, part one of AD-61): a raw SQL move of the revision pointer of a brief item
    to an EXISTING revision written by ANOTHER actor is refused with sqlstate 42501, and the same move by the actor who
    wrote that revision is accepted. «A revision written by another actor» is built so that every other condition of the
    trigger holds and only the author clause can refuse: the owner of this tenant writes the next revision as a raw INSERT
    (the insert policy of a revision takes any staff author and does not move the pointer), and the move names exactly that
    revision. The red proof on a copy of the trigger without the author clause confirms the refusal comes from it. A jump to
    a revision that does not exist is refused in both arms. SQLite has no actor (no roles and no current_setting), so the
    author clause cannot be checked on this branch: its guard keeps only the rules that need no actor, and what this arm
    asserts is the guard's own refusal of a jump to a revision that does not exist."""
    owner, base, ((alice, a), _) = agency
    path = base + PATH
    editor = staff(api, base, owner, "Editor", "editor")
    brief = create(api, path, editor, {"client_id": next(iter(a["clients"])), "title": "Spring launch", "request_key": key("brief")})
    mine = path + "/" + brief["id"]
    item = item_of(create(api, mine + "/items", editor, {"kind": "claim", "content": "Removes 90% of stains in one wash"}), "claim")["id"]
    names = {"t": owner["tenant"], "i": item}
    if bind_of().dialect.name == "sqlite":
        # SQLite has no actor: the guard refuses a jump to a revision that does not exist, and nothing else about the move.
        with Session(bind_of()) as db:
            with pytest.raises(DBAPIError, match="while the brief is a draft"):
                db.execute(text("UPDATE influence_items SET current_revision = 9 WHERE id = :i"), names)
            db.rollback()
        return
    bind = bind_of()
    # The owner writes revision 2 as a raw INSERT and commits it: the database accepts it (any staff author of the next
    # revision of a draft brief) and it leaves the pointer at revision 1, so the next step of the pointer is 2 and
    # revision 2 exists.
    with Session(bind) as db:
        set_context(db, actor=owner["id"], tenant=owner["tenant"])
        sign_actor(db, owner["id"])
        db.execute(text(REVISION), names | {"id": str(uuid4()), "revision": 2, "digest": uuid4().hex + uuid4().hex, "actor": owner["id"]})
        db.commit()
    with Session(bind) as db:
        set_context(db, actor=owner["id"], tenant=owner["tenant"])
        sign_actor(db, owner["id"])
        assert db.scalar(text("SELECT current_revision FROM influence_items WHERE id = :i"), names) == 1
        db.rollback()
    # The control: the same raw move by the actor who wrote revision 2 is accepted (each raw statement is rolled back).
    assert raw_sqlstate(bind, owner, owner["tenant"], ITEM_POINTER, names | {"revision": 2}) is None
    # The guard of the pointer step: a jump to a revision that does not exist is refused.
    assert raw_sqlstate(bind, editor, owner["tenant"], ITEM_POINTER, names | {"revision": 9}) == "42501"
    # The author clause: revision 2 exists and follows revision 1, but the owner wrote it, so the move by the editor is refused.
    assert raw_sqlstate(bind, editor, owner["tenant"], ITEM_POINTER, names | {"revision": 2}) == "42501"
    assert item_of(api.get(mine, headers=editor["headers"]).json(), "claim")["current_revision"] == 1


def test_only_staff_write_and_only_the_contact_of_this_client_reads_and_approves(api, agency):
    """Criterion 2 of the sandbox stage, with real records of another scope: the owner of another tenant and a contact of
    another client of this tenant read nothing, write nothing and approve nothing, twice over; a brand of another client in the
    body reads as not found; staff below the role write nothing and no staff member approves. Outside the API the same holds on
    the database itself. The same requests by the people who may are accepted."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    stranger = account(api, "Elsewhere")
    path, client = base + PATH, next(iter(a["clients"]))
    body = {"client_id": client, "title": "Spring launch", "request_key": key("brief")}
    brief = create(api, path, editor, body)
    mine = path + "/" + brief["id"]
    piece = {"kind": "claim", "content": "Removes 90% of stains in one wash"}
    added = create(api, mine + "/items", editor, piece)
    item = item_of(added, "claim")["id"]
    revise = mine + f"/items/{item}/revisions"
    approve = {"revision": 1, "digest": item_of(added, "claim")["revisions"][0]["digest"]}

    def writes(headers):
        """A brief, an item, a revision and a handover, sent with the headers given."""
        return (api.post(path, headers=headers, json=body | {"request_key": key("elsewhere")}), api.post(mine + "/items", headers=headers, json=piece),
                api.post(revise, headers=headers, json={"base_revision": 1, "content": "Removes 80% of stains in one wash"}),
                api.post(mine + "/handover", headers=headers))

    def everything(headers):
        """The same, with an approval of the item."""
        return (*writes(headers), api.post(mine + f"/items/{item}/approvals", headers=headers, json=approve))

    # Another tenant: every read and every write is refused twice, as for an id that exists nowhere, and nothing is recorded.
    for _ in range(2):
        for response in (api.get(path, headers=stranger["headers"]), api.get(mine, headers=stranger["headers"]), *everything(stranger["headers"])):
            assert response.status_code == 404, response.text
    # A contact of another client of this tenant: no read, no write, no approval, twice over (their list is empty, see below).
    for _ in range(2):
        for response in (api.get(mine, headers=bob["headers"]), *everything(bob["headers"])):
            assert response.status_code == 404, response.text
    # The contact of the client reads and approves but writes no brief, no item and no revision, and hands over nothing.
    for _ in range(2):
        for response in writes(alice["headers"]):
            assert response.status_code == 404, response.text
    # Staff below the role write nothing; no staff member approves, twice over.
    assert api.post(path, headers=viewer["headers"], json=body | {"request_key": key("reader")}).status_code == 404
    assert api.post(mine + "/items", headers=viewer["headers"], json=piece).status_code == 404
    assert api.post(revise, headers=viewer["headers"], json={"base_revision": 1, "content": "Removes 80% of stains in one wash"}).status_code == 404
    assert api.post(mine + "/handover", headers=viewer["headers"]).status_code == 404
    for _ in range(2):
        for actor in (owner, editor, viewer):
            refused(api.post(mine + f"/items/{item}/approvals", headers=actor["headers"], json=approve), 403, "contact of the client")
    # A brand of another client in the body, and a client that exists nowhere, read as not found, twice over; nothing is written.
    for _ in range(2):
        refused(api.post(path, headers=editor["headers"], json=body | {"brand_id": next(iter(b["brands"]))} | {"request_key": key("brand")}), 404, "not found")
        assert api.post(path, headers=editor["headers"], json=body | {"client_id": str(uuid4())} | {"request_key": key("client")}).status_code == 404
    # A kind that does not exist and an empty text are not a request.
    assert api.post(mine + "/items", headers=editor["headers"], json={"kind": "video", "content": "A video"}).status_code == 422
    assert api.post(mine + "/items", headers=editor["headers"], json=piece | {"content": "  "}).status_code == 422
    # Nothing was recorded: the tenant holds one brief with one item, unapproved, at its first revision.
    listed = api.get(path, headers=viewer["headers"]).json()
    assert len(listed) == 1
    assert [(row["kind"], row["current_revision"], row["approved"]) for row in listed[0]["items"]] == [("claim", 1, False)]
    created = [("influence.brief_created", editor["id"]), ("influence.item_added", editor["id"])]
    assert audit_of(brief["id"]) == created
    names = {"t": owner["tenant"], "b": brief["id"], "i": item}
    if bind_of().dialect.name == "sqlite":
        # SQLite has no row policies and no actor: its triggers keep the rules that need neither (the application checks the actor
        # on this branch). The rules are tried on the brief written through the API, each in a transaction of its own.
        sandbox = create(api, path, editor, body | {"request_key": key("outside")})
        outside = create(api, path + f"/{sandbox['id']}/items", editor, piece)
        raw = names | {"b": sandbox["id"], "i": item_of(outside, "claim")["id"]}
        fresh = {"id": str(uuid4()), "client": client, "actor": editor["id"], "key": uuid4().hex, "digest": uuid4().hex + uuid4().hex}
        with Session(bind_of()) as db:
            for statement, given, message in (
                    (BRIEF_HANDED, names | fresh, "starts as a draft"), (ITEM, names | fresh | {"revision": 2}, "first revision"),
                    ("UPDATE influence_briefs SET title = 'Changed' WHERE id = :b", names, "fixed"),
                    ("UPDATE influence_items SET kind = 'image' WHERE id = :i", names, "fixed"), (HANDOVER, names | fresh, "approved"),
                    ("UPDATE influence_items SET current_revision = current_revision + 1 WHERE id = :i", names, "next revision"),
                    (REVISION, names | fresh | {"revision": 3}, "next number"), (APPROVAL, names | fresh | {"revision": 2}, "current revision"),
                    (APPROVAL, names | fresh | {"revision": 1, "digest": uuid4().hex + uuid4().hex}, "digest"),
                    ("UPDATE influence_item_revisions SET content = 'Changed' WHERE item_id = :i", names, "append-only"),
                    ("DELETE FROM influence_item_revisions WHERE item_id = :i", names, "append-only"),
                    ("DELETE FROM influence_items WHERE id = :i", names, "never removed"), ("DELETE FROM influence_briefs WHERE id = :b", names, "never removed")):
                with pytest.raises(DBAPIError, match=message):
                    db.execute(text(statement), given)
                db.rollback()
            # The controls, on the second brief: the next revision, its pointer, an approval of the current revision with its digest
            # and then the handover are accepted.
            db.execute(text(REVISION), raw | fresh | {"revision": 2})
            db.execute(text("UPDATE influence_items SET current_revision = current_revision + 1 WHERE id = :i"), raw)
            db.execute(text(APPROVAL), raw | fresh | {"revision": 2})
            db.execute(text(HANDOVER), raw | fresh)
            db.commit()
            # Handed over: the brief, its items and their revisions take no change, and the history stays as it was written.
            for statement, given, message in ((ITEM, raw | fresh | {"revision": 1}, "draft"), (REVISION, raw | fresh | {"revision": 3}, "draft"),
                                              ("UPDATE influence_briefs SET handed_over_at = '2030-01-01 00:00:00' WHERE id = :b", raw, "handed over once"),
                                              ("UPDATE influence_approvals SET digest = :digest WHERE item_id = :i", raw | fresh, "append-only"),
                                              ("DELETE FROM influence_approvals WHERE item_id = :i", raw, "append-only")):
                with pytest.raises(DBAPIError, match=message):
                    db.execute(text(statement), given)
                db.rollback()
            assert [db.execute(text(f"SELECT count(*) FROM {table} WHERE tenant_id = :t"), raw).scalar() for table in TABLES] == [2, 2, 3, 1]
            assert db.execute(text("SELECT status, handed_over_by FROM influence_briefs WHERE id = :b"), raw).one() == ("handed_over", editor["id"])
    else:
        # Row policies exist on PostgreSQL only. A brief, an item, a revision and an approval written by hand by the owner of another
        # tenant (in this tenant and in their own), by a contact of another client, by a reader and by the contact of this client are refused.
        bind = bind_of()
        digest = item_of(added, "claim")["revisions"][0]["digest"]
        wrong = uuid4().hex + uuid4().hex

        def values(actor, **more):
            return names | {"id": str(uuid4()), "client": client, "actor": actor["id"], "key": uuid4().hex, "digest": digest} | more

        # An approval of the contact of this client is refused here because its digest is not the one of the current revision;
        # the control below sends the right one.
        for who in (stranger, bob, viewer, alice):
            for tenant in ((owner["tenant"], stranger["tenant"]) if who is stranger else (owner["tenant"],)):
                for statement, given in ((BRIEF, values(who)), (ITEM, values(who, revision=1)), (REVISION, values(who, revision=2)),
                                         (APPROVAL, values(who, revision=1, **({"digest": wrong} if who is alice else {})))):
                    assert raw_sqlstate(bind, who, tenant, statement, given) == "42501", (who["id"], statement)
        # An editor writes inside the scope: a brief, an item and the next revision are accepted; each is rolled back.
        for statement, given in ((BRIEF, values(editor)), (ITEM, values(editor, revision=1)), (REVISION, values(editor, revision=2))):
            assert raw_sqlstate(bind, editor, owner["tenant"], statement, given) is None, statement
        # What the database keeps itself: a brief that starts as handed over, an item that does not start at its first revision, a
        # revision that skips a number, an approval of another revision or with another digest, a handover while an item waits and a
        # pointer that jumps are refused; so is an approval written by staff, who never approve, and one naming another approver.
        # Each statement runs in a transaction of its own: a proof of identity lasts one transaction.
        for who, statement, given in ((editor, BRIEF_HANDED, values(editor)), (editor, ITEM, values(editor, revision=2)), (editor, REVISION, values(editor, revision=3)),
                                      (editor, APPROVAL, values(editor, revision=1)), (editor, APPROVAL, values(editor, revision=1, digest=wrong)),
                                      (alice, APPROVAL, values(alice, revision=2)), (alice, APPROVAL, values(alice, revision=1, digest=wrong)),
                                      (alice, APPROVAL, values(bob, revision=1)), (editor, HANDOVER, values(editor)), (editor, POINTER, values(editor))):
            assert raw_sqlstate(bind, who, owner["tenant"], statement, given) == "42501", (who["id"], statement)
        # The control: the approval of the current revision with its digest, written by the contact of this client, is accepted.
        assert raw_sqlstate(bind, alice, owner["tenant"], APPROVAL, values(alice, revision=1)) is None
        # The runtime role holds no update and no delete on what is written once, and none on the fixed columns of a brief or an item;
        # the append-only triggers stand behind the privilege.
        for statement in ("UPDATE influence_briefs SET title = 'Changed' WHERE id = :b", "UPDATE influence_items SET kind = 'image' WHERE id = :i",
                          "UPDATE influence_item_revisions SET content = 'Changed' WHERE item_id = :i", "UPDATE influence_approvals SET digest = :digest WHERE item_id = :i",
                          "DELETE FROM influence_briefs WHERE id = :b", "DELETE FROM influence_items WHERE id = :i", "DELETE FROM influence_item_revisions WHERE item_id = :i",
                          "DELETE FROM influence_approvals WHERE item_id = :i"):
            assert raw_sqlstate(bind, editor, owner["tenant"], statement, values(editor)) == "42501", statement
        # A write from another scope matches no row and says nothing about it: the counts read as zero are the proof. (The
        # contact of the client of the brief is of this scope: the editor's read below is the control of these lookups.)
        for who, tenant in ((stranger, stranger["tenant"]), (bob, owner["tenant"])):
            with Session(bind) as db:
                set_context(db, actor=who["id"], tenant=tenant)
                sign_actor(db, who["id"])
                for table in TABLES:
                    assert db.execute(text(f"SELECT count(*) FROM {table} WHERE tenant_id = :t"), names).scalar() == 0
                assert db.execute(text("UPDATE influence_items SET current_revision = current_revision + 1 WHERE tenant_id = :t"), names).rowcount == 0
                assert db.execute(text(HANDOVER.replace("WHERE id = :b", "WHERE tenant_id = :t")), names | {"actor": who["id"]}).rowcount == 0
                db.rollback()
        with Session(bind) as db:
            set_context(db, actor=editor["id"], tenant=owner["tenant"])
            sign_actor(db, editor["id"])
            # Every table of the module has its row policies and its triggers: four tables, ten policies, four triggers. The editor, who
            # may read everything of the tenant, reads the one brief, its one item at its first revision and no approval: the lookups
            # above read zero because of the scope, not because there were no rows.
            assert db.execute(text("SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relnamespace='public'::regnamespace "
                                   "AND relname IN ('influence_approvals','influence_briefs','influence_item_revisions','influence_items') ORDER BY relname")).all() == [
                ("influence_approvals", True, True), ("influence_briefs", True, True), ("influence_item_revisions", True, True), ("influence_items", True, True)]
            assert db.execute(text("SELECT count(*) FROM pg_policies WHERE schemaname='public' AND tablename IN ('influence_briefs','influence_items',"
                                   "'influence_item_revisions','influence_approvals')")).scalar() == 10
            assert db.execute(text("SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal AND tgrelid IN ('public.influence_briefs'::regclass,"
                                   "'public.influence_items'::regclass,'public.influence_item_revisions'::regclass,'public.influence_approvals'::regclass)")).scalar() == 4
            assert [db.execute(text(f"SELECT count(*) FROM {table} WHERE tenant_id = :t"), names).scalar() for table in TABLES] == [1, 1, 1, 0]
            assert db.execute(text("SELECT current_revision FROM influence_items WHERE id = :i"), names).scalar() == 1
    # The control: the same requests by the people who may are accepted, and the reader sees the result.
    approved = create(api, mine + f"/items/{item}/approvals", alice, approve)
    assert (approved["ready"], item_of(approved, "claim")["revisions"][0]["approved_by"]) == (True, alice["id"])
    handed = api.post(mine + "/handover", headers=editor["headers"])
    assert (handed.status_code, handed.json()["status"], handed.json()["handed_over_by"]) == (200, "handed_over", editor["id"])
    seen = api.get(mine, headers=viewer["headers"]).json()
    assert (seen["status"], [(row["kind"], row["approved"]) for row in seen["items"]]) == ("handed_over", [("claim", True)])
    assert api.get(path, headers=bob["headers"]).json() == [] and api.get(mine, headers=alice["headers"]).json() == seen
    assert audit_of(brief["id"]) == sorted(created + [("influence.handed_over", editor["id"])])
    # The stranger lists the briefs of their own tenant without error.
    assert api.get("/api/tenants/" + stranger["tenant"] + PATH, headers=stranger["headers"]).json() == []


def test_every_staff_write_leaves_one_audit_event_and_a_client_approval_leaves_none(api, agency):
    """Criterion 3 of the sandbox stage: each write by a staff member leaves one audit event that names the brief and the actor.
    A request sent again, a refused request and the approval of the client leave none. The item added by the editor is the
    control that shows the lookup reads what was written."""
    owner, base, ((alice, a), _) = agency
    path = base + PATH
    editor, viewer = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Viewer", "viewer")
    body = {"client_id": next(iter(a["clients"])), "title": "Spring launch", "request_key": key("brief")}
    brief = create(api, path, editor, body)
    mine = path + "/" + brief["id"]
    written = [("influence.brief_created", editor["id"])]
    assert audit_of(brief["id"]) == written
    # The same request sent again gives the same brief and leaves no event; the same key for another brief is a conflict.
    assert create(api, path, editor, body)["id"] == brief["id"]
    refused(api.post(path, headers=editor["headers"], json=body | {"title": "Autumn launch"}), 409, "request key")
    assert audit_of(brief["id"]) == written
    added = create(api, mine + "/items", editor, {"kind": "claim", "content": "Removes 90% of stains in one wash"})
    item = item_of(added, "claim")["id"]
    written.append(("influence.item_added", editor["id"]))
    assert audit_of(brief["id"]) == written
    # A revision by the owner leaves one event; the same text leaves none.
    revised = mine + f"/items/{item}/revisions"
    refused(api.post(revised, headers=owner["headers"], json={"base_revision": 1, "content": "Removes 90% of stains in one wash"}), 422, "changes nothing")
    changed = create(api, revised, owner, {"base_revision": 1, "content": "Removes 80% of stains in one wash"})
    written.append(("influence.item_revised", owner["id"]))
    assert audit_of(brief["id"]) == sorted(written)
    # The client approves twice: one record stands, and no event: the approval is the client's own record, with its approver and time.
    approved = mine + f"/items/{item}/approvals"
    given = {"revision": 2, "digest": item_of(changed, "claim")["revisions"][1]["digest"]}
    first = create(api, approved, alice, given)
    assert create(api, approved, alice, given)["items"] == first["items"]
    assert [(row["revision"], row["approved_by"], row["approved_at"] is not None) for row in item_of(first, "claim")["revisions"]] == [(1, None, False), (2, alice["id"], True)]
    assert audit_of(brief["id"]) == sorted(written)
    # A refused request leaves none: a reader's brief, a revision built on one read before the last, a wrong digest.
    assert api.post(path, headers=viewer["headers"], json=body | {"request_key": key("other")}).status_code == 404
    refused(api.post(revised, headers=editor["headers"], json={"base_revision": 1, "content": "Removes 70% of stains in one wash"}), 409, "changed since")
    refused(api.post(approved, headers=alice["headers"], json=given | {"digest": uuid4().hex + uuid4().hex}), 409, "digest")
    assert audit_of(brief["id"]) == sorted(written)
    # The handover leaves one event with the actor; a second handover leaves none.
    handed = api.post(mine + "/handover", headers=editor["headers"])
    assert (handed.status_code, handed.json()["status"], handed.json()["handed_over_by"]) == (200, "handed_over", editor["id"])
    written.append(("influence.handed_over", editor["id"]))
    assert audit_of(brief["id"]) == sorted(written)
    refused(api.post(mine + "/handover", headers=owner["headers"]), 409, "already")
    assert audit_of(brief["id"]) == sorted(written)


class SameConnection:
    """A bind whose only connection is the one the test holds, so startup reads the uncommitted partial state."""

    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_influence_line():
    """With the influence line installed whole the API starts; without its version table, or with another version, the same
    startup check refuses. Each partial state exists only inside one transaction of the migration owner, which is rolled
    back, and the check runs there as the unprivileged login the API uses."""
    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test")
            assert influence_installed(owner)
            for statement in ("DROP TABLE amc_acl.influence_versions", "UPDATE amc_acl.influence_versions SET version = 8 WHERE version = 7",
                              "DELETE FROM amc_acl.influence_versions WHERE version = 7", "INSERT INTO amc_acl.influence_versions VALUES (8)"):
                owner.rollback()
                owner.begin()
                owner.execute(text(statement))
                assert not influence_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the influence module"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
                assert influence_installed(owner)
        prepare_database(engine)
    finally:
        admin.dispose()
