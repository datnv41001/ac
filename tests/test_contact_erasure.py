"""B9 · Two administrators erase what a person typed, and nothing else changes.

After the erasure no table of the database holds the name, the number, the mail or the need, not even masked. The form still counts, its
place and money stay, and a person who asked not to be called stays blocked, also when somebody types the number in again. All people are
synthetic. Both databases walk the flow; PostgreSQL repeats the rules for a writer who holds the login of the application."""
import json
import os
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from agency_fixtures import account
from app import lead_desk
from app.access import set_context
from app.database import engine, prepare_database
from app.intake_places import day_of
from app.knowledge_models import KnowledgeCommand
from app.models import AuditEvent, User, new_id
from app.security import sign_actor
from knowledge_fixtures import accepted
from test_account_owner import bind_of, raw
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_intake_places import Places
from test_lead_desk import Desk, ago

PERSON = {"name": "Phạm Thị Diễm", "phone": "0900 000 345", "email": "Diem.Pham@example.com", "need": "Ốp tường bếp màu ngọc 37 m², gọi cô Diễm"}
OTHER = {"name": "Ngô Bá Khánh", "phone": "0900 000 712", "email": None, "need": "Lát nền kho 90 m²"}
STORE = {"lead_contacts", "lead_contact_masks"}
POSTGRES = pytest.mark.skipif(os.environ.get("AMC_TEST_PG") != "1", reason="Grants, row policies and the erasing function exist on PostgreSQL only")


class Office(Desk):
    """The desk with a second administrator, Bình: the owner asks, Bình decides."""

    def __init__(self, api, watched=False):
        self.earlier = {name: set(rows) for name, rows in tables()} if watched else None  # one PostgreSQL database serves every test
        super().__init__(api)
        self.second = reader(api, self.owner, "admin")
        accepted(api.put(self.tenant + "/staff/me", headers=self.second["headers"], json={"name": "Bình"}))

    def written(self, person=PERSON, n=0, **more):
        return accepted(self.form(n, **{**person, **more}))

    def ask(self, row, *more, who=None, scope="forms", reason="Khách gửi yêu cầu xóa ngày 02/01/2027", **fields):
        body = {"scope": scope, "form_ids": [row["form_id"], *(m["form_id"] for m in more)], "reason": reason}
        return self.act(self.lead(row["lead_id"]), "erasures", body | fields, who or self.owner)

    def decide(self, row, asked, decision="approve", who=None, lead=None, base=None, **fields):
        lead = lead or self.lead(row["lead_id"])
        return self.api.post(f"{base or self.base}/{lead['id']}/erasures/{asked['id']}/decisions", headers=(who or self.second)["headers"],
                             json={"expected_revision": lead["revision"], "decision": decision} | fields)

    def erase(self, *rows, **fields):
        return accepted(self.decide(rows[0], accepted(self.ask(*rows, **fields))))

    def shown(self, row, who=None):
        return next(f for f in self.lead(row["lead_id"], who)["forms"] if f["id"] == row["form_id"])

    def view(self, row, who=None, **more):
        return self.act(self.lead(row["lead_id"]), "contact", {"form_id": row["form_id"], "channel": "phone", "action": "view", "purpose": "quote_request",
                                                             "reason": "Xác nhận yêu cầu"} | more, who or self.owner)


def tables():
    """(table, every row as one text) of the whole database, past the row policies."""
    bind = bind_of()
    if bind.dialect.name == "sqlite":
        with bind.connect() as db:
            for name in inspect(bind).get_table_names():
                yield name, [" | ".join(map(str, row)) for row in db.execute(text(f'SELECT * FROM "{name}"'))]
        return
    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as owner:
        assert owner.info.dbname.startswith("amc_test")
        assert owner.execute("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user").fetchone()[0]
        for schema, name in owner.execute("SELECT schemaname, tablename FROM pg_tables WHERE schemaname NOT IN ('pg_catalog','information_schema')").fetchall():
            yield name, [row[0] for row in owner.execute(sql.SQL("SELECT t::text FROM {} t").format(sql.Identifier(schema, name)))]


def holding(desk, person):
    """The tables that hold any of what this person typed since the desk opened, in any writing: JSON escapes, capitals, separators in the
    number, the masked copy."""
    initials = " ".join(word[0] + "." for word in person["name"].split())
    words = [w.casefold() for w in (person["name"], person["phone"], person["email"], person["need"], re.split(r" \d", person["need"])[0], initials, "••• " + person["phone"][-3:]) if w]
    number, found = re.sub(r"\D", "", person["phone"])[-9:], set()
    for name, rows in tables():
        for row in set(rows) - desk.earlier.get(name, set()):
            row = unicodedata.normalize("NFC", re.sub(r"\\+u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), row)).casefold()
            if any(word in row for word in words) or number in re.sub(r"[\s().\-/]", "", row):
                found.add(name)
    return found


def test_nothing_of_the_person_is_left_in_any_table(api):
    desk = Office(api, watched=True)
    row, other = desk.written(), desk.written(OTHER)
    accepted(desk.view(row))
    accepted(desk.act(desk.lead(row["lead_id"]), "contact", {"form_id": row["form_id"], "channel": "email", "action": "block", "reason": "Khách không muốn nhận thư"}))
    assert holding(desk, PERSON) == holding(desk, OTHER) == STORE  # the search finds it, and it lies nowhere else
    done = desk.erase(row)
    assert (done["decision"], done["asked_by"], done["decided_by"]) == ("approved", desk.owner["id"], desk.second["id"])
    assert holding(desk, PERSON) == set()
    assert holding(desk, OTHER) == STORE and accepted(desk.view(other))["value"] == OTHER["phone"]


def test_exactly_the_named_forms_are_erased_and_the_card_still_counts_them(api):
    desk = Office(api)
    row, twin = desk.written(), desk.written(n=1)
    assert twin["lead_id"] == row["lead_id"]
    before = desk.lead(row["lead_id"])
    asked = accepted(desk.ask(row))
    assert desk.shown(row)["erasure"]["state"] == "asked" and desk.shown(row)["contact"]["phone"] == "••• 345"
    accepted(desk.decide(row, asked))
    for who in (desk.owner, desk.editor, desk.viewer):
        gone, kept = desk.shown(row, who), desk.shown(twin, who)
        assert gone["contact"] == {"masked": True, "erased": True, "name": None, "phone": None, "email": None, "need": None}
        assert (gone["erasure"]["state"], gone["erasure"]["by"]) == ("erased", desk.second["id"]) and gone["erasure"]["at"]
        assert kept["contact"]["name"] == "P. T. D." and kept["erasure"] == {"state": "kept", "keep_until": None, "overdue": False}
    after = desk.lead(row["lead_id"])
    assert len(after["forms"]) == 2 and after["consents"] == before["consents"] and after["revision"] == before["revision"]
    closed = desk.view(row)
    assert closed.status_code == 409 and "đã được xóa" in closed.json()["detail"]
    assert accepted(desk.view(twin, channel="email", purpose="newsletter"))["value"] == PERSON["email"]
    assert desk.ask(row).status_code == 409  # there is nothing left to ask for


def test_the_counts_by_place_stay(api):
    desk = Office(api)
    places = Places(api, desk.owner, desk.client)
    place = places.place("SR-01")
    rows = [desk.written(place_id=place["id"]), desk.written(OTHER)]
    before = places.read("/report"), len(desk.leads())
    assert before[0]["total"]["forms"] == 2 and before[1] == 2
    for row in rows:
        desk.erase(row)
    assert (places.read("/report"), len(desk.leads())) == before


def test_the_person_who_asked_never_approves(api):
    desk = Office(api)
    row = desk.written()
    asked = accepted(desk.ask(row))
    refused = desk.decide(row, asked, who=desk.owner)
    assert refused.status_code == 409 and "Người duyệt được: Bình." in refused.json()["detail"]
    assert desk.decide(row, asked, "reject", who=desk.owner).status_code == desk.decide(row, asked, "withdraw").status_code == 409
    for who in (desk.editor, desk.viewer, desk.contact):
        assert desk.decide(row, asked, who=who).status_code == desk.ask(row, who=who).status_code == 404
    change_fixture_membership(api, desk.owner["tenant"], desk.second["id"], "editor")
    assert "chưa có quản trị viên thứ hai" in desk.decide(row, asked, who=desk.owner).json()["detail"]
    assert desk.decide(row, asked).status_code == 404
    assert accepted(desk.view(row))["value"] == PERSON["phone"]


def test_raw_sql_of_one_person_erases_nothing(api):
    """The same login as the application, without the application: every way around the second person is refused by the database."""
    desk = Office(api, watched=True)
    row, other, second = desk.written(), desk.written(OTHER), desk.second
    asked = accepted(desk.ask(row))
    bind, values = bind_of(), {"t": desk.owner["tenant"], "c": desk.client, "r": asked["id"], "f": row["form_id"], "o": other["form_id"],
                               "me": desk.owner["id"], "them": second["id"], "n": new_id(), "both": json.dumps([row["form_id"], other["form_id"]]),
                               "one": json.dumps([other["form_id"]]), "gone": json.dumps([new_id()])}
    me = dict(actor=desk.owner, tenant=desk.owner["tenant"])
    decision = "INSERT INTO lead_erasure_decisions (request_id,tenant_id,client_id,asked_by,decision,decided_by,decided_at) VALUES (:r,:t,:c,{},'approved',:me,CURRENT_TIMESTAMP)"
    request = "INSERT INTO lead_erasure_requests (id,tenant_id,client_id,lead_id,scope,form_ids,reason,request_key,asked_by,asked_at) VALUES (:n,:t,:c,:n,'forms',{},'x',:n,:me,CURRENT_TIMESTAMP)"
    given = ":{}" if bind.dialect.name == "sqlite" else "CAST(:{} AS jsonb)"

    def refused(statement, **who):
        return raw(bind, statement, {k: v for k, v in values.items() if re.search(rf"(?<!:):{k}\b", statement)}, **(me | who))

    for statement, words in (("DELETE FROM lead_contact_masks WHERE form_id=:f", "two administrators"), ("DELETE FROM lead_contacts WHERE form_id=:f", "two administrators"),
                             ("UPDATE lead_contacts SET name='x' WHERE form_id=:f", "not changed"), ("UPDATE lead_contact_masks SET name='x' WHERE form_id=:f", "not changed"),
                             (decision.format(":me"), "lead_erasure_two_people"), (decision.format(":them"), "FOREIGN KEY"),
                             (f"UPDATE lead_erasure_requests SET form_ids={given.format('both')} WHERE id=:r", "append-only"),
                             ("UPDATE lead_erasure_requests SET asked_by=:them WHERE id=:r", "append-only"), ("DELETE FROM lead_erasure_requests WHERE id=:r", "append-only")):
        if bind.dialect.name == "postgresql":  # the login holds no such right at all, whoever signs
            assert refused(statement) == refused(statement, actor=second) == "42501", statement
        else:
            with pytest.raises(DBAPIError, match=words), bind.begin() as db:
                db.execute(text(statement), {k: v for k, v in values.items() if re.search(rf":{k}\b", statement)})
    for forms in ("gone", "both"):  # a form nobody knows; a form that already waits
        assert refused(request.format(given.format(forms))) in ("refused", "55000")
    assert refused(request.format(given.format("one"))) is None  # the same words with a form that is kept: one person may ask
    if bind.dialect.name == "postgresql":
        door = "SELECT amc_acl.decide_lead_erasure(:r,'approved')"
        assert refused(door) == refused(door, sign=False) == refused(door, actor=second, sign=False) == "42501"
        rival = account(api, "Rival")
        for who in (desk.editor, desk.viewer, desk.contact, rival):
            assert refused(door, actor=who) == "42501"
        assert refused(door, actor=rival, tenant=rival["tenant"]) == "42501"
        assert refused(request.format(given.format("one")).replace(":me", ":them")) == "42501"  # in the name of somebody else
        assert refused("SELECT amc_acl.decide_lead_erasure(:r,'rejected')") == "23514"
        assert refused("SELECT amc_acl.lead_erasure_agreed(:t,:c,:f)") == "42501"
    assert holding(desk, PERSON) == holding(desk, OTHER) == STORE
    accepted(desk.decide(row, asked))
    # What was erased does not come back, and the record of it stays.
    back = "INSERT INTO lead_contacts (form_id,tenant_id,client_id,brand_id,name,phone,need,recorded_by,recorded_at) VALUES (:f,:t,:c,:b,'x','1','x',:me,CURRENT_TIMESTAMP)"
    values["b"] = desk.brand
    assert refused(back) in ("refused", "42501")
    for statement in ("DELETE FROM lead_erasure_decisions WHERE request_id=:r", "UPDATE lead_erasure_decisions SET decided_by=:me WHERE request_id=:r"):
        assert refused(statement) in ("refused", "42501")
    assert desk.shown(row)["erasure"]["state"] == "erased" and holding(desk, PERSON) == set()


def test_a_number_that_asked_not_to_be_called_stays_blocked(api):
    desk = Office(api)
    row = desk.written()
    accepted(desk.act(desk.lead(row["lead_id"]), "contact", {"form_id": row["form_id"], "channel": "phone", "action": "block", "reason": "Khách xin đừng gọi"}))
    desk.erase(row)
    assert desk.shown(row)["guard"]["phone"]["blocked"]
    again = desk.written(phone="+84 (0) 900.000.345", email=None, received_at=ago(minutes=5))
    assert again["lead_id"] == row["lead_id"] and again["matched_on"] == ["phone"]
    assert desk.shown(again)["guard"]["phone"]["blocked"]
    for action in ("view", "prepare"):
        refused = desk.view(again, action=action)
        assert refused.status_code == 409 and "ngừng liên hệ" in refused.json()["detail"]


def test_another_customer_and_another_agency_find_nothing(api):
    desk, foreign = Office(api), Office(api)
    row = desk.written()
    asked, lead = accepted(desk.ask(row)), desk.lead(row["lead_id"])
    client, brand, _ = desk.customer("Khách hàng khác")
    elsewhere = f"{desk.tenant}/clients/{client}/leads"
    there = accepted(desk.form(base=elsewhere, brand_id=brand))
    [card] = desk.leads(base=elsewhere)
    body = {"scope": "forms", "form_ids": [row["form_id"]], "reason": "Khách yêu cầu", "expected_revision": card["revision"]}
    assert desk.decide(row, asked, who=foreign.owner, lead=lead).status_code == desk.decide(row, asked, who=foreign.second, lead=lead).status_code == 404
    assert desk.decide(row, asked, lead=card, base=elsewhere).status_code == 404
    assert desk.decide(row, asked, lead=lead, base=elsewhere).status_code == 404
    assert desk.decide(row, {"id": new_id()}).status_code == 404
    assert desk.post(f"/{card['id']}/erasures", body, base=elsewhere).status_code == 404
    assert desk.post(f"/{card['id']}/erasures", body).status_code == desk.ask(row, form_ids=[there["form_id"]]).status_code == 404
    assert desk.act(lead, "erasures", body, foreign.owner).status_code == 404
    assert desk.shown(row)["erasure"]["state"] == "asked"


def test_one_form_and_the_whole_person_are_two_requests(api):
    desk = Office(api)
    first, second = desk.written(), desk.written(n=1)
    assert desk.ask(first, scope="person").status_code == 409  # not everything on the card
    asked = accepted(desk.ask(first, second, scope="person"))
    assert desk.ask(first).status_code == 409  # already waiting
    third = desk.written(n=1)
    late = desk.decide(first, asked)
    assert late.status_code == 409 and "thêm phiếu" in late.json()["detail"]
    accepted(desk.decide(first, asked, "reject"))
    desk.erase(first, second, third, scope="person")
    lead = desk.lead(first["lead_id"])
    assert [f["erasure"]["state"] for f in lead["forms"]] == ["erased"] * 3
    assert [q["decision"] for q in lead["erasures"]] == ["rejected", "approved"]


def test_a_request_is_repeated_taken_back_and_decided_once(api):
    desk = Office(api)
    row, key = desk.written(), uuid4().hex
    asked = accepted(desk.ask(row, key=key))
    assert accepted(desk.ask(row, key=key)) == asked and desk.ask(row, key=key, reason="Lý do khác").status_code == 409
    accepted(desk.decide(row, asked, "withdraw", who=desk.owner))
    assert desk.decide(row, asked).status_code == 409 and desk.shown(row)["erasure"]["state"] == "kept"
    asked, stale = accepted(desk.ask(row)), desk.lead(row["lead_id"])
    desk.written(n=1)
    assert desk.decide(row, asked, lead=stale).status_code == 409  # the card was read before the second form came
    assert desk.act(stale, "erasures", {"scope": "forms", "form_ids": [row["form_id"]], "reason": "Khách yêu cầu"}, desk.owner).status_code == 409
    done = accepted(desk.decide(row, asked))
    assert accepted(desk.decide(row, asked, lead=stale)) == done and desk.decide(row, asked, "reject").status_code == 409
    for wrong in ({"form_ids": []}, {"form_ids": [row["form_id"]] * 2}, {"reason": " "}, {"reason": "Gọi 0900 000 345"}, {"scope": "all"}):
        assert desk.ask(row, **wrong).status_code == 422, wrong
    with Session(bind_of()) as db:
        set_context(db, actor=desk.owner["id"], tenant=desk.owner["tenant"])
        sign_actor(db, desk.owner["id"])
        trail = list(db.scalars(select(AuditEvent).filter_by(tenant_id=desk.owner["tenant"], subject_id=row["lead_id"]).order_by(AuditEvent.occurred_at)))
    assert [(e.event, e.user_id) for e in trail] == [("lead.erasure_asked", desk.owner["id"]), ("lead.erasure_withdrawn", desk.owner["id"]),
                                                     ("lead.erasure_asked", desk.owner["id"]), ("lead.contact_erased", desk.second["id"])]
    assert trail[-1].details["form_ids"] == [row["form_id"]]


@pytest.mark.parametrize("reason", ["Khách Diễm yêu cầu xóa", "Yêu cầu của pham thi diem", "Chị thị diễm gửi đơn", "Diễm yêu cầu xóa", "Khách Diem yêu cầu xóa",
                                    "Chị diễm yêu cầu xóa", "Diem.Pham xin xóa"])
def test_a_reason_that_stays_does_not_carry_the_name(api, reason):
    desk = Office(api)
    row = desk.written()
    refused = desk.ask(row, reason=reason)
    assert refused.status_code == 409 and "đừng ghi tên" in refused.json()["detail"]
    accepted(desk.ask(row, reason="Khách yêu cầu xóa, đơn số 12"))


def test_another_word_with_the_same_letters_is_no_name(api):
    desk = Office(api)
    row = desk.written({**PERSON, "name": "Nguyễn Thu Hằng"})
    assert desk.ask(row, reason="Chị Hằng yêu cầu xóa").status_code == 409
    accepted(desk.ask(row, reason="Khách hàng yêu cầu xóa"))


def test_a_form_moved_to_another_card_is_not_erased_unseen(api):
    desk = Office(api)
    row, twin = desk.written(), desk.written(n=1)
    asked = accepted(desk.ask(row, twin))
    accepted(desk.act(desk.lead(row["lead_id"]), "placements", {"form_id": twin["form_id"], "to_lead": None, "reason": "Người khác"}))
    refused = desk.decide(row, asked)
    assert refused.status_code == 409 and "chuyển sang thẻ khác" in refused.json()["detail"]
    assert all(f["erasure"]["state"] != "erased" for lead in desk.leads() for f in lead["forms"])
    accepted(desk.decide(row, asked, "reject"))


@POSTGRES
def test_a_type_of_the_session_never_runs_as_the_owner(api):
    """A login that could create a type called «text» would have it run inside the functions of the owner: it may create nothing temporary,
    and the functions of this module name the temporary schema last."""
    desk = Office(api)
    if bind_of().dialect.name != "postgresql":
        pytest.skip("PostgreSQL arm only")
    with engine.connect() as db:
        assert not db.scalar(text("SELECT has_database_privilege(current_user,current_database(),'TEMP')"))
        with pytest.raises(DBAPIError) as refused:
            db.execute(text("CREATE DOMAIN pg_temp.text AS pg_catalog.text"))
        assert refused.value.orig.sqlstate == "42501"
    with engine.connect() as db:
        paths = db.scalars(text("SELECT p.proconfig::text FROM pg_proc p WHERE p.pronamespace='amc_acl'::regnamespace AND (p.proname LIKE 'lead_%' OR p.proname='decide_lead_erasure')")).all()
    assert len(paths) >= 5 and all("pg_catalog, pg_temp" in path for path in paths), paths
    accepted(desk.ask(desk.written()))


def test_an_administrator_who_lost_the_right_asks_for_nothing_any_more(api):
    desk = Office(api)
    row, third = desk.written(), reader(api, desk.owner, "admin")
    asked = accepted(desk.ask(row, who=third))
    change_fixture_membership(api, desk.owner["tenant"], third["id"], "editor")
    refused = desk.decide(row, asked)
    assert refused.status_code == 409 and "không còn quyền" in refused.json()["detail"]
    if bind_of().dialect.name == "postgresql":
        assert raw(bind_of(), "SELECT amc_acl.decide_lead_erasure(:r,'approved')", {"r": asked["id"]}, actor=desk.second, tenant=desk.owner["tenant"]) == "42501"
    accepted(desk.decide(row, asked, "reject"))
    desk.erase(row)


def recorded_before(desk):
    """A form as the desk wrote it before the contacts left the journal: the masked copy in the event, the full one in a restricted record."""
    with Session(bind_of()) as db:
        set_context(db, actor=desk.owner["id"], tenant=desk.owner["tenant"])
        sign_actor(db, desk.owner["id"])
        s = lead_desk.Desk(db, db.get(User, desk.owner["id"]), desk.owner["tenant"], desk.client, desk.brand, write=True)
        body = lead_desk.Form(key=uuid4().hex, synthetic=True, brand_id=desk.brand, form="Biểu mẫu báo giá", page="/bao-gia", received_at=ago(hours=5),
                              consents=[{"purpose": "quote_request", "wording": "Tôi đồng ý được liên hệ"}], **PERSON)

        def make(at):
            form, lead = new_id(), new_id()
            s.insert(KnowledgeCommand, "restricted", operation="lead_contact", actor=s.actor, key="lead-contact:" + form, request_digest=s.keyed("contact", form),
                     snapshot_id=None, effective_at=at, queued_at=None, result={"form_id": form, **PERSON})
            _, count = lead_desk._leads(s)
            return {"n": count + 1, "form_id": form, "lead_id": lead, "joined": False, "matched_on": [], "differs_on": [], "candidates": [],
                    "match": {"phone": s.keyed("phone", lead_desk.phone_key(body.phone)), "email": s.keyed("email", lead_desk.mail_key(body.email))},
                    "request_key": s.keyed("request", body.key), "contact": lead_desk._masked(body), "by": s.actor, "at": at.isoformat(),
                    **body.model_dump(include={"brand_id", "form", "page", "received_at", "consents"})}, "internal", None
        return dict(s.command(lead_desk.FORM, body, make))


def test_a_form_from_before_stays_readable_and_says_it_cannot_be_erased_here(api):
    desk = Office(api, watched=True)
    old = recorded_before(desk)
    assert holding(desk, PERSON) == {"knowledge_commands"}
    shown = desk.shown(old, desk.viewer)
    assert shown["contact"]["name"] == "P. T. D." and shown["erasure"] == {"state": "old"}
    assert accepted(desk.view(old))["value"] == PERSON["phone"]
    refused = desk.ask(old)
    assert refused.status_code == 409 and "nhật ký" in refused.json()["detail"]
    new = desk.written(n=1)
    assert new["lead_id"] == old["lead_id"]
    assert desk.ask(new, scope="person").status_code == 409  # the person would stay in the journal
    desk.erase(new)
    assert [f["erasure"]["state"] for f in desk.lead(old["lead_id"])["forms"]] == ["old", "erased"]


def test_the_machine_only_reminds_of_a_contact_past_its_day(api, monkeypatch):
    desk = Office(api, watched=True)
    today, now = date.fromisoformat(day_of(datetime.now(timezone.utc))), datetime.now(timezone.utc)
    assert desk.form(**PERSON, keep_until=(today - timedelta(days=3)).isoformat()).status_code == 422
    row = desk.written(keep_until=today.isoformat())
    desk.written(OTHER)

    def page(**params):
        return accepted(api.get(desk.base, headers=desk.owner["headers"], params=params))

    assert desk.shown(row)["erasure"] == {"state": "kept", "keep_until": today.isoformat(), "overdue": False}
    assert page()["erasure"] == {"waiting": 0, "overdue": 0, "administrators": page()["erasure"]["administrators"]} and page(only="erasure")["total"] == 0
    monkeypatch.setattr(lead_desk.Desk, "now", lambda self: now + timedelta(days=1))
    assert desk.shown(row)["erasure"]["overdue"] and page()["erasure"]["overdue"] == 1 and page()["total"] == 2
    assert [lead["id"] for lead in page(only="erasure")["leads"]] == [row["lead_id"]]
    assert holding(desk, PERSON) == STORE  # the day passed and nothing was erased by itself
    asked = accepted(desk.ask(row, reason="Hết hạn giữ thông tin"))
    assert (page()["erasure"]["waiting"], page()["erasure"]["overdue"]) == (1, 0) and page(only="erasure")["total"] == 1
    accepted(desk.decide(row, asked))
    assert page(only="erasure")["total"] == 0 and page()["total"] == 2
    assert set(page()["erasure"]["administrators"]) == {desk.owner["id"], desk.second["id"]}


def test_a_repeated_form_keeps_its_answer_until_the_contact_is_erased(api):
    desk = Office(api, watched=True)
    sent = {"key": uuid4().hex, "received_at": ago(hours=1)}
    row = desk.written(**sent)
    assert row["contact"]["phone"] == "••• 345" and desk.written(**sent) == row
    desk.erase(row)
    assert desk.written(**sent) == row | {"contact": {"masked": True, "erased": True, "name": None, "phone": None, "email": None, "need": None}}
    assert holding(desk, PERSON) == set()


@POSTGRES
def test_the_login_of_the_application_reads_and_adds_and_nothing_more(api):
    desk = Office(api)
    if bind_of().dialect.name != "postgresql":
        pytest.skip("PostgreSQL arm only")
    accepted(desk.ask(desk.written()))
    may = {"lead_contacts": {"SELECT", "INSERT"}, "lead_contact_masks": {"SELECT", "INSERT"}, "lead_erasure_requests": {"SELECT", "INSERT"}, "lead_erasure_decisions": {"SELECT"}}
    with engine.connect() as db:
        for table, rights in may.items():
            held = {right for right in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER")
                    if db.scalar(text("SELECT has_table_privilege(current_user,:t,:r)"), {"t": "public." + table, "r": right})}
            assert held == rights, table
            assert not db.scalar(text("SELECT has_any_column_privilege(current_user,:t,'UPDATE')"), {"t": "public." + table})
            assert db.scalar(text("SELECT relrowsecurity AND relforcerowsecurity FROM pg_class WHERE oid=to_regclass(:t)"), {"t": "public." + table})

    def seen(who, sign=True):
        with Session(bind_of()) as db:
            set_context(db, actor=who["id"], tenant=desk.owner["tenant"])
            if sign:
                sign_actor(db, who["id"])
            return [db.scalar(text(f"SELECT count(*) FROM {table} WHERE tenant_id=:t"), {"t": desk.owner["tenant"]}) for table in may]

    assert seen(desk.owner) == seen(desk.second) == [1, 1, 1, 0]
    assert seen(desk.editor) == seen(desk.viewer) == [0, 1, 1, 0]  # the masked copy only
    assert seen(desk.contact) == seen(account(api, "Rival")) == seen(desk.owner, sign=False) == [0, 0, 0, 0]
    add = "INSERT INTO lead_contacts (form_id,tenant_id,client_id,brand_id,name,phone,need,recorded_by,recorded_at) VALUES (:f,:t,:c,:b,'x','1','x',:u,now())"
    values = {"f": new_id(), "t": desk.owner["tenant"], "c": desk.client, "b": desk.brand}
    for who, name in ((desk.editor, desk.editor), (desk.second, desk.owner)):
        assert raw(bind_of(), add, values | {"u": name["id"]}, actor=who, tenant=desk.owner["tenant"]) == "42501"


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_two_administrators_who_decide_at_once_leave_one_decision(api):
    desk = Office(api, watched=True)
    third, row = reader(api, desk.owner, "admin"), desk.written()
    asked, lead = accepted(desk.ask(row)), desk.lead(row["lead_id"])
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda job: desk.decide(row, asked, job[0], who=job[1], lead=lead), (("approve", desk.second), ("reject", third))))
    assert sorted(a.status_code for a in answers) == [200, 409]
    [request] = desk.lead(row["lead_id"])["erasures"]
    assert (request["decision"] == "approved") == (holding(desk, PERSON) == set())


@POSTGRES
def test_startup_refuses_a_partial_contact_store():
    from migrations.lead_contacts_contract import lead_contacts_installed
    from test_webhooks import SameConnection

    admin = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(os.environ["AMC_MIGRATION_DSN"]), poolclass=NullPool)
    try:
        with admin.connect() as owner:
            assert owner.scalar(text("SELECT current_database()")).startswith("amc_test") and lead_contacts_installed(owner)
            for statement in ("DROP TABLE amc_acl.lead_contact_versions", "UPDATE amc_acl.lead_contact_versions SET version = 2", "INSERT INTO amc_acl.lead_contact_versions VALUES (2)"):
                owner.rollback()
                owner.begin()
                owner.execute(text(statement))
                assert not lead_contacts_installed(owner)
                owner.execute(text("SET LOCAL ROLE amc_runtime"))
                with pytest.raises(RuntimeError, match="Run the migration publisher to install the contact store"):
                    prepare_database(SameConnection(admin.dialect, owner))
                owner.rollback()
        prepare_database(engine)
    finally:
        admin.dispose()
