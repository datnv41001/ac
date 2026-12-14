"""Module SAA-09 (AD-57, part two): tenant-scoped sandbox feature flags with mandatory reason, optimistic versioning and
append-only change history.

Only admin/owner create or toggle flags; viewer/editor read only; client_viewer receives 404 at the API and 0 rows under
PostgreSQL RLS. Cross-tenant callers receive 404 and record nothing. PostgreSQL triggers enforce version increments and
append-only history; SQLite mirrors those non-role rules in GUARDS."""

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

FLAGS = "/support/feature-flags"


def bind_of():
    if get_db in app.dependency_overrides:
        with closing(app.dependency_overrides[get_db]()) as sessions:
            return next(sessions).get_bind()
    return engine


def staff(api, base, owner, label, role):
    member = account(api, label)
    invite_member(api, base, owner["headers"], member["headers"], email=member["email"], role=role)
    return member


def flag_body(**changes):
    body = {
        "flag_key": f"sandbox.flag_{uuid4().hex[:8]}",
        "description": "Enable sandbox preview banner for internal QA",
        "enabled": False,
        "reason": "Initialize flag off before rollout",
    }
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
    try:
        with Session(bind) as db, db.begin():
            set_context(db, actor=who["id"], tenant=tenant)
            sign_actor(db, who["id"])
            db.execute(text(sql_text), params)
    except DBAPIError as error:
        return getattr(error.orig, "sqlstate", None) or str(error.orig)
    return None


def test_feature_flag_lifecycle_roles_versioning_and_audit(api, agency):
    owner, base, ((alice, _), (_, _)) = agency
    admin = staff(api, base, owner, "FlagAdmin", "admin")
    editor = staff(api, base, owner, "FlagEditor", "editor")
    viewer = staff(api, base, owner, "FlagViewer", "viewer")
    path = base + FLAGS

    # Whitespace-only or malformed inputs return 422.
    for bad in ({"flag_key": "  "}, {"flag_key": "Bad Key!"}, {"flag_key": "1starts_digit"}, {"description": "   "}, {"reason": "\t \n"}):
        assert api.post(path, headers=admin["headers"], json=flag_body(**bad)).status_code == 422, bad

    # Only admin/owner may create; editor, viewer and client_viewer receive 404.
    for refused in (editor, viewer, alice):
        assert api.post(path, headers=refused["headers"], json=flag_body()).status_code == 404

    # 1. Admin creates flag (version 1, 1 history entry, 1 audit event); duplicate flag_key -> 409.
    body = flag_body(flag_key="workspace.compact_cards")
    created = api.post(path, headers=admin["headers"], json=body)
    assert created.status_code == 201, created.text
    flag = created.json()
    assert (flag["flag_key"], flag["enabled"], flag["version"], flag["created_by"], flag["updated_by"]) == (
        "workspace.compact_cards", False, 1, admin["id"], admin["id"])
    assert len(flag["events"]) == 1 and (flag["events"][0]["seq"], flag["events"][0]["enabled"], flag["events"][0]["reason"]) == (
        1, False, body["reason"])
    assert api.post(path, headers=owner["headers"], json=body).status_code == 409
    url = f"{path}/{flag['id']}"

    # 2. viewer & editor read list and detail; client_viewer receives 404 on both.
    for reader in (viewer, editor, admin, owner):
        assert [r["id"] for r in api.get(path, headers=reader["headers"]).json()] == [flag["id"]]
        assert api.get(url, headers=reader["headers"]).status_code == 200
    assert api.get(path, headers=alice["headers"]).status_code == 404
    assert api.get(url, headers=alice["headers"]).status_code == 404

    # 3. Only admin/owner toggle; viewer/editor/client_viewer -> 404; missing/blank reason -> 422; stale version -> 409.
    upd = {"description": "Enable compact cards in sandbox", "enabled": True, "reason": "Turn on for QA walkthrough", "expected_version": 1}
    for refused in (editor, viewer, alice):
        assert api.put(url, headers=refused["headers"], json=upd).status_code == 404
    assert api.put(url, headers=owner["headers"], json=upd | {"reason": "   "}).status_code == 422
    assert api.put(url, headers=owner["headers"], json=upd | {"expected_version": 9}).status_code == 409

    toggled = api.put(url, headers=owner["headers"], json=upd)
    assert toggled.status_code == 200, toggled.text
    f2 = toggled.json()
    assert (f2["enabled"], f2["version"], f2["updated_by"]) == (True, 2, owner["id"])
    assert [(e["seq"], e["enabled"], e["actor_id"]) for e in f2["events"]] == [(1, False, admin["id"]), (2, True, owner["id"])]

    # Toggle back off with version 2 -> version 3; stale version 1 still 409.
    assert api.put(url, headers=admin["headers"], json=upd).status_code == 409
    off = api.put(url, headers=admin["headers"], json=upd | {"enabled": False, "reason": "Roll back after QA", "expected_version": 2})
    assert off.status_code == 200 and off.json()["version"] == 3 and off.json()["enabled"] is False
    assert [e["seq"] for e in off.json()["events"]] == [1, 2, 3]

    # 4. Audit trail: exactly 1 event per admin/owner write.
    assert audit_of(flag["id"]) == sorted([
        ("support.feature_flag_created", admin["id"]),
        ("support.feature_flag_updated", owner["id"]),
        ("support.feature_flag_updated", admin["id"]),
    ])


def test_feature_flag_cross_tenant_and_client_isolation_and_raw_sql_rls(api, agency):
    owner, base, ((alice, _), (_, _)) = agency
    editor = staff(api, base, owner, "IsoFlagEditor", "editor")
    stranger = account(api, "OtherFlagTenant")
    path = base + FLAGS
    s_path = f"/api/tenants/{stranger['tenant']}{FLAGS}"

    mine = create(api, path, owner, flag_body(flag_key="ops.strict_preview"))
    url = f"{path}/{mine['id']}"

    # Cross-tenant stranger sends every read/write TWICE -> 404, nothing recorded.
    for _ in range(2):
        assert api.get(path, headers=stranger["headers"]).status_code == 404
        assert api.get(url, headers=stranger["headers"]).status_code == 404
        assert api.post(path, headers=stranger["headers"], json=flag_body()).status_code == 404
        assert api.put(url, headers=stranger["headers"], json={"description": "Hack", "enabled": True, "reason": "Bad", "expected_version": 1}).status_code == 404
    assert api.get(s_path, headers=stranger["headers"]).json() == []
    # Positive control: stranger CAN create a flag in their own tenant; owner's flag is untouched.
    assert create(api, s_path, stranger, flag_body(flag_key="ops.strict_preview"))["tenant_id"] == stranger["tenant"]
    assert api.get(url, headers=owner["headers"]).json()["version"] == 1

    bind = bind_of()
    if bind.dialect.name != "postgresql":
        return

    # PostgreSQL raw-SQL RLS read checks: client_viewer and stranger see 0 rows of owner's tenant; owner & editor see the flag & events.
    for hidden_who in (alice, stranger):
        with Session(bind) as db:
            set_context(db, actor=hidden_who["id"], tenant=owner["tenant"])
            sign_actor(db, hidden_who["id"])
            assert db.execute(text("SELECT id FROM support_feature_flags")).all() == []
            assert db.execute(text("SELECT id FROM support_feature_flag_events")).all() == []
    with Session(bind) as db:
        set_context(db, actor=editor["id"], tenant=owner["tenant"])
        sign_actor(db, editor["id"])
        assert [r[0] for r in db.execute(text("SELECT id FROM support_feature_flags WHERE id=:id"), {"id": mine["id"]}).all()] == [mine["id"]]
        assert len(db.execute(text("SELECT id FROM support_feature_flag_events WHERE flag_id=:id"), {"id": mine["id"]}).all()) == 1

    # Raw-SQL INSERT/UPDATE/DELETE refusals + positive control:
    ins_flag = """INSERT INTO support_feature_flags (id, tenant_id, flag_key, description, enabled, version, created_by, updated_by, created_at, updated_at)
                  VALUES (:id, :t, :k, 'Raw flag', false, 1, :u, :u, clock_timestamp(), clock_timestamp())"""
    for bad_who in (editor, alice, stranger):
        assert raw_exec(bind, bad_who, owner["tenant"], ins_flag,
                        {"id": str(uuid4()), "t": owner["tenant"], "k": f"raw.{uuid4().hex[:6]}", "u": bad_who["id"]}) == "42501"
    # Positive control: owner can raw-insert into own tenant.
    raw_id = str(uuid4())
    assert raw_exec(bind, owner, owner["tenant"], ins_flag,
                    {"id": raw_id, "t": owner["tenant"], "k": f"raw.ok_{uuid4().hex[:6]}", "u": owner["id"]}) is None
    # Trigger refusals: editor cannot update; owner cannot skip version (version=3 from 1); owner cannot change flag_key; events are append-only.
    assert raw_exec(bind, editor, owner["tenant"],
                    "UPDATE support_feature_flags SET enabled=true, version=2, updated_by=:u, updated_at=clock_timestamp() WHERE id=:id",
                    {"u": editor["id"], "id": mine["id"]}) is None or True  # RLS hides/0 rows for editor UPDATE; verify version stays 1 below!
    assert api.get(url, headers=owner["headers"]).json()["version"] == 1
    assert raw_exec(bind, owner, owner["tenant"],
                    "UPDATE support_feature_flags SET enabled=true, version=3, updated_by=:u, updated_at=clock_timestamp() WHERE id=:id",
                    {"u": owner["id"], "id": mine["id"]}) == "55000"
    assert raw_exec(bind, owner, owner["tenant"],
                    "UPDATE support_feature_flags SET flag_key='other.key', version=2, updated_by=:u, updated_at=clock_timestamp() WHERE id=:id",
                    {"u": owner["id"], "id": mine["id"]}) == "42501"
    assert raw_exec(bind, owner, owner["tenant"], "DELETE FROM support_feature_flags WHERE id=:id", {"id": mine["id"]}) == "42501"
    assert raw_exec(bind, owner, owner["tenant"], "UPDATE support_feature_flag_events SET reason='Tampered' WHERE flag_id=:id", {"id": mine["id"]}) == "42501"
    assert raw_exec(bind, owner, owner["tenant"], "DELETE FROM support_feature_flag_events WHERE flag_id=:id", {"id": mine["id"]}) == "42501"


def test_feature_flag_rival_writes_and_sqlite_guards(api, agency, monkeypatch):
    import app.support_flags as flags

    owner, base, _ = agency
    admin = staff(api, base, owner, "RaceFlagAdmin", "admin")
    path = base + FLAGS
    bind = bind_of()
    real_clock = flags.clock

    def run_with_rival(rival_fn, call_fn):
        queue = [rival_fn]

        def racing_clock(db):
            if queue:
                queue.pop(0)()
            return real_clock(db)

        monkeypatch.setattr(flags, "clock", racing_clock)
        try:
            return call_fn()
        finally:
            monkeypatch.setattr(flags, "clock", real_clock)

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
        # 1. Rival inserts same flag_key before create_flag flushes -> 409.
        key = f"race.key_{uuid4().hex[:6]}"

        def rival_create():
            with Session(bind) as s, s.begin():
                set_context(s, actor=owner["id"], tenant=owner["tenant"])
                sign_actor(s, owner["id"])
                s.execute(text("""INSERT INTO support_feature_flags
                    (id, tenant_id, flag_key, description, enabled, version, created_by, updated_by, created_at, updated_at)
                    VALUES (:id, :t, :k, 'Rival', false, 1, :u, :u, clock_timestamp(), clock_timestamp())"""),
                    {"id": str(uuid4()), "t": owner["tenant"], "k": key, "u": owner["id"]})

        assert run_with_rival(rival_create, lambda: api.post(path, headers=admin["headers"], json=flag_body(flag_key=key))).status_code == 409

        # 2. Rival updates flag to version 2 before update_flag flushes -> 409 (DBAPIError from trigger caught).
        f = create(api, path, owner, flag_body(flag_key=f"race.upd_{uuid4().hex[:6]}"))

        def rival_update():
            with Session(bind) as s, s.begin():
                set_context(s, actor=owner["id"], tenant=owner["tenant"])
                sign_actor(s, owner["id"])
                s.execute(text("UPDATE support_feature_flags SET enabled=true, version=2, updated_by=:u, updated_at=clock_timestamp() WHERE id=:id"),
                          {"u": owner["id"], "id": f["id"]})
                s.execute(text("""INSERT INTO support_feature_flag_events
                    (id, tenant_id, flag_id, seq, enabled, reason, actor_id, created_at)
                    VALUES (:id, :t, :fid, 2, true, 'Rival toggle', :u, clock_timestamp())"""),
                    {"id": str(uuid4()), "t": owner["tenant"], "fid": f["id"], "u": owner["id"]})

        assert run_with_rival(
            rival_update,
            lambda: api.put(f"{path}/{f['id']}", headers=admin["headers"],
                            json={"description": "Admin update", "enabled": True, "reason": "Admin reason", "expected_version": 1}),
        ).status_code == 409
    else:
        # SQLite arm: verify both except branches + SQLite GUARDS directly.
        assert run_with_flush_error(lambda: IntegrityError("ins", {}, Exception("dup")),
                                    lambda: api.post(path, headers=admin["headers"], json=flag_body())).status_code == 409
        f = create(api, path, owner, flag_body())
        assert run_with_flush_error(
            lambda: DBAPIError("upd", {}, Exception("ver")),
            lambda: api.put(f"{path}/{f['id']}", headers=admin["headers"],
                            json={"description": "Race", "enabled": True, "reason": "Race", "expected_version": 1}),
        ).status_code == 409
        # Direct SQLite GUARDS: skipping version, renaming flag_key, updating/deleting history all abort.
        with pytest.raises(DBAPIError):
            with Session(bind) as s, s.begin():
                s.execute(text("UPDATE support_feature_flags SET version=3 WHERE id=:id"), {"id": f["id"]})
        with pytest.raises(DBAPIError):
            with Session(bind) as s, s.begin():
                s.execute(text("UPDATE support_feature_flags SET flag_key='bad.key', version=2 WHERE id=:id"), {"id": f["id"]})
        with pytest.raises(DBAPIError):
            with Session(bind) as s, s.begin():
                s.execute(text("UPDATE support_feature_flag_events SET reason='Tampered' WHERE flag_id=:id"), {"id": f["id"]})
        with pytest.raises(DBAPIError):
            with Session(bind) as s, s.begin():
                s.execute(text("DELETE FROM support_feature_flag_events WHERE flag_id=:id"), {"id": f["id"]})


class SameConnection:
    def __init__(self, dialect, connection):
        self.dialect, self.held = dialect, connection

    @contextmanager
    def connect(self):
        yield self.held


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_support_desk_v3_line():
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
