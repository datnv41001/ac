"""B1 · Where a customer came in. A place, a channel, a partner and a post are separate facts; what is unknown stays visible, and the money of the
places always adds up to the net revenue of the campaigns. All people, places and amounts are synthetic."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app import c3_assets, intake_places
from app.intake_places import ZONE
from app.knowledge_store import stamp
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from sales_order_fixtures import ApprovedOrders, quote_facts
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_lead_desk import Desk, ago

NOW = lambda: datetime.now(timezone.utc)  # noqa: E731
DAY = lambda n=0: (datetime.now(ZONE).date() + timedelta(days=n)).isoformat()  # noqa: E731


class Places:
    """The places of one client, as its staff use them."""
    def __init__(self, api, owner, client):
        self.api, self.owner = api, owner
        self.base = f"/api/tenants/{owner['tenant']}/clients/{client}/intake-places"

    def send(self, route="", who=None, status=201, key=None, **body):
        answer = self.api.post(self.base + route, headers=(who or self.owner)["headers"], json={"key": key or uuid4().hex} | body)
        assert answer.status_code == status, (route, answer.status_code, answer.text[:400])
        return answer.json()

    def place(self, code, who=None, **more):
        answer = {"code": code, "name": "Showroom " + code, "kind": "showroom", "province": "Hà Nội", "starts_on": DAY(-30), "ends_on": None}
        return self.send(who=who, **answer | more)

    def source(self, code, **more):
        return self.send("/sources", **{"code": code, "channel": "zalo"} | more)

    def read(self, route="", who=None):
        return accepted(self.api.get(self.base + route, headers=(who or self.owner)["headers"]))

    def rows(self, who=None, by="by_place"):
        return {row["id"]: row for row in self.read("/report", who)[by]}


@pytest.fixture
def desk(api):
    desk = Desk(api)
    desk.places = Places(api, desk.owner, desk.client)
    return desk


def test_a_code_is_used_once_even_after_its_place_has_ended(desk):
    p = desk.places
    for name in ("Gọi 0900/000/678", "Gọi 900000678"):
        p.place("SR-01", name=name, status=422)
    made = p.place(" sr-01 ", who=desk.editor, name="Showroom 01/01/2026")
    assert made["code"] == "SR-01" and p.read(who=desk.viewer)["places"][0]["end"] is None
    for again in ("SR-01", "sr-01"):
        assert desk.api.post(p.base, headers=desk.owner["headers"], json={"key": uuid4().hex, "code": again, "name": "Khác", "kind": "dealer", "province": "Huế",
                                                                          "starts_on": DAY()}).status_code == 409
    p.send(f"/{made['id']}/end", who=desk.editor, status=404, reason="Trả mặt bằng")
    p.send(f"/{made['id']}/end", reason="Trả mặt bằng")
    p.send(f"/{made['id']}/end", status=409, reason="Trả mặt bằng")
    assert desk.api.post(p.base + "/sources", headers=desk.owner["headers"], json={"key": uuid4().hex, "code": "SR-01", "channel": "zalo"}).status_code == 409
    assert p.read()["places"][0]["end"]["reason"] == "Trả mặt bằng"


@pytest.mark.parametrize("change", [{"name": "Gọi 0900 000 678"}, {"code": "SR 01"}, {"code": "-SR"}, {"kind": "nhà"}, {"ends_on": DAY(-40)}, {"name": "  "}],
                         ids=["telephone", "space", "dash", "kind", "order", "blank"])
def test_a_place_that_cannot_be_used_is_refused(desk, change):
    body = {"key": uuid4().hex, "code": "SR-01", "name": "Showroom", "kind": "showroom", "province": "Huế", "starts_on": DAY()}
    assert desk.api.post(desk.places.base, headers=desk.owner["headers"], json=body | change).status_code == 422


def test_an_ended_place_takes_nothing_new_and_keeps_what_it_had(desk):
    p, place, fair = desk.places, desk.places.place("SR-01"), desk.places.place("HC-01", kind="fair", starts_on=DAY(-9), ends_on=DAY(-7))
    accepted(desk.form(place_id=place["id"]))
    # A form on paper from the fair is written down a week later; one that came in after the fair is not from there.
    accepted(desk.form(phone="0900 000 111", place_id=fair["id"], received_at=ago(days=8)))
    assert desk.form(phone="0900 000 112", place_id=fair["id"]).status_code == 409
    p.send(f"/{place['id']}/end", reason="Trả mặt bằng")
    assert desk.form(phone="0900 000 113", place_id=place["id"]).status_code == 409
    rows = p.rows()
    assert (rows[place["id"]]["forms"], rows[fair["id"]]["forms"], rows[None]["forms"]) == (1, 1, 0)
    assert desk.form(phone="0900 000 114").status_code == 201 and p.rows()[None]["forms"] == 1


def test_only_a_record_that_carries_its_own_day_reaches_a_place_that_ended_later():
    end = datetime(2026, 5, 20, 15, tzinfo=timezone.utc)
    row = {"id": "p", "code": "SR-01", "starts_on": "2026-01-01", "ends_on": None, "end": {"at": stamp(end)}}
    known = {"places": {"p": row}, "sources": {}}
    for days, dated, reason in ((-1, True, None), (0, True, None), (1, True, "place_ended"), (-1, False, "place_ended")):
        assert intake_places.resolve(known, end + timedelta(days=days), place_code="sr-01", dated=dated)["place_reason"] == reason


def test_another_client_or_agency_finds_nothing(desk, api):
    place = desk.places.place("SR-01")
    client, brand, contact = desk.customer("Khách hàng khác")
    other, stranger = Places(api, desk.owner, client), Desk(api)
    assert other.read()["places"] == [] and other.place("SR-01")["id"] != place["id"]
    assert desk.form(base=f"{desk.tenant}/clients/{client}/leads", brand_id=brand, place_id=place["id"]).status_code == 404
    other.send(f"/{place['id']}/end", status=404, reason="Không phải của tôi")
    assert api.post(other.base + "/sources", headers=desk.owner["headers"], json={"key": uuid4().hex, "code": "X-1", "channel": "zalo", "place_id": place["id"]}).status_code == 404
    for who in (stranger.owner, desk.contact, contact):
        assert api.get(desk.places.base, headers=who["headers"]).status_code == api.get(desk.places.base + "/report", headers=who["headers"]).status_code == 404
        assert api.post(desk.places.base, headers=who["headers"], json={"key": uuid4().hex, "code": "Z-1", "name": "Z", "kind": "other", "province": "Huế",
                                                                       "starts_on": DAY()}).status_code in (403, 404)


def test_a_correction_keeps_the_old_place_and_moves_no_total(desk):
    p = desk.places
    here, there = p.place("SR-01"), p.place("SR-02")
    form = accepted(desk.form(place_id=here["id"]))
    wrong = {"kind": "form", "target_id": form["form_id"], "expected_place_id": here["id"], "place_id": there["id"], "reason": "Khách tới showroom thứ hai"}
    p.send("/corrections", who=desk.editor, status=404, **wrong)
    p.send("/corrections", status=409, **wrong | {"expected_place_id": None})
    p.send("/corrections", status=404, **wrong | {"target_id": str(uuid4())})
    key = uuid4().hex
    assert p.send("/corrections", key=key, **wrong) == p.send("/corrections", key=key, **wrong)
    shown = desk.lead(form["lead_id"], desk.viewer)["forms"][0]
    assert (shown["place_id"], shown["place_moves"][0]["from"], shown["place_moves"][0]["reason"]) == (there["id"], here["id"], "Khách tới showroom thứ hai")
    rows = p.rows()
    assert (rows[here["id"]]["forms"], rows[there["id"]]["forms"], p.read("/report")["total"]["forms"]) == (0, 1, 1)
    p.send(f"/{here['id']}/end", reason="Trả mặt bằng")
    p.send("/corrections", status=409, **wrong | {"expected_place_id": there["id"], "place_id": here["id"]})
    p.send("/corrections", **wrong | {"expected_place_id": there["id"], "place_id": None})
    assert p.read("/report")["unknown_because"] == {"set_by_person": 1}


def test_a_request_from_before_places_existed_still_gives_its_old_receipt(desk, monkeypatch):
    """The receipt is found by the digest the earlier contract made, which knew neither of the two fields."""
    from app import lead_desk
    sent, keyed = {"key": uuid4().hex}, lead_desk.Desk.keyed
    seen = []
    monkeypatch.setattr(lead_desk.Desk, "keyed", lambda s, *parts: seen.append(parts) or keyed(s, *parts))
    body = {"received_at": ago(hours=2)} | sent
    first = accepted(desk.form(**body))
    assert accepted(desk.form(**body, place_id=None, source_code=None)) == first
    assert all(not {"place_id", "source_code"} & set(parts[1]) for parts in seen if parts[0] == "form")
    assert "place_id" not in first and "place_reason" not in first
    assert desk.form(**body, place_id=desk.places.place("SR-01")["id"]).status_code == 409


def test_two_dealers_share_one_post_with_two_codes_and_two_rows(desk):
    p = desk.places
    board = f"{desk.tenant}/clients/{desk.client}/brands/{desk.brand}/post-board"
    card = accepted(desk.api.post(board, headers=desk.owner["headers"], json={"key": uuid4().hex, "title": "Gạch lát sân", "channel": "zalo", "text": "Mẫu mới tháng này"}))
    post = {"brand_id": desk.brand, "card_id": card["card_id"], "revision": card["revision"]}
    places = [p.place(code, kind="dealer") for code in ("DL-A", "DL-B")]
    codes = [accepted(desk.api.post(p.base + "/sources", headers=desk.editor["headers"], json={"key": uuid4().hex, "code": "POST-" + place["code"], "channel": "zalo",
             "partner": "Đại lý " + place["code"], "place_id": place["id"], "post": post})) for place in places]
    assert {c["post"]["digest"] for c in codes} == {card["digest"]} and codes[0]["id"] != codes[1]["id"]
    assert {row["partner"] for row in p.read()["sources"]} == {"Đại lý DL-A", "Đại lý DL-B"}
    for wrong, status in (({"post": post | {"revision": 9}}, 409), ({"post": post | {"card_id": str(uuid4())}}, 404), ({"post": post, "channel": "facebook"}, 409)):
        assert desk.api.post(p.base + "/sources", headers=desk.owner["headers"],
                             json={"key": uuid4().hex, "code": "POST-C", "channel": "zalo"} | wrong).status_code == status
    for n, code in enumerate(("POST-DL-A", "post-dl-a", "POST-DL-B")):
        accepted(desk.form(phone=f"0900 000 20{n}", source_code=code))
    assert [p.rows(by="by_source")[c["id"]]["forms"] for c in codes] == [2, 1] == [p.rows()[place["id"]]["forms"] for place in places]


def test_a_code_called_back_takes_no_new_source_and_says_why(desk):
    p, place = desk.places, desk.places.place("DL-A", kind="dealer")
    made = p.source("ZALO-A", place_id=place["id"])
    accepted(desk.form(source_code="ZALO-A"))
    p.send(f"/sources/{made['id']}/end", who=desk.editor, status=404, reason="Hết hợp tác")
    p.send(f"/sources/{made['id']}/end", reason="Hết hợp tác")
    accepted(desk.form(phone="0900 000 211", source_code="ZALO-A"))
    accepted(desk.form(phone="0900 000 212", source_code="ZALO-A&x=<b>"))
    report = p.read("/report")
    assert p.rows(by="by_source")[made["id"]]["forms"] == p.rows()[place["id"]]["forms"] == 1 and p.rows()[None]["forms"] == 2
    assert report["unknown_because"] == {"source_revoked": 1, "unknown_source": 1}


def test_the_money_of_the_places_adds_up_to_the_net_revenue(api, agency):
    owner, base, ((customer, a), (stranger, _)) = agency
    campaign, client = next(iter(a["campaigns"])), next(iter(a["clients"]))
    brand = next(c for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == campaign)["brand_id"]
    case, root, p = CASES[1], base + "/campaigns/" + campaign, Places(api, owner, client)
    snaps, _ = prepare_inputs(api, owner, customer, client, brand, campaign, case, workflows=(c3_assets.LANDING,), fact_list=quote_facts(case))
    plan = accepted(api.post(root + "/engine/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 0, "target_outcome": case["kpi"], "budget_vnd": 30000, "duration_days": 30, "secondary_rfq": True,
        "manifest_ids": [s["id"] for s in snaps]}))
    accepted(api.post(root + "/engine/plans/" + plan["id"] + "/approve", headers=owner["headers"], json={"key": uuid4().hex, "expected_digest": plan["digest"]}))
    staff, editor = reader(api, owner, "admin"), reader(api, owner, "editor")

    def send(kind, code=200, key=None, who=owner, **fields):
        answer = api.post(root + "/sandbox/commands", headers=who["headers"], json={"kind": kind, "request_id": key or uuid4().hex, "plan_id": plan["id"], **fields})
        assert answer.status_code == code, (kind, answer.status_code, answer.text[:400])
        return answer.json()

    def ask(name, **more):
        return {"rfq_id": name, "product_id": plan["product_id"], "unit": "machine", "quantity": "3", "location": "Xưởng mẫu", "required_date": DAY(3),
                "contact_purpose": "quote_request", "occurred_at": NOW().isoformat(),
                "details": {"schema_id": "service_v1", "service_scope": "Inspection", "equipment_type": "Industrial pump"}} | more

    here, there = p.place("SR-01"), p.place("XE-01", kind="vehicle")
    code = accepted(api.post(p.base + "/sources", headers=owner["headers"], json={"key": uuid4().hex, "code": "ZALO-A", "channel": "zalo", "place_id": there["id"]}))
    old = ask("before-places")
    receipt = send("rfq", key="old", **old)
    assert send("rfq", key="old", place_id=None, source_code=None, **old) == receipt and "place_id" not in receipt["value"]
    send("rfq", code=404, **ask("nowhere", place_id=str(uuid4())))
    send("rfq", **ask("at-showroom", place_id=here["id"]))
    # A visit is confirmed with its code. Another code on the same visit is refused, and a request afterwards keeps the confirmed one.
    visit = {"session_id": "visit-1", "actor_key": "visitor-1", "occurred_at": NOW().isoformat()}
    send("session", key="open", source_code="ZALO-A", **visit)
    send("session", key="open", code=409, source_code="ZALO-B", **visit)
    send("session", code=409, source_code="ZALO-B", **visit)
    api.post(f"{p.base}/sources/{code['id']}/end", headers=owner["headers"], json={"key": uuid4().hex, "reason": "Hết hợp tác"}).raise_for_status()
    send("rfq", **ask("from-link", session_id="visit-1"))

    orders = ApprovedOrders(api, root, owner, plan, seller=staff)
    for name, amount in (("at-showroom", 500), ("before-places", 300)):
        def sales(step, revision, **fields):
            return send("sales", who=staff, rfq_id=name, expected_revision=revision, step=step, occurred_at=NOW().isoformat(), **fields)
        sales("assign", 1, assignee_id=staff["id"])
        sales("accept", 2, reason="Đủ thông tin để báo giá")
        orders.win(name, amount, NOW().isoformat(), revision=3)
        sales("confirm", 6, amount_vnd=amount)
    sales_back = dict(rfq_id="at-showroom", expected_revision=7, step="refund", occurred_at=NOW().isoformat(), amount_vnd=120, reason="Hoàn một phần")
    send("sales", who=staff, **sales_back)

    def whole():
        net = accepted(api.get(root + "/sandbox", headers=owner["headers"]))["report"]["confirmed_revenue_vnd"]
        report = p.read("/report")
        for by in ("by_place", "by_source"):
            assert sum(row["net_vnd"] for row in report[by]) == report["total"]["net_vnd"] == net
            for field in ("forms", "requests", "quotes", "orders"):
                assert sum(row[field] for row in report[by]) == report["total"][field]
        return {row["id"]: (row["requests"], row["quotes"], row["orders"], row["net_vnd"]) for row in report["by_place"]}, net

    rows, net = whole()
    assert rows == {here["id"]: (1, 1, 1, 380), there["id"]: (1, 0, 0, 0), None: (1, 1, 1, 300)} and net == 680
    assert p.rows(by="by_source")[code["id"]]["requests"] == 1
    wrong = {"kind": "rfq", "campaign_id": campaign, "target_id": "at-showroom", "expected_place_id": here["id"], "place_id": there["id"], "reason": "Khách mua từ xe giao hàng"}
    p.send("/corrections", **wrong)
    rows, after = whole()
    assert rows[there["id"]] == (2, 1, 1, 380) and rows[here["id"]] == (0, 0, 0, 0) and after == net
    # B9: what the person typed is erased by two administrators; the form and every dong stay where they were.
    leads = f"{base}/clients/{client}/leads"
    form = accepted(api.post(leads + "/forms", headers=owner["headers"], json={
        "key": uuid4().hex, "synthetic": True, "brand_id": brand, "form": "Biểu mẫu báo giá", "page": "/bao-gia", "received_at": ago(hours=1), "name": "Trần Thị Mai",
        "phone": "0900 000 678", "email": None, "need": "Báo giá máy bơm", "consents": [], "place_id": here["id"]}))
    counted, card = (p.read("/report"), *whole()), f"{leads}/{form['lead_id']}"
    asked = accepted(api.post(card + "/erasures", headers=owner["headers"], json={"key": uuid4().hex, "expected_revision": 1, "scope": "person",
                                                                                  "form_ids": [form["form_id"]], "reason": "Khách yêu cầu xóa"}))
    accepted(api.post(f"{card}/erasures/{asked['id']}/decisions", headers=staff["headers"], json={"expected_revision": 1, "decision": "approve"}))
    assert accepted(api.get(card, headers=owner["headers"]))["forms"][0]["contact"]["erased"]
    assert (p.read("/report"), *whole()) == counted and counted[0]["total"]["forms"] == 1
    # Somebody without the right reads how many forms came in, never a request or money, also right after losing it.
    change_fixture_membership(api, owner["tenant"], staff["id"], "editor")
    for who in (editor, staff):
        seen = p.read("/report", who)
        assert seen["requests"] == []
        # A random UUID can contain "380". Inspect every restricted field in every breakdown.
        for row in [seen["total"], *seen["by_place"], *seen["by_source"]]:
            assert all(row[field] is None for field in ("requests", "quotes", "orders", "net_vnd"))
        p.send("/corrections", who=who, status=404, **wrong | {"expected_place_id": there["id"], "place_id": here["id"]})
    assert api.get(p.base + "/report", headers=stranger["headers"]).status_code == 404
