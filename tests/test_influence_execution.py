"""PR & Influence beyond the acceptance signal (AD-60, part one): the research list and the shortlist of a brief that was
handed over. On PostgreSQL the tests run against the lab database of the migration publisher (AMC_TEST_PG=1). Staff record
prospects of three kinds (a KOL, a KOC, a media outlet); the contact of the client approves or rejects a shortlisted prospect
by naming the version and the digest of the content read, so an edit makes every earlier decision stop counting; staff then
record what happened outside (contacted, agreed, declined), in that order, on a prospect the client approved at its current
content. The product sends nothing and pays nothing; every name here is synthetic."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import os
from uuid import uuid4

import psycopg
import pytest
from agency_fixtures import account, create
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app.access import set_context
from app.database import engine, get_db, prepare_database
from app.main import app
from app.models import AuditEvent
from app.security import sign_actor
from migrations.influence_contract import influence_installed

PATH = "/influence/briefs"
CONTENT = ("kind", "name", "outlet", "topic", "region", "language", "audience", "fee", "source_note", "fit_reason")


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
    from agency_fixtures import invite_member
    invite_member(api, base, owner["headers"], member["headers"], email=member["email"], role=role)
    return member


def key(label):
    return f"{label}-{uuid4().hex}"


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


def raw_sequence(bind, who, tenant, statements):
    """The same for raw statements that belong together in one transaction of their own (a revision and the pointer that
    names it, a check and the mark that needs it): the SQLSTATE of the statement that was refused, or None when all were
    accepted; the transaction is rolled back either way."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            for statement, names in statements:
                db.execute(text(statement), names)
            db.rollback()
        except DBAPIError as error:
            db.rollback()
            return error.orig.sqlstate
    return None


def raw_update(bind, who, tenant, statement, names):
    """One raw UPDATE outside the API: its SQLSTATE and None when the database refused it, or None and the number of rows it
    changed when it went through (an update policy that matches no row refuses silently). The transaction is rolled back."""
    with Session(bind) as db:
        set_context(db, actor=who["id"], tenant=tenant)
        sign_actor(db, who["id"])
        try:
            rows = db.execute(text(statement), names).rowcount
            db.rollback()
        except DBAPIError as error:
            db.rollback()
            return error.orig.sqlstate, None
    return None, rows


def prospect(**changes):
    """The body of a new prospect, with synthetic facts about a synthetic person or outlet."""
    body = {"kind": "kol", "name": "Lan Anh", "outlet": "TikTok", "topic": "home care", "region": "Vietnam", "language": "vi",
            "audience": "50k-200k", "fee": "5-10 million VND", "source_note": "Media kit of the agency's synthetic list",
            "fit_reason": "Audience of young families", "request_key": key("prospect")}
    return body | changes


def content(row):
    return {field: row[field] for field in CONTENT}


def decision(row, which, **changes):
    return {"decision": which, "expected_version": row["version"], "digest": row["digest"]} | changes


def handed(api, base, owner, editor, contact, client):
    """A brief with one approved item, handed over: the phase of AD-60 starts here."""
    path = base + PATH
    brief = create(api, path, editor, {"client_id": client, "title": "Spring launch", "request_key": key("brief")})
    mine = path + "/" + brief["id"]
    added = create(api, mine + "/items", editor, {"kind": "claim", "content": "Removes 90% of stains in one wash"})
    item = next(row for row in added["items"] if row["kind"] == "claim")
    create(api, mine + f"/items/{item['id']}/approvals", contact, {"revision": 1, "digest": item["revisions"][0]["digest"]})
    assert api.post(mine + "/handover", headers=editor["headers"]).status_code == 200
    return path, brief


def test_the_client_decides_on_the_shortlist_and_staff_record_what_happened(api, agency):
    """The journey of part one: three prospects are researched, two go to the shortlist, the contact of the client approves one
    by the version and the digest read and rejects the other with a reason; staff record the outcome of the approved one in
    order, and nothing can be recorded on the rejected one."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "KolEditor", "editor")
    path, brief = handed(api, base, owner, editor, alice, next(iter(a["clients"])))
    mine = path + f"/{brief['id']}/prospects"
    # 1. Three prospects of the three kinds, researched, at their first version, not decided.
    rows = [create(api, mine, editor, prospect(kind=kind, name=name)) for kind, name in (("kol", "Lan Anh"), ("koc", "Minh Duc"), ("media", "Home Weekly"))]
    assert [(row["kind"], row["status"], row["version"], row["outcome"], row["approval"], row["decisions"]) for row in rows] == [
        (kind, "researched", 1, None, None, []) for kind in ("kol", "koc", "media")]
    # The list holds the three prospects with their author, in an order that does not depend on the clock.
    assert sorted((row["id"], row["author_id"]) for row in api.get(mine, headers=alice["headers"]).json()) == sorted((row["id"], editor["id"]) for row in rows)

    def url(row):
        return mine + "/" + row["id"]

    kol, koc = rows[0], rows[1]
    # 2. Before the shortlist the client decides nothing and no outcome is recorded.
    refused(api.post(url(kol) + "/decisions", headers=alice["headers"], json=decision(kol, "approved")), 409, "shortlist")
    refused(api.put(url(kol) + "/outcome", headers=editor["headers"], json={"outcome": "contacted", "expected_version": 1}), 409, "approved")
    assert api.get(url(kol), headers=alice["headers"]).json()["decisions"] == []
    # 3. Two prospects go to the shortlist.
    listed = [api.put(url(row) + "/status", headers=editor["headers"], json={"status": "shortlisted", "expected_version": 1}) for row in (kol, koc)]
    assert [(response.status_code, response.json()["status"], response.json()["version"]) for response in listed] == [(200, "shortlisted", 2)] * 2
    kol, koc = listed[0].json(), listed[1].json()
    # 4. The contact of the client approves one by the version and the digest read, and rejects the other with a reason.
    refused(api.post(url(koc) + "/decisions", headers=alice["headers"], json=decision(koc, "rejected")), 422, "why")
    approved = create(api, url(kol) + "/decisions", alice, decision(kol, "approved"))
    rejected = create(api, url(koc) + "/decisions", alice, decision(koc, "rejected", reason="Fee above the range of the brief"))
    assert (approved["approval"]["state"], approved["approval"]["by"], rejected["approval"]["state"], len(rejected["decisions"]),
            [(row["decision"], row["counts"], row["reason"]) for row in rejected["decisions"]]) == (
        "approved", alice["id"], "rejected", 1, [("rejected", True, "Fee above the range of the brief")])
    # 5. Staff record what happened outside, in order, on the approved prospect.
    refused(api.put(url(kol) + "/outcome", headers=editor["headers"], json={"outcome": "declined", "expected_version": 2}), 409, "contact")
    contacted = api.put(url(kol) + "/outcome", headers=editor["headers"], json={"outcome": "contacted", "expected_version": 2})
    assert (contacted.status_code, contacted.json()["outcome"], contacted.json()["version"], contacted.json()["outcome_by"]) == (200, "contacted", 3, editor["id"])
    agreed = api.put(url(kol) + "/outcome", headers=editor["headers"], json={"outcome": "agreed", "expected_version": 3})
    assert (agreed.status_code, agreed.json()["outcome"], agreed.json()["outcome_at"] is not None) == (200, "agreed", True)
    refused(api.put(url(kol) + "/outcome", headers=editor["headers"], json={"outcome": "contacted", "expected_version": 4}), 409, "ended")
    # The rejected prospect takes no outcome, and the request writes nothing.
    refused(api.put(url(koc) + "/outcome", headers=editor["headers"], json={"outcome": "contacted", "expected_version": 2}), 409, "approved")
    assert api.get(url(koc), headers=alice["headers"]).json()["outcome"] is None
    # A prospect that ended in an outcome keeps its content and its list.
    refused(api.put(url(kol), headers=editor["headers"], json=content(kol) | {"fit_reason": "Another reason", "expected_version": 4}), 409, "ended")
    refused(api.put(url(kol) + "/status", headers=editor["headers"], json={"status": "researched", "expected_version": 4}), 409, "ended")
    # 6. The same decision sent again writes nothing.
    again = create(api, url(kol) + "/decisions", alice, decision(kol, "approved", expected_version=2))
    assert [(row["decision"], row["counts"]) for row in again["decisions"]] == [("approved", True)]


def test_an_edited_prospect_needs_a_new_decision_and_only_a_handed_over_brief_takes_prospects(api, agency):
    """The version and the digest are what a decision names: an edit moves the version, makes the earlier decision stop
    counting and keeps it on record; a read before the edit is refused; the same request key gives the same prospect and a
    draft brief takes no prospect."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "ListEditor", "editor")
    path, brief = handed(api, base, owner, editor, alice, next(iter(a["clients"])))
    mine = path + f"/{brief['id']}/prospects"
    body = prospect()
    first = create(api, mine, editor, body)
    url = mine + "/" + first["id"]
    # The same request again gives the same prospect; the same key for other content is a conflict; a blank name is refused.
    assert create(api, mine, editor, body)["id"] == first["id"]
    refused(api.post(mine, headers=editor["headers"], json=body | {"name": "Another name"}), 409, "request key")
    assert api.post(mine, headers=editor["headers"], json=prospect(name="   ")).status_code == 422
    assert [row["id"] for row in api.get(mine, headers=editor["headers"]).json()] == [first["id"]]
    listed = api.put(url + "/status", headers=editor["headers"], json={"status": "shortlisted", "expected_version": 1}).json()
    refused(api.put(url + "/status", headers=editor["headers"], json={"status": "shortlisted", "expected_version": 2}), 422, "already")
    approved = create(api, url + "/decisions", alice, decision(listed, "approved"))
    assert approved["approval"]["state"] == "approved"
    # The content is edited: the version moves, the approval stops counting, the earlier decision stays on record.
    edited = api.put(url, headers=editor["headers"], json=content(approved) | {"fit_reason": "Audience of new parents", "expected_version": 2})
    assert (edited.status_code, edited.json()["version"], edited.json()["digest"] != approved["digest"], edited.json()["approval"],
            [(row["decision"], row["counts"]) for row in edited.json()["decisions"]]) == (200, 3, True, None, [("approved", False)])
    refused(api.put(url, headers=editor["headers"], json=content(edited.json()) | {"expected_version": 3}), 422, "changes nothing")
    refused(api.put(url, headers=editor["headers"], json=content(edited.json()) | {"name": "Third name", "expected_version": 2}), 409, "changed since")
    refused(api.post(url + "/decisions", headers=alice["headers"], json=decision(approved, "approved")), 409, "changed")
    refused(api.post(url + "/decisions", headers=alice["headers"], json=decision(edited.json(), "approved") | {"digest": approved["digest"]}), 409, "digest")
    # The client decides again on the new content; back on the research list the prospect takes no outcome until it is shortlisted again.
    create(api, url + "/decisions", alice, decision(edited.json(), "approved"))
    researched = api.put(url + "/status", headers=editor["headers"], json={"status": "researched", "expected_version": 3}).json()
    assert (researched["status"], researched["approval"]["state"]) == ("researched", "approved")
    refused(api.put(url + "/outcome", headers=editor["headers"], json={"outcome": "contacted", "expected_version": 4}), 409, "shortlist")
    # A draft brief takes no prospect: 409, and nothing is written.
    draft = create(api, path, editor, {"client_id": next(iter(a["clients"])), "title": "Draft brief", "request_key": key("brief")})
    refused(api.post(path + f"/{draft['id']}/prospects", headers=editor["headers"], json=prospect()), 409, "draft")
    assert api.get(path + f"/{draft['id']}/prospects", headers=editor["headers"]).json() == []
    assert len(api.get(mine, headers=editor["headers"]).json()) == 1


def test_only_this_tenant_and_this_client_see_or_change_prospects(api, agency):
    """With real records of another scope: the owner of another tenant and a contact of another client of this tenant read
    nothing, write nothing and decide nothing, twice over; the contact of the client decides but writes no prospect; staff
    below the role write nothing and no staff member decides. Outside the API the same holds on the database itself."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor, viewer = staff(api, base, owner, "IsoEditor", "editor"), staff(api, base, owner, "IsoViewer", "viewer")
    stranger = account(api, "ElsewhereProspects")
    client = next(iter(a["clients"]))
    path, brief = handed(api, base, owner, editor, alice, client)
    mine = path + f"/{brief['id']}/prospects"
    row = create(api, mine, editor, prospect())
    url = mine + "/" + row["id"]
    current = api.put(url + "/status", headers=editor["headers"], json={"status": "shortlisted", "expected_version": 1}).json()

    def writes(headers, decide=True):
        """A prospect, an edit, a listing step and an outcome, with a decision when asked, sent with the headers given."""
        sent = (api.post(mine, headers=headers, json=prospect()),
                api.put(url, headers=headers, json=content(current) | {"name": "Edited elsewhere", "expected_version": 2}),
                api.put(url + "/status", headers=headers, json={"status": "researched", "expected_version": 2}),
                api.put(url + "/outcome", headers=headers, json={"outcome": "contacted", "expected_version": 2}))
        return (*sent, api.post(url + "/decisions", headers=headers, json=decision(current, "approved"))) if decide else sent

    # Another tenant: every read and every write is refused twice, as for an id that exists nowhere.
    for _ in range(2):
        for response in (api.get(mine, headers=stranger["headers"]), api.get(url, headers=stranger["headers"]), *writes(stranger["headers"])):
            assert response.status_code == 404, response.text
    # A contact of another client of this tenant: the same, twice over.
    for _ in range(2):
        for response in (api.get(mine, headers=bob["headers"]), api.get(url, headers=bob["headers"]), *writes(bob["headers"])):
            assert response.status_code == 404, response.text
    # The contact of the client reads and decides but writes no prospect, no edit, no listing step and no outcome.
    for _ in range(2):
        for response in writes(alice["headers"], decide=False):
            assert response.status_code == 404, response.text
    # Staff below the role write nothing; no staff member decides, twice over.
    for _ in range(2):
        for response in (*writes(viewer["headers"]), api.post(url + "/decisions", headers=owner["headers"], json=decision(current, "approved"))):
            assert response.status_code == 404, response.text
    # Nothing was recorded: the contact of the client reads the prospect as the editor left it, and the stranger has a tenant of their own.
    assert api.get(url, headers=alice["headers"]).json() == current
    assert [item["id"] for item in api.get(mine, headers=alice["headers"]).json()] == [row["id"]]
    assert api.get(f"/api/tenants/{stranger['tenant']}{PATH}", headers=stranger["headers"]).json() == []

    bind = bind_of()
    if bind.dialect.name != "postgresql":
        return
    tenant = owner["tenant"]
    # Reads outside the API: the contact of the other client and the owner of the other tenant see no row; the editor and the contact of the client do.
    for hidden in (bob, stranger):
        with Session(bind) as db:
            set_context(db, actor=hidden["id"], tenant=tenant)
            sign_actor(db, hidden["id"])
            assert db.execute(text("SELECT id FROM influence_prospects")).all() == []
            assert db.execute(text("SELECT id FROM influence_prospect_decisions")).all() == []
    for allowed in (editor, alice):
        with Session(bind) as db:
            set_context(db, actor=allowed["id"], tenant=tenant)
            sign_actor(db, allowed["id"])
            assert [r[0] for r in db.execute(text("SELECT id FROM influence_prospects WHERE id=:id"), {"id": row["id"]}).all()] == [row["id"]]

    ins = """INSERT INTO influence_prospects (id, tenant_id, brief_id, kind, name, outlet, topic, region, language, audience, fee, source_note, fit_reason,
              status, version, outcome, outcome_at, outcome_by, author_id, request_key, request_digest, content_digest, created_at, updated_at)
             VALUES (:id, :t, :b, 'kol', 'Raw prospect', 'TikTok', 'home care', 'Vietnam', 'vi', '50k-200k', '5-10 million VND', 'Synthetic', 'Audience fit',
                     'researched', 1, NULL, NULL, NULL, :u, :k, :d, :cd, clock_timestamp(), clock_timestamp())"""

    def names(who):
        return {"id": str(uuid4()), "t": tenant, "b": brief["id"], "u": who["id"], "k": f"raw-{uuid4().hex}", "d": uuid4().hex + uuid4().hex, "cd": uuid4().hex + uuid4().hex}

    # Control: an editor writes a prospect of a handed-over brief in raw SQL; the same is refused for a client contact, for the
    # owner of another tenant, for a version other than the first, for a status other than researched and for a draft brief.
    assert raw_sqlstate(bind, editor, tenant, ins, names(editor)) is None
    assert raw_sqlstate(bind, alice, tenant, ins, names(alice)) == "42501"
    assert raw_sqlstate(bind, stranger, tenant, ins, names(stranger)) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins.replace("'researched', 1,", "'researched', 2,"), names(editor)) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins.replace("'researched', 1,", "'shortlisted', 1,", ), names(editor)) == "42501"
    draft = create(api, path, editor, {"client_id": client, "title": "Draft brief", "request_key": key("brief")})
    assert raw_sqlstate(bind, editor, tenant, ins, names(editor) | {"b": draft["id"]}) == "42501"
    # The database keeps the version, the fixed columns, the order of the outcomes and the approval they need.
    step = "UPDATE influence_prospects SET {set}, version=version+1, updated_at=clock_timestamp() WHERE id=:id"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_prospects SET status='researched', version=version+2, updated_at=clock_timestamp() WHERE id=:id", {"id": row["id"]}) == "55000"
    # The grant refuses a change of a column that is not updatable, before any trigger runs.
    assert raw_sqlstate(bind, editor, tenant, step.format(set="brief_id=:other"), {"id": row["id"], "other": draft["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_prospects SET version=version+1, updated_at=clock_timestamp() WHERE id=:id", {"id": row["id"]}) == "55000"
    assert raw_sqlstate(bind, editor, tenant, step.format(set="name='Without digest'"), {"id": row["id"]}) == "55000"
    assert raw_sqlstate(bind, editor, tenant, step.format(set="outcome='declined', outcome_at=clock_timestamp(), outcome_by=:u"), {"id": row["id"], "u": editor["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, step.format(set="outcome='contacted', outcome_at=clock_timestamp(), outcome_by=:u"), {"id": row["id"], "u": editor["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "DELETE FROM influence_prospects WHERE id=:id", {"id": row["id"]}) == "42501"
    # A decision names the content that is current and comes from the contact of the client; a rejection says why; history takes inserts only.
    dec = """INSERT INTO influence_prospect_decisions (id, tenant_id, prospect_id, seq, decision, prospect_version, digest, reason, decider_id, created_at)
             VALUES (:id, :t, :p, 1, 'approved', :v, :d, NULL, :u, clock_timestamp())"""
    good = {"id": str(uuid4()), "t": tenant, "p": row["id"], "v": 2, "d": current["digest"], "u": alice["id"]}
    assert raw_sqlstate(bind, alice, tenant, dec, good) is None
    assert raw_sqlstate(bind, editor, tenant, dec, good | {"id": str(uuid4()), "u": editor["id"]}) == "42501"
    assert raw_sqlstate(bind, bob, tenant, dec, good | {"id": str(uuid4()), "u": bob["id"]}) == "42501"
    assert raw_sqlstate(bind, alice, tenant, dec, good | {"id": str(uuid4()), "d": uuid4().hex + uuid4().hex}) == "42501"
    assert raw_sqlstate(bind, alice, tenant, dec.replace("'approved', :v, :d, NULL", "'rejected', :v, :d, NULL"), good | {"id": str(uuid4())}) == "23514"
    assert raw_sqlstate(bind, alice, tenant, "UPDATE influence_prospect_decisions SET reason='Tampered' WHERE prospect_id=:p", {"p": row["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "DELETE FROM influence_prospect_decisions WHERE prospect_id=:p", {"p": row["id"]}) == "42501"
    # A prospect that ended in an outcome: no step back (a transition nobody may make), no new content, no other list.
    final = create(api, mine, editor, prospect(name="Quoc Khanh"))
    end = mine + "/" + final["id"]
    listed = api.put(end + "/status", headers=editor["headers"], json={"status": "shortlisted", "expected_version": 1}).json()
    create(api, end + "/decisions", alice, decision(listed, "approved"))
    api.put(end + "/outcome", headers=editor["headers"], json={"outcome": "contacted", "expected_version": 2})
    api.put(end + "/outcome", headers=editor["headers"], json={"outcome": "agreed", "expected_version": 3})
    assert raw_sqlstate(bind, editor, tenant, step.format(set="outcome='contacted', outcome_at=clock_timestamp(), outcome_by=:u"), {"id": final["id"], "u": editor["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, step.format(set="name='Too late', content_digest=:cd"), {"id": final["id"], "cd": uuid4().hex + uuid4().hex}) == "55000"
    assert raw_sqlstate(bind, editor, tenant, step.format(set="status='researched'"), {"id": final["id"]}) == "55000"


def test_every_staff_write_leaves_one_audit_event_and_a_client_decision_leaves_none(api, agency):
    """Each write by a staff member leaves one audit event that names the brief and the actor. A request sent again, a refused
    request and the decision of the client leave none. The prospect added by the editor is the control that shows the lookup
    reads what was written."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "AuditEditor", "editor")
    path, brief = handed(api, base, owner, editor, alice, next(iter(a["clients"])))
    before = audit_of(brief["id"])
    mine = path + f"/{brief['id']}/prospects"
    body = prospect()
    row = create(api, mine, editor, body)
    url = mine + "/" + row["id"]
    added = ("influence.prospect_added", editor["id"])
    assert audit_of(brief["id"]) == sorted(before + [added])
    # The same request sent again gives the same prospect and leaves no event; the same key for other content is refused and leaves none.
    assert create(api, mine, editor, body)["id"] == row["id"]
    refused(api.post(mine, headers=editor["headers"], json=body | {"name": "Another name"}), 409, "request key")
    assert audit_of(brief["id"]) == sorted(before + [added])
    listed = api.put(url + "/status", headers=owner["headers"], json={"status": "shortlisted", "expected_version": 1}).json()
    step = ("influence.prospect_listed", owner["id"])
    assert audit_of(brief["id"]) == sorted(before + [added, step])
    # The client decides twice: one record stands, and no event: the decision is the client's own record, with its author and time.
    first = create(api, url + "/decisions", alice, decision(listed, "approved"))
    assert create(api, url + "/decisions", alice, decision(listed, "approved"))["decisions"] == first["decisions"]
    assert audit_of(brief["id"]) == sorted(before + [added, step])
    # A refused request leaves none: an edit built on one read before the last, an outcome before the client approved.
    contacted = create(api, mine, editor, prospect(name="Thu Ha"))
    other = mine + "/" + contacted["id"]
    refused(api.put(other, headers=editor["headers"], json=content(contacted) | {"name": "Another name", "expected_version": 2}), 409, "changed since")
    refused(api.put(other + "/outcome", headers=editor["headers"], json={"outcome": "contacted", "expected_version": 1}), 409, "approved")
    assert audit_of(brief["id"]) == sorted(before + [added, ("influence.prospect_added", editor["id"]), step])
    # An edit and an outcome leave one event each, with the actor.
    edited = api.put(url, headers=editor["headers"], json=content(first) | {"fit_reason": "Audience of new parents", "expected_version": 2})
    assert edited.status_code == 200
    assert audit_of(brief["id"]) == sorted(before + [added, ("influence.prospect_added", editor["id"]), step, ("influence.prospect_edited", editor["id"])])
    create(api, url + "/decisions", alice, decision(edited.json(), "approved"))
    assert api.put(url + "/outcome", headers=editor["headers"], json={"outcome": "contacted", "expected_version": 3}).status_code == 200
    assert audit_of(brief["id"]) == sorted(before + [added, ("influence.prospect_added", editor["id"]), step, ("influence.prospect_edited", editor["id"]),
                                              ("influence.prospect_outcome", editor["id"])])


def test_rival_writes_reach_every_refusal_and_the_sqlite_guards_hold(api, agency, monkeypatch):
    """On PostgreSQL a rival write lands between the read and the write of each path: each refusal branch is reached and
    answers 409. On SQLite the same branches are reached by a failure injected at the flush, and the guards of the tables are
    read directly."""
    import app.influence_execution as execution

    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "RaceEditor", "editor")
    path, brief = handed(api, base, owner, editor, alice, next(iter(a["clients"])))
    mine = path + f"/{brief['id']}/prospects"
    bind = bind_of()
    real_clock = execution.clock

    def run_with_rival(rival, call):
        queue = [rival]

        def racing_clock(db):
            if queue:
                queue.pop(0)()
            return real_clock(db)

        monkeypatch.setattr(execution, "clock", racing_clock)
        try:
            return call()
        finally:
            monkeypatch.setattr(execution, "clock", real_clock)

    def run_with_flush_error(exc_factory, call):
        fired = [False]

        def fail_once(session, flush_context, instances):
            if not fired[0]:
                fired[0] = True
                raise exc_factory()

        from sqlalchemy import event
        event.listen(Session, "before_flush", fail_once)
        try:
            return call()
        finally:
            event.remove(Session, "before_flush", fail_once)

    def rival(who, statement, names):
        def write():
            with Session(bind) as s, s.begin():
                set_context(s, actor=who["id"], tenant=owner["tenant"])
                sign_actor(s, who["id"])
                s.execute(text(statement), names() if callable(names) else names)
        return write

    if bind.dialect.name == "postgresql":
        tenant = owner["tenant"]
        # 1. The same request key arrives first from a rival: the prospect is already recorded.
        body = prospect()
        ins = """INSERT INTO influence_prospects (id, tenant_id, brief_id, kind, name, outlet, topic, region, language, audience, fee, source_note, fit_reason,
                 status, version, outcome, outcome_at, outcome_by, author_id, request_key, request_digest, content_digest, created_at, updated_at)
                 VALUES (:id, :t, :b, 'kol', 'Rival', 'TikTok', 'home care', 'Vietnam', 'vi', '50k-200k', '5-10 million VND', 'Synthetic', 'Rival',
                         'researched', 1, NULL, NULL, NULL, :u, :k, :d, :cd, clock_timestamp(), clock_timestamp())"""
        race = {"id": str(uuid4()), "t": tenant, "b": brief["id"], "u": editor["id"], "k": body["request_key"], "d": uuid4().hex + uuid4().hex, "cd": uuid4().hex + uuid4().hex}
        assert run_with_rival(rival(editor, ins, race), lambda: api.post(mine, headers=editor["headers"], json=body)).status_code == 409
        # 2. A rival edits the prospect before the edit of the editor: the version moved.
        row = create(api, mine, editor, prospect())
        url = mine + "/" + row["id"]
        edit = "UPDATE influence_prospects SET name=:name, content_digest=:cd, version=version+1, updated_at=clock_timestamp() WHERE id=:id"

        def edit_names():
            return {"id": row["id"], "name": f"Rival {uuid4().hex[:8]}", "cd": uuid4().hex + uuid4().hex}
        assert run_with_rival(rival(editor, edit, edit_names), lambda: api.put(url, headers=editor["headers"], json=content(row) | {"name": "My edit", "expected_version": row["version"]})).status_code == 409
        # 3. A rival edits the prospect again before a listing step: the version moved once more.
        row = api.get(url, headers=editor["headers"]).json()
        assert row["version"] == 2
        assert run_with_rival(rival(editor, edit, edit_names), lambda: api.put(url + "/status", headers=editor["headers"], json={"status": "shortlisted", "expected_version": 2})).status_code == 409
        # 4. The content changes between the read of the contact and their decision: the digest no longer names the content.
        row = api.get(url, headers=editor["headers"]).json()
        listed = api.put(url + "/status", headers=editor["headers"], json={"status": "shortlisted", "expected_version": row["version"]}).json()
        assert run_with_rival(rival(editor, edit, edit_names), lambda: api.post(url + "/decisions", headers=alice["headers"], json=decision(listed, "approved"))).status_code == 409
        # 5. The client rejects the prospect between the read of the editor and the recorded outcome.
        current = api.get(url, headers=alice["headers"]).json()
        create(api, url + "/decisions", alice, decision(current, "approved"))
        reject = """INSERT INTO influence_prospect_decisions (id, tenant_id, prospect_id, seq, decision, prospect_version, digest, reason, decider_id, created_at)
                    VALUES (:id, :t, :p, 2, 'rejected', :v, :d, 'Changed their mind', :u, clock_timestamp())"""
        race = {"id": str(uuid4()), "t": tenant, "p": row["id"], "v": current["version"], "d": current["digest"], "u": alice["id"]}
        assert run_with_rival(rival(alice, reject, race), lambda: api.put(url + "/outcome", headers=editor["headers"], json={"outcome": "contacted", "expected_version": current["version"]})).status_code == 409
        assert api.get(url, headers=editor["headers"]).json()["outcome"] is None
    else:
        # The five refusal branches, each reached once by a failure injected at the flush.
        assert run_with_flush_error(lambda: IntegrityError("ins", {}, Exception("dup")), lambda: api.post(mine, headers=editor["headers"], json=prospect())).status_code == 409
        row = create(api, mine, editor, prospect())
        url = mine + "/" + row["id"]

        def refused_by(call):
            return run_with_flush_error(lambda: DBAPIError("upd", {}, Exception("step")), call).status_code
        assert refused_by(lambda: api.put(url, headers=editor["headers"], json=content(row) | {"name": "My edit", "expected_version": 1})) == 409
        assert refused_by(lambda: api.put(url + "/status", headers=editor["headers"], json={"status": "shortlisted", "expected_version": 1})) == 409
        assert refused_by(lambda: api.put(url + "/outcome", headers=editor["headers"], json={"outcome": "contacted", "expected_version": 1})) == 409
        # The guards of the tables are read directly on a prospect the client approved.
        listed = api.put(url + "/status", headers=editor["headers"], json={"status": "shortlisted", "expected_version": 1}).json()
        create(api, url + "/decisions", alice, decision(listed, "approved"))

        def raw(statement, names):
            with pytest.raises(DBAPIError):
                with Session(bind) as s, s.begin():
                    s.execute(text(statement), names)

        # The guards of the tables: the version, the fixed columns, the order of the outcomes, the digest, the history.
        raw("UPDATE influence_prospects SET version=version+2 WHERE id=:id", {"id": row["id"]})
        raw("UPDATE influence_prospects SET brief_id='elsewhere', version=version+1 WHERE id=:id", {"id": row["id"]})
        raw("UPDATE influence_prospects SET version=version+1 WHERE id=:id", {"id": row["id"]})
        raw("UPDATE influence_prospects SET name='Without digest', version=version+1 WHERE id=:id", {"id": row["id"]})
        raw("UPDATE influence_prospects SET outcome='declined', outcome_at=CURRENT_TIMESTAMP, outcome_by='x', version=version+1 WHERE id=:id", {"id": row["id"]})
        raw("DELETE FROM influence_prospects WHERE id=:id", {"id": row["id"]})
        raw("INSERT INTO influence_prospect_decisions (id, tenant_id, prospect_id, seq, decision, prospect_version, digest, reason, decider_id, created_at) "
            "VALUES (:id, :t, :p, 2, 'rejected', 2, :d, 'No reason needed', :u, CURRENT_TIMESTAMP)",
            {"id": str(uuid4()), "t": owner["tenant"], "p": row["id"], "d": uuid4().hex + uuid4().hex, "u": alice["id"]})
        raw("UPDATE influence_prospect_decisions SET reason='Tampered' WHERE prospect_id=:p", {"p": row["id"]})
        raw("DELETE FROM influence_prospect_decisions WHERE prospect_id=:p", {"p": row["id"]})
        # Control: the same outcome step is accepted by the guards once the client approved.
        with Session(bind) as s, s.begin():
            s.execute(text("UPDATE influence_prospects SET outcome='contacted', outcome_at=CURRENT_TIMESTAMP, outcome_by='x', version=version+1 WHERE id=:id"), {"id": row["id"]})
        assert api.get(url, headers=editor["headers"]).json()["outcome"] == "contacted"


# --- AD-60, part two: drafts with the deterministic scope check ---------------------------------------------------------------
QUOTE_OK = "The spring collection is made for young families"
LETTER = f"Dear Lan Anh, our client says «{QUOTE_OK}». The new detergent saves 45 minutes of washing a week."
LETTER_CLEAN = f"Dear Lan Anh, our client says «{QUOTE_OK}». It «Removes 90% of stains in one wash»."
WORDING = (("claim", "Removes 90% of stains in one wash"), ("statement", QUOTE_OK))


def draft(**changes):
    """The body of a new outreach letter, with synthetic wording."""
    return {"kind": "outreach", "title": "Letter to Lan Anh", "content": LETTER, "request_key": key("draft")} | changes


def current(row):
    """What a request names: the number of the revision that is current and its digest."""
    return {"revision": row["current_revision"], "digest": row["digest"]}


def handed_with(api, base, owner, editor, contact, client, *items):
    """A brief with the given (kind, content) items, every one approved at its first revision and handed over: the wording
    the client approved is what a draft of this brief may say."""
    path = base + PATH
    brief = create(api, path, editor, {"client_id": client, "title": "Spring launch", "request_key": key("brief")})
    mine = path + "/" + brief["id"]
    for kind, wording in items:
        added = create(api, mine + "/items", editor, {"kind": kind, "content": wording})
        item = next(row for row in added["items"] if row["kind"] == kind)
        create(api, mine + f"/items/{item['id']}/approvals", contact, {"revision": 1, "digest": item["revisions"][0]["digest"]})
    assert api.post(mine + "/handover", headers=editor["headers"]).status_code == 200
    return path, brief


def revision_of(row, content, **changes):
    """The body of the next revision, made from the revision that was read."""
    return {"base_revision": row["current_revision"], "digest": row["digest"], "content": content} | changes


def test_a_draft_is_marked_checked_only_after_a_check_finds_its_current_revision_within_scope(api, agency):
    """The journey of part two: an outreach letter quotes the approved wording and adds a figure no approved text holds; the
    check is a rule and answers outside_scope, naming that figure, and the draft cannot be marked as checked. The next
    revision drops the figure: the check answers within_scope for exactly that revision and digest, and the mark is taken.
    A mark that names the revision before is refused."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "DraftEditor", "editor")
    client = next(iter(a["clients"]))
    path, brief = handed_with(api, base, owner, editor, alice, client, *WORDING)
    mine = path + f"/{brief['id']}/drafts"
    # 1. A draft starts at its first revision, without a check and without a mark; the same request gives the same draft.
    body = draft()
    first = create(api, mine, editor, body)
    url = mine + "/" + first["id"]
    assert (first["kind"], first["title"], first["author_id"], first["current_revision"], first["scope"], first["checked"], len(first["revisions"]), first["checks"]) == (
        "outreach", "Letter to Lan Anh", editor["id"], 1, None, False, 1, [])
    assert (first["revisions"][0]["revision"], first["revisions"][0]["state"], first["revisions"][0]["digest"] == first["digest"]) == (1, "current", True)
    assert create(api, mine, editor, body)["id"] == first["id"]
    refused(api.post(mine, headers=editor["headers"], json=body | {"title": "Another letter"}), 409, "request key")
    assert api.post(mine, headers=editor["headers"], json=draft(content="   ")).status_code == 422
    # 2. The check is a rule: every quote in « » and every figure must stand verbatim in the wording the client approved.
    failed = create(api, url + "/scope-checks", editor, current(first))
    assert (failed["scope"], failed["checks"][0]["result"], failed["checks"][0]["findings"], failed["checks"][0]["counts"],
            (failed["checks"][0]["revision"], failed["checks"][0]["by"])) == ("outside_scope", "outside_scope", [{"kind": "figure", "text": "45"}], True, (1, editor["id"]))
    # A press release that changes one word of the approved wording is named by the quote that is not on record.
    release = create(api, mine, editor, draft(kind="press_release", title="Press release", content=f"«{QUOTE_OK.replace('families', 'parents')}»"))
    quoted = create(api, url.replace(first["id"], release["id"]) + "/scope-checks", editor, current(release))
    assert (quoted["scope"], quoted["checks"][0]["findings"]) == ("outside_scope", [{"kind": "quote", "text": "The spring collection is made for young parents"}])
    # 3. A draft is marked as checked only when a check found its current revision within scope.
    refused(api.put(url + "/checked", headers=editor["headers"], json=current(first)), 409, "within scope")
    assert api.get(url, headers=editor["headers"]).json()["checked"] is False
    # 4. The next revision drops the figure: it is checked from the revision that was read, and the check names what it read.
    refused(api.post(url + "/revisions", headers=editor["headers"], json={"base_revision": 1, "digest": first["digest"], "content": LETTER}), 422, "changes nothing")
    second = create(api, url + "/revisions", editor, revision_of(first, LETTER_CLEAN))
    assert (second["current_revision"], second["scope"], second["checked"], [(row["revision"], row["state"]) for row in second["revisions"]]) == (
        2, None, False, [(1, "superseded"), (2, "current")])
    refused(api.post(url + "/scope-checks", headers=editor["headers"], json=current(first)), 409, "changed")
    refused(api.post(url + "/scope-checks", headers=editor["headers"], json=current(second) | {"digest": first["digest"]}), 409, "digest")
    passed = create(api, url + "/scope-checks", editor, current(second))
    assert (passed["scope"], passed["checks"][-1]["result"], passed["checks"][-1]["findings"], [row["counts"] for row in passed["checks"]]) == (
        "within_scope", "within_scope", [], [False, True])
    # The same check sent again gives the records that stand and writes nothing.
    assert create(api, url + "/scope-checks", editor, current(second))["checks"] == passed["checks"]
    # 5. The mark is taken for the revision that is current; the revision before, and another digest, are refused.
    marked = api.put(url + "/checked", headers=editor["headers"], json=current(second))
    assert (marked.status_code, marked.json()["checked"], marked.json()["checked_by"], marked.json()["scope"]) == (200, True, editor["id"], "within_scope")
    refused(api.put(url + "/checked", headers=editor["headers"], json=current(second)), 422, "already")
    refused(api.put(url + "/checked", headers=editor["headers"], json=current(first)), 409, "changed")
    refused(api.put(url + "/checked", headers=editor["headers"], json=current(second) | {"digest": first["digest"]}), 409, "digest")
    # 6. A new revision makes the mark stop counting; the mark moves forward only, to a revision a check found within scope.
    third = create(api, url + "/revisions", editor, revision_of(passed, LETTER))
    assert (third["current_revision"], third["checked"], api.get(url, headers=alice["headers"]).json()["scope"]) == (3, False, None)
    create(api, url + "/scope-checks", editor, current(third))
    refused(api.put(url + "/checked", headers=editor["headers"], json=current(third)), 409, "within scope")
    fourth = create(api, url + "/revisions", editor, revision_of(third, LETTER_CLEAN))
    create(api, url + "/scope-checks", editor, current(fourth))
    moved = api.put(url + "/checked", headers=editor["headers"], json=current(fourth))
    assert (moved.status_code, moved.json()["checked"], moved.json()["revisions"][-1]["revision"]) == (200, True, 4)
    refused(api.post(url + "/revisions", headers=editor["headers"], json=revision_of(passed, "Dear Lan Anh, another text")), 409, "changed since")
    # The list holds the two drafts with their author, in an order that does not depend on the clock.
    listed = api.get(mine, headers=alice["headers"]).json()
    assert sorted((row["id"], row["author_id"]) for row in listed) == sorted((row["id"], editor["id"]) for row in (first, release))
    assert [row["kind"] for row in listed] == ["outreach", "press_release"]
    # 7. A draft brief takes no draft: 409, and nothing is written.
    sketch = create(api, path, editor, {"client_id": client, "title": "Draft brief", "request_key": key("brief")})
    refused(api.post(path + f"/{sketch['id']}/drafts", headers=editor["headers"], json=draft()), 409, "draft")
    assert api.get(path + f"/{sketch['id']}/drafts", headers=editor["headers"]).json() == []
    assert len(api.get(mine, headers=editor["headers"]).json()) == 2


def test_only_this_tenant_reads_or_writes_drafts_and_the_database_keeps_the_rules(api, agency):
    """With real records of another scope: the owner of another tenant, a contact of another client of this tenant, the
    contact of the client and staff below the role read nothing or write nothing, twice over. Outside the API the same holds
    on the database itself, with every rule read in raw SQL: who writes, the order of the revisions, the mark, the history."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor, viewer = staff(api, base, owner, "DraftIsoEditor", "editor"), staff(api, base, owner, "DraftIsoViewer", "viewer")
    stranger = account(api, "ElsewhereDrafts")
    client = next(iter(a["clients"]))
    path, brief = handed_with(api, base, owner, editor, alice, client, *WORDING)
    mine = path + f"/{brief['id']}/drafts"
    row = create(api, mine, editor, draft(content=LETTER_CLEAN))
    create(api, mine + "/" + row["id"] + "/scope-checks", editor, current(row))
    url = mine + "/" + row["id"]

    def writes(headers):
        """A draft, a revision, a check and a mark, sent with the headers given."""
        return (api.post(mine, headers=headers, json=draft()),
                api.post(url + "/revisions", headers=headers, json=revision_of(row, LETTER)),
                api.post(url + "/scope-checks", headers=headers, json=current(row)),
                api.put(url + "/checked", headers=headers, json=current(row)))

    # Another tenant: every read and every write is refused twice, as for an id that exists nowhere.
    for _ in range(2):
        for response in (api.get(mine, headers=stranger["headers"]), api.get(url, headers=stranger["headers"]), *writes(stranger["headers"])):
            assert response.status_code == 404, response.text
    # A contact of another client of this tenant: the same, twice over.
    for _ in range(2):
        for response in (api.get(mine, headers=bob["headers"]), api.get(url, headers=bob["headers"]), *writes(bob["headers"])):
            assert response.status_code == 404, response.text
    # The contact of the client reads but writes no draft, no revision, no check and no mark; staff below the role write nothing.
    for _ in range(2):
        for response in (*writes(alice["headers"]), *writes(viewer["headers"])):
            assert response.status_code == 404, response.text
    assert api.get(url, headers=alice["headers"]).json()["checked"] is False
    assert [item["id"] for item in api.get(mine, headers=alice["headers"]).json()] == [row["id"]]
    assert api.get(f"/api/tenants/{stranger['tenant']}{PATH}", headers=stranger["headers"]).json() == []

    bind = bind_of()
    if bind.dialect.name != "postgresql":
        return
    tenant = owner["tenant"]
    # Reads outside the API: the contact of the other client and the owner of the other tenant see no row; the editor and the
    # contact of the client do.
    for hidden in (bob, stranger):
        with Session(bind) as db:
            set_context(db, actor=hidden["id"], tenant=tenant)
            sign_actor(db, hidden["id"])
            assert db.execute(text("SELECT id FROM influence_drafts")).all() == []
            assert db.execute(text("SELECT id FROM influence_scope_checks")).all() == []
    for allowed in (editor, alice):
        with Session(bind) as db:
            set_context(db, actor=allowed["id"], tenant=tenant)
            sign_actor(db, allowed["id"])
            assert [r[0] for r in db.execute(text("SELECT id FROM influence_drafts WHERE id=:id"), {"id": row["id"]}).all()] == [row["id"]]

    ins = """INSERT INTO influence_drafts (id, tenant_id, brief_id, kind, title, author_id, current_revision, request_key, request_digest, created_at, updated_at)
             VALUES (:id, :t, :b, 'outreach', 'Raw draft', :u, 1, :k, :d, clock_timestamp(), clock_timestamp())"""

    def names(who, brief_id=brief["id"]):
        return {"id": str(uuid4()), "t": tenant, "b": brief_id, "u": who["id"], "k": f"raw-{uuid4().hex}", "d": uuid4().hex + uuid4().hex}

    # Control: an editor writes a draft of a handed-over brief in raw SQL; the same is refused for a client contact, for the
    # owner of another tenant, for a revision other than the first and for a draft brief.
    assert raw_sqlstate(bind, editor, tenant, ins, names(editor)) is None
    assert raw_sqlstate(bind, alice, tenant, ins, names(alice)) == "42501"
    assert raw_sqlstate(bind, stranger, tenant, ins, names(stranger)) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins.replace("'Raw draft', :u, 1,", "'Raw draft', :u, 2,"), names(editor)) == "42501"
    sketch = create(api, path, editor, {"client_id": client, "title": "Draft brief", "request_key": key("brief")})
    assert raw_sqlstate(bind, editor, tenant, ins, names(editor, sketch["id"])) == "42501"
    # A revision is written by staff as the next number of the draft; history takes inserts only.
    own = create(api, mine, editor, draft(title="Raw revisions", content=LETTER_CLEAN))
    rev = """INSERT INTO influence_draft_revisions (id, tenant_id, draft_id, revision, content, digest, author_id, created_at)
             VALUES (:id, :t, :d, :r, 'Raw revision', :dg, :u, clock_timestamp())"""
    second = {"id": str(uuid4()), "t": tenant, "d": own["id"], "r": 2, "dg": uuid4().hex + uuid4().hex, "u": editor["id"]}
    assert raw_sqlstate(bind, editor, tenant, rev, second) is None
    assert raw_sqlstate(bind, alice, tenant, rev, second | {"id": str(uuid4()), "u": alice["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, rev, second | {"id": str(uuid4()), "r": 5}) == "42501"
    # Without the UPDATE or DELETE grant the database refuses the statement before any trigger runs.
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_draft_revisions SET content='Tampered' WHERE draft_id=:d", {"d": own["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "DELETE FROM influence_draft_revisions WHERE draft_id=:d", {"d": own["id"]}) == "42501"
    # The pointer moves one step at a time, to a revision that stands on record and was written by the staff member who moves
    # it; a change changes something; the fixed columns stay.
    pointer = "UPDATE influence_drafts SET current_revision=current_revision+{step}, updated_at=clock_timestamp() WHERE id=:d"
    assert raw_sequence(bind, editor, tenant, [(rev, second), (pointer.format(step=2), {"d": own["id"]})]) == "55000"
    assert raw_sequence(bind, editor, tenant, [(rev, second), (pointer.format(step=1), {"d": own["id"]})]) is None
    assert raw_sequence(bind, editor, tenant, [(rev, second), (pointer.format(step=1), {"d": own["id"]}), (pointer.format(step=1), {"d": own["id"]})]) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_drafts SET updated_at=clock_timestamp() WHERE id=:d", {"d": own["id"]}) == "55000"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_drafts SET title='Another title' WHERE id=:d", {"d": own["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_drafts SET checked_by=:u WHERE id=:d", {"d": own["id"], "u": editor["id"]}) == "55000"
    assert raw_sqlstate(bind, editor, tenant, "DELETE FROM influence_drafts WHERE id=:d", {"d": own["id"]}) == "42501"
    # A check names the revision that is current with its digest, comes from staff, and agrees with its findings; one pass per revision.
    chk = """INSERT INTO influence_scope_checks (id, tenant_id, draft_id, seq, revision, digest, result, findings, checked_by, created_at)
             VALUES (:id, :t, :d, :s, :r, :dg, :result, :f, :u, clock_timestamp())"""
    # The controls name a draft that has no check yet: the draft above already carries the pass of its revision.
    probe = create(api, mine, editor, draft(title="Unchecked letter", content=LETTER_CLEAN))
    good = {"id": str(uuid4()), "t": tenant, "d": probe["id"], "s": 50, "r": 1, "dg": probe["digest"], "result": "within_scope", "f": "[]", "u": editor["id"]}
    assert raw_sqlstate(bind, editor, tenant, chk, good) is None
    assert raw_sqlstate(bind, alice, tenant, chk, good | {"id": str(uuid4()), "u": alice["id"]}) == "42501"
    assert raw_sqlstate(bind, bob, tenant, chk, good | {"id": str(uuid4()), "u": bob["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, chk, good | {"id": str(uuid4()), "dg": uuid4().hex + uuid4().hex}) == "42501"
    # One pass per revision: the draft above already carries the pass of its revision, written through the API.
    assert raw_sqlstate(bind, editor, tenant, chk, good | {"id": str(uuid4()), "s": 51, "d": row["id"], "dg": row["digest"]}) == "23505"
    assert raw_sqlstate(bind, editor, tenant, chk, good | {"id": str(uuid4()), "s": 52, "result": "outside_scope"}) == "23514"
    assert raw_sqlstate(bind, editor, tenant, chk, good | {"id": str(uuid4()), "s": 53, "result": "outside_scope", "f": '[{"kind": "figure", "text": "45"}]'}) is None
    assert raw_sqlstate(bind, editor, tenant, chk, good | {"id": str(uuid4()), "s": 54, "f": '[{"kind": "figure", "text": "45"}]'}) == "23514"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_scope_checks SET result='outside_scope' WHERE draft_id=:d", {"d": row["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "DELETE FROM influence_scope_checks WHERE draft_id=:d", {"d": row["id"]}) == "42501"
    # The mark names the revision that is current with its digest and a check within scope; it only moves forward and is never cleared.
    mark = """UPDATE influence_drafts SET checked_revision={r}, checked_digest=:dg, checked_at=clock_timestamp(), checked_by=:u, updated_at=clock_timestamp()
              WHERE id=:d"""
    step1, who = (pointer.format(step=1), {"d": own["id"]}), {"d": own["id"], "u": editor["id"]}
    pass2 = (chk, {"id": str(uuid4()), "t": tenant, "d": own["id"], "s": 50, "r": 2, "dg": second["dg"], "result": "within_scope", "f": "[]", "u": editor["id"]})
    # Without a pass for the revision: refused; for the revision before the pointer: refused; with the pass of the current revision: taken.
    assert raw_sequence(bind, editor, tenant, [(rev, second), step1, (mark.format(r=2), who | {"dg": second["dg"]})]) == "42501"
    assert raw_sequence(bind, editor, tenant, [(rev, second), step1, pass2, (mark.format(r=1), who | {"dg": row["digest"]})]) == "42501"
    assert raw_sequence(bind, editor, tenant, [(rev, second), step1, pass2, (mark.format(r=2), who | {"dg": uuid4().hex + uuid4().hex})]) == "42501"
    assert raw_sequence(bind, editor, tenant, [(rev, second), step1, pass2, (mark.format(r=2), who | {"dg": second["dg"]})]) is None
    assert raw_sqlstate(bind, editor, tenant, mark.format(r=1), {"d": row["id"], "dg": uuid4().hex + uuid4().hex, "u": editor["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, mark.format(r=1), {"d": row["id"], "dg": row["digest"], "u": editor["id"]}) is None
    # The mark is set through the API, so that it stands on record; in raw SQL it is never cleared and never names another revision.
    assert api.put(url + "/checked", headers=editor["headers"], json=current(row)).status_code == 200
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_drafts SET checked_revision=NULL, checked_digest=NULL, checked_at=NULL, checked_by=NULL WHERE id=:d", {"d": row["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, mark.format(r=2), {"d": row["id"], "dg": row["digest"], "u": editor["id"]}) == "42501"
    marked = api.get(url, headers=editor["headers"]).json()
    assert (marked["checked"], marked["checked_by"]) == (True, editor["id"])
    api.post(url + "/revisions", headers=editor["headers"], json=revision_of(marked, LETTER_CLEAN + " Kind regards.")).raise_for_status()
    create(api, url + "/scope-checks", editor, current(api.get(url, headers=editor["headers"]).json()))
    now = api.get(url, headers=editor["headers"]).json()
    # The mark moves forward to the new revision, in raw SQL and through the API; in raw SQL it does not go back to the
    # revision before, even with the digest that was marked then.
    assert raw_sqlstate(bind, editor, tenant, mark.format(r=2), {"d": row["id"], "dg": now["digest"], "u": editor["id"]}) is None
    assert api.put(url + "/checked", headers=editor["headers"], json=current(now)).status_code == 200
    assert raw_sqlstate(bind, editor, tenant, mark.format(r=1), {"d": row["id"], "dg": row["digest"], "u": editor["id"]}) == "42501"
    assert api.get(url, headers=editor["headers"]).json()["checked"] is True


def test_every_staff_write_on_a_draft_leaves_one_audit_event(api, agency):
    """Each write by a staff member on a draft leaves one audit event that names the brief and the actor: adding, revising,
    checking and marking. A request sent again and a refused request leave none; the client writes nothing."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "DraftAuditEditor", "editor")
    path, brief = handed_with(api, base, owner, editor, alice, next(iter(a["clients"])), *WORDING)
    before = audit_of(brief["id"])
    mine = path + f"/{brief['id']}/drafts"
    body = draft(content=LETTER_CLEAN)
    row = create(api, mine, editor, body)
    url = mine + "/" + row["id"]
    events = [("influence.draft_added", editor["id"])]
    assert audit_of(brief["id"]) == sorted(before + events)
    # The same request sent again gives the same draft and leaves no event; a refused request leaves none.
    assert create(api, mine, editor, body)["id"] == row["id"]
    refused(api.post(mine, headers=editor["headers"], json=body | {"content": LETTER}), 409, "request key")
    refused(api.put(url + "/checked", headers=editor["headers"], json=current(row)), 409, "within scope")
    assert audit_of(brief["id"]) == sorted(before + events)
    # The check is written once; the same check sent again writes nothing.
    events.append(("influence.draft_checked", editor["id"]))
    create(api, url + "/scope-checks", editor, current(row))
    assert audit_of(brief["id"]) == sorted(before + events)
    create(api, url + "/scope-checks", editor, current(row))
    assert audit_of(brief["id"]) == sorted(before + events)
    # The mark leaves one event; marking again is refused and leaves none.
    events.append(("influence.draft_marked", owner["id"]))
    assert api.put(url + "/checked", headers=owner["headers"], json=current(row)).status_code == 200
    assert audit_of(brief["id"]) == sorted(before + events)
    refused(api.put(url + "/checked", headers=owner["headers"], json=current(row)), 422, "already")
    assert audit_of(brief["id"]) == sorted(before + events)
    # A revision leaves one event.
    events.append(("influence.draft_revised", editor["id"]))
    assert api.post(url + "/revisions", headers=editor["headers"], json=revision_of(row, LETTER)).status_code == 201
    assert audit_of(brief["id"]) == sorted(before + events)


def test_rival_writes_reach_every_refusal_of_the_draft_paths_and_the_sqlite_guards_hold(api, agency, monkeypatch):
    """On PostgreSQL a rival write lands between the read and the write of each refusal branch: six branches, each reached
    and answering 409, the two branches of a taken number by their text. On SQLite the same branches are reached by a failure
    injected at the flush, and the guards of the three tables are read directly."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "DraftRaceEditor", "editor")
    path, brief = handed_with(api, base, owner, editor, alice, next(iter(a["clients"])), *WORDING)
    mine = path + f"/{brief['id']}/drafts"
    bind = bind_of()

    def rival(who, statement, names):
        return rival_of(bind, who, owner["tenant"], statement, names)

    def run_with_rival(rival, call):
        return with_rival(monkeypatch, rival, call)

    def run_with_flush_error(exc_factory, call):
        return with_flush_error(exc_factory, call)

    ins = """INSERT INTO influence_drafts (id, tenant_id, brief_id, kind, title, author_id, current_revision, request_key, request_digest, created_at, updated_at)
             VALUES (:id, :t, :b, 'outreach', 'Rival', :u, 1, :k, :d, clock_timestamp(), clock_timestamp())"""
    rev = """INSERT INTO influence_draft_revisions (id, tenant_id, draft_id, revision, content, digest, author_id, created_at)
             VALUES (:id, :t, :d, :r, 'Rival revision', :dg, :u, clock_timestamp())"""
    step = rev + ";;UPDATE influence_drafts SET current_revision=current_revision+1, updated_at=clock_timestamp() WHERE id=:d"
    chk = """INSERT INTO influence_scope_checks (id, tenant_id, draft_id, seq, revision, digest, result, findings, checked_by, created_at)
             VALUES (:id, :t, :d, 999, :r, :dg, 'within_scope', '[]', :u, clock_timestamp())"""

    def race(row):
        return {"id": str(uuid4()), "t": owner["tenant"], "b": brief["id"], "d": row["id"], "r": row["current_revision"] + 1, "k": f"race-{uuid4().hex}",
                "dg": uuid4().hex + uuid4().hex, "u": editor["id"]}

    if bind.dialect.name == "postgresql":
        # 1. The same request key arrives first from a rival: the draft is already recorded.
        body = draft()
        same_key = {"id": str(uuid4()), "t": owner["tenant"], "b": brief["id"], "u": editor["id"], "k": body["request_key"], "d": uuid4().hex + uuid4().hex}
        assert run_with_rival(rival(editor, ins, same_key), lambda: api.post(mine, headers=editor["headers"], json=body)).status_code == 409
        # 2. A rival writes the next revision number without moving the pointer: the revision number is taken.
        row = create(api, mine, editor, draft())
        url = mine + "/" + row["id"]
        refused(run_with_rival(rival(editor, rev, lambda: race(row)), lambda: api.post(url + "/revisions", headers=editor["headers"], json=revision_of(row, LETTER_CLEAN))), 409, "already changed")
        # 3. A rival adds the next revision before the revision of the editor: the pointer moved.
        fresh = create(api, mine, editor, draft(title="Second letter"))
        url = mine + "/" + fresh["id"]
        assert run_with_rival(rival(editor, step, lambda: race(fresh)), lambda: api.post(url + "/revisions", headers=editor["headers"], json=revision_of(fresh, LETTER_CLEAN))).status_code == 409
        # 4. A rival records the pass of the same revision first: one pass per revision.
        clean = create(api, mine, editor, draft(title="Clean letter", content=LETTER_CLEAN))
        url = mine + "/" + clean["id"]
        refused(run_with_rival(rival(editor, chk, lambda: race(clean) | {"r": clean["current_revision"], "dg": clean["digest"]}), lambda: api.post(url + "/scope-checks", headers=editor["headers"], json=current(clean))), 409, "already found within scope")
        # 5. The draft gains a revision between the read of the editor and their check: the revision checked is no longer current.
        row = create(api, mine, editor, draft(title="Checked twice"))
        url = mine + "/" + row["id"]
        assert run_with_rival(rival(editor, step, lambda: race(row)), lambda: api.post(url + "/scope-checks", headers=editor["headers"], json=current(row))).status_code == 409
        # 6. The draft gains a revision between the read of the editor and their mark: the mark no longer names the current revision.
        row = create(api, mine, editor, draft(title="Marked once", content=LETTER_CLEAN))
        url = mine + "/" + row["id"]
        create(api, url + "/scope-checks", editor, current(row))
        assert run_with_rival(rival(editor, step, lambda: race(row)), lambda: api.put(url + "/checked", headers=editor["headers"], json=current(row))).status_code == 409
        assert api.get(url, headers=editor["headers"]).json()["checked"] is False
    else:
        # The six refusal branches, each reached once by a failure injected at the flush.
        assert run_with_flush_error(lambda: IntegrityError("ins", {}, Exception("dup")), lambda: api.post(mine, headers=editor["headers"], json=draft())).status_code == 409
        row = create(api, mine, editor, draft(content=LETTER_CLEAN))
        url = mine + "/" + row["id"]

        def refused_by(exc_factory, call):
            return run_with_flush_error(exc_factory, call).status_code

        dup, step = (lambda: IntegrityError("ins", {}, Exception("dup"))), (lambda: DBAPIError("upd", {}, Exception("step")))
        refused(run_with_flush_error(dup, lambda: api.post(url + "/revisions", headers=editor["headers"], json=revision_of(row, LETTER))), 409, "already changed")
        assert refused_by(step, lambda: api.post(url + "/revisions", headers=editor["headers"], json=revision_of(row, LETTER))) == 409
        refused(run_with_flush_error(dup, lambda: api.post(url + "/scope-checks", headers=editor["headers"], json=current(row))), 409, "already found within scope")
        assert refused_by(step, lambda: api.post(url + "/scope-checks", headers=editor["headers"], json=current(row))) == 409
        assert refused_by(step, lambda: api.put(url + "/checked", headers=editor["headers"], json=current(row))) == 409
        # The six refusals wrote nothing: the draft added by the editor is the only event about a draft.
        assert [event for event in audit_of(brief["id"]) if event[0].startswith("influence.draft_")] == [("influence.draft_added", editor["id"])]
        # The guards of the three tables, read directly on a draft that passed the check.
        create(api, url + "/scope-checks", editor, current(row))

        def raw(statement, names):
            with pytest.raises(DBAPIError):
                with Session(bind) as s, s.begin():
                    s.execute(text(statement), names)

        t, u = owner["tenant"], editor["id"]
        digest = uuid4().hex + uuid4().hex
        # The guards of the drafts: the first revision, the fixed columns, the pointer, the mark, nothing removed.
        raw("INSERT INTO influence_drafts (id, tenant_id, brief_id, kind, title, author_id, current_revision, request_key, request_digest, created_at, updated_at) "
            "VALUES (:id, :t, :b, 'outreach', 'No first revision', :u, 2, 'k', :d, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", {"id": str(uuid4()), "t": t, "b": brief["id"], "u": u, "d": digest})
        raw("INSERT INTO influence_drafts (id, tenant_id, brief_id, kind, title, author_id, current_revision, request_key, request_digest, checked_revision, checked_digest, checked_at, checked_by, created_at, updated_at) "
            "VALUES (:id, :t, :b, 'outreach', 'Marked at birth', :u, 1, 'k', :d, 1, :d, CURRENT_TIMESTAMP, :u, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", {"id": str(uuid4()), "t": t, "b": brief["id"], "u": u, "d": digest})
        raw("UPDATE influence_drafts SET title='Another title', updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]})
        raw("UPDATE influence_drafts SET current_revision=current_revision+2, updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]})
        raw("UPDATE influence_drafts SET current_revision=current_revision+1, updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]})
        raw("UPDATE influence_drafts SET updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]})
        raw("UPDATE influence_drafts SET checked_by=:u, updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"], "u": u})
        raw("UPDATE influence_drafts SET checked_revision=1, checked_digest=:d, checked_at=CURRENT_TIMESTAMP, checked_by=:u, updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"], "u": u, "d": digest})
        raw("DELETE FROM influence_drafts WHERE id=:id", {"id": row["id"]})
        # Control: the mark is accepted by the guards once a check found the current revision within scope.
        with Session(bind) as s, s.begin():
            s.execute(text("UPDATE influence_drafts SET checked_revision=1, checked_digest=:d, checked_at=CURRENT_TIMESTAMP, checked_by=:u, updated_at=CURRENT_TIMESTAMP WHERE id=:id"), {"id": row["id"], "u": u, "d": row["digest"]})
        assert api.get(url, headers=editor["headers"]).json()["checked"] is True
        raw("UPDATE influence_drafts SET checked_revision=NULL, checked_digest=NULL, checked_at=NULL, checked_by=NULL WHERE id=:id", {"id": row["id"]})
        # The guards of the revisions and of the checks: inserts only, in order, one pass per revision, findings that agree with the result.
        raw("INSERT INTO influence_draft_revisions (id, tenant_id, draft_id, revision, content, digest, author_id, created_at) VALUES (:id, :t, :d, 5, 'Out of order', :dg, :u, CURRENT_TIMESTAMP)",
            {"id": str(uuid4()), "t": t, "d": row["id"], "dg": digest, "u": u})
        with Session(bind) as s, s.begin():
            s.execute(text("INSERT INTO influence_draft_revisions (id, tenant_id, draft_id, revision, content, digest, author_id, created_at) VALUES (:id, :t, :d, 2, 'In order', :dg, :u, CURRENT_TIMESTAMP)"),
                      {"id": str(uuid4()), "t": t, "d": row["id"], "dg": digest, "u": u})
        raw("UPDATE influence_draft_revisions SET content='Tampered' WHERE draft_id=:d", {"d": row["id"]})
        raw("DELETE FROM influence_draft_revisions WHERE draft_id=:d", {"d": row["id"]})
        raw("INSERT INTO influence_scope_checks (id, tenant_id, draft_id, seq, revision, digest, result, findings, checked_by, created_at) VALUES (:id, :t, :d, 50, 1, :dg, 'within_scope', '[]', :u, CURRENT_TIMESTAMP)",
            {"id": str(uuid4()), "t": t, "d": row["id"], "dg": digest, "u": u})
        raw("INSERT INTO influence_scope_checks (id, tenant_id, draft_id, seq, revision, digest, result, findings, checked_by, created_at) VALUES (:id, :t, :d, 51, 1, :d, 'within_scope', '[]', :u, CURRENT_TIMESTAMP)",
            {"id": str(uuid4()), "t": t, "d": row["id"], "dg": row["digest"], "u": u})
        raw("UPDATE influence_scope_checks SET result='outside_scope' WHERE draft_id=:d", {"d": row["id"]})
        raw("DELETE FROM influence_scope_checks WHERE draft_id=:d", {"d": row["id"]})


def with_rival(monkeypatch, rival, call):
    """The route reads, then asks the clock: the rival write lands there, in a transaction of its own, before the write."""
    import app.influence_execution as execution

    real_clock = execution.clock
    queue = [rival]

    def racing_clock(db):
        if queue:
            queue.pop(0)()
        return real_clock(db)

    monkeypatch.setattr(execution, "clock", racing_clock)
    try:
        return call()
    finally:
        monkeypatch.setattr(execution, "clock", real_clock)


def with_flush_error(exc_factory, call):
    """A failure injected once at the flush of the first write."""
    fired = [False]

    def fail_once(session, flush_context, instances):
        if not fired[0]:
            fired[0] = True
            raise exc_factory()

    from sqlalchemy import event
    event.listen(Session, "before_flush", fail_once)
    try:
        return call()
    finally:
        event.remove(Session, "before_flush", fail_once)


def rival_of(bind, who, tenant, statement, names):
    """A rival write in a transaction of its own, as the actor given; statements split by `;;` belong together."""
    def write():
        with Session(bind) as s, s.begin():
            set_context(s, actor=who["id"], tenant=tenant)
            sign_actor(s, who["id"])
            for part in statement.split(";;"):
                s.execute(text(part), names() if callable(names) else names)
    return write


# --- Part three: the agreement file (rights, contract, price and fee) -------------------------------------------------------------
FORM_DIGEST = "c3" * 32
LINE = {"consent_form": "Image rights consent, spring campaign 2027", "consent_digest": FORM_DIGEST,
        "fee_amount": "12000000", "fee_currency": "VND", "fee_unit": "per post"}


def agreement(prospect, **changes):
    """The body of a new agreement line on a prospect: the consent form and its digest, the fee with its currency and unit."""
    return {"prospect_id": prospect["id"], **LINE, "request_key": key("agreement")} | changes


def line_revision(row, **changes):
    """The body of the next revision of a line, made from the revision that was read."""
    return {"base_revision": row["current_revision"], "digest": row["digest"], **LINE} | changes


def contract(row, which):
    """A contract step, made from the revision that was read."""
    return {"contract": which, "expected_revision": row["current_revision"]}


def with_agreement_line(api, base, owner, editor, alice, client):
    """A brief that was handed over, with a prospect on its shortlist: an agreement line stands on a prospect."""
    path, brief = handed(api, base, owner, editor, alice, client)
    mine = path + f"/{brief['id']}"
    added = create(api, mine + "/prospects", editor, prospect())
    listed = api.put(mine + f"/prospects/{added['id']}/status", headers=editor["headers"], json={"status": "shortlisted", "expected_version": added["version"]})
    assert listed.status_code == 200, listed.text
    return path, brief, listed.json()


def signed_through(api, editor, alice, url, row):
    """A line approved by the contact of the client, sent outside and signed, through the API, so that it stands on record."""
    create(api, url + "/approvals", alice, current(row))
    for which in ("sent_outside", "signed"):
        answer = api.put(url + "/contract", headers=editor["headers"], json=contract(row, which))
        assert answer.status_code == 200, answer.text
    return answer.json()


def test_a_contract_is_recorded_as_signed_only_on_a_line_the_client_approved_at_its_current_revision(api, agency):
    """The journey of part three: staff write an agreement line on a prospect that names the consent form and its digest and a
    fee with its currency and unit. Recording the contract as signed before the client approved the line answers 409 and writes
    nothing. The contact of the client approves the line by the number and the digest of its current revision; the contract goes
    sent_outside, then signed. A signed line is fixed: no step back, no revision, no approval."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "AgreementEditor", "editor")
    client = next(iter(a["clients"]))
    path, brief, listed = with_agreement_line(api, base, owner, editor, alice, client)
    lines = path + f"/{brief['id']}/agreements"
    # 1. A line starts at its first revision, drafted, without an approval; the same request gives the same line.
    body = agreement(listed)
    first = create(api, lines, editor, body)
    url = lines + "/" + first["id"]
    revision = first["revisions"][0]
    assert (first["prospect_id"], first["author_id"], first["current_revision"], first["contract"], first["approval"], len(first["approvals"])) == (
        listed["id"], editor["id"], 1, "drafted", None, 0)
    assert (revision["revision"], revision["state"], revision["consent_form"], revision["consent_digest"], revision["fee_amount"], revision["fee_currency"],
            revision["fee_unit"], revision["author_id"], revision["digest"] == first["digest"]) == (
        1, "current", LINE["consent_form"], FORM_DIGEST, "12000000", "VND", "per post", editor["id"], True)
    assert create(api, lines, editor, body)["id"] == first["id"]
    refused(api.post(lines, headers=editor["headers"], json=body | {"fee_amount": "20000000"}), 409, "request key")
    # The fee is written in digits, without separators; its currency is three capital letters; the digest of the consent form
    # is a digest; the form is not blank.
    for broken in ({"fee_amount": "twelve million"}, {"fee_amount": "12,000,000"}, {"fee_currency": "dong"},
                    {"consent_digest": "not a digest"}, {"consent_form": "   "}):
        assert api.post(lines, headers=editor["headers"], json=agreement(listed, **broken)).status_code == 422
    # 2. The contract goes drafted, then sent outside, then signed, one step at a time, from the revision that was read.
    refused(api.put(url + "/contract", headers=editor["headers"], json=contract(first, "signed")), 409, "then to signed")
    outside = api.put(url + "/contract", headers=editor["headers"], json=contract(first, "sent_outside"))
    assert (outside.status_code, outside.json()["contract"], outside.json()["current_revision"], outside.json()["approval"]) == (200, "sent_outside", 1, None)
    line = outside.json()
    refused(api.put(url + "/contract", headers=editor["headers"], json=contract(line, "sent_outside")), 422, "already")
    # Signed before the client approved the line: 409, and nothing is written.
    refused(api.put(url + "/contract", headers=editor["headers"], json=contract(line, "signed")), 409, "approved")
    standing = api.get(url, headers=editor["headers"]).json()
    assert (standing["contract"], standing["approval"], standing["approvals"]) == ("sent_outside", None, [])
    # 3. The contact of the client approves the line by the number and the digest of its current revision; then signed is recorded.
    approved = create(api, url + "/approvals", alice, current(line))
    assert (approved["approval"]["state"], approved["approval"]["by"], [(row["revision"], row["counts"], row["by"]) for row in approved["approvals"]]) == (
        "approved", alice["id"], [(1, True, alice["id"])])
    # The same approval sent again gives the record that stands and writes nothing.
    assert create(api, url + "/approvals", alice, current(line))["approvals"] == approved["approvals"]
    refused(api.put(url + "/contract", headers=editor["headers"], json=contract(line, "sent_outside")), 422, "already")
    done = api.put(url + "/contract", headers=editor["headers"], json=contract(approved, "signed"))
    assert (done.status_code, done.json()["contract"], done.json()["approval"]["state"]) == (200, "signed", "approved")
    # 4. A signed line is fixed: no step back, no revision, no approval.
    final = done.json()
    refused(api.put(url + "/contract", headers=editor["headers"], json=contract(final, "sent_outside")), 409, "never goes back")
    refused(api.post(url + "/revisions", headers=editor["headers"], json=line_revision(final, fee_amount="15000000")), 409, "signed")
    refused(api.post(url + "/approvals", headers=alice["headers"], json=current(final)), 409, "signed")
    fixed = api.get(url, headers=alice["headers"]).json()
    assert (fixed["revisions"][0]["fee_amount"], len(fixed["revisions"]), len(fixed["approvals"])) == ("12000000", 1, 1)
    # 5. A new revision needs a new approval: the approval of the revision before stops counting.
    second = create(api, lines, editor, agreement(listed))
    url = lines + "/" + second["id"]
    create(api, url + "/approvals", alice, current(second))
    moved = create(api, url + "/revisions", editor, line_revision(second, fee_amount="15000000"))
    assert (moved["current_revision"], moved["approval"], moved["contract"], [(row["revision"], row["counts"]) for row in moved["approvals"]]) == (
        2, None, "drafted", [(1, False)])
    assert moved["revisions"][1]["fee_amount"] == "15000000"
    assert api.put(url + "/contract", headers=editor["headers"], json=contract(moved, "sent_outside")).status_code == 200
    moved = api.get(url, headers=editor["headers"]).json()
    refused(api.put(url + "/contract", headers=editor["headers"], json=contract(moved, "signed")), 409, "approved")
    refused(api.post(url + "/approvals", headers=alice["headers"], json=current(second)), 409, "changed")
    refused(api.post(url + "/approvals", headers=alice["headers"], json=current(moved) | {"digest": second["digest"]}), 409, "digest")
    create(api, url + "/approvals", alice, current(moved))
    assert api.put(url + "/contract", headers=editor["headers"], json=contract(moved, "signed")).status_code == 200
    # 6. A revision is made from the revision that was read and changes something; staff approve nothing.
    third = create(api, lines, editor, agreement(listed))
    url = lines + "/" + third["id"]
    refused(api.post(url + "/revisions", headers=editor["headers"], json=line_revision(third, fee_amount="15000000") | {"base_revision": 2}), 409, "changed since")
    refused(api.post(url + "/revisions", headers=editor["headers"], json=line_revision(third, fee_amount="15000000") | {"digest": FORM_DIGEST}), 409, "digest")
    refused(api.post(url + "/revisions", headers=editor["headers"], json=line_revision(third)), 422, "changes nothing")
    assert api.post(url + "/revisions", headers=editor["headers"], json=line_revision(third, consent_form="   ")).status_code == 422
    refused(api.post(url + "/approvals", headers=editor["headers"], json=current(third)), 404, "not found")
    refused(api.post(url + "/approvals", headers=owner["headers"], json=current(third)), 404, "not found")
    # 7. A line stands on a prospect of its own brief, twice over; a draft brief takes none; the list does not depend on the clock.
    _, other = handed(api, base, owner, editor, alice, client)
    foreign = create(api, path + f"/{other['id']}/prospects", editor, prospect(name="Minh"))
    for _ in range(2):
        assert api.post(lines, headers=editor["headers"], json=agreement(foreign)).status_code == 404
        assert api.get(path + f"/{other['id']}/agreements/{first['id']}", headers=editor["headers"]).status_code == 404
    sketch = create(api, path, editor, {"client_id": client, "title": "Draft brief", "request_key": key("brief")})
    refused(api.post(path + f"/{sketch['id']}/agreements", headers=editor["headers"], json=agreement(listed)), 409, "draft")
    assert api.get(path + f"/{sketch['id']}/agreements", headers=editor["headers"]).json() == []
    assert [row["id"] for row in api.get(lines, headers=alice["headers"]).json()] == sorted((first["id"], second["id"], third["id"]))


def test_only_this_tenant_and_this_client_see_or_change_agreements_and_the_database_keeps_the_rules(api, agency):
    """With real records of another scope: the owner of another tenant, a contact of another client of this tenant, the
    contact of the client and staff below the role read nothing or write nothing, twice over. Outside the API the same holds
    on the database itself, with every rule read in raw SQL: who writes, the order of the revisions, the steps of the contract,
    the approval they need, the history."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor, viewer = staff(api, base, owner, "AgreementIsoEditor", "editor"), staff(api, base, owner, "AgreementIsoViewer", "viewer")
    stranger = account(api, "ElsewhereAgreements")
    client = next(iter(a["clients"]))
    path, brief, listed = with_agreement_line(api, base, owner, editor, alice, client)
    mine = path + f"/{brief['id']}"
    lines = mine + "/agreements"
    row = create(api, lines, editor, agreement(listed))
    url = lines + "/" + row["id"]

    def writes(headers, approval=True):
        """A line, a revision, a contract step and, when asked, an approval, sent one after the other with the headers given."""
        requests = [lambda: api.post(lines, headers=headers, json=agreement(listed)),
                    lambda: api.post(url + "/revisions", headers=headers, json=line_revision(row, fee_amount="15000000")),
                    lambda: api.put(url + "/contract", headers=headers, json=contract(row, "sent_outside")),
                    lambda: api.post(url + "/approvals", headers=headers, json=current(row))]
        return [request() for request in requests[:4 if approval else 3]]

    # Another tenant: every read and every write is refused twice, as for an id that exists nowhere.
    for _ in range(2):
        for response in (api.get(lines, headers=stranger["headers"]), api.get(url, headers=stranger["headers"]), *writes(stranger["headers"])):
            assert response.status_code == 404, response.text
    # A prospect id of another scope in the body of a line: 404, as for an id that exists nowhere, twice over.
    for _ in range(2):
        assert api.post(lines, headers=editor["headers"], json=agreement({"id": str(uuid4())})).status_code == 404
    # A contact of another client of this tenant: the same, twice over.
    for _ in range(2):
        for response in (api.get(lines, headers=bob["headers"]), api.get(url, headers=bob["headers"]), *writes(bob["headers"])):
            assert response.status_code == 404, response.text
    # The contact of the client reads but writes no line, no revision and no contract step; staff approve nothing.
    for _ in range(2):
        for response in (*writes(alice["headers"], approval=False), *writes(viewer["headers"])):
            assert response.status_code == 404, response.text
    assert api.get(url, headers=alice["headers"]).json()["approval"] is None
    assert [item["id"] for item in api.get(lines, headers=alice["headers"]).json()] == [row["id"]]
    assert api.get(f"/api/tenants/{stranger['tenant']}{PATH}", headers=stranger["headers"]).json() == []

    bind = bind_of()
    if bind.dialect.name != "postgresql":
        return
    tenant = owner["tenant"]
    # Reads outside the API: the contact of the other client and the owner of the other tenant see no row; the editor and the
    # contact of the client do.
    for hidden in (bob, stranger):
        with Session(bind) as db:
            set_context(db, actor=hidden["id"], tenant=tenant)
            sign_actor(db, hidden["id"])
            assert db.execute(text("SELECT id FROM influence_agreements")).all() == []
            assert db.execute(text("SELECT id FROM influence_agreement_approvals")).all() == []
    for allowed in (editor, alice):
        with Session(bind) as db:
            set_context(db, actor=allowed["id"], tenant=tenant)
            sign_actor(db, allowed["id"])
            assert [r[0] for r in db.execute(text("SELECT id FROM influence_agreements WHERE id=:id"), {"id": row["id"]}).all()] == [row["id"]]

    ins = """INSERT INTO influence_agreements (id, tenant_id, brief_id, prospect_id, author_id, current_revision, contract, request_key, request_digest, created_at, updated_at)
             VALUES (:id, :t, :b, :p, :u, 1, 'drafted', :k, :d, clock_timestamp(), clock_timestamp())"""
    rev = """INSERT INTO influence_agreement_revisions (id, tenant_id, agreement_id, revision, consent_form, consent_digest, fee_amount, fee_currency, fee_unit, digest, author_id, created_at)
             VALUES (:id, :t, :a, :r, 'Raw consent form', :cd, '10000000', 'VND', 'per post', :dg, :u, clock_timestamp())"""
    ok = """INSERT INTO influence_agreement_approvals (id, tenant_id, agreement_id, revision, digest, approver_id, created_at)
            VALUES (:id, :t, :a, :r, :dg, :u, clock_timestamp())"""
    pointer = "UPDATE influence_agreements SET current_revision=current_revision+{step}, updated_at=clock_timestamp() WHERE id=:a"
    moving = "UPDATE influence_agreements SET contract='{which}', updated_at=clock_timestamp() WHERE id=:a"

    def born(who, prospect=listed["id"]):
        return {"id": str(uuid4()), "t": tenant, "b": brief["id"], "p": prospect, "u": who["id"], "k": f"raw-{uuid4().hex}", "d": uuid4().hex + uuid4().hex}

    def revision(line, number, who=editor):
        return {"id": str(uuid4()), "t": tenant, "a": line, "r": number, "cd": FORM_DIGEST, "dg": uuid4().hex + uuid4().hex, "u": who["id"]}

    # Control: an editor writes a line on a prospect of a handed-over brief in raw SQL, with its first revision. The line alone
    # is refused for a client contact, for the owner of another tenant, for another revision than the first, for a contract that
    # is not drafted and on a prospect of another brief; on a prospect of another brief of this tenant it is written.
    line = born(editor)
    assert raw_sequence(bind, editor, tenant, [(ins, line), (rev, revision(line["id"], 1))]) is None
    assert raw_sqlstate(bind, alice, tenant, ins, line | {"id": str(uuid4()), "u": alice["id"]}) == "42501"
    assert raw_sqlstate(bind, stranger, tenant, ins, line | {"id": str(uuid4()), "u": stranger["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins.replace("1, 'drafted'", "2, 'drafted'"), born(editor)) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins.replace("1, 'drafted'", "1, 'signed'"), born(editor)) == "42501"
    _, other = handed(api, base, owner, editor, alice, client)
    foreign = create(api, path + f"/{other['id']}/prospects", editor, prospect(name="Minh"))
    assert raw_sqlstate(bind, editor, tenant, ins, born(editor, foreign["id"])) == "42501"
    elsewhere = born(editor, foreign["id"]) | {"b": other["id"]}
    assert raw_sequence(bind, editor, tenant, [(ins, elsewhere), (rev, revision(elsewhere["id"], 1))]) is None
    # A revision is written by staff as the next number of the line, or as its first one by the author of the line; a signed
    # line takes none; history takes inserts only.
    own = create(api, lines, editor, agreement(listed))
    second = revision(own["id"], 2)
    assert raw_sqlstate(bind, editor, tenant, rev, second) is None
    assert raw_sqlstate(bind, alice, tenant, rev, second | {"id": str(uuid4()), "u": alice["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, rev, second | {"id": str(uuid4()), "r": 5}) == "42501"
    assert raw_sqlstate(bind, owner, tenant, rev, second | {"id": str(uuid4()), "r": 1, "u": owner["id"]}) == "42501"
    sealed = create(api, lines, editor, agreement(listed))
    sealed = signed_through(api, editor, alice, lines + "/" + sealed["id"], sealed)
    assert raw_sequence(bind, editor, tenant, [(rev, revision(sealed["id"], 2)), (pointer.format(step=1), {"a": sealed["id"]})]) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_agreement_revisions SET fee_amount='1' WHERE agreement_id=:a", {"a": own["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "DELETE FROM influence_agreement_revisions WHERE agreement_id=:a", {"a": own["id"]}) == "42501"
    # The pointer moves one step at a time, to a revision that stands on record and was written by the staff member who moves
    # it; a change changes something; the fixed columns stay; nothing is removed.
    assert raw_sequence(bind, editor, tenant, [(rev, second), (pointer.format(step=2), {"a": own["id"]})]) == "55000"
    assert raw_sequence(bind, editor, tenant, [(rev, second), (pointer.format(step=1), {"a": own["id"]})]) is None
    assert raw_sequence(bind, editor, tenant, [(rev, second), (pointer.format(step=1), {"a": own["id"]}), (pointer.format(step=1), {"a": own["id"]})]) == "42501"
    assert raw_sqlstate(bind, editor, tenant, pointer.format(step=1), {"a": own["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_agreements SET updated_at=clock_timestamp() WHERE id=:a", {"a": own["id"]}) == "55000"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_agreements SET prospect_id=:p WHERE id=:a", {"a": own["id"], "p": foreign["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "DELETE FROM influence_agreements WHERE id=:a", {"a": own["id"]}) == "42501"
    # The contract goes drafted, then sent outside, then signed; signed only on a line the client approved at its current revision.
    plain = create(api, lines, editor, agreement(listed))
    assert raw_sqlstate(bind, editor, tenant, moving.format(which="signed"), {"a": plain["id"]}) == "42501"
    # The update policy of a line is for staff: the step by a client contact matches no row, which the database answers with
    # no error and no row changed; the same step by an editor changes one row.
    assert raw_update(bind, alice, tenant, moving.format(which="sent_outside"), {"a": plain["id"]}) == (None, 0)
    assert raw_update(bind, editor, tenant, moving.format(which="sent_outside"), {"a": plain["id"]}) == (None, 1)
    assert raw_sqlstate(bind, editor, tenant, moving.format(which="sent_outside"), {"a": plain["id"]}) is None
    ready = create(api, lines, editor, agreement(listed))
    create(api, lines + "/" + ready["id"] + "/approvals", alice, current(ready))
    assert api.put(lines + "/" + ready["id"] + "/contract", headers=editor["headers"], json=contract(ready, "sent_outside")).status_code == 200
    stale = create(api, lines, editor, agreement(listed))
    create(api, lines + "/" + stale["id"] + "/approvals", alice, current(stale))
    stale = create(api, lines + "/" + stale["id"] + "/revisions", editor, line_revision(stale, fee_amount="15000000"))
    assert api.put(lines + "/" + stale["id"] + "/contract", headers=editor["headers"], json=contract(stale, "sent_outside")).status_code == 200
    # The controls name lines sent outside: `ready` carries the approval of its current revision, `stale` only that of the revision before.
    assert raw_sqlstate(bind, editor, tenant, moving.format(which="signed"), {"a": ready["id"]}) is None
    assert raw_sqlstate(bind, editor, tenant, moving.format(which="signed"), {"a": stale["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, moving.format(which="sent_outside"), {"a": sealed["id"]}) == "42501"
    # An approval names the revision that is current with its digest; it comes from the contact of the client of the brief, on a
    # line that is not signed; one approval per revision.
    late = create(api, lines, editor, agreement(listed))
    good = {"id": str(uuid4()), "t": tenant, "a": late["id"], "r": 1, "dg": late["digest"], "u": alice["id"]}
    assert raw_sqlstate(bind, alice, tenant, ok, good) is None
    assert raw_sqlstate(bind, editor, tenant, ok, good | {"id": str(uuid4()), "u": editor["id"]}) == "42501"
    assert raw_sqlstate(bind, bob, tenant, ok, good | {"id": str(uuid4()), "u": bob["id"]}) == "42501"
    assert raw_sqlstate(bind, alice, tenant, ok, good | {"id": str(uuid4()), "dg": uuid4().hex + uuid4().hex}) == "42501"
    assert raw_sqlstate(bind, alice, tenant, ok, good | {"id": str(uuid4()), "r": 2}) == "42501"
    assert raw_sqlstate(bind, alice, tenant, ok, good | {"id": str(uuid4()), "a": stale["id"], "r": 1, "dg": stale["revisions"][0]["digest"]}) == "42501"
    assert raw_sqlstate(bind, alice, tenant, ok, good | {"id": str(uuid4()), "a": sealed["id"], "dg": sealed["digest"]}) == "42501"
    # One approval per revision: `ready` carries the approval of its current revision, written through the API.
    assert raw_sqlstate(bind, alice, tenant, ok, good | {"id": str(uuid4()), "a": ready["id"], "dg": ready["digest"]}) == "23505"
    assert raw_sqlstate(bind, alice, tenant, "UPDATE influence_agreement_approvals SET digest=:dg WHERE agreement_id=:a",
                        {"a": ready["id"], "dg": uuid4().hex + uuid4().hex}) == "42501"
    assert raw_sqlstate(bind, alice, tenant, "DELETE FROM influence_agreement_approvals WHERE agreement_id=:a", {"a": ready["id"]}) == "42501"


def test_every_staff_write_on_an_agreement_leaves_one_audit_event_and_a_client_approval_leaves_none(api, agency):
    """Each write by a staff member on an agreement line leaves one audit event that names the brief and the actor: adding the
    line, writing a revision and recording a step of the contract. A request sent again and a refused request leave none; the
    approval of the client leaves none."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "AgreementAuditEditor", "editor")
    path, brief, listed = with_agreement_line(api, base, owner, editor, alice, next(iter(a["clients"])))
    before = audit_of(brief["id"])
    mine = path + f"/{brief['id']}/agreements"
    body = agreement(listed)
    row = create(api, mine, editor, body)
    url = mine + "/" + row["id"]
    events = [("influence.agreement_added", editor["id"])]
    assert audit_of(brief["id"]) == sorted(before + events)
    # The same request sent again gives the same line and leaves no event; a refused request leaves none.
    assert create(api, mine, editor, body)["id"] == row["id"]
    refused(api.post(mine, headers=editor["headers"], json=body | {"fee_unit": "per event"}), 409, "request key")
    refused(api.put(url + "/contract", headers=editor["headers"], json=contract(row, "sent_outside") | {"expected_revision": 2}), 409, "changed since")
    refused(api.put(url + "/contract", headers=editor["headers"], json=contract(row, "signed")), 409, "then to signed")
    assert audit_of(brief["id"]) == sorted(before + events)
    # The approval of the client leaves no event.
    create(api, url + "/approvals", alice, current(row))
    create(api, url + "/approvals", alice, current(row))
    assert audit_of(brief["id"]) == sorted(before + events)
    # A step of the contract leaves one event; the same step again is refused and leaves none.
    events.append(("influence.agreement_contract", owner["id"]))
    assert api.put(url + "/contract", headers=owner["headers"], json=contract(row, "sent_outside")).status_code == 200
    assert audit_of(brief["id"]) == sorted(before + events)
    refused(api.put(url + "/contract", headers=owner["headers"], json=contract(row, "sent_outside")), 422, "already")
    assert audit_of(brief["id"]) == sorted(before + events)
    # A revision leaves one event.
    events.append(("influence.agreement_revised", editor["id"]))
    assert api.post(url + "/revisions", headers=editor["headers"], json=line_revision(row, fee_amount="15000000")).status_code == 201
    assert audit_of(brief["id"]) == sorted(before + events)


def test_rival_writes_reach_every_refusal_of_the_agreement_paths_and_the_sqlite_guards_hold(api, agency, monkeypatch):
    """On PostgreSQL a rival write lands between the read and the write of each refusal branch: four branches (adding a line,
    writing a revision, approving, recording a step), each reached and answering 409 with the text of its branch. On SQLite the
    same branches are reached by a failure injected at the flush, with the same texts, and the guards of the three tables are
    read directly."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "AgreementRaceEditor", "editor")
    client = next(iter(a["clients"]))
    path, brief, listed = with_agreement_line(api, base, owner, editor, alice, client)
    mine = path + f"/{brief['id']}/agreements"
    bind, tenant = bind_of(), owner["tenant"]

    ins = """INSERT INTO influence_agreements (id, tenant_id, brief_id, prospect_id, author_id, current_revision, contract, request_key, request_digest, created_at, updated_at)
             VALUES (:id, :t, :b, :p, :u, 1, 'drafted', :k, :d, clock_timestamp(), clock_timestamp())"""
    rev = """INSERT INTO influence_agreement_revisions (id, tenant_id, agreement_id, revision, consent_form, consent_digest, fee_amount, fee_currency, fee_unit, digest, author_id, created_at)
             VALUES (:id, :t, :a, :r, 'Rival consent form', :cd, '10000000', 'VND', 'per post', :dg, :u, clock_timestamp())"""
    step = rev + ";;UPDATE influence_agreements SET current_revision=current_revision+1, updated_at=clock_timestamp() WHERE id=:a"
    ok = """INSERT INTO influence_agreement_approvals (id, tenant_id, agreement_id, revision, digest, approver_id, created_at)
            VALUES (:id, :t, :a, :r, :dg, :u, clock_timestamp())"""

    def rival(who, statement, names):
        return rival_of(bind, who, tenant, statement, names)

    def race(line, **changes):
        return {"id": str(uuid4()), "t": tenant, "a": line["id"], "r": line["current_revision"] + 1, "cd": FORM_DIGEST, "dg": uuid4().hex + uuid4().hex, "u": editor["id"]} | changes

    if bind.dialect.name == "postgresql":
        # 1. The same request key arrives first from a rival: the line is already recorded.
        body = agreement(listed)
        same_key = {"id": str(uuid4()), "t": tenant, "b": brief["id"], "p": listed["id"], "u": editor["id"], "k": body["request_key"], "d": uuid4().hex + uuid4().hex}
        refused(with_rival(monkeypatch, rival(editor, ins, same_key), lambda: api.post(mine, headers=editor["headers"], json=body)), 409, "already recorded")
        # 2. A rival writes the next revision number without moving the pointer: the revision number is taken.
        row = create(api, mine, editor, agreement(listed))
        url = mine + "/" + row["id"]
        refused(with_rival(monkeypatch, rival(editor, rev, race(row)), lambda: api.post(url + "/revisions", headers=editor["headers"], json=line_revision(row, fee_amount="15000000"))),
                409, "already changed")
        # 3. A rival adds the next revision before the revision of the editor: the pointer moved.
        fresh = create(api, mine, editor, agreement(listed))
        url = mine + "/" + fresh["id"]
        refused(with_rival(monkeypatch, rival(editor, step, race(fresh)), lambda: api.post(url + "/revisions", headers=editor["headers"], json=line_revision(fresh, fee_amount="15000000"))),
                409, "changed since it was read")
        # 4. A rival approval of the same revision, by the same contact in a session of its own: one approval per revision.
        clean = create(api, mine, editor, agreement(listed))
        url = mine + "/" + clean["id"]
        approval = {"id": str(uuid4()), "t": tenant, "a": clean["id"], "r": 1, "dg": clean["digest"], "u": alice["id"]}
        refused(with_rival(monkeypatch, rival(alice, ok, approval), lambda: api.post(url + "/approvals", headers=alice["headers"], json=current(clean))), 409, "already approved")
        # 5. The line gains a revision between the read of the contact and their approval: the revision approved is no longer current.
        row = create(api, mine, editor, agreement(listed))
        url = mine + "/" + row["id"]
        refused(with_rival(monkeypatch, rival(editor, step, race(row)), lambda: api.post(url + "/approvals", headers=alice["headers"], json=current(row))), 409, "changed between the read")
        # 6. The line gains a revision between the read of the editor and the step that signs: the approval no longer names the
        # revision that is current, and the database itself refuses signed.
        row = create(api, mine, editor, agreement(listed))
        url = mine + "/" + row["id"]
        create(api, url + "/approvals", alice, current(row))
        assert api.put(url + "/contract", headers=editor["headers"], json=contract(row, "sent_outside")).status_code == 200
        refused(with_rival(monkeypatch, rival(editor, step, race(row)), lambda: api.put(url + "/contract", headers=editor["headers"], json=contract(row, "signed"))), 409, "changed between the read")
        standing = api.get(url, headers=editor["headers"]).json()
        assert (standing["contract"], standing["current_revision"], standing["approval"], standing["approvals"][0]["counts"]) == ("sent_outside", 2, None, False)
    else:
        # The refusal branches, each reached once by a failure injected at the flush.
        dup, guard = (lambda: IntegrityError("ins", {}, Exception("dup"))), (lambda: DBAPIError("upd", {}, Exception("step")))

        def refused_by(exc_factory, call, word):
            refused(with_flush_error(exc_factory, call), 409, word)

        refused_by(dup, lambda: api.post(mine, headers=editor["headers"], json=agreement(listed)), "already recorded")
        row = create(api, mine, editor, agreement(listed))
        url = mine + "/" + row["id"]
        refused_by(dup, lambda: api.post(url + "/revisions", headers=editor["headers"], json=line_revision(row, fee_amount="15000000")), "already changed")
        refused_by(guard, lambda: api.post(url + "/revisions", headers=editor["headers"], json=line_revision(row, fee_amount="15000000")), "changed since it was read")
        refused_by(dup, lambda: api.post(url + "/approvals", headers=alice["headers"], json=current(row)), "already approved")
        refused_by(guard, lambda: api.post(url + "/approvals", headers=alice["headers"], json=current(row)), "changed between the read")
        refused_by(guard, lambda: api.put(url + "/contract", headers=editor["headers"], json=contract(row, "sent_outside")), "changed between the read")
        # The refusals wrote nothing: the line added by the editor is the only event about an agreement.
        assert [event for event in audit_of(brief["id"]) if event[0].startswith("influence.agreement_")] == [("influence.agreement_added", editor["id"])]
        # The approval is written through the API, so that it stands on record.
        create(api, url + "/approvals", alice, current(row))
        # A second line, revised after the approval of its first revision; a third, signed through the API.
        stale = create(api, mine, editor, agreement(listed))
        create(api, mine + "/" + stale["id"] + "/approvals", alice, current(stale))
        stale = create(api, mine + "/" + stale["id"] + "/revisions", editor, line_revision(stale, fee_amount="15000000"))
        sealed = create(api, mine, editor, agreement(listed))
        sealed = signed_through(api, editor, alice, mine + "/" + sealed["id"], sealed)
        _, other = handed(api, base, owner, editor, alice, client)
        foreign = create(api, path + f"/{other['id']}/prospects", editor, prospect(name="Minh"))

        def run(*statements):
            """One transaction of raw statements; True when the database refused it."""
            try:
                with Session(bind) as s, s.begin():
                    for statement, values in statements:
                        s.execute(text(statement), values)
            except DBAPIError:
                return True
            return False

        def fresh(**changes):
            return {"id": str(uuid4()), "t": tenant, "b": brief["id"], "p": listed["id"], "u": editor["id"], "k": f"raw-{uuid4().hex}", "d": uuid4().hex + uuid4().hex} | changes

        def revision(line, number):
            return {"id": str(uuid4()), "t": tenant, "a": line, "r": number, "cd": FORM_DIGEST, "dg": uuid4().hex + uuid4().hex, "u": editor["id"]}

        def approval(line, number, digest):
            return {"id": str(uuid4()), "t": tenant, "a": line, "r": number, "dg": digest, "u": alice["id"]}

        line = ("INSERT INTO influence_agreements (id, tenant_id, brief_id, prospect_id, author_id, current_revision, contract, request_key, request_digest, created_at, updated_at) "
                "VALUES (:id, :t, :b, :p, :u, {r}, '{c}', :k, :d, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)")
        revision_sql = ("INSERT INTO influence_agreement_revisions (id, tenant_id, agreement_id, revision, consent_form, consent_digest, fee_amount, fee_currency, fee_unit, digest, author_id, created_at) "
                        "VALUES (:id, :t, :a, :r, 'Raw consent form', :cd, '10000000', 'VND', 'per post', :dg, :u, CURRENT_TIMESTAMP)")
        approval_sql = ("INSERT INTO influence_agreement_approvals (id, tenant_id, agreement_id, revision, digest, approver_id, created_at) "
                        "VALUES (:id, :t, :a, :r, :dg, :u, CURRENT_TIMESTAMP)")
        pointer = "UPDATE influence_agreements SET current_revision=current_revision+{step}, updated_at=CURRENT_TIMESTAMP WHERE id=:a"
        moving = "UPDATE influence_agreements SET contract='{which}', updated_at=CURRENT_TIMESTAMP WHERE id=:a"
        # Control: a line with its first revision is accepted, on a prospect of another brief of this tenant too.
        born = fresh()
        elsewhere = fresh(p=foreign["id"], b=other["id"])
        assert not run((line.format(r=1, c="drafted"), born), (revision_sql, revision(born["id"], 1)))
        assert not run((line.format(r=1, c="drafted"), elsewhere), (revision_sql, revision(elsewhere["id"], 1)))
        # The guards of the lines: born at the first revision and drafted, on a prospect of a brief that was handed over; the
        # fixed columns; the pointer, one step at a time, to a revision on record, before the contract is signed; nothing removed.
        assert run((line.format(r=2, c="drafted"), fresh()))
        assert run((line.format(r=1, c="signed"), fresh()))
        assert run((line.format(r=1, c="drafted"), fresh(b=other["id"])))
        assert run(("UPDATE influence_agreements SET prospect_id=:p, updated_at=CURRENT_TIMESTAMP WHERE id=:a", {"a": row["id"], "p": foreign["id"]}))
        assert run(("UPDATE influence_agreements SET updated_at=CURRENT_TIMESTAMP WHERE id=:a", {"a": row["id"]}))
        assert run((pointer.format(step=2), {"a": row["id"]}))
        assert run((pointer.format(step=1), {"a": row["id"]}))
        assert run((revision_sql, revision(sealed["id"], 2)), (pointer.format(step=1), {"a": sealed["id"]}))
        # Control: the next revision with its pointer; on record the line is at its second revision.
        plain = create(api, mine, editor, agreement(listed))
        assert not run((revision_sql, revision(plain["id"], 2)), (pointer.format(step=1), {"a": plain["id"]}))
        assert api.get(mine + "/" + plain["id"], headers=editor["headers"]).json()["current_revision"] == 2
        # The contract goes drafted, then sent outside, then signed; signed only on a line the client approved at its current revision.
        late = create(api, mine, editor, agreement(listed))
        assert run((moving.format(which="signed"), {"a": late["id"]}))
        assert run((moving.format(which="signed"), {"a": row["id"]}))
        assert run((moving.format(which="sent_outside"), {"a": sealed["id"]}))
        assert api.put(mine + "/" + stale["id"] + "/contract", headers=editor["headers"], json=contract(stale, "sent_outside")).status_code == 200
        assert run((moving.format(which="signed"), {"a": stale["id"]}))
        # Control: sent outside, then signed, on a line the client approved at its current revision.
        assert not run((moving.format(which="sent_outside"), {"a": row["id"]}), (moving.format(which="signed"), {"a": row["id"]}))
        assert api.get(url, headers=editor["headers"]).json()["contract"] == "signed"
        # An approval names the revision that is current with its digest, on a line that is not signed.
        assert run((approval_sql, approval(late["id"], 2, late["digest"])))
        assert run((approval_sql, approval(late["id"], 1, stale["revisions"][1]["digest"])))
        assert run((approval_sql, approval(stale["id"], 1, stale["revisions"][0]["digest"])))
        assert run((approval_sql, approval(sealed["id"], 1, sealed["digest"])))
        # Control: the current revision of a line that was not approved yet is approved.
        assert not run((approval_sql, approval(late["id"], 1, late["digest"])))
        assert api.get(mine + "/" + late["id"], headers=editor["headers"]).json()["approval"]["by"] == alice["id"]
        # Revisions: the first one or the next number; history takes inserts only, on both tables; a line is never removed.
        assert run((revision_sql, revision(late["id"], 5)))
        assert not run((revision_sql, revision(late["id"], 2)))
        assert run(("UPDATE influence_agreement_revisions SET fee_amount='1' WHERE agreement_id=:a", {"a": late["id"]}))
        assert run(("DELETE FROM influence_agreement_revisions WHERE agreement_id=:a", {"a": late["id"]}))
        assert run(("UPDATE influence_agreement_approvals SET digest=:dg WHERE agreement_id=:a", {"a": row["id"], "dg": uuid4().hex + uuid4().hex}))
        assert run(("DELETE FROM influence_agreement_approvals WHERE agreement_id=:a", {"a": row["id"]}))
        assert run(("DELETE FROM influence_agreements WHERE id=:a", {"a": late["id"]}))


# --- Part four: event tasks ---------------------------------------------------------------------------------------------------------
def event_task(**changes):
    """The body of a new event task: a title, a deadline that carries its UTC offset, and the staff member in charge."""
    return {"title": "Book the venue", "deadline": "2027-03-01T10:00:00+07:00", "request_key": key("task")} | changes


def test_an_event_task_is_overdue_only_as_read_and_the_client_only_reads(api, agency, monkeypatch):
    """The journey of part four: staff add three tasks, each with a deadline that carries its offset and a staff member in
    charge; two are finished, one of them after a change of the staff member in charge; the third reads as overdue once its
    deadline has passed, and that is computed at the read (nothing stores it). The contact of the client reads the list and
    changes nothing."""
    import app.influence_execution as execution

    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "TaskEditor", "editor")
    helper = staff(api, base, owner, "TaskHelper", "editor")
    client = next(iter(a["clients"]))
    path, brief = handed(api, base, owner, editor, alice, client)
    mine = path + f"/{brief['id']}/tasks"
    noon = datetime(2027, 3, 1, 2, 0, tzinfo=timezone.utc)
    moment = {"now": noon}
    monkeypatch.setattr(execution, "clock", lambda db: moment["now"])
    # 1. A task starts as todo, at its first version, not overdue; the deadline comes back as the same instant.
    body = event_task(assignee_id=editor["id"])
    venue = create(api, mine, editor, body)
    url = mine + "/" + venue["id"]
    assert (venue["title"], venue["assignee_id"], venue["status"], venue["overdue"], venue["version"], venue["author_id"],
            venue["deadline"], venue["done_at"], venue["done_by"]) == ("Book the venue", editor["id"], "todo", False, 1, editor["id"], "2027-03-01T03:00:00+00:00", None, None)
    assert create(api, mine, editor, body)["id"] == venue["id"]
    refused(api.post(mine, headers=editor["headers"], json=body | {"title": "Another task"}), 409, "request key")
    # A deadline without its offset, a blank title and a short request key are not a task.
    for broken in ({"deadline": "2027-03-01T10:00:00"}, {"title": "   "}, {"request_key": "short"}):
        assert api.post(mine, headers=editor["headers"], json=event_task(assignee_id=editor["id"], **broken)).status_code == 422
    # 2. Three tasks; the list follows the deadlines. At noon nothing is overdue, not even the task due at noon.
    host = create(api, mine, editor, event_task(title="Confirm the host", deadline="2027-03-01T09:30:00+07:00", assignee_id=editor["id"]))
    backdrops = create(api, mine, editor, event_task(title="Print the backdrops", deadline="2027-03-01T09:00:00+07:00", assignee_id=editor["id"]))
    assert [(row["title"], row["deadline"], row["overdue"]) for row in api.get(mine, headers=alice["headers"]).json()] == [
        ("Print the backdrops", "2027-03-01T02:00:00+00:00", False), ("Confirm the host", "2027-03-01T02:30:00+00:00", False), ("Book the venue", "2027-03-01T03:00:00+00:00", False)]
    # 3. Two tasks are finished, the venue after a change of the staff member in charge; a finished task is fixed.
    moved = api.put(url + "/assignee", headers=editor["headers"], json={"assignee_id": helper["id"], "expected_version": 1})
    assert (moved.status_code, moved.json()["assignee_id"], moved.json()["version"]) == (200, helper["id"], 2)
    for row in (moved.json(), host):
        done = api.put(mine + f"/{row['id']}/done", headers=editor["headers"], json={"expected_version": row["version"]})
        assert (done.status_code, done.json()["status"], done.json()["overdue"], done.json()["done_by"], done.json()["done_at"], done.json()["version"]) == (
            200, "done", False, editor["id"], "2027-03-01T02:00:00+00:00", row["version"] + 1)
    refused(api.put(url + "/assignee", headers=editor["headers"], json={"assignee_id": editor["id"], "expected_version": 2}), 409, "finished")
    refused(api.put(url + "/done", headers=editor["headers"], json={"expected_version": 3}), 409, "finished")
    # 4. The third task reads as overdue once its deadline has passed: computed at the read; nothing on record says so.
    late = mine + f"/{backdrops['id']}"
    assert api.get(late, headers=alice["headers"]).json()["overdue"] is False
    moment["now"] = noon + timedelta(seconds=1)
    standing = api.get(late, headers=alice["headers"]).json()
    assert (standing["status"], standing["overdue"], standing["version"], standing["done_at"], standing["done_by"]) == ("todo", True, 1, None, None)
    assert [row["overdue"] for row in api.get(mine, headers=editor["headers"]).json()] == [True, False, False]
    # 5. A change names the version that was read; the same assignee changes nothing; the assignee is a staff member.
    refused(api.put(late + "/assignee", headers=editor["headers"], json={"assignee_id": helper["id"], "expected_version": 2}), 409, "changed since")
    refused(api.put(late + "/assignee", headers=editor["headers"], json={"assignee_id": editor["id"], "expected_version": 1}), 422, "already")
    refused(api.put(late + "/assignee", headers=editor["headers"], json={"assignee_id": alice["id"], "expected_version": 1}), 404, "not found")
    refused(api.put(late + "/done", headers=editor["headers"], json={"expected_version": 2}), 409, "changed since")
    # 6. The contact of the client reads and changes nothing, twice over; a draft brief takes no task.
    for _ in range(2):
        assert api.post(mine, headers=alice["headers"], json=event_task(assignee_id=editor["id"])).status_code == 404
        assert api.put(late + "/done", headers=alice["headers"], json={"expected_version": 1}).status_code == 404
    assert len(api.get(mine, headers=alice["headers"]).json()) == 3
    sketch = create(api, path, editor, {"client_id": client, "title": "Draft brief", "request_key": key("brief")})
    refused(api.post(path + f"/{sketch['id']}/tasks", headers=editor["headers"], json=event_task(assignee_id=editor["id"])), 409, "draft")
    assert api.get(path + f"/{sketch['id']}/tasks", headers=editor["headers"]).json() == []
    assert api.post(mine, headers=editor["headers"], json=event_task(assignee_id=alice["id"])).status_code == 404


def test_only_this_tenant_and_this_client_see_or_change_event_tasks_and_the_database_keeps_the_rules(api, agency):
    """With real records of another scope: the owner of another tenant, a contact of another client of this tenant, the
    contact of the client and staff below the role read nothing or write nothing, twice over. Outside the API the same holds
    on the database itself, with every rule read in raw SQL: who writes, the staff member in charge, the step of the version,
    the finish and its author, the history."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor, viewer = staff(api, base, owner, "TaskIsoEditor", "editor"), staff(api, base, owner, "TaskIsoViewer", "viewer")
    stranger = account(api, "ElsewhereTasks")
    client = next(iter(a["clients"]))
    path, brief = handed(api, base, owner, editor, alice, client)
    mine = path + f"/{brief['id']}/tasks"
    row = create(api, mine, editor, event_task(assignee_id=editor["id"]))
    url = mine + "/" + row["id"]

    def writes(headers):
        """A task, a change of assignee and a finish, sent one after the other with the headers given."""
        requests = [lambda: api.post(mine, headers=headers, json=event_task(assignee_id=editor["id"])),
                    lambda: api.put(url + "/assignee", headers=headers, json={"assignee_id": owner["id"], "expected_version": 1}),
                    lambda: api.put(url + "/done", headers=headers, json={"expected_version": 1})]
        return [request() for request in requests]

    # Another tenant and a contact of another client of this tenant: every read and every write is refused twice.
    for outsider in (stranger, bob):
        for _ in range(2):
            for response in (api.get(mine, headers=outsider["headers"]), api.get(url, headers=outsider["headers"]), *writes(outsider["headers"])):
                assert response.status_code == 404, response.text
    # The contact of the client reads but writes nothing; staff below the role write nothing.
    for _ in range(2):
        for response in (*writes(alice["headers"]), *writes(viewer["headers"])):
            assert response.status_code == 404, response.text
    assert [item["id"] for item in api.get(mine, headers=alice["headers"]).json()] == [row["id"]]
    assert api.get(f"/api/tenants/{stranger['tenant']}{PATH}", headers=stranger["headers"]).json() == []

    bind = bind_of()
    if bind.dialect.name != "postgresql":
        return
    tenant = owner["tenant"]
    for hidden in (bob, stranger):
        with Session(bind) as db:
            set_context(db, actor=hidden["id"], tenant=tenant)
            sign_actor(db, hidden["id"])
            assert db.execute(text("SELECT id FROM influence_event_tasks")).all() == []
    for allowed in (editor, alice):
        with Session(bind) as db:
            set_context(db, actor=allowed["id"], tenant=tenant)
            sign_actor(db, allowed["id"])
            assert [r[0] for r in db.execute(text("SELECT id FROM influence_event_tasks WHERE id=:id"), {"id": row["id"]}).all()] == [row["id"]]

    ins = """INSERT INTO influence_event_tasks (id, tenant_id, brief_id, title, assignee_id, deadline, status, done_at, done_by, author_id, version, request_key, request_digest, created_at, updated_at)
             VALUES (:id, :t, :b, 'Raw task', :a, '2027-03-01 03:00:00+00', 'todo', NULL, NULL, :u, 1, :k, :d, clock_timestamp(), clock_timestamp())"""
    moving = "UPDATE influence_event_tasks SET assignee_id={who}, version=version+{step}, updated_at=clock_timestamp() WHERE id=:id"
    finishing = "UPDATE influence_event_tasks SET status='done', done_at=clock_timestamp(), done_by={by}, version=version+1, updated_at=clock_timestamp() WHERE id=:id"

    def born(who, assignee=None, brief_id=brief["id"]):
        return {"id": str(uuid4()), "t": tenant, "b": brief_id, "a": assignee or who["id"], "u": who["id"], "k": f"raw-{uuid4().hex}", "d": uuid4().hex + uuid4().hex}

    other = staff(api, base, owner, "TaskIsoOther", "admin")
    # Control: an editor writes a task of a handed-over brief in raw SQL, with a staff member in charge. The same is refused
    # for a client contact, for the owner of another tenant, for an assignee who is not a staff member, for a task born
    # finished and for a draft brief; a blank title breaks a constraint.
    assert raw_sqlstate(bind, editor, tenant, ins, born(editor)) is None
    assert raw_sqlstate(bind, alice, tenant, ins, born(alice)) == "42501"
    assert raw_sqlstate(bind, stranger, tenant, ins, born(stranger)) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins, born(editor, assignee=alice["id"])) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins, born(editor, assignee=viewer["id"])) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins.replace("'todo', NULL, NULL", "'done', clock_timestamp(), :u"), born(editor)) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins.replace("'Raw task', :a", "'   ', :a"), born(editor)) == "23514"
    sketch = create(api, path, editor, {"client_id": client, "title": "Draft brief", "request_key": key("brief")})
    assert raw_sqlstate(bind, editor, tenant, ins, born(editor, brief_id=sketch["id"])) == "42501"
    # A change of assignee moves the version by one, to a staff member, on a task that is not finished; a change changes
    # something; the fixed columns stay; nothing is removed; a client contact matches no row.
    assert raw_sqlstate(bind, editor, tenant, moving.format(who=":a2", step=1), {"id": row["id"], "a2": other["id"]}) is None
    assert raw_sqlstate(bind, editor, tenant, moving.format(who=":a2", step=2), {"id": row["id"], "a2": other["id"]}) == "55000"
    assert raw_sqlstate(bind, editor, tenant, moving.format(who=":a2", step=1), {"id": row["id"], "a2": alice["id"]}) == "42501"
    assert raw_update(bind, alice, tenant, moving.format(who=":a2", step=1), {"id": row["id"], "a2": other["id"]}) == (None, 0)
    assert raw_update(bind, editor, tenant, moving.format(who=":a2", step=1), {"id": row["id"], "a2": other["id"]}) == (None, 1)
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_event_tasks SET updated_at=clock_timestamp() WHERE id=:id", {"id": row["id"]}) == "55000"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_event_tasks SET title='Another title' WHERE id=:id", {"id": row["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "DELETE FROM influence_event_tasks WHERE id=:id", {"id": row["id"]}) == "42501"
    # A task is finished with the time and the author of the finish; the author is the staff member who finishes it; a
    # finished task takes no change and never goes back.
    fresh = create(api, mine, editor, event_task(assignee_id=editor["id"]))
    fid = {"id": fresh["id"]}
    assert raw_sqlstate(bind, editor, tenant, finishing.format(by=":u"), fid | {"u": editor["id"]}) is None
    assert raw_sqlstate(bind, editor, tenant, finishing.format(by=":u"), fid | {"u": other["id"]}) == "55000"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_event_tasks SET status='done', version=version+1, updated_at=clock_timestamp() WHERE id=:id", fid) == "42501"
    sealed = api.put(mine + f"/{fresh['id']}/done", headers=editor["headers"], json={"expected_version": 1}).json()
    assert (sealed["status"], sealed["version"], sealed["done_by"]) == ("done", 2, editor["id"])
    assert raw_sqlstate(bind, editor, tenant, moving.format(who=":a2", step=1), fid | {"a2": other["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_event_tasks SET status='todo', done_at=NULL, done_by=NULL, version=version+1, updated_at=clock_timestamp() WHERE id=:id", fid) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_event_tasks SET done_at=done_at + interval '1 hour' WHERE id=:id", fid) == "55000"


def test_every_staff_write_on_an_event_task_leaves_one_audit_event(api, agency):
    """Each write by a staff member on an event task leaves one audit event that names the brief and the actor: adding the
    task, changing the assignee, finishing it. A request sent again and a refused request leave none; the client writes
    nothing."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "TaskAuditEditor", "editor")
    path, brief = handed(api, base, owner, editor, alice, next(iter(a["clients"])))
    before = audit_of(brief["id"])
    mine = path + f"/{brief['id']}/tasks"
    body = event_task(assignee_id=editor["id"])
    row = create(api, mine, editor, body)
    url = mine + "/" + row["id"]
    events = [("influence.task_added", editor["id"])]
    assert audit_of(brief["id"]) == sorted(before + events)
    # The same request sent again gives the same task and leaves no event; a refused request leaves none.
    assert create(api, mine, editor, body)["id"] == row["id"]
    refused(api.post(mine, headers=editor["headers"], json=body | {"title": "Another task"}), 409, "request key")
    refused(api.put(url + "/assignee", headers=editor["headers"], json={"assignee_id": editor["id"], "expected_version": 1}), 422, "already")
    assert audit_of(brief["id"]) == sorted(before + events)
    # A change of assignee leaves one event.
    events.append(("influence.task_reassigned", owner["id"]))
    assigned = api.put(url + "/assignee", headers=owner["headers"], json={"assignee_id": owner["id"], "expected_version": 1})
    assert (assigned.status_code, assigned.json().get("assignee_id"), assigned.json().get("version")) == (200, owner["id"], 2), assigned.text
    assert audit_of(brief["id"]) == sorted(before + events)
    # The finish leaves one event; finishing again is refused and leaves none.
    events.append(("influence.task_done", editor["id"]))
    finished = api.put(url + "/done", headers=editor["headers"], json={"expected_version": 2})
    assert (finished.status_code, finished.json().get("status"), finished.json().get("version")) == (200, "done", 3), finished.text
    assert audit_of(brief["id"]) == sorted(before + events)
    refused(api.put(url + "/done", headers=editor["headers"], json={"expected_version": 3}), 409, "finished")
    assert audit_of(brief["id"]) == sorted(before + events)


def test_rival_writes_reach_every_refusal_of_the_event_task_paths_and_the_sqlite_guards_hold(api, agency, monkeypatch):
    """On PostgreSQL a rival write lands between the read and the write of each refusal branch: three branches (adding a
    task, changing the assignee, finishing), each reached and answering 409 with the text of its branch. On SQLite the same
    branches are reached by a failure injected at the flush, with the same texts, and the guards of the table are read directly."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "TaskRaceEditor", "editor")
    helper = staff(api, base, owner, "TaskRaceHelper", "editor")
    viewer = staff(api, base, owner, "TaskRaceViewer", "viewer")
    client = next(iter(a["clients"]))
    path, brief = handed(api, base, owner, editor, alice, client)
    mine = path + f"/{brief['id']}/tasks"
    bind, tenant = bind_of(), owner["tenant"]

    ins = """INSERT INTO influence_event_tasks (id, tenant_id, brief_id, title, assignee_id, deadline, status, author_id, version, request_key, request_digest, created_at, updated_at)
             VALUES (:id, :t, :b, 'Rival task', :a, '2027-03-01 03:00:00+00', 'todo', :u, 1, :k, :d, clock_timestamp(), clock_timestamp())"""
    moving = "UPDATE influence_event_tasks SET assignee_id=:a, version=version+1, updated_at=clock_timestamp() WHERE id=:id"
    finishing = "UPDATE influence_event_tasks SET status='done', done_at=clock_timestamp(), done_by=:u, version=version+1, updated_at=clock_timestamp() WHERE id=:id"

    def rival(who, statement, names):
        return rival_of(bind, who, tenant, statement, names)

    if bind.dialect.name == "postgresql":
        # 1. The same request key arrives first from a rival: the task is already recorded.
        body = event_task(assignee_id=editor["id"])
        same_key = {"id": str(uuid4()), "t": tenant, "b": brief["id"], "a": editor["id"], "u": editor["id"], "k": body["request_key"], "d": uuid4().hex + uuid4().hex}
        refused(with_rival(monkeypatch, rival(editor, ins, same_key), lambda: api.post(mine, headers=editor["headers"], json=body)), 409, "already recorded")
        # 2. A rival changes the assignee between the read of the editor and their change: the version moved.
        row = create(api, mine, editor, event_task(assignee_id=editor["id"]))
        url = mine + "/" + row["id"]
        refused(with_rival(monkeypatch, rival(owner, moving, {"id": row["id"], "a": owner["id"]}),
                           lambda: api.put(url + "/assignee", headers=editor["headers"], json={"assignee_id": helper["id"], "expected_version": 1})), 409, "changed between the read")
        assert api.get(url, headers=editor["headers"]).json()["assignee_id"] == owner["id"]
        # 3. A rival finishes the task between the read of the editor and their finish: the task is already finished.
        row = create(api, mine, editor, event_task(assignee_id=editor["id"]))
        url = mine + "/" + row["id"]
        refused(with_rival(monkeypatch, rival(owner, finishing, {"id": row["id"], "u": owner["id"]}),
                           lambda: api.put(url + "/done", headers=editor["headers"], json={"expected_version": 1})), 409, "changed between the read")
        standing = api.get(url, headers=editor["headers"]).json()
        assert (standing["status"], standing["version"], standing["done_by"]) == ("done", 2, owner["id"])
    else:
        # The refusal branches, each reached once by a failure injected at the flush.
        dup, guard = (lambda: IntegrityError("ins", {}, Exception("dup"))), (lambda: DBAPIError("upd", {}, Exception("step")))

        def refused_by(exc_factory, call, word):
            refused(with_flush_error(exc_factory, call), 409, word)

        refused_by(dup, lambda: api.post(mine, headers=editor["headers"], json=event_task(assignee_id=editor["id"])), "already recorded")
        row = create(api, mine, editor, event_task(assignee_id=editor["id"]))
        url = mine + "/" + row["id"]
        refused_by(guard, lambda: api.put(url + "/assignee", headers=editor["headers"], json={"assignee_id": helper["id"], "expected_version": 1}), "changed between the read")
        refused_by(guard, lambda: api.put(url + "/done", headers=editor["headers"], json={"expected_version": 1}), "changed between the read")
        # The refusals wrote nothing: the task added by the editor is the only event about a task.
        assert [event for event in audit_of(brief["id"]) if event[0].startswith("influence.task_")] == [("influence.task_added", editor["id"])]
        sketch = create(api, path, editor, {"client_id": client, "title": "Draft brief", "request_key": key("brief")})
        sealed = create(api, mine, editor, event_task(title="Already finished", assignee_id=editor["id"]))
        sealed = api.put(mine + f"/{sealed['id']}/done", headers=editor["headers"], json={"expected_version": 1}).json()

        messages = []

        def run(*statements):
            """One transaction of raw statements; True when the database refused it (the message is kept for the assertion)."""
            try:
                with Session(bind) as s, s.begin():
                    for statement, values in statements:
                        s.execute(text(statement), values)
            except DBAPIError as error:
                messages.append(str(error.orig))
                return True
            return False

        def fresh(**changes):
            return {"id": str(uuid4()), "t": tenant, "b": brief["id"], "a": editor["id"], "u": editor["id"], "k": f"raw-{uuid4().hex}", "d": uuid4().hex + uuid4().hex} | changes

        line = ("INSERT INTO influence_event_tasks (id, tenant_id, brief_id, title, assignee_id, deadline, status, author_id, version, request_key, request_digest, created_at, updated_at) "
                "VALUES (:id, :t, :b, 'Raw task', :a, '2027-03-01 03:00:00', '{status}', :u, {version}, :k, :d, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)")
        moving = "UPDATE influence_event_tasks SET assignee_id={who}, version=version+{step}, updated_at=CURRENT_TIMESTAMP WHERE id=:id"
        # Control: a task is born todo, at its first version, with a staff member in charge, on a brief that was handed over.
        assert not run((line.format(status="todo", version=1), fresh())), messages[-1:]
        # The guards of the tasks: how a task is born, the fixed columns, a change changes something, the version moves by one.
        assert run((line.format(status="done", version=1), fresh()))
        assert run((line.format(status="todo", version=2), fresh()))
        assert run((line.format(status="todo", version=1), fresh(a=alice["id"])))
        assert run((line.format(status="todo", version=1), fresh(a=viewer["id"])))
        assert run((line.format(status="todo", version=1), fresh(b=sketch["id"])))
        assert run(("UPDATE influence_event_tasks SET title='Another title', updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]}))
        assert run(("UPDATE influence_event_tasks SET updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]}))
        assert run((moving.format(who=":a", step=2), {"id": row["id"], "a": helper["id"]}))
        assert run((moving.format(who=":a", step=1), {"id": row["id"], "a": alice["id"]}))
        # Control: the assignee changes to a staff member and the version moves by one, on record.
        assert not run((moving.format(who=":a", step=1), {"id": row["id"], "a": helper["id"]})), messages[-1:]
        assert api.get(url, headers=editor["headers"]).json()["version"] == 2
        # The finish: with its time and its author together, once, never back; a finished task takes no change.
        finishing = "UPDATE influence_event_tasks SET status='done'{time}, version=version+{step}, updated_at=CURRENT_TIMESTAMP WHERE id=:id"
        assert run((finishing.format(time="", step=1), {"id": row["id"]}))
        assert run((finishing.format(time=", done_at=CURRENT_TIMESTAMP", step=1), {"id": row["id"]}))
        assert run((finishing.format(time=", done_at=CURRENT_TIMESTAMP, done_by=:u", step=2), {"id": row["id"], "u": editor["id"]}))
        assert not run((finishing.format(time=", done_at=CURRENT_TIMESTAMP, done_by=:u", step=1), {"id": row["id"], "u": editor["id"]})), messages[-1:]
        assert api.get(url, headers=editor["headers"]).json()["status"] == "done"
        assert run((moving.format(who=":a", step=1), {"id": row["id"], "a": helper["id"]}))
        assert run(("UPDATE influence_event_tasks SET status='todo', done_at=NULL, done_by=NULL, version=version+1, updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]}))
        assert run(("UPDATE influence_event_tasks SET done_at=CURRENT_TIMESTAMP, updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]}))
        assert run(("DELETE FROM influence_event_tasks WHERE id=:id", {"id": sealed["id"]}))


# --- Part five: outcomes -------------------------------------------------------------------------------------------------------------
RECEIPT = "ab" * 32
COUNTS = ("reach", "views", "interactions", "reposts")


def outcome(**changes):
    """The body of a declared outcome: where and when it was posted, the declared figures, and the source of the figures with
    its date. The prospect or the draft it is about is named by the caller; every value is synthetic."""
    body = {"post_address": "https://post.example/spring-launch-1", "posted_on": "2027-03-02", "reach": 12000, "views": 5400, "interactions": 310, "reposts": 12,
            "source": "Analytics export of the platform, synthetic", "source_date": "2027-03-09", "request_key": key("outcome")}
    return body | changes


def receipt(row, digest=RECEIPT):
    return {"receipt_digest": digest, "expected_version": row["version"]}


def totals(**changes):
    return {"count": 0, "reach": 0, "views": 0, "interactions": 0, "reposts": 0} | changes


def test_outcomes_are_summed_when_read_and_reconciled_only_with_a_receipt_digest(api, agency, monkeypatch):
    """The journey of part five: staff declare two outcomes with a source and its date, one about a prospect and one about a
    draft; the summary computed at the read holds the right totals; a missing source or date answers 422; with the digest of a
    receipt an outcome becomes reconciled and moves from the declared totals to the reconciled ones. The client only reads."""
    import app.influence_execution as execution

    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "MeasureEditor", "editor")
    client = next(iter(a["clients"]))
    path, brief = handed(api, base, owner, editor, alice, client)
    root = path + f"/{brief['id']}"
    mine = root + "/outcomes"
    kol = create(api, root + "/prospects", editor, prospect())
    letter = create(api, root + "/drafts", editor, draft())
    noon = datetime(2027, 3, 10, 9, 0, tzinfo=timezone.utc)
    moment = {"now": noon}
    monkeypatch.setattr(execution, "clock", lambda db: moment["now"])
    # 1. An outcome starts declared, at its first version, without a receipt; the figures and the dates come back as sent.
    first_body = outcome(prospect_id=kol["id"])
    first = create(api, mine, editor, first_body)
    url = mine + "/" + first["id"]
    assert (first["prospect_id"], first["draft_id"], first["post_address"], first["posted_on"], first["source"], first["source_date"], first["status"],
            first["receipt_digest"], first["reconciled_at"], first["reconciled_by"], first["version"], first["author_id"]) == (
        kol["id"], None, "https://post.example/spring-launch-1", "2027-03-02", "Analytics export of the platform, synthetic", "2027-03-09", "declared", None, None, None, 1, editor["id"])
    assert [first[count] for count in COUNTS] == [12000, 5400, 310, 12]
    assert create(api, mine, editor, first_body)["id"] == first["id"]
    refused(api.post(mine, headers=editor["headers"], json=first_body | {"reach": 1}), 409, "request key")
    # A second outcome, about a draft, with other figures.
    second = create(api, mine, editor, outcome(draft_id=letter["id"], posted_on="2027-03-04", reach=8000, views=3000, interactions=150, reposts=4, source_date="2027-03-10"))
    # 2. The summary is computed at the read and stored nowhere: everything is declared so far; the list follows the post dates.
    summary = api.get(mine + "/summary", headers=alice["headers"]).json()
    assert summary == {"computed_at": "2027-03-10T09:00:00+00:00", "reconciled": totals(), "declared": totals(count=2, reach=20000, views=8400, interactions=460, reposts=16)}
    assert [row["id"] for row in api.get(mine, headers=alice["headers"]).json()] == [first["id"], second["id"]]
    # 3. A source and its date are part of a measurement: blank or missing answers 422, as does a source older than the post,
    #    a negative figure, a body that names both subjects or neither, and an id that is no subject of this brief.
    for broken in ({"source": "   "}, {"source": None}, {"source_date": None}, {"source_date": "2027-03-01"}, {"reach": -1}, {"posted_on": "not a date"}):
        assert api.post(mine, headers=editor["headers"], json=outcome(prospect_id=kol["id"]) | broken).status_code == 422, broken
    assert api.post(mine, headers=editor["headers"], json=outcome(prospect_id=kol["id"], draft_id=letter["id"])).status_code == 422
    assert api.post(mine, headers=editor["headers"], json=outcome()).status_code == 422
    refused(api.post(mine, headers=editor["headers"], json=outcome(prospect_id=alice["id"])), 404, "not found")
    # 4. With the digest of a receipt an outcome is reconciled: once, with the time and the staff member who reconciled it.
    assert api.put(url + "/receipt", headers=editor["headers"], json={"expected_version": 1}).status_code == 422
    assert api.put(url + "/receipt", headers=editor["headers"], json=receipt(first, digest=RECEIPT.upper())).status_code == 422
    assert api.put(url + "/receipt", headers=editor["headers"], json=receipt(first, digest=RECEIPT[:63])).status_code == 422
    refused(api.put(url + "/receipt", headers=editor["headers"], json=receipt(first) | {"expected_version": 2}), 409, "changed since")
    sealed = api.put(url + "/receipt", headers=editor["headers"], json=receipt(first))
    assert (sealed.status_code, sealed.json()["status"], sealed.json()["receipt_digest"], sealed.json()["reconciled_at"], sealed.json()["reconciled_by"],
            sealed.json()["version"]) == (200, "reconciled", RECEIPT, "2027-03-10T09:00:00+00:00", editor["id"], 2), sealed.text
    refused(api.put(url + "/receipt", headers=editor["headers"], json=receipt(sealed.json())), 409, "already reconciled")
    # 5. The summary tells reconciled figures from declared ones; it narrows to one subject; a later read moves its own time only.
    moment["now"] = noon + timedelta(minutes=5)
    summary = api.get(mine + "/summary", headers=alice["headers"]).json()
    assert summary == {"computed_at": "2027-03-10T09:05:00+00:00",
                       "reconciled": totals(count=1, reach=12000, views=5400, interactions=310, reposts=12),
                       "declared": totals(count=1, reach=8000, views=3000, interactions=150, reposts=4)}
    assert api.get(mine + "/summary", headers=alice["headers"], params={"prospect_id": kol["id"]}).json()["declared"] == totals()
    assert api.get(mine + "/summary", headers=alice["headers"], params={"draft_id": letter["id"]}).json()["declared"] == totals(count=1, reach=8000, views=3000, interactions=150, reposts=4)
    assert [row["id"] for row in api.get(mine, headers=alice["headers"], params={"draft_id": letter["id"]}).json()] == [second["id"]]
    refused(api.get(mine + "/summary", headers=editor["headers"], params={"prospect_id": kol["id"], "draft_id": letter["id"]}), 422, "one subject")
    assert api.get(mine + "/summary", headers=editor["headers"], params={"prospect_id": alice["id"]}).status_code == 404
    # 6. The contact of the client reads and changes nothing, twice over; a draft brief takes no outcome; a subject of another
    #    brief is not a subject of this one.
    for _ in range(2):
        assert api.post(mine, headers=alice["headers"], json=outcome(prospect_id=kol["id"])).status_code == 404
        assert api.put(mine + f"/{second['id']}/receipt", headers=alice["headers"], json=receipt(second)).status_code == 404
    sketch = create(api, path, editor, {"client_id": client, "title": "Draft brief", "request_key": key("brief")})
    refused(api.post(path + f"/{sketch['id']}/outcomes", headers=editor["headers"], json=outcome(prospect_id=kol["id"])), 409, "draft")
    empty = api.get(path + f"/{sketch['id']}/outcomes/summary", headers=editor["headers"]).json()
    assert (empty["reconciled"], empty["declared"]) == (totals(), totals())
    _, other_brief = handed(api, base, owner, editor, alice, client)
    refused(api.post(path + f"/{other_brief['id']}/outcomes", headers=editor["headers"], json=outcome(prospect_id=kol["id"])), 404, "not found")


def test_only_this_tenant_and_this_client_see_or_change_outcomes_and_the_database_keeps_the_rules(api, agency):
    """With real records of another scope: the owner of another tenant, a contact of another client of this tenant, the
    contact of the client and staff below the role read nothing or write nothing, twice over. Outside the API the same holds
    on the database itself, with every rule read in raw SQL: who writes, the subject of an outcome, its source and its figures,
    the step of the version, the receipt and its author, the history."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor, viewer = staff(api, base, owner, "MeasureIsoEditor", "editor"), staff(api, base, owner, "MeasureIsoViewer", "viewer")
    stranger = account(api, "ElsewhereMeasures")
    client = next(iter(a["clients"]))
    path, brief = handed(api, base, owner, editor, alice, client)
    root = path + f"/{brief['id']}"
    mine = root + "/outcomes"
    kol = create(api, root + "/prospects", editor, prospect())
    row = create(api, mine, editor, outcome(prospect_id=kol["id"]))
    url = mine + "/" + row["id"]

    def writes(headers):
        """An outcome and a receipt, sent one after the other with the headers given."""
        return [api.post(mine, headers=headers, json=outcome(prospect_id=kol["id"])),
                api.put(url + "/receipt", headers=headers, json=receipt(row))]

    # Another tenant and a contact of another client of this tenant: every read and every write is refused twice.
    for outsider in (stranger, bob):
        for _ in range(2):
            for response in (api.get(mine, headers=outsider["headers"]), api.get(url, headers=outsider["headers"]),
                             api.get(mine + "/summary", headers=outsider["headers"]), *writes(outsider["headers"])):
                assert response.status_code == 404, response.text
    # The contact of the client reads but writes nothing; staff below the role write nothing.
    for _ in range(2):
        for response in (*writes(alice["headers"]), *writes(viewer["headers"])):
            assert response.status_code == 404, response.text
    assert [item["id"] for item in api.get(mine, headers=alice["headers"]).json()] == [row["id"]]
    assert api.get(mine + "/summary", headers=alice["headers"]).json()["declared"]["count"] == 1

    bind = bind_of()
    if bind.dialect.name != "postgresql":
        return
    tenant = owner["tenant"]
    for hidden in (bob, stranger):
        with Session(bind) as db:
            set_context(db, actor=hidden["id"], tenant=tenant)
            sign_actor(db, hidden["id"])
            assert db.execute(text("SELECT id FROM influence_outcomes")).all() == []
    for allowed in (editor, alice):
        with Session(bind) as db:
            set_context(db, actor=allowed["id"], tenant=tenant)
            sign_actor(db, allowed["id"])
            assert [r[0] for r in db.execute(text("SELECT id FROM influence_outcomes WHERE id=:id"), {"id": row["id"]}).all()] == [row["id"]]

    ins = """INSERT INTO influence_outcomes (id, tenant_id, brief_id, prospect_id, draft_id, post_address, posted_on, reach, views, interactions, reposts, source, source_date,
                                           status, receipt_digest, reconciled_at, reconciled_by, author_id, version, request_key, request_digest, created_at, updated_at)
             VALUES (:id, :t, :b, :p, NULL, 'https://post.example/raw-1', '2027-03-02', 1000, 400, 20, 1, 'Raw source, synthetic', '2027-03-09',
                     'declared', NULL, NULL, NULL, :u, 1, :k, :d, clock_timestamp(), clock_timestamp())"""
    reconciling = ("UPDATE influence_outcomes SET status='reconciled'{digest}, reconciled_at=clock_timestamp(), reconciled_by=:u, version=version+1, "
                   "updated_at=clock_timestamp() WHERE id=:id")
    sealed_receipt = reconciling.format(digest=", receipt_digest=:dg")

    def born(who, prospect=None, brief_id=brief["id"]):
        return {"id": str(uuid4()), "t": tenant, "b": brief_id, "p": prospect or kol["id"], "u": who["id"], "k": f"raw-{uuid4().hex}", "d": uuid4().hex + uuid4().hex}

    letter = create(api, root + "/drafts", editor, draft())
    other = staff(api, base, owner, "MeasureIsoOther", "admin")
    _, other_brief = handed(api, base, owner, editor, alice, client)
    other_kol = create(api, path + f"/{other_brief['id']}/prospects", editor, prospect())
    sketch = create(api, path, editor, {"client_id": client, "title": "Draft brief", "request_key": key("brief")})
    # Control: an editor declares an outcome of a handed-over brief in raw SQL, about a prospect or a draft of that brief. The same
    # is refused for a client contact, for the owner of another tenant, for a user who is no subject, for an outcome born
    # reconciled, for a subject of another brief and for a draft brief; a blank source, a negative figure and a missing date break a
    # constraint; a missing or a doubled subject is refused by the policy of insertion first (42501), the constraint repeats it.
    assert raw_sqlstate(bind, editor, tenant, ins, born(editor)) is None
    assert raw_sqlstate(bind, editor, tenant, ins.replace(":p, NULL", "NULL, :p"), born(editor, prospect=letter["id"])) is None
    assert raw_sqlstate(bind, alice, tenant, ins, born(alice)) == "42501"
    assert raw_sqlstate(bind, stranger, tenant, ins, born(stranger)) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins, born(editor, prospect=alice["id"])) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins.replace("'declared', NULL, NULL, NULL", "'reconciled', :dg, clock_timestamp(), :u"), born(editor) | {"dg": RECEIPT}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins, born(editor, prospect=other_kol["id"])) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins, born(editor, brief_id=sketch["id"])) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins.replace("'Raw source, synthetic'", "'   '"), born(editor)) == "23514"
    assert raw_sqlstate(bind, editor, tenant, ins.replace(":p, NULL", "NULL, NULL"), born(editor)) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins.replace(":p, NULL", ":p, :p"), born(editor)) == "42501"
    assert raw_sqlstate(bind, editor, tenant, ins.replace("1000, 400", "-1, 400"), born(editor)) == "23514"
    assert raw_sqlstate(bind, editor, tenant, ins.replace("'2027-03-09'", "NULL"), born(editor)) == "23502"
    # A receipt reconciles once, with its digest, its time and the staff member who reconciled it; the version moves by one; an
    # author who is not the writer, a digest left out, a step skipped and a client contact are refused; the declared content and
    # the source stay; nothing is removed.
    fresh = create(api, mine, editor, outcome(prospect_id=kol["id"]))
    fid, dg = {"id": fresh["id"]}, uuid4().hex + uuid4().hex
    assert raw_sqlstate(bind, editor, tenant, sealed_receipt, fid | {"u": editor["id"], "dg": dg}) is None
    assert raw_sqlstate(bind, editor, tenant, sealed_receipt, fid | {"u": other["id"], "dg": dg}) == "55000"
    assert raw_sqlstate(bind, editor, tenant, reconciling.format(digest=""), fid | {"u": editor["id"]}) == "42501"
    assert raw_sqlstate(bind, editor, tenant, sealed_receipt.replace("version+1", "version+2"), fid | {"u": editor["id"], "dg": dg}) == "55000"
    assert raw_update(bind, alice, tenant, sealed_receipt, {"id": fresh["id"], "u": alice["id"], "dg": dg}) == (None, 0)
    assert raw_update(bind, editor, tenant, sealed_receipt, {"id": fresh["id"], "u": editor["id"], "dg": dg}) == (None, 1)
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_outcomes SET source='Another source' WHERE id=:id", fid) == "42501"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_outcomes SET updated_at=clock_timestamp() WHERE id=:id", fid) == "55000"
    assert raw_sqlstate(bind, editor, tenant, "DELETE FROM influence_outcomes WHERE id=:id", fid) == "42501"
    # A reconciled outcome takes no change and never goes back.
    sealed = api.put(mine + f"/{fresh['id']}/receipt", headers=editor["headers"], json=receipt(fresh)).json()
    assert (sealed["status"], sealed["version"], sealed["reconciled_by"]) == ("reconciled", 2, editor["id"])
    assert raw_sqlstate(bind, editor, tenant, sealed_receipt, fid | {"u": editor["id"], "dg": dg}) == "55000"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_outcomes SET status='declared', receipt_digest=NULL, reconciled_at=NULL, reconciled_by=NULL, version=version+1, updated_at=clock_timestamp() WHERE id=:id", fid) == "55000"
    assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_outcomes SET reconciled_at=reconciled_at + interval '1 hour' WHERE id=:id", fid) == "55000"


def test_every_staff_write_on_an_outcome_leaves_one_audit_event(api, agency):
    """Each write by a staff member on an outcome leaves one audit event that names the brief and the actor: declaring the
    outcome, recording its receipt. A request sent again and a refused request leave none; the client writes nothing."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "MeasureAuditEditor", "editor")
    path, brief = handed(api, base, owner, editor, alice, next(iter(a["clients"])))
    root = path + f"/{brief['id']}"
    mine = root + "/outcomes"
    kol = create(api, root + "/prospects", editor, prospect())
    before = audit_of(brief["id"])
    body = outcome(prospect_id=kol["id"])
    row = create(api, mine, editor, body)
    url = mine + "/" + row["id"]
    events = [("influence.outcome_added", editor["id"])]
    assert audit_of(brief["id"]) == sorted(before + events)
    # The same request sent again gives the same outcome and leaves no event; a refused request leaves none.
    assert create(api, mine, editor, body)["id"] == row["id"]
    refused(api.post(mine, headers=editor["headers"], json=body | {"reach": 1}), 409, "request key")
    assert audit_of(brief["id"]) == sorted(before + events)
    # A receipt leaves one event; reconciling again is refused and leaves none; the reads of the client leave none.
    events.append(("influence.outcome_reconciled", owner["id"]))
    sealed = api.put(url + "/receipt", headers=owner["headers"], json=receipt(row))
    assert (sealed.status_code, sealed.json().get("status"), sealed.json().get("version")) == (200, "reconciled", 2), sealed.text
    assert audit_of(brief["id"]) == sorted(before + events)
    refused(api.put(url + "/receipt", headers=editor["headers"], json=receipt(sealed.json())), 409, "already reconciled")
    assert api.get(mine + "/summary", headers=alice["headers"]).status_code == 200
    assert api.get(mine, headers=alice["headers"]).status_code == 200
    assert audit_of(brief["id"]) == sorted(before + events)


def test_rival_writes_reach_every_refusal_of_the_outcome_paths_and_the_sqlite_guards_hold(api, agency, monkeypatch):
    """On PostgreSQL a rival write lands between the read and the write of each refusal branch: two branches (declaring an
    outcome, recording its receipt), each reached and answering 409 with the text of its branch. On SQLite the same branches
    are reached by a failure injected at the flush, with the same texts, and the guards of the table are read directly."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "MeasureRaceEditor", "editor")
    client = next(iter(a["clients"]))
    path, brief = handed(api, base, owner, editor, alice, client)
    root = path + f"/{brief['id']}"
    mine = root + "/outcomes"
    kol = create(api, root + "/prospects", editor, prospect())
    letter = create(api, root + "/drafts", editor, draft())
    bind, tenant = bind_of(), owner["tenant"]

    ins = """INSERT INTO influence_outcomes (id, tenant_id, brief_id, prospect_id, draft_id, post_address, posted_on, reach, views, interactions, reposts, source, source_date,
                                           status, author_id, version, request_key, request_digest, created_at, updated_at)
             VALUES (:id, :t, :b, :p, NULL, 'https://post.example/rival-1', '2027-03-02', 1000, 400, 20, 1, 'Rival source, synthetic', '2027-03-09', 'declared', :u, 1, :k, :d, clock_timestamp(), clock_timestamp())"""
    reconciling = "UPDATE influence_outcomes SET status='reconciled', receipt_digest=:dg, reconciled_at=clock_timestamp(), reconciled_by=:u, version=version+1, updated_at=clock_timestamp() WHERE id=:id"

    def rival(who, statement, names):
        return rival_of(bind, who, tenant, statement, names)

    if bind.dialect.name == "postgresql":
        # 1. The same request key arrives first from a rival: the outcome is already recorded.
        body = outcome(prospect_id=kol["id"])
        same_key = {"id": str(uuid4()), "t": tenant, "b": brief["id"], "p": kol["id"], "u": editor["id"], "k": body["request_key"], "d": uuid4().hex + uuid4().hex}
        refused(with_rival(monkeypatch, rival(editor, ins, same_key), lambda: api.post(mine, headers=editor["headers"], json=body)), 409, "already recorded")
        # 2. A rival reconciles the outcome between the read of the editor and their write: the version moved.
        row = create(api, mine, editor, outcome(prospect_id=kol["id"]))
        url = mine + "/" + row["id"]
        refused(with_rival(monkeypatch, rival(owner, reconciling, {"id": row["id"], "u": owner["id"], "dg": RECEIPT}),
                           lambda: api.put(url + "/receipt", headers=editor["headers"], json=receipt(row))), 409, "changed between the read")
        standing = api.get(url, headers=editor["headers"]).json()
        assert (standing["status"], standing["version"], standing["reconciled_by"], standing["receipt_digest"]) == ("reconciled", 2, owner["id"], RECEIPT)
    else:
        # The refusal branches, each reached once by a failure injected at the flush.
        dup, guard = (lambda: IntegrityError("ins", {}, Exception("dup"))), (lambda: DBAPIError("upd", {}, Exception("receipt")))

        def refused_by(exc_factory, call, word):
            refused(with_flush_error(exc_factory, call), 409, word)

        refused_by(dup, lambda: api.post(mine, headers=editor["headers"], json=outcome(prospect_id=kol["id"])), "already recorded")
        row = create(api, mine, editor, outcome(prospect_id=kol["id"]))
        url = mine + "/" + row["id"]
        refused_by(guard, lambda: api.put(url + "/receipt", headers=editor["headers"], json=receipt(row)), "changed between the read")
        # The refusals wrote nothing: the outcome added by the editor is the only event about an outcome.
        assert [event for event in audit_of(brief["id"]) if event[0].startswith("influence.outcome_")] == [("influence.outcome_added", editor["id"])]
        sketch = create(api, path, editor, {"client_id": client, "title": "Draft brief", "request_key": key("brief")})
        _, other_brief = handed(api, base, owner, editor, alice, client)
        other_kol = create(api, path + f"/{other_brief['id']}/prospects", editor, prospect())
        sealed = create(api, mine, editor, outcome(prospect_id=kol["id"]))
        sealed = api.put(mine + f"/{sealed['id']}/receipt", headers=editor["headers"], json=receipt(sealed)).json()

        messages = []

        def run(*statements):
            """One transaction of raw statements; True when the database refused it (the message is kept for the assertion)."""
            try:
                with Session(bind) as s, s.begin():
                    for statement, values in statements:
                        s.execute(text(statement), values)
            except DBAPIError as error:
                messages.append(str(error.orig))
                return True
            return False

        def fresh(**changes):
            return {"id": str(uuid4()), "t": tenant, "b": brief["id"], "p": kol["id"], "l": letter["id"], "x": alice["id"], "o": other_kol["id"], "u": editor["id"],
                    "k": f"raw-{uuid4().hex}", "d": uuid4().hex + uuid4().hex, "dg": uuid4().hex + uuid4().hex} | changes

        line = ("INSERT INTO influence_outcomes (id, tenant_id, brief_id, prospect_id, draft_id, post_address, posted_on, reach, views, interactions, reposts, source, source_date, "
                "status, receipt_digest, reconciled_at, reconciled_by, author_id, version, request_key, request_digest, created_at, updated_at) "
                "VALUES (:id, :t, :b, {prospect}, {draft}, 'https://post.example/raw-1', '2027-03-02', 1000, 400, 20, 1, 'Raw source, synthetic', '2027-03-09', "
                "'{status}', NULL, {time}, NULL, :u, {version}, :k, :d, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)")
        plain = line.format(prospect=":p", draft="NULL", status="declared", time="NULL", version=1)
        # Control: an outcome is born declared, at its first version, about a prospect or a draft of a brief that was handed over.
        assert not run((plain, fresh())), messages[-1:]
        assert not run((line.format(prospect="NULL", draft=":l", status="declared", time="NULL", version=1), fresh())), messages[-1:]
        # The guards of the outcomes: how an outcome is born and about what.
        assert run((plain, fresh(b=sketch["id"])))
        assert run((line.format(prospect=":p", draft="NULL", status="declared", time="NULL", version=2), fresh()))
        assert run((line.format(prospect=":p", draft="NULL", status="declared", time="CURRENT_TIMESTAMP", version=1), fresh()))
        assert run((line.format(prospect=":p", draft=":l", status="declared", time="NULL", version=1), fresh()))
        assert run((line.format(prospect="NULL", draft="NULL", status="declared", time="NULL", version=1), fresh()))
        assert run((plain, fresh(p=alice["id"])))
        assert run((plain, fresh(p=other_kol["id"])))
        # The fixed columns stay; a change changes something.
        assert run(("UPDATE influence_outcomes SET source='Another source', updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]}))
        assert run(("UPDATE influence_outcomes SET updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]}))
        # The receipt: with its digest, its time and its author together, once, never back; a reconciled outcome takes no change.
        sealing = "UPDATE influence_outcomes SET status='reconciled'{digest}{time}, version=version+{step}, updated_at=CURRENT_TIMESTAMP WHERE id=:id"
        assert run((sealing.format(digest="", time="", step=1), {"id": row["id"]}))
        assert run((sealing.format(digest=", receipt_digest=:dg", time=", reconciled_at=CURRENT_TIMESTAMP", step=2), {"id": row["id"], "dg": RECEIPT}))
        assert run((sealing.format(digest=", receipt_digest='abc'", time=", reconciled_at=CURRENT_TIMESTAMP, reconciled_by=:u", step=1), {"id": row["id"], "u": editor["id"]}))
        assert run((sealing.format(digest=", receipt_digest=:dg", time=", reconciled_at=CURRENT_TIMESTAMP, reconciled_by=:u", step=1), {"id": row["id"], "u": editor["id"], "dg": RECEIPT.upper()}))
        assert not run((sealing.format(digest=", receipt_digest=:dg", time=", reconciled_at=CURRENT_TIMESTAMP, reconciled_by=:u", step=1), {"id": row["id"], "u": editor["id"], "dg": RECEIPT})), messages[-1:]
        assert api.get(url, headers=editor["headers"]).json()["status"] == "reconciled"
        assert run((sealing.format(digest=", receipt_digest=:dg", time=", reconciled_at=CURRENT_TIMESTAMP, reconciled_by=:u", step=1), {"id": row["id"], "u": editor["id"], "dg": RECEIPT}))
        assert run(("UPDATE influence_outcomes SET status='declared', receipt_digest=NULL, reconciled_at=NULL, reconciled_by=NULL, version=version+1, updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]}))
        assert run(("UPDATE influence_outcomes SET reconciled_at=CURRENT_TIMESTAMP, updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": row["id"]}))
        assert run(("DELETE FROM influence_outcomes WHERE id=:id", {"id": sealed["id"]}))


def withdrawal(row, **changes):
    """The body of the withdrawal of a declared outcome: the reason and the version that was read."""
    return {"reason": "The figures were typed for another post", "expected_version": row["version"]} | changes


def test_a_declared_outcome_is_withdrawn_once_with_a_reason_counts_in_no_total_and_is_declared_again(api, agency, monkeypatch):
    """The journey of the withdrawal path (decided at run 106): a declared outcome that was recorded wrong is withdrawn by staff
    with a reason, from the version that was read; it stays readable, counts in neither total and takes no change; a reconciled
    outcome is never withdrawn; the outcome is then declared again with a new request. Each write leaves one audit event, and a
    refused request leaves none."""
    import app.influence_execution as execution

    owner, base, ((alice, a), (bob, b)) = agency
    editor, viewer = staff(api, base, owner, "WithdrawEditor", "editor"), staff(api, base, owner, "WithdrawViewer", "viewer")
    stranger = account(api, "ElsewhereWithdraw")
    client = next(iter(a["clients"]))
    path, brief = handed(api, base, owner, editor, alice, client)
    root = path + f"/{brief['id']}"
    mine = root + "/outcomes"
    kol = create(api, root + "/prospects", editor, prospect())
    noon = datetime(2027, 3, 10, 9, 0, tzinfo=timezone.utc)
    moment = {"now": noon}
    monkeypatch.setattr(execution, "clock", lambda db: moment["now"])
    before = audit_of(brief["id"])
    wrong = create(api, mine, editor, outcome(prospect_id=kol["id"]))
    url = mine + "/" + wrong["id"]
    assert (wrong["status"], wrong["withdraw_reason"], wrong["withdrawn_at"], wrong["withdrawn_by"]) == ("declared", None, None, None)
    events = [("influence.outcome_added", editor["id"])]
    # 1. The reason is part of a withdrawal: blank, too long or missing answers 422, as does a missing version, a version below
    #    one and an unknown field.
    for broken in ({"reason": "   "}, {"reason": ""}, {"reason": "x" * 241}, {"reason": None}, {"expected_version": None}, {"expected_version": 0}, {"note": "extra"}):
        assert api.put(url + "/withdraw", headers=editor["headers"], json=withdrawal(wrong) | broken).status_code == 422, broken
    # 2. A withdrawal from a version that was not read answers 409; the refusals wrote nothing and left no event.
    refused(api.put(url + "/withdraw", headers=editor["headers"], json=withdrawal(wrong, expected_version=2)), 409, "changed since")
    assert audit_of(brief["id"]) == sorted(before + events)
    # 3. Staff withdraw the outcome: once, with the time and the staff member who withdrew it; the version moves by one; the
    #    reason is kept trimmed; the receipt stays empty.
    moment["now"] = noon + timedelta(minutes=5)
    gone = api.put(url + "/withdraw", headers=editor["headers"], json=withdrawal(wrong, reason="  The figures were typed for another post  "))
    assert (gone.status_code, gone.json()["status"], gone.json()["withdraw_reason"], gone.json()["withdrawn_at"], gone.json()["withdrawn_by"],
            gone.json()["version"], gone.json()["receipt_digest"]) == (200, "withdrawn", "The figures were typed for another post", "2027-03-10T09:05:00+00:00",
                                                                        editor["id"], 2, None), gone.text
    events.append(("influence.outcome_withdrawn", editor["id"]))
    assert audit_of(brief["id"]) == sorted(before + events)
    # 4. The withdrawn outcome stays readable and counts in neither total.
    standing = api.get(url, headers=alice["headers"]).json()
    assert (standing["status"], standing["version"], standing["reach"], standing["withdrawn_by"]) == ("withdrawn", 2, 12000, editor["id"])
    assert [row["id"] for row in api.get(mine, headers=alice["headers"]).json()] == [wrong["id"]]
    summary = api.get(mine + "/summary", headers=alice["headers"]).json()
    assert (summary["reconciled"], summary["declared"]) == (totals(), totals())
    # 5. It takes no change: a second withdrawal (from the version read or the old one), a receipt: each answers 409 and leaves
    #    no event, and the outcome read again is the same.
    refused(api.put(url + "/withdraw", headers=editor["headers"], json=withdrawal(gone.json())), 409, "already withdrawn")
    refused(api.put(url + "/withdraw", headers=editor["headers"], json=withdrawal(wrong)), 409, "already withdrawn")
    refused(api.put(url + "/receipt", headers=editor["headers"], json=receipt(gone.json())), 409, "withdrawn")
    assert api.get(url, headers=editor["headers"]).json() == standing
    assert audit_of(brief["id"]) == sorted(before + events)
    # 6. The outcome is declared again with a new request: it counts as declared; the withdrawn one stays as it is.
    again = create(api, mine, editor, outcome(prospect_id=kol["id"], posted_on="2027-03-03", reach=13000))
    assert (again["id"] != wrong["id"], again["status"], again["version"]) == (True, "declared", 1)
    summary = api.get(mine + "/summary", headers=alice["headers"]).json()
    assert (summary["reconciled"], summary["declared"]) == (totals(), totals(count=1, reach=13000, views=5400, interactions=310, reposts=12))
    # 7. A reconciled outcome is never withdrawn.
    third = create(api, mine, editor, outcome(prospect_id=kol["id"], posted_on="2027-03-04", reach=7000, source_date="2027-03-10"))
    sealed = api.put(mine + f"/{third['id']}/receipt", headers=owner["headers"], json=receipt(third))
    assert (sealed.status_code, sealed.json()["status"]) == (200, "reconciled"), sealed.text
    refused(api.put(mine + f"/{third['id']}/withdraw", headers=editor["headers"], json=withdrawal(sealed.json())), 409, "reconciled")
    # 8. The contact of the client, a contact of another client, the owner of another tenant and staff below the role withdraw
    #    nothing, twice over.
    fresh = create(api, mine, editor, outcome(prospect_id=kol["id"], posted_on="2027-03-05", reach=500, source_date="2027-03-10"))
    for _ in range(2):
        for outsider in (alice, bob, stranger, viewer):
            assert api.put(mine + f"/{fresh['id']}/withdraw", headers=outsider["headers"], json=withdrawal(fresh)).status_code == 404
    assert api.get(mine + f"/{fresh['id']}", headers=editor["headers"]).json()["status"] == "declared"
    # 9. A reason of 240 characters is the longest one kept; the list follows the post dates; the totals hold the rest.
    longest = api.put(mine + f"/{again['id']}/withdraw", headers=editor["headers"], json=withdrawal(again, reason="x" * 240))
    assert (longest.status_code, len(longest.json()["withdraw_reason"])) == (200, 240), longest.text
    assert [row["id"] for row in api.get(mine, headers=alice["headers"]).json()] == [wrong["id"], again["id"], third["id"], fresh["id"]]
    summary = api.get(mine + "/summary", headers=alice["headers"]).json()
    assert summary["reconciled"] == totals(count=1, reach=7000, views=5400, interactions=310, reposts=12)
    assert summary["declared"] == totals(count=1, reach=500, views=5400, interactions=310, reposts=12)
    events += [("influence.outcome_added", editor["id"]), ("influence.outcome_added", editor["id"]), ("influence.outcome_reconciled", owner["id"]),
               ("influence.outcome_added", editor["id"]), ("influence.outcome_withdrawn", editor["id"])]
    assert audit_of(brief["id"]) == sorted(before + events)


def test_rival_writes_reach_the_refusal_of_the_withdrawal_and_the_database_keeps_its_rules(api, agency, monkeypatch):
    """On PostgreSQL a rival withdrawal lands between the read and the write of the editor: the branch answers 409 with its text.
    Outside the API the same rules hold in raw SQL: who withdraws, from which status, with a reason, the step of the version and
    the history of a withdrawn outcome. On SQLite the branch is reached by a failure injected at the flush and the guards of the
    table are read directly."""
    owner, base, ((alice, a), _) = agency
    editor = staff(api, base, owner, "WithdrawRaceEditor", "editor")
    client = next(iter(a["clients"]))
    path, brief = handed(api, base, owner, editor, alice, client)
    root = path + f"/{brief['id']}"
    mine = root + "/outcomes"
    kol = create(api, root + "/prospects", editor, prospect())
    bind, tenant = bind_of(), owner["tenant"]
    stamp = "clock_timestamp()" if bind.dialect.name == "postgresql" else "CURRENT_TIMESTAMP"
    withdrawing = ("UPDATE influence_outcomes SET status='withdrawn', withdraw_reason=:r, withdrawn_at=" + stamp + ", withdrawn_by=:u, version=version+1, "
                   "updated_at=" + stamp + " WHERE id=:id")
    back = ("UPDATE influence_outcomes SET status='declared', withdraw_reason=NULL, withdrawn_at=NULL, withdrawn_by=NULL, version=version+1, "
            "updated_at=" + stamp + " WHERE id=:id")
    row = create(api, mine, editor, outcome(prospect_id=kol["id"]))
    url = mine + "/" + row["id"]
    mine_editor = {"u": editor["id"], "r": "Typed for another post"}
    if bind.dialect.name == "postgresql":
        # 1. A rival withdraws the outcome between the read of the editor and their write.
        def rival(who, statement, names):
            return rival_of(bind, who, tenant, statement, names)

        refused(with_rival(monkeypatch, rival(owner, withdrawing, {"id": row["id"], "u": owner["id"], "r": "Rival withdrawal, synthetic"}),
                           lambda: api.put(url + "/withdraw", headers=editor["headers"], json=withdrawal(row))), 409, "changed between the read")
        standing = api.get(url, headers=editor["headers"]).json()
        assert (standing["status"], standing["version"], standing["withdrawn_by"], standing["withdraw_reason"]) == ("withdrawn", 2, owner["id"], "Rival withdrawal, synthetic")
        # 2. Outside the API. Control: an editor withdraws a declared outcome in raw SQL. The author of the withdrawal must be the
        #    writer; a client contact changes no row; a withdrawn outcome takes no change; a reason is needed, not blank and not
        #    longer than 240 characters; the version moves by one; the columns of a withdrawal move with its status; a reconciled
        #    outcome is not withdrawn; nothing is removed.
        other = staff(api, base, owner, "WithdrawOther", "admin")

        def declared():
            return create(api, mine, editor, outcome(prospect_id=kol["id"]))["id"]

        assert raw_sqlstate(bind, editor, tenant, withdrawing, {"id": declared()} | mine_editor) is None
        assert raw_sqlstate(bind, editor, tenant, withdrawing, {"id": declared(), "u": other["id"], "r": "Typed for another post"}) == "55000"
        untouched = declared()
        assert raw_update(bind, alice, tenant, withdrawing, {"id": untouched} | mine_editor) == (None, 0)
        assert raw_update(bind, editor, tenant, withdrawing, {"id": untouched} | mine_editor) == (None, 1)
        assert raw_sqlstate(bind, editor, tenant, withdrawing, {"id": standing["id"]} | mine_editor) == "55000"
        assert raw_sqlstate(bind, editor, tenant, back, {"id": standing["id"]}) == "55000"
        assert raw_sqlstate(bind, editor, tenant, "UPDATE influence_outcomes SET withdraw_reason='Another reason' WHERE id=:id", {"id": standing["id"]}) == "55000"
        assert raw_sqlstate(bind, editor, tenant, withdrawing.replace("withdraw_reason=:r", "withdraw_reason=NULL"), {"id": declared(), "u": editor["id"]}) == "42501"
        assert raw_sqlstate(bind, editor, tenant, withdrawing.replace("withdraw_reason=:r", "withdraw_reason='   '"), {"id": declared(), "u": editor["id"]}) == "23514"
        assert raw_sqlstate(bind, editor, tenant, withdrawing.replace("withdraw_reason=:r", "withdraw_reason='" + "x" * 241 + "'"), {"id": declared(), "u": editor["id"]}) == "22001"
        assert raw_sqlstate(bind, editor, tenant, withdrawing.replace("version+1", "version+2"), {"id": declared()} | mine_editor) == "55000"
        assert raw_sqlstate(bind, editor, tenant, withdrawing.replace("status='withdrawn', ", ""), {"id": declared()} | mine_editor) == "55000"
        sealed_row = create(api, mine, editor, outcome(prospect_id=kol["id"]))
        sealed_row = api.put(mine + f"/{sealed_row['id']}/receipt", headers=editor["headers"], json=receipt(sealed_row)).json()
        assert raw_sqlstate(bind, editor, tenant, withdrawing, {"id": sealed_row["id"]} | mine_editor) == "55000"
        assert raw_sqlstate(bind, editor, tenant, "DELETE FROM influence_outcomes WHERE id=:id", {"id": standing["id"]}) == "42501"
    else:
        # The refusal branch, reached once by a failure injected at the flush; the refusal wrote nothing and left no event.
        refused(with_flush_error(lambda: DBAPIError("upd", {}, Exception("withdraw")), lambda: api.put(url + "/withdraw", headers=editor["headers"], json=withdrawal(row))),
                409, "changed between the read")
        assert api.get(url, headers=editor["headers"]).json()["status"] == "declared"
        assert [event for event in audit_of(brief["id"]) if event[0].startswith("influence.outcome_")] == [("influence.outcome_added", editor["id"])]
        gone = create(api, mine, editor, outcome(prospect_id=kol["id"]))
        gone = api.put(mine + f"/{gone['id']}/withdraw", headers=editor["headers"], json=withdrawal(gone)).json()
        assert (gone["status"], gone["version"]) == ("withdrawn", 2)

        messages = []

        def run(*statements):
            """One transaction of raw statements; True when the database refused it (the message is kept for the assertion)."""
            try:
                with Session(bind) as s, s.begin():
                    for statement, values in statements:
                        s.execute(text(statement), values)
            except DBAPIError as error:
                messages.append(str(error.orig))
                return True
            return False

        def declared():
            return create(api, mine, editor, outcome(prospect_id=kol["id"]))["id"]

        # Control: a declared outcome is withdrawn by raw SQL with its reason, its time, its author and the step of its version.
        assert not run((withdrawing, {"id": declared()} | mine_editor)), messages[-1:]
        # A withdrawn outcome takes no change: not again, not with the columns of a withdrawal alone, not back to declared, not a
        # reason changed, not a time changed, not a receipt.
        assert run((withdrawing, {"id": gone["id"]} | mine_editor))
        assert run((withdrawing.replace("status='withdrawn', ", ""), {"id": gone["id"]} | mine_editor))
        assert run((back, {"id": gone["id"]}))
        assert run(("UPDATE influence_outcomes SET withdraw_reason='Another reason', updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": gone["id"]}))
        assert run(("UPDATE influence_outcomes SET updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": gone["id"]}))
        assert run(("UPDATE influence_outcomes SET status='reconciled', receipt_digest=:dg, reconciled_at=CURRENT_TIMESTAMP, reconciled_by=:u, version=version+1, "
                    "updated_at=CURRENT_TIMESTAMP WHERE id=:id", {"id": gone["id"], "u": editor["id"], "dg": RECEIPT}))
        # A withdrawal needs its reason, not blank; the version moves by one; the columns of a withdrawal move with its status.
        assert run((withdrawing.replace("withdraw_reason=:r", "withdraw_reason=NULL"), {"id": declared(), "u": editor["id"]}))
        assert run((withdrawing.replace("withdraw_reason=:r", "withdraw_reason='   '"), {"id": declared(), "u": editor["id"]}))
        assert run((withdrawing.replace("version+1", "version+2"), {"id": declared()} | mine_editor))
        assert run((withdrawing.replace("status='withdrawn', ", ""), {"id": declared()} | mine_editor))
        assert run(("DELETE FROM influence_outcomes WHERE id=:id", {"id": gone["id"]}))
        assert api.get(url, headers=editor["headers"]).json()["status"] == "declared"


class SameConnection:
    """A bind whose only connection is the one the test holds, so startup reads the uncommitted partial state."""

    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_influence_line_at_version_7():
    """With version 7 of the influence line installed the API starts; without the version table, with version 7 missing, with
    another version in its place or with a version beyond it, the same startup check refuses."""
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
