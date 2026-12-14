"""PR & Influence beyond the acceptance signal (AD-60, part one): the research list and the shortlist of a brief that was
handed over. On PostgreSQL the tests run against the lab database of the migration publisher (AMC_TEST_PG=1). Staff record
prospects of three kinds (a KOL, a KOC, a media outlet); the contact of the client approves or rejects a shortlisted prospect
by naming the version and the digest of the content read, so an edit makes every earlier decision stop counting; staff then
record what happened outside (contacted, agreed, declined), in that order, on a prospect the client approved at its current
content. The product sends nothing and pays nothing; every name here is synthetic."""
from contextlib import contextmanager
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


class SameConnection:
    """A bind whose only connection is the one the test holds, so startup reads the uncommitted partial state."""

    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_influence_line_at_version_2():
    """With version 2 of the influence line installed the API starts; without the version table, with version 2 missing, with
    another version in its place or with a version beyond it, the same startup check refuses."""
    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test")
            assert influence_installed(owner)
            for statement in ("DROP TABLE amc_acl.influence_versions", "UPDATE amc_acl.influence_versions SET version = 3 WHERE version = 2",
                              "DELETE FROM amc_acl.influence_versions WHERE version = 2", "INSERT INTO amc_acl.influence_versions VALUES (3)"):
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
