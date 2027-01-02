"""C14 · A colleague is chosen by name: the list of the staff of a workspace, the name each person gives themselves, and the one
check that a person can be given work now. Both databases walk the flow; PostgreSQL repeats the rules for a writer outside the API."""
import json
import os

import psycopg
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from agency_fixtures import account
from app.access import set_context
from app.database import engine, prepare_database
from app.security import sign_actor
from app.staff_directory import can_take_work
from knowledge_fixtures import accepted
from test_account_owner import bind_of, raw
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader


def team_of(api, agency):
    owner, base, ((customer, _), _) = agency
    return {"owner": owner, "base": base, "customer": customer, **{role: reader(api, owner, role) for role in ("viewer", "editor", "admin")}}


def listed(api, team, actor):
    return accepted(api.get(team["base"] + "/staff", headers=actor["headers"]))


def rename(api, team, actor, name):
    return api.put(team["base"] + "/staff/me", headers=actor["headers"], json={"name": name})


def test_every_staff_member_reads_all_colleagues_by_name_and_role_without_an_address(api, agency):
    team = team_of(api, agency)
    accepted(rename(api, team, team["editor"], "  Lan   Anh "))
    accepted(rename(api, team, team["admin"], "Bình"))
    for who in ("owner", "admin", "editor", "viewer"):
        page = listed(api, team, team[who])
        assert page["you"] == team[who]["id"]
        assert [(row["name"], row["role"]) for row in page["members"][:2]] == [("Bình", "admin"), ("Lan Anh", "editor")]
        assert {row["id"]: row["role"] for row in page["members"]} == {team[r]["id"]: r for r in ("owner", "admin", "editor", "viewer")}
        assert all(set(row) == {"id", "name", "role"} for row in page["members"])
        assert "@" not in json.dumps(page) and "example.com" not in json.dumps(page)
    # the contact of a customer is no colleague and learns nothing, not even that the list exists
    assert team["customer"]["id"] not in {row["id"] for row in listed(api, team, team["owner"])["members"]}
    assert api.get(team["base"] + "/staff", headers=team["customer"]["headers"]).status_code == 404
    assert rename(api, team, team["customer"], "Khách").status_code == 404


def test_another_workspace_is_neither_read_nor_named(api, agency):
    team = team_of(api, agency)
    other = account(api, "OtherStaff")
    theirs = "/api/tenants/" + other["tenant"] + "/staff"
    assert api.get(team["base"] + "/staff", headers=other["headers"]).status_code == 404
    assert rename(api, team, other, "Người lạ").status_code == 404
    accepted(rename(api, team, team["owner"], "Chủ A"))
    mine = accepted(api.get(theirs, headers=other["headers"]))["members"]
    assert mine == [{"id": other["id"], "name": None, "role": "owner"}]
    assert not {other["id"]} & {row["id"] for row in listed(api, team, team["owner"])["members"]}


def test_a_name_is_one_line_is_no_address_and_can_be_taken_back(api, agency):
    team = team_of(api, agency)
    editor = team["editor"]
    for wrong in ("", "   ", "lan@example.com", "a" * 61, "Lan\nAnh", "Lan\u202eAnh", "Lan\u200bAnh", 7):
        assert rename(api, team, editor, wrong).status_code == 422, repr(wrong)
    assert api.put(team["base"] + "/staff/me", headers=editor["headers"], json={"name": "Lan", "user_id": team["admin"]["id"]}).status_code == 422
    accepted(rename(api, team, editor, "Lan"))
    accepted(rename(api, team, editor, "Lan"))
    accepted(rename(api, team, editor, "Lan Anh"))
    accepted(rename(api, team, editor, None))
    accepted(rename(api, team, editor, None))
    assert all(row["name"] is None for row in listed(api, team, editor)["members"])
    # every role of the staff may name themselves, and the name stays out of the trail
    for role in ("viewer", "editor", "admin", "owner"):
        accepted(rename(api, team, team[role], "Tên " + role))
    assert "Tên " not in json.dumps(accepted(api.get(team["base"] + "/audit", headers=team["owner"]["headers"])), ensure_ascii=False)


def test_a_person_who_lost_the_right_is_not_listed_and_takes_no_new_work(api, agency):
    team = team_of(api, agency)
    owner, editor = team["owner"], team["editor"]
    report = {"request_key": "staff-directory-1", "title": "Trang chậm", "detail": "Thử", "kind": "outage", "severity": "p3"}
    incident = accepted(api.post(team["base"] + "/support/incidents", headers=owner["headers"], json=report))

    def give(person):
        return api.post(f"{team['base']}/support/incidents/{incident['id']}/owner", headers=owner["headers"], json={"owner_id": person["id"]})

    assert accepted(give(editor))["owner_id"] == editor["id"]
    change_fixture_membership(api, owner["tenant"], editor["id"], "viewer")
    assert give(editor).status_code == 404
    assert give(team["customer"]).status_code == give(account(api, "Stranger")).status_code == 404
    assert accepted(give(team["admin"]))["owner_id"] == team["admin"]["id"]
    with Session(bind_of()) as db:
        set_context(db, actor=owner["id"], tenant=owner["tenant"])
        if db.get_bind().dialect.name == "postgresql":
            sign_actor(db, owner["id"])
        ask = lambda person, **roles: can_take_work(db, owner["tenant"], person["id"], **roles)  # noqa: E731
        assert [ask(p) for p in (owner, team["admin"], editor, team["customer"])] == [True, True, False, False]
        assert ask(editor, roles=("viewer", "editor")) and not ask(team["customer"], roles=("viewer", "editor"))


def test_the_name_leaves_with_the_membership(api, agency):
    """A reader becomes the contact of a customer and then loses the access: the row of the name goes with the membership."""
    team = team_of(api, agency)
    owner, person = team["owner"], team["viewer"]
    accepted(rename(api, team, person, "Người xem"))
    client = accepted(api.get(team["base"] + "/clients", headers=owner["headers"]))[0]["id"]
    scope = f"{team['base']}/members/{person['id']}/client-scope"
    accepted(api.put(scope, headers=owner["headers"], json={"client_id": client}))
    assert person["id"] not in {row["id"] for row in listed(api, team, owner)["members"]}
    assert api.delete(scope, headers=owner["headers"]).status_code == 204
    assert person["id"] not in {row["id"] for row in listed(api, team, owner)["members"]}


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Row policies and the directory function exist on PostgreSQL only")
def test_the_database_repeats_the_rules(api, agency):
    team = team_of(api, agency)
    bind = bind_of()
    if bind.dialect.name != "postgresql":
        pytest.skip("PostgreSQL arm only")
    tenant, editor, admin = team["owner"]["tenant"], team["editor"], team["admin"]
    other = account(api, "OtherStaffRaw")
    accepted(rename(api, team, admin, "Bình"))
    add = "INSERT INTO staff_names (tenant_id,user_id,name,updated_at) VALUES (:t,:u,:n,now())"
    own = dict(actor=editor, tenant=tenant)
    assert raw(bind, add, {"t": tenant, "u": admin["id"], "n": "Giả"}, **own) in ("42501", "23505")
    assert raw(bind, add, {"t": tenant, "u": team["viewer"]["id"], "n": "Giả"}, **own) == "42501"
    assert raw(bind, add, {"t": tenant, "u": editor["id"], "n": "Lan"}, **own, sign=False) == "42501"
    assert raw(bind, add, {"t": tenant, "u": other["id"], "n": "Lạ"}, actor=other, tenant=other["tenant"]) == "42501"
    assert raw(bind, add, {"t": tenant, "u": team["customer"]["id"], "n": "Khách"}, actor=team["customer"], tenant=tenant) == "42501"
    assert raw(bind, add, {"t": tenant, "u": editor["id"], "n": "a@b"}, **own) == "23514"
    assert raw(bind, add, {"t": tenant, "u": editor["id"], "n": "Lan"}, **own) is None
    assert raw(bind, "UPDATE staff_names SET user_id=:u WHERE user_id=:me", {"u": team["viewer"]["id"], "me": editor["id"]}, **own) == "42501"

    def seen(actor, at=tenant, sign=True):
        with Session(bind) as db:
            set_context(db, actor=actor["id"], tenant=at)
            if sign:
                sign_actor(db, actor["id"])
            members = db.execute(text("SELECT count(*) FROM memberships WHERE tenant_id=:t"), {"t": tenant}).scalar()
            names = db.execute(text("SELECT count(*) FROM staff_names")).scalar()
            return len(db.execute(text("SELECT * FROM amc_acl.staff_directory(:t)"), {"t": tenant}).all()), members, names

    # the function opens the list; the tables behind it stay as narrow as before
    assert seen(editor) == (4, 1, 1)
    assert seen(editor, sign=False)[0] == seen(team["customer"])[0] == seen(other)[0] == seen(other, at=other["tenant"])[0] == 0


@pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Real version table and startup check required")
def test_startup_refuses_a_partial_staff_directory():
    from migrations.staff_contract import staff_installed
    from test_webhooks import SameConnection

    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test") and staff_installed(owner)
            for statement in ("DROP TABLE amc_acl.staff_versions", "UPDATE amc_acl.staff_versions SET version = 2", "INSERT INTO amc_acl.staff_versions VALUES (2)"):
                owner.rollback()
                owner.begin()
                owner.execute(text(statement))
                assert not staff_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the staff directory"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
        prepare_database(engine)
    finally:
        admin.dispose()
