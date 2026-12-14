"""Module AIO-11 / AIO-05, the first webhook receiver (AD-56): an event a provider signs is recorded once; a delivery that is
sent again, or that fails, duplicates no ad spend, posting, mail or invoice (mandatory negative test 5 of the gate document).

Only the owner of a tenant creates and revokes an endpoint, and the signing secret is shown once. A delivery names its endpoint in
a header, carries a timestamp and an HMAC over «timestamp.raw body». Missing headers, a timestamp outside the window, a wrong
signature, an unknown or revoked endpoint and an endpoint of another provider are refused with one answer, and nothing is recorded.
On PostgreSQL the same writes are refused by the row policies for every SQL writer that is not the signed receiver: a member, a
session that only names an endpoint, and a session without the receiver's proof."""

from contextlib import closing, contextmanager
from collections import Counter
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
import time
from uuid import uuid4

import psycopg
import pytest
from agency_fixtures import account, create, invite_member
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app import webhooks
from app.access import set_context
from app.database import engine, get_db, prepare_database
from app.main import app
from app.models import AuditEvent
from app.security import sign_actor

PATH = "/webhooks"
PROVIDER = "sandbox-ad"
ENDPOINT, STAMP, SIGNATURE = "X-AMC-Webhook-Endpoint", "X-AMC-Webhook-Timestamp", "X-AMC-Webhook-Signature"
BODIES = {"spend": {"campaign_ref": "campaign-spring", "amount": 1250000, "currency": "VND"},
          "post": {"post_ref": "post-7", "channel": "facebook_page"},
          "mail": {"mail_ref": "mail-9", "recipient_count": 240},
          "invoice": {"invoice_ref": "INV-2026-0042", "amount": 9000000, "currency": "VND"}}
RAW_EVENT = """INSERT INTO webhook_events (id, tenant_id, endpoint_id, provider, provider_event_id, kind, body_digest, first_result, created_at)
            VALUES (:id, :tenant, :endpoint, :provider, :external, 'spend', :digest, cast(:result AS jsonb), clock_timestamp())"""
RAW_EFFECT = """INSERT INTO webhook_effects (id, tenant_id, endpoint_id, event_id, kind, subject, amount, currency, detail, created_at)
            VALUES (:id, :tenant, :endpoint, :event, :kind, 'campaign-raw', 700, 'VND', '{}'::jsonb, clock_timestamp())"""


def event(kind, **changes):
    return {"id": uuid4().hex, "type": kind} | BODIES[kind] | changes


def deliver(api, body, *, endpoint, secret, timestamp=None, provider=PROVIDER, headers=None):
    """One delivery signed the way the gate document names it: HMAC-SHA256 over «timestamp.raw body»."""
    stamp = str(int(time.time()) if timestamp is None else timestamp)
    raw = json.dumps(body).encode()
    signed = {ENDPOINT: endpoint, STAMP: stamp, SIGNATURE: "sha256=" + hmac.new(secret.encode(), stamp.encode() + b"." + raw, "sha256").hexdigest()}
    return api.post("/api/webhooks/" + provider, content=raw, headers=signed | (headers or {}))


def standing_clock(at):
    """`datetime` for the receiver module whose `now` stands at `at` (epoch seconds). The window check reads a clock with a
    fractional second while a stamp is whole: unpinned, a stamp one second beyond the window is accepted whenever the check
    falls after the next whole second."""
    return type("Standing", (datetime,), {"now": classmethod(lambda cls, tz=None: datetime.fromtimestamp(at, tz))})


def bind_of():
    """The database the API of this test arm writes to."""
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            return next(sessions).get_bind()
    return engine


def staff(api, base, owner, label, role):
    """An account that accepted an invitation of the owner's tenant with an internal role."""
    member = account(api, label)
    invite_member(api, base, owner["headers"], member["headers"], email=member["email"], role=role)
    return member


def audit_of(endpoint_id):
    """(event, actor, details) of every audit event about one endpoint. On PostgreSQL it is read through the migration owner,
    whose read is not narrowed by a row policy; on SQLite through the database of this test arm."""
    bind = bind_of()
    if bind.dialect.name == "postgresql":
        with psycopg.connect(os.environ["AMC_MIGRATION_DSN"]) as monitor:
            assert monitor.info.dbname.startswith("amc_test"), monitor.info.dbname
            return sorted(monitor.execute("SELECT event, user_id, details::text FROM audit_events WHERE subject_id=%s", (endpoint_id,)).fetchall())
    with Session(bind) as db:
        return sorted((event, actor, json.dumps(details)) for event, actor, details in db.execute(
            select(AuditEvent.event, AuditEvent.user_id, AuditEvent.details).where(AuditEvent.subject_id == endpoint_id)))


def test_a_signed_webhook_is_recorded_once_and_a_replay_or_a_failure_duplicates_nothing(api, agency, monkeypatch):
    """The acceptance journey of the sheet, and mandatory negative test 5: four effects stay four after replays and after
    refusals, and the spend is counted once."""
    owner, base, ((alice, _), (bob, _)) = agency
    path = base + PATH + "/endpoints"
    created = create(api, path, owner, {"provider": PROVIDER})
    endpoint, secret = created, created["secret"]
    assert len(secret) == 64 and int(secret, 16) >= 0 and (created["provider"], created["revoked_at"], created["created_by"]) == (PROVIDER, None, owner["id"])
    # The secret is shown once: no later read carries it.
    listed = api.get(path, headers=owner["headers"])
    assert listed.status_code == 200 and [item["id"] for item in listed.json()] == [endpoint["id"]] and "secret" not in listed.json()[0]
    # 1. Four signed events of the four kinds: one event and one effect each.
    first = {}
    for kind in BODIES:
        body = event(kind)
        accepted = deliver(api, body, endpoint=endpoint["id"], secret=secret)
        assert accepted.status_code == 201, accepted.text
        first[kind] = (body, accepted.json())
    assert {kind: (answer["kind"], answer["effect"]["kind"], answer["effect"]["subject"]) for kind, (_, answer) in first.items()} == {
        "spend": ("spend", "spend", "campaign-spring"), "post": ("post", "post", "post-7"), "mail": ("mail", "mail", "mail-9"), "invoice": ("invoice", "invoice", "INV-2026-0042")}
    assert (first["spend"][1]["effect"]["amount"], first["spend"][1]["effect"]["currency"], first["mail"][1]["effect"]["detail"]) == (1250000, "VND", {"recipient_count": 240})
    assert all(answer["provider"] == PROVIDER and answer["provider_event_id"] == body["id"] for body, answer in first.values())
    # 2. The same four delivered three times more: the answer of the first time, and still four events.
    for _ in range(3):
        for kind, (body, answer) in first.items():
            again = deliver(api, body, endpoint=endpoint["id"], secret=secret)
            assert again.status_code == 200 and again.json() == answer, again.text
    # 3. Refused with one answer, and nothing recorded: a wrong secret, a timestamp outside the window on either side, an
    #    unknown endpoint, a missing signature, an endpoint of another provider, a delivery of another provider.
    stale = int(time.time())
    with monkeypatch.context() as window:
        # The receiver's clock is pinned half a second after the truncated time: both stamps stay outside the window whatever
        # the wall clock does between these lines (run 90 saw 201 instead of 401 when the check crossed the next whole second).
        window.setattr(webhooks, "datetime", standing_clock(stale + 0.5))
        for refused in (deliver(api, event("post"), endpoint=endpoint["id"], secret="0" * 64),
                        deliver(api, event("post"), endpoint=endpoint["id"], secret=secret, timestamp=stale - 301),
                        deliver(api, event("post"), endpoint=endpoint["id"], secret=secret, timestamp=stale + 301),
                        deliver(api, event("post"), endpoint=str(uuid4()), secret=secret),
                        deliver(api, event("post"), endpoint=endpoint["id"], secret=secret, headers={SIGNATURE: ""}),
                        deliver(api, event("post"), endpoint=endpoint["id"], secret=secret, provider="sandbox-other")):
            assert refused.status_code == 401, (refused.status_code, refused.text)
        inside = deliver(api, event("post"), endpoint=endpoint["id"], secret=secret, timestamp=stale - 240)
        assert inside.status_code == 201, inside.text
    # 4. Signed but not acceptable: an unknown kind, a missing field and the id of an earlier event with another body leave
    #    nothing behind; a failed delivery does not block a later valid one with the same id.
    for bad in ({"id": uuid4().hex, "type": "refund", "amount": 5}, {"id": uuid4().hex, "type": "post"}, {"id": uuid4().hex, "type": "spend", "campaign_ref": "c", "amount": -5, "currency": "VND"},
                first["post"][0] | {"post_ref": "post-8"}, "not json"):
        assert deliver(api, bad, endpoint=endpoint["id"], secret=secret).status_code in (409, 422), bad
    recovered = deliver(api, first["post"][0] | {"id": "failed-then-valid", "post_ref": "post-10"}, endpoint=endpoint["id"], secret=secret)
    assert recovered.status_code == 201, recovered.text
    # 5. A revoked endpoint accepts nothing; the same secret on a new endpoint is another endpoint.
    revoked = api.post(path + "/" + endpoint["id"] + "/revoke", headers=owner["headers"])
    assert revoked.status_code == 200 and revoked.json()["revoked_at"] and revoked.json()["revoked_by"] == owner["id"] and "secret" not in revoked.json()
    assert api.post(path + "/" + endpoint["id"] + "/revoke", headers=owner["headers"]).status_code == 409
    assert deliver(api, event("mail"), endpoint=endpoint["id"], secret=secret).status_code == 401
    # 6. Signed with the secret of this tenant but naming the endpoint of another tenant: refused there and here.
    stranger = account(api, "Elsewhere")
    other = "/api/tenants/" + stranger["tenant"] + PATH + "/endpoints"
    theirs = create(api, other, stranger, {"provider": PROVIDER})
    assert deliver(api, event("spend"), endpoint=theirs["id"], secret=secret).status_code == 401
    assert deliver(api, event("spend"), endpoint=endpoint["id"], secret=theirs["secret"]).status_code == 401
    assert api.get(other.replace("/endpoints", "/events"), headers=stranger["headers"]).json() == []
    assert api.get(path, headers=stranger["headers"]).status_code == 404
    # Nothing of the refusals was recorded: one spend of one amount, one posting, one failed-then-valid posting, one mail,
    # one invoice, plus the posting delivered inside the window.
    events = api.get(base + PATH + "/events", headers=owner["headers"]).json()
    assert Counter(item["kind"] for item in events) == {"spend": 1, "post": 3, "mail": 1, "invoice": 1}, events
    assert [(item["effect"]["amount"], item["effect"]["subject"]) for item in events if item["kind"] == "spend"] == [(1250000, "campaign-spring")]
    assert [item["id"] for item in events if item["kind"] == "post"] != [] and len({item["id"] for item in events}) == 6


def test_two_deliveries_with_the_same_clock_value_keep_their_order_of_arrival(api, agency, monkeypatch):
    """Run 79: the browser journey went red once because two deliveries in a row carried the same stamp and the list fell back
    to the random id. Clock and ids are pinned here, the later event with the smaller id, so only a stamp that moves past the
    newest one of its endpoint keeps the order: the list is oldest first and the page reverses it."""
    owner, base, ((alice, _), (bob, _)) = agency
    created = create(api, base + PATH + "/endpoints", owner, {"provider": PROVIDER})
    fixed = datetime(2026, 12, 14, tzinfo=timezone.utc)
    monkeypatch.setattr(webhooks, "clock", lambda db: fixed)
    head = uuid4().hex[:16]  # ids that no earlier run left in the lab database
    ids = [head + "b" * 16, head + "e" * 16, head + "a" * 16, head + "d" * 16]  # the first event, its effect, the second event (the smaller id), its effect
    written = ids[0], ids[2]
    monkeypatch.setattr(webhooks, "new_id", lambda: ids.pop(0))
    for kind in ("spend", "post"):
        assert deliver(api, event(kind), endpoint=created["id"], secret=created["secret"]).status_code == 201
    events = api.get(base + PATH + "/events", headers=owner["headers"]).json()
    assert [item["id"] for item in events] == list(written), events
    assert [item["kind"] for item in events] == ["spend", "post"], events
    stamped = [datetime.fromisoformat(item["received_at"]) for item in events]
    assert fixed <= stamped[0] < stamped[1] and (stamped[1] - stamped[0]).total_seconds() < 1, events


def test_only_the_owner_of_the_tenant_manages_endpoints_and_only_staff_read_them(api, agency):
    """Another tenant, a client contact, an editor and an administrator create and revoke nothing and read nothing they may not;
    the owner does, and a staff member reads."""
    owner, base, ((alice, a), (bob, b)) = agency
    stranger = account(api, "Elsewhere")
    editor, admin = staff(api, base, owner, "Editor", "editor"), staff(api, base, owner, "Admin", "admin")
    path, other = base + PATH + "/endpoints", "/api/tenants/" + stranger["tenant"] + PATH + "/endpoints"
    mine = create(api, path, owner, {"provider": PROVIDER})
    url = path + "/" + mine["id"]
    # Another tenant and a client contact read nothing; an editor and an administrator read but create and revoke nothing.
    for refused, role in ((stranger, "another tenant"), (alice, "a client contact"), (editor, "an editor"), (admin, "an administrator")):
        for _ in range(2):
            assert api.post(path, headers=refused["headers"], json={"provider": PROVIDER}).status_code == 404, role
            assert api.post(url + "/revoke", headers=refused["headers"]).status_code == 404, role
        assert api.get(path, headers=refused["headers"]).status_code == (200 if refused in (editor, admin) else 404), role
    for reader in (stranger, alice, bob):
        assert api.get(base + PATH + "/events", headers=reader["headers"]).status_code == 404
        assert deliver(api, event("post"), endpoint=mine["id"], secret=mine["secret"], timestamp=int(time.time()) - 301).status_code == 401
    assert api.post(path, headers=owner["headers"], json={"provider": "Bad Provider"}).status_code == 422
    assert api.post(url + "/revoke", headers=owner["headers"]).status_code == 200
    assert [item["id"] for item in api.get(path, headers=editor["headers"]).json()] == [mine["id"]]
    assert api.get(other, headers=stranger["headers"]).json() == [] and api.post(url + "/revoke", headers=owner["headers"]).status_code == 409
    assert next(iter(a["clients"])) != next(iter(b["clients"]))


def test_every_staff_write_leaves_one_audit_event_without_the_secret(api, agency, monkeypatch):
    """Creating and revoking an endpoint leave one audit event each that names the endpoint and the actor and holds no secret.
    With the audit write switched off in memory the lookup finds nothing, so this test would be red without it."""
    owner, base, ((alice, _), (bob, _)) = agency
    path = base + PATH + "/endpoints"
    mine = create(api, path, owner, {"provider": PROVIDER})
    assert audit_of(mine["id"]) == [("webhook.endpoint_created", owner["id"], json.dumps({"provider": PROVIDER}, sort_keys=True))]
    assert api.post(path + "/" + mine["id"] + "/revoke", headers=owner["headers"]).status_code == 200
    assert [row[:2] for row in audit_of(mine["id"])] == sorted([("webhook.endpoint_created", owner["id"]), ("webhook.endpoint_revoked", owner["id"])])
    assert all(mine["secret"] not in row[2] for row in audit_of(mine["id"]))
    monkeypatch.setattr(webhooks, "audit", lambda *args, **options: None)
    unrecorded = create(api, path, owner, {"provider": PROVIDER})
    assert audit_of(unrecorded["id"]) == []
    monkeypatch.undo()
    recorded = create(api, path, owner, {"provider": PROVIDER})
    assert audit_of(recorded["id"]) == [("webhook.endpoint_created", owner["id"], json.dumps({"provider": PROVIDER}, sort_keys=True))]


def raw(bind, statement, values, *, actor, tenant, sign=False, endpoint=None):
    """One statement written outside the API in a session of its own; the SQLSTATE of a refusal, or None when it was accepted."""
    try:
        with Session(bind) as db, db.begin():
            set_context(db, actor=actor, tenant=tenant)
            if sign:
                sign_actor(db, actor)
            if endpoint is not None:
                db.execute(text("SELECT set_config('amc.webhook_endpoint',:endpoint,true)"), {"endpoint": endpoint})
            db.execute(text(statement), values)
    except DBAPIError as error:
        return error.orig.sqlstate
    return None


def test_raw_sql_records_an_event_only_as_the_signed_receiver_and_one_effect_per_event(api, agency):
    """Outside the API (row policies exist on PostgreSQL only): a member, a session that only names an endpoint and a session
    without the receiver's proof record nothing; the signed receiver records one event, and the ledger refuses a second effect
    for it, an effect of another kind, an effect for another endpoint and any event of a revoked endpoint."""
    owner, base, _ = agency
    path = base + PATH + "/endpoints"
    bind = bind_of()
    live, gone = create(api, path, owner, {"provider": PROVIDER}), create(api, path, owner, {"provider": PROVIDER})
    accepted = deliver(api, event("spend"), endpoint=live["id"], secret=live["secret"])
    assert accepted.status_code == 201 and api.post(path + "/" + gone["id"] + "/revoke", headers=owner["headers"]).status_code == 200
    if bind.dialect.name != "postgresql":
        pytest.skip("Row policies and the receiver's proof exist on PostgreSQL only")
    tenant, endpoint = owner["tenant"], live["id"]
    def event_of():
        return {"id": str(uuid4()), "tenant": tenant, "endpoint": endpoint, "provider": PROVIDER, "external": uuid4().hex, "digest": uuid4().hex + uuid4().hex, "result": '{"kind":"spend"}'}
    for refused in (dict(actor=owner["id"], tenant=tenant, sign=True), dict(actor=owner["id"], tenant=tenant, sign=True, endpoint=endpoint),
                    dict(actor=webhooks.RECEIVER, tenant=tenant, endpoint=endpoint), dict(actor=webhooks.RECEIVER, tenant=tenant, sign=True, endpoint=str(uuid4()))):
        assert raw(bind, RAW_EVENT, event_of(), **refused) == "42501", refused
    stranger = account(api, "Elsewhere")
    assert raw(bind, RAW_EVENT, event_of(), actor=webhooks.RECEIVER, tenant=stranger["tenant"], sign=True, endpoint=endpoint) == "42501"
    assert raw(bind, RAW_EVENT, event_of() | {"provider": "sandbox-other"}, actor=webhooks.RECEIVER, tenant=tenant, sign=True, endpoint=endpoint) == "42501"
    assert raw(bind, RAW_EVENT, event_of() | {"endpoint": gone["id"]}, actor=webhooks.RECEIVER, tenant=tenant, sign=True, endpoint=gone["id"]) == "42501"
    # The receiver reads the endpoint it names and nothing else: without a tenant it sees that one endpoint, not the revoked
    # one; with the tenant it sees the events of that endpoint alone.
    with Session(bind) as db:
        set_context(db, actor=webhooks.RECEIVER)
        sign_actor(db, webhooks.RECEIVER)
        db.execute(text("SELECT set_config('amc.webhook_endpoint',:endpoint,true)"), {"endpoint": endpoint})
        assert db.scalar(text("SELECT count(*) FROM webhook_endpoints")) == 1
    # Control: the same statement as the signed receiver is accepted, and the ledger holds exactly one effect per event.
    recorded = event_of()
    assert raw(bind, RAW_EVENT, recorded, actor=webhooks.RECEIVER, tenant=tenant, sign=True, endpoint=endpoint) is None
    with Session(bind) as db:
        set_context(db, actor=webhooks.RECEIVER, tenant=tenant)
        sign_actor(db, webhooks.RECEIVER)
        db.execute(text("SELECT set_config('amc.webhook_endpoint',:endpoint,true)"), {"endpoint": endpoint})
        assert db.scalar(text("SELECT count(*) FROM webhook_events WHERE provider_event_id=:external"), {"external": recorded["external"]}) == 1
    def effect(event_id, kind="spend"):
        return {"id": str(uuid4()), "tenant": tenant, "endpoint": endpoint, "event": event_id, "kind": kind}

    receiver = dict(actor=webhooks.RECEIVER, tenant=tenant, sign=True, endpoint=endpoint)
    # Control: the receiver writes the one effect of the event it recorded; a second effect for it, and an effect for the
    # event the API already gave one, are refused by the key of the ledger.
    assert raw(bind, RAW_EFFECT, effect(recorded["id"]), **receiver) is None
    assert raw(bind, RAW_EFFECT, effect(recorded["id"]), **receiver) == "23505"
    assert raw(bind, RAW_EFFECT, effect(accepted.json()["id"]), **receiver) == "23505"
    assert raw(bind, RAW_EFFECT, effect(recorded["id"], "post"), **receiver) == "42501"
    assert raw(bind, RAW_EFFECT, effect(recorded["id"]) | {"endpoint": gone["id"]}, **receiver) == "42501"
    assert raw(bind, RAW_EFFECT, effect(recorded["id"]), **dict(receiver, endpoint=str(uuid4()))) == "42501"
    # A member does not write into the ledger either; the runtime login holds no right to change or delete a received event
    # or an effect, so the history is refused before the append-only trigger would need to speak.
    assert raw(bind, RAW_EFFECT, effect(recorded["id"]), actor=owner["id"], tenant=tenant, sign=True, endpoint=endpoint) == "42501"
    for statement in ("UPDATE webhook_events SET kind='post'", "DELETE FROM webhook_effects"):
        assert raw(bind, statement, {}, **receiver) == "42501"
    events = api.get(base + PATH + "/events", headers=owner["headers"]).json()
    assert Counter((item["provider_event_id"] == recorded["external"], item["effect"]["subject"] == "campaign-raw") for item in events) == {(False, False): 1, (True, True): 1}


def test_a_delivery_that_loses_the_race_to_its_own_twin_gets_the_twin_s_answer_and_records_nothing_more(api, agency, monkeypatch):
    """Run 79: the branch of two simultaneous deliveries of one event had no test and answered 500 on PostgreSQL — after its
    rollback it read the endpoint of an expired object, in a transaction that had lost the receiver's proof. The rival is
    written by another connection between the lookup and the insert (the clock is read exactly there): the same digest gets
    the answer of the rival, another digest a 409, and the ledger holds the rival's event alone either way. PostgreSQL only:
    SQLite locks the file instead of deciding by the unique key."""
    owner, base, _ = agency
    bind = bind_of()
    if bind.dialect.name != "postgresql":
        pytest.skip("The race is decided by the unique key on PostgreSQL; SQLite locks the file instead")
    created = create(api, base + PATH + "/endpoints", owner, {"provider": PROVIDER})
    endpoint, tenant = created["id"], owner["tenant"]
    real_clock, rivals = webhooks.clock, []

    def clock_with_rival(db):
        answer = real_clock(db)
        if rivals:
            rival = rivals.pop()
            assert raw(bind, RAW_EVENT, rival, actor=webhooks.RECEIVER, tenant=tenant, sign=True, endpoint=endpoint) is None
            assert raw(bind, RAW_EFFECT, {"id": str(uuid4()), "tenant": tenant, "endpoint": endpoint, "event": rival["id"], "kind": "spend"},
                       actor=webhooks.RECEIVER, tenant=tenant, sign=True, endpoint=endpoint) is None
        return answer

    monkeypatch.setattr(webhooks, "clock", clock_with_rival)
    twins = [event("spend"), event("spend")]
    for twin, same_digest in zip(twins, (True, False)):
        digest = hashlib.sha256(json.dumps(twin).encode()).hexdigest()
        rivals.append({"id": str(uuid4()), "tenant": tenant, "endpoint": endpoint, "provider": PROVIDER, "external": twin["id"],
                       "digest": digest if same_digest else uuid4().hex + uuid4().hex, "result": '{"kind":"spend","rival":true}'})
        delivered = deliver(api, twin, endpoint=endpoint, secret=created["secret"])
        assert rivals == []  # the rival was written between the lookup and the insert
        assert delivered.status_code == (200 if same_digest else 409), delivered.text
        assert delivered.json() == ({"kind": "spend", "rival": True} if same_digest else {"detail": "The event id was already used for a different delivery"}), delivered.text
    events = api.get(base + PATH + "/events", headers=owner["headers"]).json()
    assert Counter((item["provider_event_id"], item["effect"]["subject"]) for item in events) == Counter((twin["id"], "campaign-raw") for twin in twins), events


class SameConnection:
    """A bind whose only connection is the one the test holds, so startup reads the uncommitted partial state."""

    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_webhook_line():
    """With the webhook line installed whole the API starts; without its version table, or with another version, the same
    startup check refuses. Each partial state exists only inside one transaction of the migration owner, which is rolled
    back, and the check runs there as the unprivileged login the API uses."""
    from migrations.webhooks_contract import webhooks_installed

    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test")
            assert webhooks_installed(owner)
            for statement in ("DROP TABLE amc_acl.webhook_versions", "UPDATE amc_acl.webhook_versions SET version = 2", "INSERT INTO amc_acl.webhook_versions VALUES (2)"):
                owner.rollback()
                owner.begin()
                owner.execute(text(statement))
                assert not webhooks_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the webhook receiver"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
                assert webhooks_installed(owner)
        prepare_database(engine)
    finally:
        admin.dispose()
