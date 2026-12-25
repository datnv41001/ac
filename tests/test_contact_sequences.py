"""WF-14 · Lifecycle/CRM: «Chuỗi liên hệ có consent. Người opt-out giữa chừng được loại đúng.»

A sequence of messages goes to contacts who agreed to this purpose on this channel. Another person approves the exact text, and each
step works out its recipients when it runs. Contacts are synthetic codes; nothing is sent.
"""
from datetime import datetime, timedelta, timezone
from time import sleep
from uuid import uuid4

import pytest

from agency_fixtures import account, create
from app import contact_sequences, reply_drafts, weekly_handover
from app.knowledge_models import KnowledgeCommand
from app.knowledge_store import Store
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from test_claim_desk import reader

SHOP = ("Tiệm bánh Sớm", "offers", "Bánh mới tuần này", ["Mời bạn thử bánh yến mạch.", "Bánh yến mạch còn trong tuần."])
CLINIC = ("Nha khoa An", "service_follow_up", "Nhắc lịch kiểm tra", ["Bạn đã làm sạch răng tháng trước.", "Đã đến lúc kiểm tra lại."])


def ago(**kw):
    if not kw:
        sleep(0.05)  # "now" has to fall after the last record; the clock of Windows moves in steps of about 16 ms
    return (datetime.now(timezone.utc) - timedelta(**kw)).isoformat()


class Lifecycle:
    def __init__(self, api, story=SHOP):
        self.api, self.owner = api, account(api, "Lifecycle")
        name, self.purpose, self.title, self.texts = story
        self.tenant = "/api/tenants/" + self.owner["tenant"]
        self.client = create(api, self.tenant + "/clients", self.owner, {"name": name})["id"]
        self.base = self.brand(name)
        self.editor, self.approver = reader(api, self.owner, "editor"), reader(api, self.owner, "admin")

    def brand(self, name, client=None):
        client = client or self.client
        made = create(self.api, self.tenant + "/brands", self.owner, {"client_id": client, "name": name})["id"]
        return f"{self.tenant}/clients/{client}/brands/{made}/contact-sequences"

    def post(self, route, body, who=None, base=None):
        return self.api.post((base or self.base) + route, headers=(who or self.editor)["headers"], json={"key": uuid4().hex} | body)

    def consent(self, contact, who=None, base=None, **more):
        return self.post("/consents", {"synthetic": True, "contact": contact, "channel": "email", "purpose": self.purpose, "given_at": ago(days=2),
                                       "evidence": "Phiếu đăng ký tại quầy"} | more, who, base)

    def leave(self, contact, who=None, base=None, **more):
        return self.post("/opt-outs", {"contact": contact, "note": "Trả lời DỪNG"} | more, who, base)

    def draft(self, contacts, days=(0, 0), who=None, base=None, **more):
        return self.post("", {"name": self.title, "purpose": self.purpose, "channel": "email", "contacts": contacts, "opt_out_line": "Trả lời DỪNG để không nhận nữa.",
                              "steps": [{"after_days": d, "text": t} for d, t in zip(days, self.texts)]} | more, who, base)

    def decide(self, row, decision="approve", who=None, base=None, **more):
        return self.post(f"/{row['id']}/decisions", {"decision": decision, "digest": row["digest"]} | more, who or self.approver, base)

    def step(self, row, number, who=None, base=None, **more):
        return self.post(f"/{row['id']}/steps", {"step": number, "digest": row["digest"]} | more, who, base)

    def view(self, row, who=None):
        return next(s for s in accepted(self.api.get(self.base, headers=(who or self.editor)["headers"]))["sequences"] if s["id"] == row["id"])


@pytest.mark.parametrize("story", [SHOP, CLINIC], ids=["bakery", "clinic"])
def test_a_person_who_opts_out_between_two_steps_is_left_out_of_the_next_one(api, story):
    crm = Lifecycle(api, story)
    for contact in ("KH-001", "KH-002", "KH-003"):
        accepted(crm.consent(contact))
    row = accepted(crm.draft(["KH-001", "KH-002", "KH-003"]))
    assert crm.step(row, 1).status_code == 409  # nobody approved it
    assert crm.decide(row, who=crm.editor).status_code == 404 and crm.decide(row, digest="0" * 64).status_code == 409
    own = accepted(crm.draft(["KH-001"], who=crm.approver))
    assert crm.decide(own).status_code == 409
    accepted(crm.decide(row))
    assert crm.decide(row).status_code == 409 and crm.step(row, 2).status_code == 409
    first = accepted(crm.step(row, 1, key="first-step"))
    assert (first["recipients"], first["left_out"], first["sent"]) == (["KH-001", "KH-002", "KH-003"], [], False)
    assert first["text"].startswith(crm.texts[0]) and first["text"].endswith("Trả lời DỪNG để không nhận nữa.")

    accepted(crm.leave("KH-002"))
    assert accepted(crm.step(row, 1, key="first-step")) == first and crm.step(row, 1).status_code == 409
    assert [(b["contact"], b["reason"]) for b in crm.view(row)["barred_now"]] == [("KH-002", "opted_out")]
    second = accepted(crm.step(row, 2))
    assert (second["recipients"], [(b["contact"], b["reason"]) for b in second["left_out"]]) == (["KH-001", "KH-003"], [("KH-002", "opted_out")])
    seen = crm.view(row, reader(api, crm.owner, "viewer"))
    assert (seen["state"], seen["report"]) == ("finished", [{"step": 1, "recipients": 3, "left_out": 0}, {"step": 2, "recipients": 2, "left_out": 1}])
    assert crm.step(row, 3).status_code == 409


def test_consent_holds_for_its_purpose_and_channel_and_an_older_one_does_not_undo_an_opt_out(api):
    crm = Lifecycle(api)
    assert "KH-009" in crm.draft(["KH-009"]).json()["detail"]
    accepted(crm.consent("KH-009", purpose="newsletter"))
    accepted(crm.consent("KH-009", channel="sms"))
    assert crm.draft(["KH-009"]).status_code == 409
    accepted(crm.consent("KH-009"))
    accepted(crm.draft(["KH-009"]))
    accepted(crm.leave("KH-009", channel="sms"))
    accepted(crm.draft(["KH-009"]))  # leaving one channel leaves the other
    accepted(crm.leave("KH-009"))
    assert crm.draft(["KH-009"]).status_code == 409
    accepted(crm.consent("KH-009", given_at=ago(days=1)))  # a form signed before the opt-out, filed after it
    assert crm.draft(["KH-009"]).status_code == 409
    accepted(crm.consent("KH-009", given_at=ago()))
    accepted(crm.draft(["KH-009"]))
    accepted(crm.leave("NEVER-SEEN"))  # an opt-out is never refused
    accepted(crm.consent("NEVER-SEEN"))
    assert crm.draft(["NEVER-SEEN"]).status_code == 409


def test_a_new_consent_does_not_bring_a_person_back_into_a_running_sequence(api):
    crm = Lifecycle(api)
    for contact in ("KH-001", "KH-002"):
        accepted(crm.consent(contact))
    row = accepted(crm.draft(["KH-001", "KH-002"], (0, 0, 0), steps=[{"after_days": 0, "text": f"Tin {n}"} for n in range(3)]))
    accepted(crm.decide(row))
    accepted(crm.leave("KH-001"))
    assert accepted(crm.step(row, 1))["recipients"] == ["KH-002"]
    accepted(crm.consent("KH-001", given_at=ago()))
    assert accepted(crm.step(row, 2))["recipients"] == ["KH-002"]
    accepted(crm.decide(row, "stop"))
    assert crm.view(row)["state"] == "stopped" and crm.step(row, 3).status_code == 409


def test_an_opt_out_during_a_sequence_holds_for_that_sequence_even_when_the_person_agrees_again(api):
    crm = Lifecycle(api)
    for contact in ("KH-001", "KH-002"):
        accepted(crm.consent(contact))
    row = accepted(crm.draft(["KH-001", "KH-002"]))
    accepted(crm.decide(row))
    accepted(crm.step(row, 1))
    accepted(crm.leave("KH-001"))
    accepted(crm.consent("KH-001", given_at=ago()))  # both between the two steps
    assert [b["contact"] for b in crm.view(row)["barred_now"]] == ["KH-001"]
    assert accepted(crm.step(row, 2))["recipients"] == ["KH-002"]
    accepted(crm.decide(accepted(crm.draft(["KH-001"]))))  # the new consent carries a new sequence


def test_a_code_is_one_person_however_it_is_typed(api):
    crm = Lifecycle(api)
    accepted(crm.consent("KH-00a"))
    row = accepted(crm.draft(["KH-00A"]))
    accepted(crm.decide(row))
    assert crm.draft(["KH-00A", "kh-00a"]).status_code == 422
    accepted(crm.leave("kh-00a"))
    assert accepted(crm.step(row, 1))["recipients"] == []


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_later_step_runs_on_its_day_and_leaves_out_who_left_while_it_waited(api, monkeypatch):
    crm = Lifecycle(api, CLINIC)
    for contact in ("KH-001", "KH-002"):
        accepted(crm.consent(contact))
    row = accepted(crm.draft(["KH-001", "KH-002"], (0, 3)))
    accepted(crm.decide(row))
    accepted(crm.step(row, 1))
    accepted(crm.leave("KH-002"))
    clock = Store.now
    for days, code in ((2, 409), (3, 201)):
        monkeypatch.setattr(Store, "now", lambda s, days=days: clock(s) + timedelta(days=days))
        answer = crm.step(row, 2)
        assert answer.status_code == code, answer.text
    assert answer.json()["recipients"] == ["KH-001"]


def test_every_command_name_fits_the_column_of_the_journal():
    """PostgreSQL refuses a longer name; SQLite does not look."""
    size = KnowledgeCommand.__table__.c.operation.type.length
    names = (*contact_sequences.OPS, *reply_drafts.OPS, weekly_handover.HAND, weekly_handover.ACCEPT)
    assert [name for name in names if len(name) > size] == []


def test_a_step_waits_for_its_day_and_wrong_input_is_refused(api):
    crm = Lifecycle(api)
    accepted(crm.consent("KH-001"))
    row = accepted(crm.draft(["KH-001"], (0, 3)))
    accepted(crm.decide(row))
    accepted(crm.step(row, 1))
    assert "due" in crm.step(row, 2).json()["detail"]
    for wrong in ("0912345678", "KH0912345678", "KH-0912-345-678", "an@example.com", "KH 1", ""):
        assert crm.consent(wrong).status_code == 422 and crm.leave(wrong).status_code == 422
    assert crm.consent("KH-2", synthetic=False).status_code == 422
    assert crm.consent("KH-2", given_at="2026-05-03T10:00:00").status_code == 422  # no offset
    assert crm.consent("KH-2", given_at=20260503).status_code == 422
    assert crm.consent("KH-2", given_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()).status_code == 409
    assert crm.draft(["KH-001", "KH-001"]).status_code == 422 and crm.draft(["KH-001"], (3, 0)).status_code == 422
    assert crm.step(row, 2, digest="0" * 64).status_code == 409


def test_only_staff_of_the_brand_reach_the_sequences(api):
    crm = Lifecycle(api)
    accepted(crm.consent("KH-001"))
    row = accepted(crm.draft(["KH-001"]))
    foreign, buyer, viewer = account(api, "Foreign"), account(api, "Buyer"), reader(api, crm.owner, "viewer")
    invite_member(api, crm.tenant, crm.owner["headers"], buyer["headers"], email=buyer["email"], role="client_viewer", client_id=crm.client)
    for person in (foreign, buyer):
        assert api.get(crm.base, headers=person["headers"]).status_code == 404
    for person in (foreign, buyer, viewer):
        for answer in (crm.consent("KH-2", person), crm.leave("KH-001", person), crm.draft(["KH-001"], who=person), crm.decide(row, who=person), crm.step(row, 1, person)):
            assert answer.status_code in (403, 404)
    other = create(api, crm.tenant + "/clients", crm.owner, {"name": "Khách khác"})["id"]
    for base in (crm.brand("Sớm Express"), crm.brand("Khách khác", other)):
        assert accepted(api.get(base, headers=crm.owner["headers"]))["sequences"] == []
        assert crm.draft(["KH-001"], base=base).status_code == 409  # the consent was given to another brand
        assert crm.decide(row, base=base).status_code == 404 and crm.step(row, 1, base=base).status_code == 404
