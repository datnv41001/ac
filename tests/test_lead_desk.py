"""WF-01 · Lead-to-Client: «SOW đúng client. Hai form cùng lead và sửa giá sau signoff.»

Two forms of one person become one lead that keeps both forms and both consents. The lead, the statement of work signed by the contact of
that customer and the onboarding are read as one record. All people, numbers and addresses are synthetic.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from agency_fixtures import account, create
from app import lead_desk
from app.access import set_context
from app.knowledge_models import KnowledgeCommand
from app.lead_desk import mail_key, onboarding_for, phone_key
from app.models import User
from app.security import sign_actor
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_commercial import bind_of
from test_skill_packages import remove

TILES = {"client": "Gạch Minh Phát", "name": "Trần Thị Mai", "phones": ("0900 000 678", "+84 (0) 900.000.678"), "mail": "Mai.Tran@example.com",
         "purposes": ("quote_request", "newsletter"), "need": "Báo giá 200 m² gạch lát sân", "title": "Trang giới thiệu gạch lát sân", "price": "12000000"}
CLINIC = {"client": "Phòng khám Răng Việt", "name": "Lê Văn Hòa", "phones": ("84900000321", "0900-000-321"), "mail": "hoa@clinic.example.com",
          "purposes": ("appointment_request", "offers"), "need": "Tư vấn lịch khám cho nhân viên", "title": "Chiến dịch khám định kỳ", "price": "8500000"}


def ago(**kw):
    return (datetime.now(timezone.utc) - timedelta(**kw)).isoformat()


class Desk:
    """One agency with a customer, its brand, its contact who signs, and the staff around it."""
    def __init__(self, api, story=TILES):
        self.api, self.story, self.owner = api, story, account(api, "Agency")
        self.tenant = "/api/tenants/" + self.owner["tenant"]
        self.client, self.brand, self.contact = self.customer(story["client"])
        self.base = f"{self.tenant}/clients/{self.client}/leads"
        self.editor, self.viewer = reader(api, self.owner, "editor"), reader(api, self.owner, "viewer")

    def customer(self, name):
        client = create(self.api, self.tenant + "/clients", self.owner, {"name": name})["id"]
        contact = account(self.api, "Contact")
        invite_member(self.api, self.tenant, self.owner["headers"], contact["headers"], email=contact["email"], role="client_viewer", client_id=client)
        return client, self.new_brand(client, name), contact

    def new_brand(self, client, name):
        return create(self.api, self.tenant + "/brands", self.owner, {"client_id": client, "name": name})["id"]

    def post(self, route, body, who=None, base=None):
        return self.api.post((base or self.base) + route, headers=(who or self.owner)["headers"], json={"key": uuid4().hex} | body)

    def form(self, n=0, who=None, base=None, **more):
        """The n-th form of the person of the story: another way of writing the number, another page, another purpose."""
        story = self.story
        return self.post("/forms", {"synthetic": True, "brand_id": self.brand, "form": ("Biểu mẫu báo giá", "Biểu mẫu tải tài liệu")[n], "page": ("/bao-gia", "/tai-lieu")[n],
                                    "received_at": ago(hours=2 - n), "name": story["name"], "phone": story["phones"][n], "email": None, "need": story["need"],
                                    "consents": [{"purpose": story["purposes"][n], "wording": "Tôi đồng ý được liên hệ"}]} | more, who, base)

    def leads(self, who=None, base=None):
        return accepted(self.api.get(base or self.base, headers=(who or self.owner)["headers"]))["leads"]

    def lead(self, lead_id, who=None):
        return accepted(self.api.get(f"{self.base}/{lead_id}", headers=(who or self.owner)["headers"]))

    def act(self, lead, route, body, who=None):
        return self.post(f"/{lead['id']}/{route}", {"expected_revision": lead["revision"]} | body, who or self.editor)

    def sow(self, client=None, **more):
        return create(self.api, self.tenant + "/commercial/sows", self.editor, {
            "client_id": client or self.client, "title": self.story["title"], "scope": self.story["need"], "price_amount": self.story["price"],
            "currency": "VND", "request_key": uuid4().hex} | more)

    def sign(self, sow, who=None):
        now = sow["revisions"][-1]
        return self.api.post(f"{self.tenant}/commercial/sows/{sow['id']}/signoffs", headers=(who or self.contact)["headers"],
                             json={"revision": now["revision"], "digest": now["digest"]})

    def revise(self, sow, price):
        now = sow["revisions"][-1]
        return accepted(self.api.post(f"{self.tenant}/commercial/sows/{sow['id']}/revisions", headers=self.editor["headers"], json={
            "base_revision": now["revision"], "scope": now["scope"], "price_amount": price, "currency": "VND", "reason": "Khách thêm hạng mục"}))

    def journal(self, client=None):
        with Session(bind_of()) as db:
            set_context(db, actor=self.owner["id"], tenant=self.owner["tenant"])
            sign_actor(db, self.owner["id"])
            return [(row.visibility, row.result) for row in db.scalars(select(KnowledgeCommand).filter_by(client_id=client or self.client))]

    def given(self, brand):
        """What the next step reads with the session of its own request."""
        with Session(bind_of()) as db:
            set_context(db, actor=self.editor["id"], tenant=self.owner["tenant"])
            sign_actor(db, self.editor["id"])
            return onboarding_for(db, User(id=self.editor["id"]), self.owner["tenant"], self.client, brand)

    def open(self, lead, sow, who=None, **more):
        now = sow["revisions"][-1]
        return self.act(lead, "onboarding", {"brand_id": self.brand, "sow_revision": now["revision"], "sow_digest": now["digest"]} | more, who)


@pytest.mark.parametrize("story", [TILES, CLINIC], ids=["tiles", "clinic"])
def test_two_forms_become_one_lead_and_the_chain_to_onboarding_is_one_record(api, story):
    desk = Desk(api, story)
    # 1. Two forms with their own request keys; the number is written in two ways.
    first, second = accepted(desk.form(0)), accepted(desk.form(1))
    assert first["form_id"] != second["form_id"] and first["lead_id"] == second["lead_id"]
    assert (first["joined"], second["joined"], second["matched_on"]) == (False, True, ["phone"])
    lead, = desk.leads()
    assert [(f["id"], f["form"], f["page"], f["contact"]["phone"]) for f in lead["forms"]] == [
        (first["form_id"], "Biểu mẫu báo giá", "/bao-gia", "••• " + phone_key(story["phones"][0])[-3:]),
        (second["form_id"], "Biểu mẫu tải tài liệu", "/tai-lieu", "••• " + phone_key(story["phones"][1])[-3:])]
    # Each consent keeps its purpose and the form it came from.
    assert [(c["purpose"], c["form_id"], c["page"]) for c in lead["consents"]] == [
        (story["purposes"][0], first["form_id"], "/bao-gia"), (story["purposes"][1], second["form_id"], "/tai-lieu")]
    # 2. The statement of work of this customer; onboarding waits for the signature of the customer's own contact.
    sow = desk.sow()
    accepted(desk.act(lead, "scope", {"sow_id": sow["id"]}))
    lead = desk.lead(lead["id"])
    assert (lead["state"], lead["scope"]["sow_id"], lead["scope"]["signed"]) == ("signoff_needed", sow["id"], False)
    assert desk.open(lead, sow).status_code == 409
    _, _, stranger = desk.customer("Khách hàng khác")
    assert desk.sign(sow, stranger).status_code == 404
    accepted(desk.sign(sow))
    lead = desk.lead(lead["id"])
    assert (lead["state"], lead["scope"]["signed_by"]) == ("signed", desk.contact["id"])
    # 3. Onboarding: one record a person reads, with both forms, both consents, the signed scope and the brand to set up.
    accepted(desk.open(lead, sow))
    lead = desk.lead(lead["id"], desk.viewer)
    assert (lead["state"], len(lead["forms"]), len(lead["consents"])) == ("onboarding", 2, 2)
    assert {k: lead["onboarding"][k] for k in ("lead_id", "brand_id", "sow_id", "sow_digest", "opened_by", "state")} == {
        "lead_id": lead["id"], "brand_id": desk.brand, "sow_id": sow["id"], "sow_digest": sow["revisions"][0]["digest"], "opened_by": desk.editor["id"], "state": "in_force"}
    # 4. A price changed after the signature needs a new one, and the onboarding is confirmed again on the new terms.
    dearer = desk.revise(sow, "15500000")
    lead = desk.lead(lead["id"])
    assert (lead["state"], lead["scope"]["signed"], lead["scope"]["signed_before"], lead["onboarding"]["state"]) == ("signoff_needed", False, True, "signoff_needed")
    assert desk.open(lead, dearer).status_code == 409 and desk.open(lead, sow).status_code == 409
    accepted(desk.sign(dearer))
    lead = desk.lead(lead["id"])
    assert (lead["state"], lead["onboarding"]["state"], lead["scope"]["price_amount"]) == ("confirm_onboarding", "terms_changed", "15500000.00")
    assert desk.open(lead, sow).status_code == 409  # the terms that were signed before
    accepted(desk.open(lead, dearer))
    lead = desk.lead(lead["id"])
    assert (lead["state"], lead["onboarding"]["revision"], lead["onboarding"]["sow_revision"]) == ("onboarding", 2, 2)
    assert desk.open(lead, dearer).status_code == 409  # already open on these terms


def test_a_person_says_not_the_same_person_and_takes_it_back(api):
    desk = Desk(api)
    first = accepted(desk.form(0))
    # A colleague on the same line: the forms are put together, and the desk says that the address differs.
    accepted(desk.form(0, email="mai@example.com"))
    second = accepted(desk.form(1, name="Nguyễn Văn Bình", email="binh@example.com"))
    assert second["lead_id"] == first["lead_id"]
    lead, = desk.leads()
    assert lead["forms"][-1]["differs_on"] == ["email"]
    apart = {"form_id": second["form_id"], "to_lead": None, "reason": "Hai người dùng chung số bàn"}
    split = accepted(desk.act(lead, "placements", apart))
    leads = {row["id"]: row for row in desk.leads()}
    assert set(leads) == {first["lead_id"], split["lead_id"]} and split["lead_id"] != first["lead_id"]
    # Every form and every consent went with its own person; nothing was lost.
    assert [f["id"] for f in leads[split["lead_id"]]["forms"]] == [second["form_id"]] == [c["form_id"] for c in leads[split["lead_id"]]["consents"]]
    # The card of the other person no longer says why the form was once put with the first one.
    assert (leads[split["lead_id"]]["forms"][0]["matched_on"], leads[split["lead_id"]]["forms"][0]["differs_on"]) == ([], [])
    assert second["form_id"] not in json.dumps(leads[first["lead_id"]]["consents"]) and len(leads[first["lead_id"]]["consents"]) == 2
    # The number now belongs to two people: a form with the number alone is not guessed, one with the address is.
    third, fourth = accepted(desk.form(1)), accepted(desk.form(1, email=" BINH@example.com "))
    assert not third["joined"] and set(third["candidates"]) == set(leads)
    assert (fourth["lead_id"], fourth["matched_on"]) == (split["lead_id"], ["email", "phone"])
    # A person decides for the form that waited, and may bring the two leads together again.
    alone = desk.lead(third["lead_id"])
    assert set(alone["candidates"]) == set(leads)
    accepted(desk.act(alone, "placements", {"form_id": third["form_id"], "to_lead": first["lead_id"], "reason": "Mai xác nhận qua điện thoại"}))
    assert third["form_id"] in [f["id"] for f in desk.lead(first["lead_id"])["forms"]]
    for form in list(desk.lead(split["lead_id"])["forms"]):
        accepted(desk.act(desk.lead(split["lead_id"]), "placements", {"form_id": form["id"], "to_lead": first["lead_id"], "reason": "Cùng một người, hai tên"}))
    lead, = desk.leads()
    assert len(lead["forms"]) == len(lead["consents"]) == 5
    assert [p["reason"] for p in lead["placements"]][0] == "Hai người dùng chung số bàn"


def test_the_only_form_and_a_lead_with_a_scope_are_not_emptied(api):
    desk = Desk(api)
    a = accepted(desk.form(0))
    b = accepted(desk.form(0, phone="0900 000 111"))
    lead, other = desk.lead(a["lead_id"]), desk.lead(b["lead_id"])
    assert desk.act(lead, "placements", {"form_id": a["form_id"], "to_lead": None, "reason": "Không có gì để tách"}).status_code == 409
    sow = desk.sow()
    accepted(desk.act(lead, "scope", {"sow_id": sow["id"]}))
    lead = desk.lead(lead["id"])
    assert desk.act(lead, "placements", {"form_id": a["form_id"], "to_lead": b["lead_id"], "reason": "Cùng người"}).status_code == 409
    assert desk.act(other, "scope", {"sow_id": sow["id"]}).status_code == 409  # one statement of work belongs to one lead
    accepted(desk.act(other, "placements", {"form_id": b["form_id"], "to_lead": a["lead_id"], "reason": "Cùng người"}))
    assert api.get(f"{desk.base}/{b['lead_id']}", headers=desk.owner["headers"]).status_code == 404
    assert (len(desk.lead(a["lead_id"])["forms"]), desk.lead(a["lead_id"])["scope"]["sow_id"]) == (2, sow["id"])


def test_a_statement_of_work_or_a_brand_chosen_by_mistake_is_corrected(api):
    desk = Desk(api)
    sister, sow = desk.new_brand(desk.client, "Gạch cao cấp"), desk.sow()
    wrong, right = (accepted(desk.form(0, phone=phone))["lead_id"] for phone in ("0900 000 111", "0900 000 222"))
    assert desk.act(desk.lead(wrong), "scope", {"sow_id": None}).status_code == 409  # nothing is linked yet
    accepted(desk.act(desk.lead(wrong), "scope", {"sow_id": sow["id"]}))
    accepted(desk.act(desk.lead(wrong), "scope", {"sow_id": None}))
    assert (desk.lead(wrong)["state"], desk.lead(wrong)["scope"]) == ("new", None)
    accepted(desk.act(desk.lead(right), "scope", {"sow_id": sow["id"]}))
    accepted(desk.sign(sow))
    accepted(desk.open(desk.lead(right), sow))
    assert desk.act(desk.lead(right), "scope", {"sow_id": None}).status_code == 409  # onboarding stands on it
    accepted(desk.open(desk.lead(right), sow, brand_id=sister))
    opened = desk.lead(right)["onboarding"]
    assert (opened["brand_id"], opened["revision"], opened["state"]) == (sister, 2, "in_force")
    assert desk.given(desk.brand) is None and desk.given(sister)["id"] == opened["id"]


def test_a_person_with_fewer_rights_or_none_loses_the_contacts_at_once(api):
    desk = Desk(api)
    admin, tenant, key = reader(api, desk.owner, "admin"), desk.owner["tenant"], uuid4().hex
    sent = accepted(desk.form(0, admin, key=key, received_at=(at := ago(hours=1))))
    change_fixture_membership(api, tenant, admin["id"], "editor")
    assert desk.lead(sent["lead_id"], admin)["forms"][0]["contact"]["masked"]
    assert desk.form(0, admin, key=key, received_at=at).status_code == 404  # not even the answer of the earlier request
    remove(api, tenant, admin)
    for path in ("", "/" + sent["lead_id"]):
        assert api.get(desk.base + path, headers=admin["headers"]).status_code == 404
    assert desk.act(desk.lead(sent["lead_id"]), "scope", {"sow_id": desk.sow()["id"]}, admin).status_code == 404


def test_a_name_alone_never_joins_and_a_customer_or_an_agency_never_shares_a_lead(api):
    desk, foreign = Desk(api), Desk(api, CLINIC | {"phones": TILES["phones"], "name": TILES["name"]})
    here = accepted(desk.form(0))
    assert not accepted(desk.form(0, phone="0900 000 999"))["joined"]  # the same name, another number
    client, brand, _ = desk.customer("Khách hàng thứ hai")
    there = f"{desk.tenant}/clients/{client}/leads"
    elsewhere = accepted(desk.form(1, base=there, brand_id=brand))
    assert not elsewhere["joined"] and elsewhere["candidates"] == [] and len(desk.leads(base=there)) == 1
    assert not accepted(foreign.form(1))["joined"]
    # The stored digest of one number differs per customer and agency, so nobody can follow a person from one to another.
    kept = [desk.journal(), desk.journal(client), foreign.journal()]
    marks = [{result["match"]["phone"] for _, result in rows if "match" in result} for rows in kept]
    assert [len(found) for found in marks] == [2, 1, 1] and len(set.union(*marks)) == 4
    # A second brand of the same customer is the same customer: one lead, and the consent says for which brand it was given.
    sister = desk.new_brand(desk.client, "Gạch cao cấp")
    joined = accepted(desk.form(1, brand_id=sister))
    assert joined["lead_id"] == here["lead_id"]
    assert [c["brand_id"] for c in desk.lead(here["lead_id"])["consents"]] == [desk.brand, sister]
    # Another customer, brand or agency reads as an id that exists nowhere.
    lead = desk.lead(here["lead_id"])
    assert desk.form(0, brand_id=brand).status_code == 404
    assert api.get(f"{there}/{lead['id']}", headers=desk.owner["headers"]).status_code == 404
    assert api.get(desk.base, headers=foreign.owner["headers"]).status_code == 404
    assert api.get(desk.base, headers=desk.contact["headers"]).status_code == 404
    assert desk.act(lead, "scope", {"sow_id": desk.sow(client=client)["id"]}).status_code == 404
    assert desk.act(lead, "placements", {"form_id": here["form_id"], "to_lead": elsewhere["lead_id"], "reason": "Khác khách hàng"}).status_code == 404
    sow = desk.sow()
    accepted(desk.act(lead, "scope", {"sow_id": sow["id"]}))
    accepted(desk.sign(sow))
    assert desk.open(desk.lead(lead["id"]), sow, brand_id=brand).status_code == 404


def test_people_without_the_right_see_no_contact_and_cannot_record_one(api):
    desk = Desk(api)
    sent = accepted(desk.form(0, email=TILES["mail"], need="Gọi chị Trần Thị Mai số 0900.000.678 hoặc mai.tran@example.com về gạch lát sân"))
    raw = ("Trần Thị Mai", "Thị Mai", "0900 000", "0900.000", "000.678", "mai.tran", "example.com")
    for who in (desk.viewer, desk.editor, desk.owner):
        for path in ("", "/" + sent["lead_id"]):
            answer = api.get(desk.base + path, headers=who["headers"])
            text = json.dumps(answer.json(), ensure_ascii=False).lower()
            assert answer.status_code == 200 and not [word for word in raw if word.lower() in text], text
        contact = desk.lead(sent["lead_id"], who)["forms"][0]["contact"]
        assert contact["masked"] and contact["phone"].endswith("678") and "gạch lát sân" in contact["need"]
    contact = desk.lead(sent["lead_id"])["forms"][0]["contact"]
    assert (contact["masked"], contact["name"], contact["phone"], contact["email"]) == (True, "T. T. M.", "••• 678", "M•••@•••")
    # The journal, which nobody can change, holds neither the contact nor its masked copy (B9: tests/test_contact_erasure.py).
    kept = json.dumps([result for _, result in desk.journal()], ensure_ascii=False).lower()
    assert sent["form_id"] in kept and not [word for word in (*raw, "•••", "t. t. m.", "gạch lát sân") if word.lower() in kept]
    # Neither the answer to the form nor the record shows the digest it was matched on.
    assert "match" not in json.dumps([sent, desk.lead(sent["lead_id"])]).replace("matched_on", "")
    lead = desk.lead(sent["lead_id"])
    assert desk.form(1, desk.editor).status_code == desk.form(1, desk.viewer).status_code == desk.form(1, desk.contact).status_code == 404
    sow = desk.sow()
    for who in (desk.viewer, desk.contact):
        assert desk.act(lead, "scope", {"sow_id": sow["id"]}, who).status_code == 404
        assert desk.act(lead, "placements", {"form_id": sent["form_id"], "to_lead": None, "reason": "Không có quyền"}, who).status_code == 404
        assert desk.open(lead, sow, who).status_code == 404
    # A number in a field that everybody reads is refused, not stored.
    for field in ({"form": "Gọi 900000678"}, {"page": "Gọi 0900/000/678"},
                  {"form": "Gọi ０９００ ０００ ６７８"}, {"form": "Gọi 0900\u200b000\u200b678"}, {"page": "/bao-gia?sdt=0900000678"}, {"form": "Mai 0900 000 678"}, {"consents": [{"purpose": "offers", "wording": "Gọi 0900000678"}]}):
        assert desk.form(1, **field).status_code == 422, field


@pytest.mark.parametrize("need", ["Gọi chị mai giúp em", "Gọi MAI nhé", "Goi chi tran thi mai", "Tên em là Trâ\u0300n Thi\u0323 Mai", "Zalo 900 000 678", "Số ０９００ ０００ ６７８",
                                  "Số 0900\u200b000\u200b678", "Thư mai.tran@example.com"],
                         ids=["small", "capitals", "no-accents", "other-unicode-form", "no-zero", "full-width", "hidden-characters", "mail"])
def test_what_a_person_wrote_is_masked_however_it_is_written(api, need):
    desk = Desk(api)
    accepted(desk.form(0, need=need + ", lát mái nhà"))
    seen = desk.leads(desk.viewer)[0]["forms"][0]["contact"]["need"]
    assert seen.endswith(", lát mái nhà") and lead_desk.HIDDEN in seen
    assert not [word for word in ("mai", "tran", "900", "678", "\uff19") if word in seen.casefold()], seen


def test_a_replay_gives_the_same_answer_and_a_stale_lead_is_refused(api):
    desk = Desk(api)
    key, when = uuid4().hex, ago(hours=1)
    first = accepted(desk.form(0, key=key, received_at=when))
    assert accepted(desk.form(0, key=key, received_at=when)) == first
    assert desk.form(0, key=key, received_at=when, name="Người khác").status_code == 409
    # The same request handed in by a colleague, or for another brand, is not a second form.
    assert desk.form(0, reader(api, desk.owner, "admin"), key=key, received_at=when).status_code == 409
    assert desk.form(0, key=key, received_at=when, brand_id=desk.new_brand(desk.client, "Gạch cao cấp")).status_code == 409
    stale = desk.lead(first["lead_id"])
    accepted(desk.form(1))
    assert desk.act(stale, "scope", {"sow_id": desk.sow()["id"]}).status_code == 409
    lead, link = desk.lead(first["lead_id"]), {"key": uuid4().hex, "sow_id": desk.sow()["id"]}
    linked = accepted(desk.act(lead, "scope", link))
    assert accepted(desk.act(lead, "scope", link)) == linked
    assert len(desk.lead(lead["id"])["forms"]) == 2


def test_the_next_step_gets_the_onboarding_only_while_its_terms_are_signed(api):
    desk = Desk(api)
    sister = desk.new_brand(desk.client, "Gạch cao cấp")
    given = desk.given
    lead, sow = desk.lead(accepted(desk.form(0))["lead_id"]), desk.sow()
    accepted(desk.act(lead, "scope", {"sow_id": sow["id"]}))
    accepted(desk.sign(sow))
    assert given(desk.brand) is None
    opened = accepted(desk.open(desk.lead(lead["id"]), sow))
    held = given(desk.brand)
    assert (held["id"], held["digest"], held["revision"], held["state"]) == (opened["id"], opened["digest"], 1, "in_force") and given(sister) is None
    dearer = desk.revise(sow, "15500000")
    assert given(desk.brand) is None
    accepted(desk.sign(dearer))
    assert given(desk.brand) is None  # the customer signed the new price, nobody confirmed the onboarding on it yet
    accepted(desk.open(desk.lead(lead["id"]), dearer))
    assert (given(desk.brand)["revision"], given(desk.brand)["sow_digest"]) == (2, dearer["revisions"][-1]["digest"])


def test_the_next_step_gets_the_newest_of_two_onboardings_opened_at_the_same_time(api, monkeypatch):
    desk, opened, ids = Desk(api), [], iter(range(10**6, 0, -1))
    leads = [desk.lead(accepted(desk.form(0, phone=phone))["lead_id"]) for phone in ("0900 000 111", "0900 000 222")]
    at = datetime.now(timezone.utc)
    monkeypatch.setattr(lead_desk.Desk, "now", lambda self: at)
    monkeypatch.setattr(lead_desk, "new_id", lambda: f"{next(ids):036d}")
    for lead in leads:
        sow = desk.sow()
        accepted(desk.act(lead, "scope", {"sow_id": sow["id"]}))
        accepted(desk.sign(sow))
        opened.append(accepted(desk.open(desk.lead(lead["id"]), sow)))
        assert desk.given(desk.brand)["id"] == opened[-1]["id"]
    # Onboarding holds the lead to its statement of work: another one is not linked behind it.
    assert desk.act(desk.lead(leads[0]["id"]), "scope", {"sow_id": desk.sow()["id"]}).status_code == 409
    # The newest one stops at a new price; the other still stands.
    desk.revise(sow, "15500000")
    assert desk.given(desk.brand)["id"] == opened[0]["id"]


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_two_forms_at_the_same_moment_for_two_brands_become_one_lead(api):
    desk = Desk(api)
    brands = [desk.brand, desk.new_brand(desk.client, "Gạch cao cấp")]
    with ThreadPoolExecutor(2) as pool:
        for _ in range(3):
            assert [r.status_code for r in pool.map(lambda n: desk.form(n, brand_id=brands[n]), (0, 1))] == [201, 201]
    lead, = desk.leads()
    assert len(lead["forms"]) == len(lead["consents"]) == 6


def test_a_form_that_waited_is_confirmed_as_another_person(api):
    desk = Desk(api)
    a = accepted(desk.form(0))
    b = accepted(desk.form(0))
    accepted(desk.act(desk.lead(a["lead_id"]), "placements", {"form_id": b["form_id"], "to_lead": None, "reason": "Hai người dùng chung số"}))
    c = accepted(desk.form(1))
    waiting = desk.lead(c["lead_id"])
    assert len(waiting["candidates"]) == 2
    accepted(desk.act(waiting, "placements", {"form_id": c["form_id"], "to_lead": None, "reason": "Người thứ ba"}))
    # Another form stays with the lead it stands in: there the person confirms the lead, also when it already holds more forms.
    d = accepted(desk.form(1))
    assert d["lead_id"] != c["lead_id"] and len(d["candidates"]) == 3
    e = desk.lead(accepted(desk.form(0, phone="0900 000 111"))["lead_id"])
    accepted(desk.act(e, "placements", {"form_id": e["forms"][0]["id"], "to_lead": d["lead_id"], "reason": "Cùng một người"}))
    accepted(desk.act(desk.lead(d["lead_id"]), "placements", {"form_id": d["form_id"], "to_lead": d["lead_id"], "reason": "Đúng người này"}))
    kept = desk.lead(d["lead_id"])
    assert (kept["candidates"], [f["id"] for f in kept["forms"]]) == ([], [d["form_id"], e["forms"][0]["id"]])
    assert desk.act(kept, "placements", {"form_id": d["form_id"], "to_lead": d["lead_id"], "reason": "Không còn gì để chọn"}).status_code == 404
    settled = desk.lead(c["lead_id"])
    assert (settled["candidates"], [f["id"] for f in settled["forms"]], settled["placements"][0]["reason"]) == ([], [c["form_id"]], "Người thứ ba")


@pytest.mark.parametrize("change", [{"phone": None}, {"phone": "gọi sau"}, {"phone": "12345"}, {"phone": "0900 000 678 ext 12"}, {"email": "mai@"}, {"synthetic": False},
                                    {"received_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()}, {"received_at": "2026-01-01T09:00:00"},
                                    {"consents": [{"purpose": "offers", "wording": "Đồng ý"}] * 2}, {"consents": [{"purpose": "everything", "wording": "Đồng ý"}]}],
                         ids=["no-contact", "words", "short", "extension", "mail", "real", "future", "no-offset", "twice", "purpose"])
def test_a_form_that_cannot_be_used_is_refused(api, change):
    desk = Desk(api)
    assert desk.form(0, **change).status_code in (409, 422)
    assert desk.leads() == []


def test_every_vietnamese_way_of_writing_a_number_gives_one_key():
    ways = ("0900000678", "0900 000 678", "0900.000.678", "+84900000678", "+84 900 000 678", "+84 (0) 900-000-678", "0084 900 000 678", "84900000678", "(+84) 900 000 678",
            "900000678", "０９００ ０００ ６７８", "0900\u200b000\u00a0678", " \u202a+84 900 000 678\u202c")
    assert {phone_key(way) for way in ways} == {"+84900000678"}
    assert phone_key("024 3999 0000") == phone_key("+84 24 3999 0000") == "+842439990000"
    assert phone_key("0841 234 567") == phone_key("+84 841 234 567") == phone_key("841234567")  # a mobile number that itself starts with 84
    assert phone_key("+1 202 555 0143") == "+12025550143" != phone_key("0202 555 0143")
    assert len({phone_key("0900000678"), phone_key("0900000679"), phone_key("+85 900 000 678")}) == 3
    assert mail_key(" Mai.Tran@Example.COM ") == mail_key("mai.tran@example.com") != mail_key("maitran@example.com")


def test_suggested_people_follow_the_contact_not_an_old_card(api):
    desk = Desk(api)
    first = accepted(desk.form())
    two = accepted(desk.form(email="binh@example.com"))
    a = first["lead_id"]
    b = accepted(desk.act(desk.lead(a), "placements", {
        "form_id": two["form_id"], "to_lead": None, "reason": "Dùng chung số bàn"}))["lead_id"]
    # A second, unrelated address stays on card B after the shared phone is moved away.
    other = accepted(desk.form(phone=None, email="binh@example.com"))
    assert other["lead_id"] == b
    pending = accepted(desk.form(1))
    c = pending["lead_id"]
    before = desk.lead(c)
    assert set(before["candidates"]) == {a, b}
    move = {"form_id": pending["form_id"], "to_lead": b, "reason": "Đối chiếu thẻ đã đọc",
            "expected_target_revision": desk.lead(b)["revision"]}
    accepted(desk.act(desk.lead(b), "placements", {
        "form_id": two["form_id"], "to_lead": a, "reason": "Đã đối chiếu lại hai phiếu"}))
    assert desk.lead(c)["candidates"] == [a]
    assert desk.lead(c, desk.viewer)["forms"][0]["candidates"] == [a]
    assert desk.act(before, "placements", move).status_code == 409
    assert len(desk.leads()) == 3 and len(desk.lead(b)["forms"]) == 1
    # A deliberate choice based on the current card is still possible.
    accepted(desk.act(desk.lead(c), "placements", move | {"to_lead": a, "expected_target_revision": desk.lead(a)["revision"]}))
    assert len(desk.leads()) == 2


def test_withdrawal_stays_with_one_purpose_of_one_form_through_split_and_rejoin(api):
    desk = Desk(api)
    purposes = [{"purpose": p, "wording": "Đồng ý cho mục đích này"} for p in ("quote_request", "newsletter")]
    a = accepted(desk.form(consents=purposes))
    b = accepted(desk.form(1, consents=purposes))
    lead = desk.lead(a["lead_id"])
    data = {"key": uuid4().hex, "form_id": b["form_id"], "purpose": "newsletter"}
    def withdraw(**fields):
        return desk.act(lead, "withdrawals", data | fields, desk.owner)
    for actor in (desk.viewer, desk.editor, desk.contact):
        assert desk.act(lead, "withdrawals", data, actor).status_code == 404
    assert withdraw(form_id=str(uuid4())).status_code == 404
    assert withdraw(purpose="offers").status_code == 404
    assert withdraw(purpose="everything").status_code == 422
    assert withdraw(expected_revision=1).status_code == 409
    receipt = accepted(withdraw())
    assert receipt == accepted(withdraw()) and receipt["by"] == desk.owner["id"]
    assert withdraw(purpose="quote_request").status_code == 409
    assert desk.act(lead, "withdrawals", data, desk.editor).status_code == 404
    current = desk.lead(lead["id"])
    assert len(current["consents"]) == 3
    assert desk.act(current, "withdrawals", data | {"key": uuid4().hex}, desk.owner).status_code == 409
    split = accepted(desk.act(current, "placements", {"form_id": b["form_id"], "to_lead": None, "reason": "Hồ sơ riêng"}))
    separate = desk.lead(split["lead_id"], desk.viewer)
    assert [item["purpose"] for item in separate["consents"]] == ["quote_request"]
    [withdrawn] = separate["withdrawals"]
    assert (withdrawn["form_id"], withdrawn["purpose"], withdrawn["at"]) == (b["form_id"], "newsletter", receipt["at"])
    assert desk.lead(lead["id"])["withdrawals"] == []
    assert desk.act(desk.lead(lead["id"]), "withdrawals", data | {"key": uuid4().hex}, desk.owner).status_code == 404
    accepted(desk.act(separate, "placements", {"form_id": b["form_id"], "to_lead": lead["id"], "reason": "Khách đã xác nhận"}))
    final, = desk.leads()
    assert final["withdrawals"] == [withdrawn]
    assert [(c["form_id"], c["purpose"]) for c in final["consents"]] == [
        (a["form_id"], "quote_request"), (a["form_id"], "newsletter"), (b["form_id"], "quote_request")]
    assert accepted(withdraw()) == receipt and desk.leads() == [final]


def test_withdrawals_cannot_cross_agency_or_customer_or_replay_after_demotion(api):
    desk, foreign = Desk(api), Desk(api)
    first = accepted(desk.form())
    client, brand, _ = desk.customer("Khách riêng")
    base = f"{desk.tenant}/clients/{client}/leads"
    other = accepted(desk.form(base=base, brand_id=brand))
    lead = desk.lead(first["lead_id"])
    body = {"key": uuid4().hex, "form_id": first["form_id"], "purpose": "quote_request"}
    assert desk.act(lead, "withdrawals", body, foreign.owner).status_code == 404
    assert desk.act(lead, "withdrawals", body | {"form_id": other["form_id"]}, desk.owner).status_code == 404
    admin = reader(api, desk.owner, "admin")
    accepted(desk.act(lead, "withdrawals", body, admin))
    change_fixture_membership(api, desk.owner["tenant"], admin["id"], "editor")
    assert desk.act(lead, "withdrawals", body, admin).status_code == 404
    assert len(desk.leads(base=base)[0]["consents"]) == 1


def test_legacy_placement_digest(api):
    from app.knowledge_store import canonical, digest

    desk = Desk(api)
    a, b = accepted(desk.form()), accepted(desk.form())
    lead = desk.lead(a["lead_id"])
    body = {"key": uuid4().hex, "form_id": b["form_id"], "to_lead": None, "reason": "Hai người cùng số", "expected_revision": lead["revision"]}
    result = accepted(desk.act(lead, "placements", body))
    with Session(bind_of()) as db:
        set_context(db, actor=desk.owner["id"], tenant=desk.owner["tenant"])
        sign_actor(db, desk.owner["id"])
        stored = db.scalar(select(KnowledgeCommand.request_digest).filter_by(client_id=desk.client, key=body["key"]))
    assert stored == digest(canonical(["lead_place", lead["id"], body]))
    assert accepted(desk.act(lead, "placements", body)) == result
