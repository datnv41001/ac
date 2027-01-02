"""B8, round 1 · The orders of a shop come in as a CSV: counted once, compared by code, and what does not fit stands apart. All orders are synthetic."""
from base64 import b64encode
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from agency_fixtures import account, create
from fastapi.security import HTTPAuthorizationCredentials
import pytest
from sqlalchemy import select

from app import c3_assets, store_orders
from app.database import get_db
from app.intake_places import ZONE
from app.knowledge_models import KnowledgeCommand
from app.knowledge_store import Store
from app.lead_desk import Desk
from app.main import app
from app.security import current_user
from campaign_planner_fixtures import CASES, prepare_inputs
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, scope
from sales_order_fixtures import ApprovedOrders, quote_facts
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader

HEAD = "Mã đơn,Ngày,Trạng thái,Tổng tiền,Tiền hoàn,Ngày hoàn,Mã nơi,Mã nguồn\n"
EVENTS = "Mã đơn,Mã sự kiện,Ngày,Trạng thái,Tổng tiền,Tiền hoàn,Ngày hoàn\n"
MEANS = {"chờ xử lý": "pending", "Hoàn tất": "confirmed", "Đã hủy": "cancelled", "Trả hàng": "refund"}


def at(day, hour=9):
    return f"2026-{day}T{hour:02}:00:00+07:00"


class Shop:
    def __init__(self, api, owner=None, path=None):
        self.api, self.owner = api, owner or account(api, "Shop")
        self.brand_path = (path or scope(api, self.owner, "Cửa hàng mẫu")).removesuffix("/knowledge")
        self.path = self.brand_path + "/store-orders"

    def body(self, text, taken="06-30", **more):
        raw = text if isinstance(text, bytes) else text.encode()
        return {"name": "don-hang.csv", "content": b64encode(raw).decode(), "taken_at": at(taken) if len(taken) == 5 else taken,
                "dates": "dmy", "statuses": [{"label": label, "state": state} for label, state in MEANS.items()]} | more

    def post(self, route="", who=None, **body):
        return self.api.post(self.path + route, headers=(who or self.owner)["headers"], json=body)

    def check(self, text, taken="06-30", **more):
        return accepted(self.post("/check", **self.body(text, taken, **more)))

    def bring(self, text, taken="06-30", **more):
        """Check the file, look at the reading, save exactly that reading."""
        seen = self.check(text, taken, **more)
        assert not seen["questions"], seen["questions"]
        return accepted(self.post(key=uuid4().hex, digest=seen["digest"] or "0" * 64, **self.body(text, taken, **more)))

    def read(self, route="", who=None, **params):
        return accepted(self.api.get(self.path + route, headers=(who or self.owner)["headers"], params=params))

    def order(self, code="DH1"):
        return next(item for item in self.read(limit=200)["items"] if item["code"] == code)

    def why(self, code="DH1"):
        return sorted(part["reason"] for part in self.order(code)["apart"])

    def net(self):
        return self.read()["totals"]["net_vnd"]

    def choose(self, code, wanted, status=201):
        """Answers the open question of an order with the option whose content `wanted` recognises."""
        question, = self.order(code)["questions"]
        pick, = [option["pick"] for option in question["options"] if wanted(option["content"])]
        answer = self.post("/choices", key=uuid4().hex, code=code, event=question["event"], seen=question["seen"], pick=pick)
        assert answer.status_code == status, answer.text


@pytest.fixture
def shop(api):
    return Shop(api)


def test_a_file_imported_twice_changes_no_total(shop):
    text = HEAD + "DH1,01/03/2026,Hoàn tất,500.000,,,,\nDH2,02/03/2026,chờ xử lý,300.000,,,,\nDH3,02/03/2026,Đã hủy,900.000,,,,\nDH1,01/03/2026,Hoàn tất,500.000,,,,\n"
    seen = shop.check(text)
    assert (seen["state"], seen["before"]["net_vnd"], seen["after"]["net_vnd"], seen["counts"]["new"]) == ("new", 0, 500_000, 3)
    assert shop.read()["files"] == []  # a check saves nothing
    first = shop.bring(text)
    again = shop.bring(text, "07-15")  # the same bytes, said to be newer and under another name
    assert again == {"id": first["id"], "revision": 1, "already_recorded": True}
    # The same orders in another file: other bytes, nothing new.
    seen = shop.check(text + "\n", "07-15")
    assert (seen["counts"]["repeated"], seen["counts"]["new"], seen["changes"]) == (3, 0, [])
    shop.bring(text + "\n", "07-15")
    read = shop.read()
    assert (read["totals"]["orders"], read["totals"]["net_vnd"], len(read["files"])) == (1, 500_000, 2)
    assert {item["code"]: (item["standing"], item["net_vnd"], item["total_vnd"]) for item in read["items"]} == {
        "DH1": ("counted", 500_000, 500_000), "DH2": ("pending", None, 300_000), "DH3": ("cancelled", None, 900_000)}
    body = shop.body(text + "\n\n") | {"key": uuid4().hex, "digest": shop.check(text + "\n\n")["digest"]}
    assert accepted(shop.post(**body)) == accepted(shop.post(**body)) and len(shop.read()["files"]) == 3  # a request sent twice


def test_a_partial_refund_gives_the_net_amount_and_the_month_of_the_refund(shop):
    shop.bring(HEAD + "DH1,20/01/2026,Hoàn tất,500000,100000,05/02/2026,,\nDH2,21/01/2026,Hoàn tất,200000,50000,,,\n", "02-10")
    one, two = shop.order("DH1"), shop.order("DH2")
    assert (one["month"], one["gross_vnd"], one["refunded_vnd"], one["net_vnd"]) == ("2026-01", 500_000, 100_000, 400_000)
    assert [(part["amount_vnd"], part["month"]) for part in one["refunds"]] == [(100_000, "2026-02")]
    assert two["net_vnd"] == 150_000 and two["refunds"][0]["month"] is None  # «chưa rõ kỳ»
    assert shop.read()["totals"]["months"] == [{"month": "2026-01", "gross_vnd": 700_000, "refunded_vnd": 0}, {"month": "2026-02", "gross_vnd": 0, "refunded_vnd": 100_000},
                                               {"month": None, "gross_vnd": 0, "refunded_vnd": 50_000}]
    # The shop states one growing sum: what the newer file adds belongs to its own month, and the month before keeps what it had.
    shop.bring(HEAD + "DH1,20/01/2026,Hoàn tất,500000,250000,03/03/2026,,\n", "03-31", reconciled=True)
    assert [(part["amount_vnd"], part["month"]) for part in shop.order()["refunds"]] == [(100_000, "2026-02"), (150_000, "2026-03")] and shop.order()["net_vnd"] == 250_000


def test_an_unknown_status_is_asked_and_nothing_is_saved_before_the_answer(shop):
    text = HEAD + "DH1,01/03/2026,Hoàn tất,500000,,,,\nDH2,01/03/2026,Giao một phần,100000,,,,\nDH3,01/03/2026,,100000,,,,\n"
    seen = shop.check(text)
    assert seen["questions"] == [{"about": "statuses", "examples": ["", "Giao một phần"]}] and seen["digest"] is None and seen["rows"] == []
    assert shop.post(key=uuid4().hex, digest="0" * 64, **shop.body(text)).status_code == 422 and shop.read()["files"] == []
    more = [{"label": label, "state": state} for label, state in (MEANS | {"giao  MỘT phần": "confirmed", "": "pending"}).items()]
    shop.bring(text, statuses=more)
    assert (shop.net(), shop.order("DH3")["standing"]) == (600_000, "pending")
    # The next file of this brand starts from the same answers, and a status nobody has met is asked again.
    later = shop.check(HEAD + "DH4,02/03/2026,Giao một phần,1000,,,,\nDH5,02/03/2026,Treo,1000,,,,\n", statuses=None)
    assert {item["label"]: item["state"] for item in later["statuses"]} == {"Giao một phần": "confirmed", "Treo": None}


def test_an_order_from_an_unknown_place_is_kept_and_says_so(shop):
    places = shop.brand_path.rsplit("/brands/", 1)[0] + "/intake-places"

    def place(code):
        return accepted(shop.api.post(places, headers=shop.owner["headers"], json={"key": uuid4().hex, "code": code, "name": "Showroom " + code, "kind": "showroom",
                                                                                 "province": "Hà Nội", "starts_on": "2026-01-01"}))
    known = place("SR-01")
    source = accepted(shop.api.post(places + "/sources", headers=shop.owner["headers"], json={"key": uuid4().hex, "code": "ZALO-A", "channel": "zalo", "place_id": known["id"]}))
    text = HEAD + "DH1,01/03/2026,Hoàn tất,100,,,sr-01,\nDH2,01/03/2026,Hoàn tất,200,,,SR-99,\nDH3,01/03/2026,Hoàn tất,300,,,,ZALO-A\nDH4,01/03/2026,Hoàn tất,400,,,=1+1,\nDH5,01/03/2026,Hoàn tất,500,,,,\n"
    assert shop.check(text)["unknown_places"] == [{"code": "?", "lines": 1}, {"code": "SR-99", "lines": 1}]
    shop.bring(text)
    found = {item["code"]: (item["place_id"], item["source_id"], item["place_reason"]) for item in shop.read()["items"]}
    assert found == {"DH1": (known["id"], None, None), "DH2": (None, None, "unknown_place"), "DH3": (known["id"], source["id"], None),
                     "DH4": (None, None, "unknown_place"), "DH5": (None, None, "not_named")} and shop.net() == 1500
    # A place that ends keeps the orders it had; one that is written down later finds its own.
    accepted(shop.api.post(f"{places}/{known['id']}/end", headers=shop.owner["headers"], json={"key": uuid4().hex, "reason": "Trả mặt bằng"}))
    late = place("SR-99")
    assert (shop.order("DH1")["place_id"], shop.order("DH2")["place_id"], shop.order("DH2")["place_reason"]) == (known["id"], late["id"], None)
    # A file that arrives after the end still counts an order of the days before for the place and the code it names.
    accepted(shop.api.post(f"{places}/sources/{source['id']}/end", headers=shop.owner["headers"], json={"key": uuid4().hex, "reason": "Hết hợp tác"}))
    shop.bring(HEAD + "DH6,01/03/2026,Hoàn tất,600,,,SR-01,ZALO-A\n", "07-01")
    assert (shop.order("DH6")["place_id"], shop.order("DH6")["source_id"], shop.order("DH6")["place_reason"]) == (known["id"], source["id"], None)


def test_only_the_owner_and_the_admins_of_this_client_get_in(api, shop):
    made = shop.bring(HEAD + "DH1,01/03/2026,Hoàn tất,500000,,,,\n")
    admin, editor, viewer = (reader(api, shop.owner, role) for role in ("admin", "editor", "viewer"))
    client = shop.path.split("/")[5]
    contact = account(api, "Contact")
    invite_member(api, "/api/tenants/" + shop.owner["tenant"], shop.owner["headers"], contact["headers"], email=contact["email"], role="client_viewer", client_id=client)
    other = Shop(api)
    assert shop.read(who=admin)["totals"]["net_vnd"] == 500_000
    change_fixture_membership(api, shop.owner["tenant"], admin["id"], "editor")
    text = HEAD + "DH9,01/03/2026,Hoàn tất,1,,,,\n"
    calls = [("/check", shop.body(text)), ("", shop.body(text) | {"key": "k", "digest": "0" * 64}), (f"/files/{made['id']}/withdrawal", {"key": "k", "revision": 1, "reason": "Nhầm tệp"}),
             ("/choices", {"key": "k", "code": "DH1", "event": None, "seen": "0" * 64, "pick": "0" * 64}),
             ("/matches", {"key": "k", "code": "DH1", "campaign_id": str(uuid4()), "rfq_id": "R1", "same": True})]
    for who in (admin, editor, viewer, contact, other.owner):  # the admin has just lost the right
        for route in ("", "/history?code=DH1"):
            answer = api.get(shop.path + route, headers=who["headers"])
            assert answer.status_code == 404 and "DH1" not in answer.text
        assert [shop.post(route, who, **body).status_code for route, body in calls] == [404] * len(calls)
    # The path of one client never opens the records of another one.
    sister = Shop(api, shop.owner, scope(api, shop.owner, "Khách hàng khác"))
    assert sister.read()["items"] == [] and sister.post(f"/files/{made['id']}/withdrawal", key="k", revision=1, reason="Nhầm tệp").status_code == 404
    assert api.get(shop.path.replace(client, other.path.split("/")[5]), headers=shop.owner["headers"]).status_code == 404
    with session(shop.owner) as (db, user):
        Store(db, user, *shop.path.split("/")[3:8:2], write=False)  # the rows of a client are read inside its scope
        assert {row.visibility for row in db.scalars(select(KnowledgeCommand).where(KnowledgeCommand.operation.in_((store_orders.FILE, store_orders.MATCH))))} == {"restricted"}


ROWS = ("DH1,B1,01/03/2026,Hoàn tất,500000,,\nDH1,H1,01/03/2026,Trả hàng,,100000,05/03/2026\nDH1,H2,01/03/2026,Trả hàng,,100000,05/03/2026\n"
        "DH1,H2,01/03/2026,Trả hàng,,100000,05/03/2026\nDH1,H3,01/03/2026,Trả hàng,,350000,09/04/2026\nDH2,H9,,Trả hàng,,70000,01/03/2026\n"
        "DH3,B3,02/03/2026,chờ xử lý,10000,,\nDH3,H4,02/03/2026,Trả hàng,,10000,03/03/2026\nDH4,B4,03/03/2026,Hoàn tất,90000,,\nDH4,H5,03/03/2026,Trả hàng,,60000,04/03/2026\n"
        "DH4,H6,03/03/2026,Trả hàng,,50000,04/03/2026\nDH5,B5,03/03/2026,Hoàn tất,80000,90000,04/03/2026\nDH6,B6,03/03/2026,Hoàn tất,1000,,\nDH6,B7,03/03/2026,Hoàn tất,2000,,\n").splitlines()


def test_the_order_of_the_lines_changes_nothing(api):
    shops = [Shop(api) for _ in range(2)]
    for shop, rows in zip(shops, (ROWS, ROWS[::-1])):
        shop.bring(EVENTS + "\n".join(rows))
    one, two = (shop.read(limit=200) for shop in shops)
    assert one["items"] == two["items"] and one["totals"] == two["totals"] and one["totals"]["net_vnd"] == 300_000 + 90_000


def test_a_refund_that_does_not_fit_or_has_no_order_stands_apart(shop):
    shop.bring(EVENTS + "\n".join(ROWS))
    # 500.000 less two refunds of 100.000; the third asks for more than the 300.000 that remain.
    first = shop.order("DH1")
    assert (first["net_vnd"], [part["event"] for part in first["refunds"]], [(p["reason"], p["event"], p["amount_vnd"]) for p in first["apart"]]) == (
        300_000, ["H1", "H2"], [("refund_too_large", "H3", 350_000)])
    lost = shop.order("DH2")
    assert (lost["standing"], lost["net_vnd"]) == ("apart", None) and shop.why("DH2") == ["no_order", "no_order"]
    assert shop.order("DH3")["standing"] == "pending" and shop.why("DH3") == ["order_not_counted"]
    # Neither of two refunds of one day is the right one by itself, and a line that contradicts itself is not counted at all.
    assert shop.order("DH4")["net_vnd"] == 90_000 and shop.why("DH4") == ["refund_too_large"] * 2
    assert (shop.order("DH5")["standing"], shop.why("DH5")) == ("apart", ["refund_too_large"])
    assert (shop.order("DH6")["standing"], shop.why("DH6")) == ("apart", ["two_lines"])
    assert shop.read(waiting=True)["found"] == 6
    # The order the refund was waiting for arrives: the refund counts without anybody typing it again.
    shop.bring(EVENTS + "DH2,B2,28/02/2026,Hoàn tất,100000,,\n", "07-01")
    assert shop.order("DH2")["net_vnd"] == 30_000 and shop.order("DH2")["apart"] == []


def test_two_true_refunds_are_told_from_one_line_twice_by_their_code_only(shop):
    bare = EVENTS.replace("Mã sự kiện,", "")
    order, back = "DH1,01/03/2026,Hoàn tất,500000,,\n", "DH1,01/03/2026,Trả hàng,,100000,05/03/2026\n"
    shop.bring(bare + order + back)
    assert shop.order()["net_vnd"] == 400_000
    # The same line stands in the next export: one refund. Twice in one file: nothing in the file says whether it happened twice.
    shop.bring(bare + back + order, "07-01")
    assert shop.order()["net_vnd"] == 400_000 and shop.why() == []
    seen = shop.check(bare + order + back + back, "07-02", reconciled=True)
    assert seen["counts"]["held"] == 1 and seen["after"]["net_vnd"] == 400_000
    shop.bring(bare + order + back + back, "07-02", reconciled=True)
    assert shop.order()["net_vnd"] == 400_000 and shop.why() == ["no_event_code"]
    shop.choose("DH1", lambda content: len(content["refunds"]) == 2)
    assert shop.order()["net_vnd"] == 300_000 and shop.why() == []
    # Answered once: the same two lines in the next file are not asked again. A refund of another day is.
    shop.bring(bare + order + back + back + "\n", "07-03")
    assert shop.order()["net_vnd"] == 300_000 and shop.why() == []
    shop.bring(bare + "DH1,01/03/2026,Trả hàng,,100000,06/03/2026\n", "07-04", reconciled=True)
    assert shop.order()["net_vnd"] == 300_000 and shop.why() == ["no_event_code"]
    shop.choose("DH1", lambda content: len(content["refunds"]) == 3)
    assert shop.order()["net_vnd"] == 200_000


def test_changed_content_counts_only_after_somebody_compared_it(shop):
    shop.bring(HEAD + "DH1,01/03/2026,chờ xử lý,500000,,,,\nDH2,01/03/2026,Hoàn tất,100000,,,,\n", "03-31")
    newer = HEAD + "DH1,01/03/2026,Hoàn tất,500000,,,,\nDH2,01/03/2026,Hoàn tất,70000,,,,\n"
    seen = shop.check(newer, "04-30")
    assert [(c["code"], c["before"]["total_vnd"], c["after"][0]["total_vnd"], c["outcome"]) for c in seen["changes"]] == [("DH1", 500_000, 500_000, "held"), ("DH2", 100_000, 70_000, "held")]
    assert seen["after"]["net_vnd"] == 100_000
    shop.bring(newer, "04-30")
    assert shop.net() == 100_000 and shop.why("DH2") == ["changed"]
    shop.choose("DH2", lambda content: content["total_vnd"] == 100_000)
    shop.choose("DH1", lambda content: content["state"] == "confirmed")
    assert shop.net() == 600_000 and shop.read(waiting=True)["items"] == []
    assert [entry["outcome"] for entry in shop.read("/history", code="dh2")["lines"][0]["log"]] == ["new", "held", "decided"]
    # Compared on the screen before saving, the new content counts at once. What was compared is what is saved.
    last = HEAD + "DH2,01/03/2026,Đã hủy,100000,,,,\n"
    unticked = shop.check(last, "05-31")["digest"]
    assert shop.post(key=uuid4().hex, digest=unticked, **shop.body(last, "05-31", reconciled=True)).status_code == 409
    shop.bring(last, "05-31", reconciled=True)
    assert shop.net() == 500_000 and shop.order("DH2")["standing"] == "cancelled"
    # The code of a refund holds one amount: another one under the same code waits, and an equal amount under another code is another refund.
    shop.bring(EVENTS + "DH7,B7,01/03/2026,Hoàn tất,500000,,\nDH7,H7,01/03/2026,Trả hàng,,100000,02/03/2026\n", "06-01")
    shop.bring(EVENTS + "DH7,H7,01/03/2026,Trả hàng,,150000,02/03/2026\nDH7,H8,01/03/2026,Trả hàng,,100000,02/03/2026\n", "06-02")
    assert (shop.order("DH7")["net_vnd"], shop.why("DH7")) == (300_000, ["changed"])
    shop.choose("DH7", lambda content: content["refunds"][0]["amount_vnd"] == 150_000)
    assert (shop.order("DH7")["net_vnd"], shop.why("DH7")) == (250_000, [])
    # A question that was answered, or that changed meanwhile, takes no second answer.
    assert shop.post("/choices", key=uuid4().hex, code="DH2", event=None, seen="0" * 64, pick="0" * 64).status_code == 409


def test_a_person_sees_every_change_before_the_whole_file_counts(shop):
    lines = lambda last: HEAD + "".join(f"DH{n:03},20/01/2026,Hoàn tất,{last if n == 101 else 1000 + (last > 1000)},,,,\n" for n in range(1, 102))  # noqa: E731
    shop.bring(lines(1000), "02-28")
    seen = shop.check(lines(999_999), "03-31")
    assert len(seen["changes"]) == 101 and seen["changes"][-1]["after"][0]["total_vnd"] == 999_999


def test_an_older_file_never_overwrites_a_newer_one(shop):
    newer, older = (HEAD + f"DH1,20/01/2026,Hoàn tất,500000,{back},{day},,\n" for back, day in (("250000", "03/03/2026"), ("100000", "05/02/2026")))
    shop.bring(newer, "03-31")
    seen = shop.check(older, "02-28", reconciled=True)
    assert seen["counts"]["older"] == 1 and seen["changes"] == []
    shop.bring(older, "02-28", reconciled=True)
    item = shop.order()
    # The net amount is the newer one; the older file still tells which part of it went back in February, as if it had come first.
    assert item["net_vnd"] == 250_000 and [(p["amount_vnd"], p["month"]) for p in item["refunds"]] == [(100_000, "2026-02"), (150_000, "2026-03")]
    assert [entry["outcome"] for entry in shop.read("/history", code="DH1")["lines"][0]["log"]] == ["new", "older"]
    # Two files of one moment that disagree: none of them is newer, so a person looks at it.
    shop.bring(newer.replace("500000", "400000"), "03-31")
    assert shop.order()["net_vnd"] == 250_000 and shop.why() == ["changed"]


def test_a_refund_stated_twice_or_without_an_amount_is_not_counted_twice(shop):
    shop.bring(EVENTS + "DH1,B1,01/03/2026,Hoàn tất,500000,100000,05/03/2026\nDH1,H1,01/03/2026,Trả hàng,,100000,05/03/2026\n"
               "DH2,B2,01/03/2026,Hoàn tất,500000,,\nDH2,H2,01/03/2026,Trả hàng,500000,,05/03/2026\n")
    assert (shop.order("DH1")["net_vnd"], shop.why("DH1")) == (400_000, ["stated_twice"])
    assert (shop.order("DH2")["net_vnd"], shop.why("DH2")) == (500_000, ["refund_without_amount"])
    shop.bring(HEAD + "DH3,01/03/2026,Trả hàng,500000,,,,\nDH4,01/03/2026,Trả hàng,500000,500000,09/03/2026,,\n")
    assert (shop.order("DH3")["standing"], shop.why("DH3")) == ("apart", ["refund_without_amount"])
    assert (shop.order("DH4")["standing"], shop.order("DH4")["net_vnd"]) == ("counted", 0)


@pytest.mark.parametrize("column,value,hidden", [("Tên khách hàng", "Người Mẫu", False), ("SĐT", "không có", False), ("customerName", "Nguoi Mau", False), ("Người nhận", "Mẫu", False),
                                                 ("E-mail", "x", False), ("Địa chỉ giao", "Số 1", False), ("Ghi chú", "viết cho mau@example.com nhé", False),
                                                 ("Cột lạ", "0900.000.123", False), ("0900000123", "a", True)])
def test_a_column_that_names_people_is_refused_and_no_value_is_repeated(shop, column, value, hidden):
    text = HEAD.replace("\n", f",{column}\n") + f"DH1,01/03/2026,Hoàn tất,500000,,,,,{value}\n"
    answer = shop.post("/check", **shop.body(text))
    assert answer.status_code == 422 and value not in answer.json()["detail"] and "DH1" not in answer.text
    assert answer.json()["detail"].endswith("cột 9" if hidden else f"cột 9 «{column}»")
    assert shop.post(key=uuid4().hex, digest="0" * 64, **shop.body(text)).status_code == 422 and shop.read()["files"] == []


@pytest.mark.parametrize("text", [HEAD.replace("Tổng tiền", "Tổng tiền (USD)") + "DH1,01/03/2026,Hoàn tất,5,,,,\n", HEAD + "DH1,01/03/2026,Hoàn tất,$5,,,,\n",
                                  HEAD.replace("Mã nguồn", "Loại tiền") + "DH1,01/03/2026,Hoàn tất,5,,,,USD\n", b"PK\x03\x04 zipped", HEAD.encode("utf-16-le") + b"\xff"],
                         ids=["heading", "cell", "column", "zip", "encoding"])
def test_only_dong_and_only_readable_text_is_taken(shop, text):
    assert shop.post("/check", **shop.body(text)).status_code == 422


def test_lines_that_cannot_be_read_are_named_by_number_and_never_repeated(shop):
    text = (HEAD + '"=HYPERLINK(""x"")",01/03/2026,Hoàn tất,1,,,,\n1.2E+17,01/03/2026,Hoàn tất,1,,,,\nDH3,31/02/2026,Hoàn tất,1,,,,\nDH4,01/09/2026,Hoàn tất,1,,,,\n'
            'DH5,01/03/2026,Hoàn tất,,,,,\nDH6,01/03/2026,Hoàn tất,-5,,,,\nDH7,01/03/2026,Hoàn tất,1,2\nTổng,,,999,,,,\n,01/03/2026,Hoàn tất,1,,,,\n="0012",01/03/2026,Hoàn tất,7,,,,\n')
    seen = shop.check(text)
    assert [(item["line"], item["reason"]) for item in seen["left_out"]] == [(2, "bad_code"), (3, "damaged_id"), (4, "bad_day"), (5, "after_export"), (6, "no_total"), (7, "negative"),
                                                                           (8, "cells"), (9, "total_line"), (10, "no_code")]
    assert set(seen["left_out"][0]) == {"line", "reason", "at"} and [row["code"] for row in seen["rows"]] == ["0012"]
    # What the file leaves open is asked: a day that can be two days, an amount that can be two amounts, a column nobody named.
    about = lambda text, **more: {q["about"]: q["examples"] for q in shop.check(text, **more)["questions"]}  # noqa: E731
    assert about(HEAD + "DH1,04/05/2026,Hoàn tất,1,,,,\n", dates=None) == {"dates": ["04/05/2026"]} and about(HEAD + "DH1,04/05/2026,Hoàn tất,1,,,,\n", dates="mdy") == {}
    assert about(HEAD + 'DH1,01/03/2026,Hoàn tất,"1,000.0","1.000,0",,,\n') == {"numbers": ["1,000.0", "1.000,0"]}
    odd = HEAD.replace("Mã đơn", "Số phiếu") + "DH1,01/03/2026,Hoàn tất,1,,,,\n"
    assert about(odd) == {"columns": ["code"]}
    assert about(odd, columns=[{"column": n, "field": field} for n, field in enumerate(("code", "day", "state", "total"))]) == {}


def test_a_wrong_reading_is_replaced_a_wrong_file_withdrawn_and_no_second_brand_takes_it(api, shop):
    text = HEAD + "DH1,01/03/2026,Hoàn tất,500000,,,,\n"
    first = shop.bring(text)
    wrong = {"statuses": [{"label": "Hoàn tất", "state": "pending"}]}
    assert shop.check(text, **wrong)["state"] == "same_file" and shop.post(key=uuid4().hex, digest="0" * 64, **shop.body(text, **wrong)).status_code == 409
    second = shop.bring(text, **wrong, replaces=first["id"])
    assert (second["id"], second["revision"], shop.order()["standing"], len(shop.read()["files"])) == (first["id"], 2, "pending", 1)
    assert shop.bring(text, "05-01", replaces=first["id"])["revision"] == 3 and shop.read()["files"][0]["taken_at"].startswith("2026-05-01")
    assert shop.post("/check", **shop.body(text + "\n", replaces=first["id"])).status_code == 409
    sister = create(api, f"/api/tenants/{shop.owner['tenant']}/brands", shop.owner, {"client_id": shop.path.split("/")[5], "name": "Nhãn thứ hai"})["id"]
    other = Shop(api, shop.owner, f"{shop.brand_path.rsplit('/', 1)[0]}/{sister}/knowledge")
    assert other.check(text)["state"] == "other_brand" and other.post(key=uuid4().hex, digest=other.check(text)["digest"], **other.body(text)).status_code == 409
    end = {"key": uuid4().hex, "revision": 3, "reason": "Nhầm thương hiệu"}
    assert shop.post(f"/files/{first['id']}/withdrawal", **end | {"revision": 1}).status_code == 409
    accepted(shop.post(f"/files/{first['id']}/withdrawal", **end))
    assert shop.net() == 0 and shop.read()["files"][0]["withdrawn"] == {"reason": "Nhầm thương hiệu"}
    other.bring(text)
    assert other.net() == 500_000


def test_reading_an_earlier_file_again_lets_no_later_change_in_unseen(shop):
    """A file that is read again keeps its place: the change that waits behind it still waits for a person."""
    early, late = (HEAD + f"DH1,01/03/2026,Hoàn tất,{total},,,,\n" for total in (500_000, 900_000))
    first = shop.bring(early, "03-31")
    shop.bring(late, "04-30")
    assert shop.net() == 500_000 and [option["now"] for option in shop.order()["questions"][0]["options"]] == [True, False]
    wrong = {"statuses": [{"label": "Hoàn tất", "state": "pending"}], "replaces": first["id"]}
    assert [(c["before"]["state"], c["after"][0]["state"]) for c in shop.check(early, "03-31", **wrong)["changes"]] == [("confirmed", "pending")]
    shop.bring(early, "03-31", **wrong)
    assert (shop.order()["standing"], shop.why()) == ("pending", ["changed"])
    shop.choose("DH1", lambda content: content["total_vnd"] == 900_000)
    assert shop.net() == 900_000


@contextmanager
def session(actor):
    """A database session of this person, as a request gets it."""
    token = HTTPAuthorizationCredentials(scheme="Bearer", credentials=actor["headers"]["Authorization"].split(" ", 1)[1])
    with contextmanager(app.dependency_overrides.get(get_db, get_db))() as db:
        yield db, current_user(token, db)


def test_orders_of_amc_are_met_by_code_and_equal_money_is_only_a_suspicion(api, agency):
    owner, base, ((customer, a), _) = agency
    campaign, client = next(iter(a["campaigns"])), next(iter(a["clients"]))
    brand = next(c for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == campaign)["brand_id"]
    case, root = CASES[1], base + "/campaigns/" + campaign
    snaps, _ = prepare_inputs(api, owner, customer, client, brand, campaign, case, workflows=(c3_assets.LANDING,), fact_list=quote_facts(case))
    plan = accepted(api.post(root + "/engine/plans", headers=owner["headers"], json={
        "key": uuid4().hex, "expected_revision": 0, "target_outcome": case["kpi"], "budget_vnd": 30000, "duration_days": 30, "secondary_rfq": True, "manifest_ids": [s["id"] for s in snaps]}))
    accepted(api.post(root + "/engine/plans/" + plan["id"] + "/approve", headers=owner["headers"], json={"key": uuid4().hex, "expected_digest": plan["digest"]}))
    staff, now = reader(api, owner, "admin"), lambda: datetime.now(timezone.utc).isoformat()
    sales = ApprovedOrders(api, root, owner, plan, seller=staff)

    def send(kind, who=owner, **fields):
        accepted(api.post(root + "/sandbox/commands", headers=who["headers"], json={"kind": kind, "request_id": uuid4().hex, "plan_id": plan["id"], "occurred_at": now(), **fields}))

    d1, d2, d3 = sorted(str(uuid4()) for _ in range(3))
    for name, amount in ((d1, 500), (d2, 300), (d3, 300)):
        send("rfq", rfq_id=name, product_id=plan["product_id"], unit="machine", quantity="3", location="Xưởng mẫu", required_date=datetime.now(ZONE).date().isoformat(),
             contact_purpose="quote_request", details={"schema_id": "service_v1", "service_scope": "Inspection", "equipment_type": "Industrial pump"})
        send("sales", staff, rfq_id=name, expected_revision=1, step="assign", assignee_id=staff["id"])
        send("sales", staff, rfq_id=name, expected_revision=2, step="accept", reason="Đủ thông tin để báo giá")
        sales.win(name, amount, now(), revision=3)
        send("sales", staff, rfq_id=name, expected_revision=6, step="confirm", amount_vnd=amount)
    ledger = lambda: {k: v for k, v in accepted(api.get(root + "/sandbox", headers=owner["headers"])).items() if k in ("report", "leads")}  # noqa: E731
    before = ledger()
    shop = Shop(api, owner, f"{base}/clients/{client}/brands/{brand}/knowledge")
    day = lambda ago: (datetime.now(ZONE).date() - timedelta(days=ago)).isoformat()  # noqa: E731
    shop.bring(HEAD + f"{d1.upper()},{day(40)},Hoàn tất,480,,,,\nA2,{day(3)},Hoàn tất,300,,,,\nA3,{day(4)},Hoàn tất,300,,,,\nA4,{day(0)},Hoàn tất,301,,,,\nA5,{day(0)},chờ xử lý,300,,,,\n", now())
    one, two = shop.order(d1.upper()), shop.order("A2")
    assert (one["standing"], one["amc"]["rfq_id"], one["amc"]["by"], one["amc"]["net_vnd"], one["net_vnd"]) == ("in_amc", d1, "code", 500, 480)
    assert (two["standing"], two["amc"], two["net_vnd"], [s["rfq_id"] for s in two["suspects"]], shop.why("A2")) == ("apart", None, None, [d2, d3], ["suspected_duplicate"])
    assert shop.net() == 300 + 301 and [shop.order(code)["suspects"] for code in ("A3", "A4", "A5")] == [[], [], []]

    def say(code, rfq, same, status=201):
        answer = shop.post("/matches", key=uuid4().hex, code=code, campaign_id=campaign, rfq_id=rfq, same=same)
        assert answer.status_code == status, answer.text
    say("A4", d2, True, 404)  # a pair nobody was shown
    say("A2", d2, False)
    assert [s["rfq_id"] for s in shop.order("A2")["suspects"]] == [d3]
    say("A2", d3, True)
    assert (shop.order("A2")["standing"], shop.order("A2")["amc"]["by"], shop.net()) == ("in_amc", "person", 601)
    say("A2", d2, True, 409)
    say("A2", d3, False)
    say(d1.upper(), d1, False)  # a shop may use the same code for something else
    assert (shop.order("A2")["standing"], shop.order(d1.upper())["standing"], shop.net()) == ("counted", "counted", 1381)
    assert ledger() == before and len(before["leads"]) == 3  # AMC got no order and no money

    # What the revenue report asks for: through the store of the brand or through the desk of the client, for an approver only.
    parts = dict(tenant_id=owner["tenant"], client_id=client)
    with session(owner) as (db, user):
        found = store_orders.orders(Store(db, user, *parts.values(), brand, write=False))
        assert found["totals"]["net_vnd"] == 1381 and {item["brand_id"] for item in found["items"]} == {brand}
        assert store_orders.orders(Desk(db, user, *parts.values())) == found
    change_fixture_membership(api, owner["tenant"], staff["id"], "editor")
    with session(staff) as (db, user), pytest.raises(Exception) as refused:
        store_orders.orders(Desk(db, user, *parts.values()))
    assert refused.value.status_code == 404
