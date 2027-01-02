"""B4 · A telephone reservation, the outcome and an audited read are three different things.

All contacts are synthetic. Times below use the advertising example in the lab, not a rule for a real campaign.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import lead_desk
from app.access import set_context
from app.models import AuditEvent
from app.security import sign_actor
from test_commercial import bind_of
from knowledge_fixtures import accepted
from test_claim_desk import reader
from test_lead_desk import Desk, TILES


def local(hour, minute=0, day=1):
    return datetime(2030, 3, day, hour, minute, tzinfo=timezone(timedelta(hours=7))).astimezone(timezone.utc)


def clock(monkeypatch, hour, minute=0, day=1):
    moment = local(hour, minute, day)
    monkeypatch.setattr(lead_desk.Desk, "now", lambda self: moment)


def form(desk, index=0, *, at=None, purposes=("offers", "quote_request"), **fields):
    return accepted(desk.form(index, received_at=(at or local(7)).isoformat(),
                              consents=[{"purpose": p, "wording": "Đồng ý được liên hệ cho mục này"} for p in purposes], **fields))


def action(desk, row, kind, who=None, *, channel="phone", **opts):
    lead = desk.lead(row["lead_id"])
    body = {"form_id": row["form_id"], "channel": channel, "action": kind, "reason": "Xác nhận yêu cầu của khách"}
    return desk.act(lead, "contact", body | opts, who or desk.owner)


def state(desk, row, channel="phone"):
    lead = desk.lead(row["lead_id"])
    return next(f["guard"][channel] for f in lead["forms"] if f["id"] == row["form_id"])


def test_lift_requires_a_new_consent_then_opening_a_contact_and_calling_are_separate(api, monkeypatch):
    desk = Desk(api)
    admin = reader(api, desk.owner, "admin")
    clock(monkeypatch, 9)
    old = form(desk)
    viewed = accepted(action(desk, old, "view", purpose="quote_request"))
    assert viewed["value"] == TILES["phones"][0] and not viewed.get("call_id")
    block = accepted(action(desk, old, "block", desk.editor))
    assert state(desk, old)["blocked"] and state(desk, old)["block_id"] == block["block_id"]
    proof = {"block_id": block["block_id"], "purpose": "offers"}
    assert action(desk, old, "lift", admin, **proof).status_code == 409

    clock(monkeypatch, 9, 5)
    fresh = form(desk, 1, at=local(9, 4))
    assert fresh["lead_id"] == old["lead_id"] and state(desk, fresh)["blocked"]
    assert action(desk, fresh, "prepare", purpose="offers").status_code == 409
    assert action(desk, fresh, "lift", desk.editor, **proof).status_code == 404
    assert action(desk, fresh, "lift", desk.owner, **proof).status_code == 409
    accepted(action(desk, fresh, "lift", admin, **proof))
    assert not state(desk, old)["blocked"] and not state(desk, fresh)["blocked"]

    assert action(desk, fresh, "view", purpose="quote_request").status_code == 409
    assert action(desk, old, "prepare", purpose="offers").status_code == 409
    prepared = accepted(action(desk, fresh, "prepare", purpose="offers"))
    assert prepared["value"] == TILES["phones"][1]
    assert datetime.fromisoformat(prepared["expires_at"]) == local(9, 5) + timedelta(minutes=15)
    result = accepted(action(desk, fresh, "result", call_id=prepared["call_id"], outcome="reached"))
    assert not result.get("value")


def test_every_role_sees_masked_lists_and_an_opening_cannot_be_replayed(api, monkeypatch):
    desk = Desk(api)
    clock(monkeypatch, 10)
    row = form(desk, email=TILES["mail"], need="Vui lòng liên hệ qua 0900.000.678 hoặc Mai.Tran@example.com")
    key = uuid4().hex
    opened = accepted(action(desk, row, "view", purpose="quote_request", key=key))
    assert opened["value"] == TILES["phones"][0]
    replay = action(desk, row, "view", purpose="quote_request", key=key)
    assert replay.status_code == 409 and TILES["phones"][0] not in replay.text
    for actor in (desk.owner, reader(api, desk.owner, "admin"), desk.editor, desk.viewer):
        for lead in (desk.leads(actor)[0], desk.lead(row["lead_id"], actor)):
            contact = lead["forms"][0]["contact"]
            assert contact["masked"] and contact["phone"].endswith("678")
            body = json.dumps(lead, ensure_ascii=False).casefold()
            for text in (*TILES["phones"], TILES["mail"], "0900.000.678", TILES["name"]):
                assert text.casefold() not in body


def test_offer_window_and_a_pending_reservation_are_distinct_from_a_completed_call(api, monkeypatch):
    desk = Desk(api)
    clock(monkeypatch, 7, 59)
    row = form(desk)
    assert action(desk, row, "prepare", purpose="offers").status_code == 409
    clock(monkeypatch, 8)
    key = uuid4().hex
    first = accepted(action(desk, row, "prepare", purpose="offers", key=key))
    assert first["value"] == TILES["phones"][0]
    replay = action(desk, row, "prepare", purpose="offers", key=key)
    assert replay.status_code == 409 and first["value"] not in replay.text
    clock(monkeypatch, 8, 14)
    assert action(desk, row, "prepare", purpose="offers").status_code == 409
    clock(monkeypatch, 8, 15)
    replacement = accepted(action(desk, row, "prepare", purpose="offers"))
    assert replacement["call_id"] != first["call_id"]
    clock(monkeypatch, 17)
    assert action(desk, row, "prepare", purpose="offers").status_code == 409


def test_rescheduling_never_waives_the_offer_limit_across_cards_and_phone_spellings(api, monkeypatch):
    desk = Desk(api)
    clock(monkeypatch, 8)
    first = form(desk)
    other = form(desk, 1, brand_id=desk.new_brand(desk.client, "Chi nhánh thứ hai"))
    assert first["lead_id"] == other["lead_id"]
    apart = accepted(desk.act(desk.lead(first["lead_id"]), "placements",
                              {"form_id": other["form_id"], "to_lead": None, "reason": "Hai thẻ dùng chung số"}))
    other = {**other, "lead_id": apart["lead_id"]}
    assert other["lead_id"] != first["lead_id"]
    call = accepted(action(desk, first, "prepare", purpose="offers"))
    assert action(desk, other, "prepare", purpose="offers").status_code == 409
    clock(monkeypatch, 8, 1)
    accepted(action(desk, first, "result", call_id=call["call_id"], outcome="reschedule"))
    # 24 hours from preparation, but only 23 hours 59 minutes from the recorded outcome.
    clock(monkeypatch, 8, day=2)
    assert action(desk, other, "prepare", purpose="offers").status_code == 409
    clock(monkeypatch, 8, 1, day=2)
    assert accepted(action(desk, other, "prepare", purpose="offers"))["value"] == TILES["phones"][1]


def test_a_refusal_blocks_the_number_and_a_backdated_form_cannot_lift_it(api, monkeypatch):
    desk = Desk(api)
    admin = reader(api, desk.owner, "admin")
    clock(monkeypatch, 9)
    row = form(desk)
    prepared = accepted(action(desk, row, "prepare", purpose="offers"))
    outcome = {"call_id": prepared["call_id"], "outcome": "do_not_call"}
    assert action(desk, row, "result", admin, **outcome).status_code == 404
    assert not state(desk, row)["blocked"]
    accepted(action(desk, row, "result", **outcome))
    guard = state(desk, row)
    assert guard["blocked"] and guard["block_id"]
    clock(monkeypatch, 10, day=2)
    later = form(desk, 1, at=local(8, 59))
    assert state(desk, later)["blocked"]
    assert action(desk, later, "lift", admin, block_id=guard["block_id"], purpose="offers").status_code == 409
    assert action(desk, later, "prepare", purpose="offers").status_code == 409


def test_purpose_cannot_be_borrowed_from_another_form_or_used_after_withdrawal(api, monkeypatch):
    desk = Desk(api)
    clock(monkeypatch, 10)
    quote = form(desk, purposes=("quote_request",))
    promo = form(desk, 1, purposes=("offers", "newsletter"))
    assert action(desk, quote, "prepare", purpose="offers").status_code == 409
    assert action(desk, promo, "view", purpose="offers").status_code == 409
    assert action(desk, promo, "prepare", purpose="newsletter").status_code == 409
    before = desk.lead(quote["lead_id"])
    accepted(desk.act(before, "withdrawals", {"form_id": promo["form_id"], "purpose": "offers"}, desk.owner))
    assert action(desk, quote, "view", purpose="quote_request", expected_revision=before["revision"]).status_code == 409
    assert action(desk, promo, "prepare", purpose="offers").status_code == 409
    assert accepted(action(desk, quote, "view", purpose="quote_request"))["value"] == TILES["phones"][0]


def test_mail_block_follows_the_address_but_never_another_customer(api, monkeypatch):
    desk = Desk(api)
    clock(monkeypatch, 11)
    first = form(desk, email=TILES["mail"], purposes=("newsletter", "quote_request"))
    alias = form(desk, 1, email=TILES["mail"].lower(), purposes=("newsletter",))
    accepted(action(desk, first, "block", desk.editor, channel="email"))
    assert state(desk, alias, "email")["blocked"] and not state(desk, first)["blocked"]
    assert action(desk, alias, "view", channel="email", purpose="newsletter").status_code == 409
    client, brand, _ = desk.customer("Khách hàng khác")
    elsewhere = f"{desk.tenant}/clients/{client}/leads"
    other = form(desk, base=elsewhere, brand_id=brand, email=TILES["mail"], purposes=("newsletter",))
    [lead] = desk.leads(base=elsewhere)
    body = {"form_id": other["form_id"], "expected_revision": lead["revision"], "channel": "email",
            "action": "view", "purpose": "newsletter", "reason": "Kiểm tra đăng ký bản tin"}
    assert accepted(desk.post(f"/{other['lead_id']}/contact", body, base=elsewhere))["value"] == TILES["mail"]
    assert desk.post(f"/{other['lead_id']}/contact", body).status_code == 404
    assert action(desk, first, "view", channel="email", form_id=other["form_id"], purpose="newsletter").status_code == 404


def test_only_an_approver_can_open_a_contact_and_a_reason_is_required(api, monkeypatch):
    desk = Desk(api)
    clock(monkeypatch, 11)
    row = form(desk)
    for actor in (desk.editor, desk.viewer, desk.contact):
        assert action(desk, row, "prepare", actor, purpose="offers").status_code == 404
        assert action(desk, row, "view", actor, purpose="quote_request").status_code == 404
    for actor in (desk.viewer, desk.contact):
        assert action(desk, row, "block", actor).status_code == 404
    for reason in (" ", "a" * 201, "Xác minh 0900.000.678", "Gọi 900000678", "Gọi 0900/000/678", "Kiểm tra Mai.Tran@example.com"):
        assert action(desk, row, "view", purpose="quote_request", reason=reason).status_code == 422
    assert not state(desk, row)["blocked"]


def test_expiry_and_late_refusal_are_enforced_even_after_a_second_reservation(api, monkeypatch):
    desk = Desk(api)
    clock(monkeypatch, 10)
    row = accepted(desk.form(0, received_at=local(9).isoformat(), consents=[
        {"purpose": "offers", "wording": "Cho gọi", "valid_until": local(11).isoformat()}]))
    first = accepted(action(desk, row, "prepare", purpose="offers"))
    clock(monkeypatch, 10, 20)
    accepted(action(desk, row, "prepare", purpose="offers"))
    accepted(action(desk, row, "result", call_id=first["call_id"], outcome="do_not_call"))
    assert state(desk, row)["blocked"]
    other = accepted(desk.form(0, phone="0900 000 111", received_at=local(9).isoformat(), consents=[
        {"purpose": "quote_request", "wording": "Báo giá", "valid_until": local(11).isoformat()}]))
    clock(monkeypatch, 11)
    assert not desk.lead(other["lead_id"])["consents"]
    assert action(desk, other, "view", purpose="quote_request").status_code == 409


def logs(desk, row):
    with Session(bind_of()) as db:
        set_context(db, actor=desk.owner["id"], tenant=desk.owner["tenant"])
        sign_actor(db, desk.owner["id"])
        return list(db.scalars(select(AuditEvent).filter_by(tenant_id=desk.owner["tenant"], subject_id=row["lead_id"],
                                                          event="lead.contact_opened")))


def test_audit_failure_exposes_nothing_and_releases_the_hold(api, monkeypatch):
    desk = Desk(api)
    clock(monkeypatch, 10)
    row = form(desk)
    add = Session.add

    def unavailable(db, obj, *args, **kwargs):
        if isinstance(obj, AuditEvent) and obj.event == "lead.contact_opened":
            raise HTTPException(503, "No audit writer")
        return add(db, obj, *args, **kwargs)

    with monkeypatch.context() as change:
        change.setattr(Session, "add", unavailable)
        failed = action(desk, row, "prepare", purpose="offers")
    assert failed.status_code == 503 and TILES["phones"][0] not in failed.text
    assert not logs(desk, row) and not state(desk, row)["active"]
    opened = action(desk, row, "prepare", purpose="offers")
    assert opened.headers["cache-control"] == "private, no-store"
    assert accepted(opened)["value"] == TILES["phones"][0]
    [event] = logs(desk, row)
    assert event.user_id == desk.owner["id"] and event.details["reason"] == "Xác nhận yêu cầu của khách"
    assert event.details["at"] == local(10).isoformat() and event.details["purpose"] == "offers"
    assert TILES["phones"][0] not in json.dumps(event.details)
    assert not any(TILES["phones"][0] in json.dumps(v) for visibility, v in desk.journal() if visibility != "restricted")


def test_a_result_after_the_hold_still_starts_the_24_hours(api, monkeypatch):
    desk = Desk(api)
    clock(monkeypatch, 10)
    row = form(desk)
    call = accepted(action(desk, row, "prepare", purpose="offers"))
    assert call["name"] == TILES["name"] and state(desk, row)["unfinished"] == call["call_id"]
    clock(monkeypatch, 10, 16)
    guard = state(desk, row)
    assert guard["active"] is None and guard["unfinished"] == call["call_id"]
    accepted(action(desk, row, "result", call_id=call["call_id"], outcome="reached"))
    assert state(desk, row)["unfinished"] is None
    assert action(desk, row, "prepare", purpose="offers").status_code == 409
    clock(monkeypatch, 10, 16, day=2)
    accepted(action(desk, row, "prepare", purpose="offers"))


def test_the_number_of_an_own_advertising_call_opens_again_while_it_is_held(api, monkeypatch):
    desk = Desk(api)
    admin = reader(api, desk.owner, "admin")
    clock(monkeypatch, 16, 55)
    row = form(desk)
    call = accepted(action(desk, row, "prepare", purpose="offers"))
    assert datetime.fromisoformat(call["expires_at"]) == local(17)  # the hold ends with the hours for advertising
    assert action(desk, row, "view", admin, purpose="offers").status_code == 409
    assert accepted(action(desk, row, "view", purpose="offers"))["value"] == TILES["phones"][0]
    assert len(logs(desk, row)) == 2
    clock(monkeypatch, 17)
    assert action(desk, row, "view", purpose="offers").status_code == 409


def test_a_form_after_the_lift_stands_for_itself(api, monkeypatch):
    desk = Desk(api)
    admin = reader(api, desk.owner, "admin")
    clock(monkeypatch, 9)
    old = form(desk)
    block = accepted(action(desk, old, "block"))
    clock(monkeypatch, 9, 5)
    fresh = form(desk, 1, at=local(9, 4))
    accepted(action(desk, fresh, "lift", admin, block_id=block["block_id"], purpose="offers"))
    clock(monkeypatch, 9, day=3)
    later = form(desk, 1, at=local(8, day=3))
    assert action(desk, old, "view", purpose="quote_request").status_code == 409
    accepted(action(desk, later, "view", purpose="quote_request"))
    accepted(action(desk, later, "prepare", purpose="offers"))


def test_a_withdrawal_counts_for_every_number_of_the_same_person(api, monkeypatch):
    desk = Desk(api)
    clock(monkeypatch, 10)
    first = form(desk, email=TILES["mail"])
    other = form(desk, 1, email=TILES["mail"], phone="0900 000 111")
    assert first["lead_id"] == other["lead_id"]
    accepted(desk.act(desk.lead(first["lead_id"]), "withdrawals", {"form_id": other["form_id"], "purpose": "offers"}, desk.owner))
    assert action(desk, first, "prepare", purpose="offers").status_code == 409
    accepted(action(desk, first, "view", purpose="quote_request"))


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_two_people_cannot_reserve_the_same_number_at_once(api, monkeypatch):
    desk = Desk(api)
    admin = reader(api, desk.owner, "admin")
    clock(monkeypatch, 10)
    row = form(desk)
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda actor: action(desk, row, "prepare", actor, purpose="offers"), (desk.owner, admin)))
    assert sorted(a.status_code for a in answers) == [200, 409]
    assert sum(TILES["phones"][0] in a.text for a in answers) == 1 and len(logs(desk, row)) == 1


@pytest.mark.parametrize("text, refused", [
    ("Hẹn gọi lại 03/01/2027 09:30", False), ("Ngân sách 350.000.000 đồng", False), ("Từ 1/1/2027 đến 5-1-2027 8h30", False),
    ("Từ 01/01/2026-31/01/2026", False), ("350.000.000 - 500.000.000 đồng", False), ("Kỳ 09/2026 - 12/2026", False), ("350 000 000 đồng", False),
    ("Chọn mẫu 3, 5, 7, 8, 9, 10, 11", False), ("Gọi 0912,345,678", True), ("Gọi 0912_345_678", True), ("Gọi 0912·345·678", True), ("Gọi 0912:345:678", True),
    ("Giao 08:30 - 09:00 05/01/2027", False),
    ("Gọi 912 345 678", True), ("Gọi 0912/345/678", True), ("Gọi 03/01/2027 912345678", True), ("84.912.345.678 đồng", True), ("0301202709", True)])
def test_a_day_or_an_amount_is_no_telephone_number(text, refused):
    from app.lead_desk import _open_text
    if refused:
        with pytest.raises(ValueError):
            _open_text(text)
    else:
        assert _open_text(text) == text
