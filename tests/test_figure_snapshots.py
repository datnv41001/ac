"""WF-17 and MKT-16: a CSV of figures is kept as it came, read beside, counted once, corrected by revision and compared with the events."""
from base64 import b64decode, b64encode
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
from uuid import uuid4
from zoneinfo import ZoneInfo

from agency_fixtures import account, create
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session

from app import figure_snapshots
from app.database import get_db
from app.main import app
from app.models import Membership
from knowledge_fixtures import accepted, scope
from test_claim_desk import reader
from test_webhooks import PROVIDER, deliver, event

VN = "Asia/Ho_Chi_Minh"


def day(ago, zone=VN):
    return (datetime.now(ZoneInfo(zone)) - timedelta(days=ago)).date()


def vn(value):
    return value.strftime("%d/%m/%Y")


def desk(path):
    return path.removesuffix("/knowledge") + "/figures"


def terms(text, **data):
    raw = text if isinstance(text, bytes) else text.encode()
    return {"name": "export.csv", "content": b64encode(raw).decode(), "source": "google_ads", "account": "123-456-7890", "currency": "VND", "time_zone": VN,
            "from_day": day(9).isoformat(), "to_day": day(3).isoformat(), "retrieved_at": datetime.now(timezone.utc).isoformat(), **data}


def check(api, actor, path, text, **data):
    return api.post(desk(path) + "/check", headers=actor["headers"], json=terms(text, **data))


def bring(api, actor, path, text, **data):
    """What a person does: check the file, look at the reading, save exactly that reading."""
    body = terms(text, **data)
    seen = accepted(api.post(desk(path) + "/check", headers=actor["headers"], json=body))
    assert not seen["questions"], seen["questions"]
    return api.post(desk(path), headers=actor["headers"], json={**body, "key": uuid4().hex, "digest": seen["digest"]})


def read(api, actor, path, suffix="", **params):
    return accepted(api.get(desk(path) + suffix, headers=actor["headers"], params=params))


def pin(made):
    return {name: made[name] for name in ("id", "revision", "digest")}


def week(api, actor, path, first=9, last=3):
    return read(api, actor, path, "/period", from_day=day(first).isoformat(), to_day=day(last).isoformat())


def test_a_file_is_kept_unchanged_counted_once_and_corrected_by_a_new_revision(api):
    owner = account(api, "Figures")
    path = scope(api, owner, "Tiệm bánh mì")
    editor = reader(api, owner, "editor")
    text = ("\ufeffNgày;Chiến dịch;Lượt hiển thị;Lượt nhấp;Chi phí\r\n"
            f"{vn(day(8))};Khai trương;12.345;120;1.250.000\r\n{vn(day(7))};Khai trương;9.876;;980.500\r\n{vn(day(7))};Giao tận nơi;1.002;15;75.000\r\n")
    raw, when = text.encode(), (datetime.now(timezone.utc) - timedelta(hours=5)).isoformat()
    body = terms(raw, retrieved_at=when, dates="dmy")
    seen = accepted(check(api, editor, path, raw, retrieved_at=when, dates="dmy"))
    assert (seen["state"], seen["reading"]["separator"], seen["reading"]["numbers"], seen["reading"]["encoding"]) == ("new", ";", "comma", "utf-8 with BOM")
    assert read(api, editor, path)["items"] == []  # a check saves nothing
    save = {**body, "key": uuid4().hex, "digest": seen["digest"]}
    first = accepted(api.post(desk(path), headers=editor["headers"], json=save))
    assert accepted(api.post(desk(path), headers=editor["headers"], json=save)) == first  # a replay of the same request

    kept = read(api, editor, path, f"/{first['id']}/revisions/1")
    assert (kept["file"]["sha256"], kept["file"]["bytes"]) == (hashlib.sha256(raw).hexdigest(), len(raw))
    assert (kept["source"], kept["account"], kept["from_day"], kept["to_day"], kept["time_zone"]) == (
        "google_ads", "123-456-7890", day(9).isoformat(), day(3).isoformat(), VN)
    assert datetime.fromisoformat(kept["retrieved_at"]) == datetime.fromisoformat(when) and kept["recorded_by"] == editor["id"]
    assert [row["v"] for row in kept["items"]] == [{"impressions": 12345, "clicks": 120, "cost": 1250000}, {"impressions": 9876, "clicks": None, "cost": 980500},
                                                   {"impressions": 1002, "clicks": 15, "cost": 75000}]
    original = read(api, editor, path, f"/{first['id']}/revisions/1/file")
    assert b64decode(original["base64"]) == raw and original["sha256"] == hashlib.sha256(raw).hexdigest()

    # The same file again, another day and by another person: nothing is added and the first time of retrieval stays.
    again = accepted(bring(api, owner, path, raw, dates="dmy", account="1234567890", name="copy.csv"))
    assert again == {**first, "already_recorded": True}
    assert [item["retrieved_at"] for item in read(api, editor, path)["items"]] == [kept["retrieved_at"]]
    assert week(api, editor, path)["entries"][0]["totals"] == {"impressions": 23223, "clicks": 135, "cost": 2305500}

    # The corrected file is refused as a second snapshot; as a correction it becomes revision 2 and says what changed.
    fixed = text.replace("980.500", "990.500").replace(f"{vn(day(7))};Giao tận nơi;1.002;15;75.000", f"{vn(day(6))};Quà tết;50;2;10.000")
    offered = accepted(check(api, editor, path, fixed, dates="dmy"))
    assert offered["state"] == "needs_correction" and pin(offered["current"]) == pin(first)
    assert bring(api, editor, path, fixed, dates="dmy").status_code == 409
    second = accepted(bring(api, editor, path, fixed, dates="dmy", corrects=pin(first)))
    assert (second["id"], second["revision"]) == (first["id"], 2)
    after = read(api, editor, path, f"/{first['id']}/revisions/2")["changes"]
    assert after["counts"] == {"changed": 1, "added": 1, "removed": 1}
    assert after["changed"][0]["of"] == {"campaign": "Khai trương"} and after["changed"][0]["values"] == {"cost": [980500, 990500]}
    assert after["totals"]["cost"] == [2305500, 2250500] and after["added"][0]["of"]["campaign"] == "Quà tết"
    entry, = week(api, editor, path)["entries"]
    assert (entry["revision"], entry["digest"], entry["totals"]["cost"]) == (2, second["digest"], 2250500)
    assert read(api, editor, path, f"/{first['id']}/revisions/1")["items"] == kept["items"]  # the first reading stays
    stale = check(api, editor, path, text, dates="dmy", corrects=pin(first))
    assert stale.status_code == 409


def test_events_and_snapshot_are_reconciled_by_id_time_zone_and_revision(api):
    owner = account(api, "Recon")
    path = scope(api, owner, "Phòng gym")
    ends = create(api, f"/api/tenants/{owner['tenant']}/webhooks/endpoints", owner, {"provider": PROVIDER})
    # A zone whose day differs from the UTC day now, at any hour the test runs.
    zone = "Pacific/Kiritimati" if datetime.now(timezone.utc).hour >= 11 else "Etc/GMT+12"
    today, utc = day(0, zone), day(0, "UTC")
    assert today != utc
    sent = {name: event("spend", campaign_ref=ref, amount=amount, currency=money) for name, ref, amount, money in (
        ("fine", "summer", 500000, "VND"), ("zone", "summer", 70000, "VND"), ("amount", "summer", 90000, "VND"), ("money", "summer", 12, "USD"),
        ("absent", "summer", 33000, "VND"), ("foreign", "another-customer", 1, "VND"))}
    for body in sent.values():
        for _ in range(2):  # a delivery sent twice stays one event
            assert deliver(api, body, endpoint=ends["id"], secret=ends["secret"]).status_code in (200, 201)

    def lines(amount):
        rows = [("fine", today, 500000), ("zone", utc, 70000), ("amount", today, amount), ("money", today, 12)]
        return "Event ID,Date,Campaign,Cost\n" + "".join(f"{sent[name]['id']},{when},summer,{cost}\n" for name, when, cost in rows) + f"never-sent,{today},summer,4\n"

    span = dict(time_zone=zone, from_day=min(today, utc).isoformat(), to_day=max(today, utc).isoformat(), source="other")
    made = accepted(bring(api, owner, path, lines(91000), **span))

    def compared(item):
        return api.get(f"{desk(path)}/{item['id']}/reconciliation", headers=owner["headers"],
                       params={"endpoint_id": ends["id"], "revision": item["revision"], "digest": item["digest"]})

    seen = accepted(compared(made))
    found = {item["kind"]: item for item in seen["differences"]}
    assert seen["counts"] == dict.fromkeys(("amount", "currency", "missing_in_events", "missing_in_file", "time_zone"), 1) and seen["agreed"] == 1
    assert (found["amount"]["event_id"], found["amount"]["file"], found["amount"]["event"]) == (sent["amount"]["id"], 91000, 90000)
    assert (found["time_zone"]["event_id"], found["time_zone"]["file"], found["time_zone"]["event"]) == (sent["zone"]["id"], utc.isoformat(), today.isoformat())
    assert found["missing_in_file"]["event_id"] == sent["absent"]["id"] and found["missing_in_events"]["event_id"] == "never-sent"
    assert seen["events_of_other_campaigns"] == 1 and sent["foreign"]["id"] not in str(seen)
    # The corrected revision settles its line; the old revision is no longer the one to compare.
    second = accepted(bring(api, owner, path, lines(90000), corrects=pin(made), **span))
    assert "amount" not in accepted(compared(second))["counts"] and compared(made).status_code == 409


def test_what_the_file_leaves_open_is_asked_and_never_guessed(api):
    owner = account(api, "Asks")
    path = scope(api, owner, "Xưởng gốm")
    about = lambda text, **data: {q["about"]: q.get("examples") for q in accepted(check(api, owner, path, text, **data))["questions"]}  # noqa: E731
    # 1.234 conversions: one thousand or one and a bit?
    text = "Campaign\tConversions\nMen lam\t1.234\n"
    assert about(text) == {"numbers": ["1.234"]}
    for mark, value in (("comma", "1234"), ("dot", "1.234")):
        assert accepted(check(api, owner, path, text, numbers=mark))["rows"][0]["v"] == {"conversions": value}
    # 04/05 is April or May: asked while the stated period allows both, settled when it allows one.
    open_day = dict(from_day="2026-01-01", to_day="2026-06-30")
    text = "Date,Clicks\n04/05/2026,7\n"
    assert about(text, **open_day) == {"dates": ["04/05/2026"]}
    assert accepted(check(api, owner, path, text, dates="mdy", **open_day))["rows"][0]["day"] == "2026-04-05"
    assert accepted(check(api, owner, path, text, from_day="2026-05-01", to_day="2026-05-31"))["rows"][0]["day"] == "2026-05-04"
    assert about("Campaign,Amount spent (USD)\nA,12.50\n") == {"currency": ["USD"]}
    assert accepted(check(api, owner, path, "Campaign,Amount spent (USD)\nA,12.50\n", currency="USD"))["rows"][0]["v"] == {"cost": 12_500_000}
    # Two columns called Clicks: neither is chosen until the person names one by its position.
    text = "Page,Clicks,Clicks\n/lo-nung,3,8\n"
    assert about(text, source="search_console") == {"columns": None}
    chosen = accepted(check(api, owner, path, text, source="search_console", columns=[{"column": 0, "field": "page"}, {"column": 2, "field": "clicks"}]))
    assert chosen["rows"][0]["v"] == {"clicks": 8}
    unsaved = api.post(desk(path), headers=owner["headers"], json={**terms(text), "key": uuid4().hex, "digest": "0" * 64})
    assert unsaved.status_code == 422 and read(api, owner, path)["items"] == []
    # April was on the screen, May is sent: only the reading the person saw can be saved.
    text = "Date,Clicks\n04/05/2026,7\n"
    for order, status in (("dmy", 409), ("mdy", 201)):
        body = {**terms(text, dates=order, **open_day), "retrieved_at": "2026-07-01T09:00:00+07:00"}
        april = accepted(api.post(desk(path) + "/check", headers=owner["headers"], json={**body, "dates": "mdy"}))["digest"]
        assert api.post(desk(path), headers=owner["headers"], json={**body, "key": uuid4().hex, "digest": april}).status_code == status


def test_lines_that_cannot_be_counted_are_named_and_left_out(api):
    owner = account(api, "Lines")
    path = scope(api, owner, "Nhà xe")
    d = day(5).isoformat()
    text = (f"Campaign report\n\"All time, account A\"\nDay,Campaign,Event ID,Cost,Clicks\n{d},Vé tết,=\"0012\",1000.00,5\n{d},Vé tết,0012,1000,5\n"
            f"{d},Vé tết,0013,1,5,2\n{d},Vé tết,1.2E+17,900,5\n{day(30).isoformat()},Vé tết,0014,900,5\n{d},Vé tết,0015,900.5,5\n"
            f"{d},Vé tết,0016,--,many\nTotal,,,2900,10\n{d},Vé tết,0017,--,0\n")
    seen = accepted(check(api, owner, path, text))
    assert [(item["line"], item["reason"]) for item in seen["left_out"]] == [
        (5, "repeats_line"), (6, "cells"), (7, "damaged_id"), (8, "outside_period"), (9, "fraction"), (10, "bad_number"), (11, "total_line")]
    assert [(row["of"]["event_id"], row["v"]) for row in seen["rows"]] == [("0012", {"clicks": 5, "cost": 1000}), ("0017", {"clicks": 0, "cost": None})]
    assert seen["meta"]["totals"] == {"clicks": 5, "cost": 1000} and seen["meta"]["left_out"] == 7


@pytest.mark.parametrize("content", [b"PK\x03\x04 zipped", "Chi phí\n1".encode("cp1258", "ignore") + b"\xff", b"Day,Clicks\n2026-01-01,\x00", b'Page,Clicks\n"/a,3\n',
                                     b"Email,Clicks\na,3\n", "Tên khách hàng,Clicks\na,3\n".encode(), b"So dien thoai,Clicks\na,3\n", b"Page,Clicks\n" + b"/a,1\n" * 5001, b"Page,Clicks\n" + b"x" * 1_000_001])
def test_a_file_that_cannot_be_read_whole_is_refused(api, content):
    owner = account(api, "Refuse")
    answer = check(api, owner, scope(api, owner, "Quán chay"), content)
    assert answer.status_code == 422, answer.text


def test_exports_of_ai_answers_have_a_ready_column_map(api):
    owner = account(api, "Answers")
    path = scope(api, owner, "Khách sạn ven biển")
    d = day(5)
    google = f"Date,Page,Clicks,Impressions,CTR\n{d},https://example.com/phong,4,200,2%\n"
    seen = accepted(check(api, owner, path, google.encode("utf-16"), source="search_console_ai", time_zone="America/Los_Angeles", currency=None))
    assert seen["rows"][0]["v"] == {"impressions": 200, "clicks": 4} and [h["heading"] for h in seen["headings"] if h["field"] is None] == ["CTR"]
    accepted(bring(api, owner, path, google, source="search_console_ai", time_zone="America/Los_Angeles", currency=None))
    accepted(bring(api, owner, path, f"Date,Grounding Query,Citations\n{d},khách sạn gần biển,31\n", source="bing_ai", account="example.com", currency=None))
    entries = {entry["source"]: entry for entry in week(api, owner, path)["entries"]}
    assert {key: (entry["group"], entry["totals"], entry["other_time_zone"]) for key, entry in entries.items()} == {
        "search_console_ai": ("ai", {"impressions": 200, "clicks": 4}, True), "bing_ai": ("ai", {"citations": 31}, False)}
    sources = {item["id"]: item for item in read(api, owner, path)["sources"]}
    # Google writes «not available» as 0 in both downloads, so the report has to know that a zero may be no measurement.
    assert sources["search_console_ai"]["zero_may_be_unknown"] and sources["search_console"]["zero_may_be_unknown"]
    assert entries["search_console_ai"]["zero_may_be_unknown"] and not entries["bing_ai"]["zero_may_be_unknown"] and not sources["bing_ai"]["documented"]


def test_the_weekly_read_counts_no_figure_twice_and_says_what_it_leaves_out(api):
    owner = account(api, "Weekly")
    path = scope(api, owner, "Vườn ươm")
    daily = "".join(f"{day(n)},Cây cảnh,{n},{n * 1000}\n" for n in range(3, 10) if n != 5)
    accepted(bring(api, owner, path, "Day,Campaign,Clicks,Cost\n" + daily))
    accepted(bring(api, owner, path, "Device,Cost\nMobile,30000\n"))
    overlap = accepted(check(api, owner, path, "Day,Campaign,Clicks,Cost\n" + f"{day(3)},Cây cảnh,3,3000\n", from_day=day(3).isoformat(), to_day=day(1).isoformat()))
    assert overlap["state"] == "overlaps"  # as a correction it would drop six days
    dated, whole = sorted(week(api, owner, path)["entries"], key=lambda entry: entry["breakdown"], reverse=False)
    assert dated["totals"] == {"clicks": 37, "cost": 37000} and dated["days_without_a_row"] == [day(5).isoformat()] and dated["also_in"] == [whole["id"]]
    part = week(api, owner, path, 7, 0)
    assert part["entries"][0]["totals"]["clicks"] == 3 + 4 + 6 + 7 and len(part["entries"][0]["days_not_covered"]) == 3
    assert [item["id"] for item in part["not_counted"]] == [whole["id"]]
    # Other days in another breakdown are other figures: a report may add them.
    older = dict(from_day=day(12).isoformat(), to_day=day(10).isoformat())
    before = accepted(bring(api, owner, path, f"Day,Device,Clicks\n{day(11)},Mobile,5\n", **older))
    apart = {entry["id"]: entry["also_in"] for entry in week(api, owner, path, 12, 3)["entries"]}
    assert apart[before["id"]] == [] and before["id"] not in apart[dated["id"]] and apart[dated["id"]] == [whole["id"]]


def test_the_largest_file_is_read_and_shown_in_pages(api):
    owner = account(api, "Large")
    path = scope(api, owner, "Kho sách cũ")
    made = accepted(bring(api, owner, path, "Query,Clicks\n" + "".join(f"sách số {n},{n}\n" for n in range(5000))))
    first, last = (read(api, owner, path, f"/{made['id']}/revisions/1", limit=200, offset=at) for at in (0, 4800))
    assert first["totals"] == {"clicks": 4999 * 2500} and (len(first["items"]), first["more"], last["more"]) == (200, True, False)
    assert last["items"][-1]["of"] == {"query": "sách số 4999"}


def test_a_text_that_a_spreadsheet_would_run_is_exported_as_text(api):
    owner = account(api, "Formula")
    path = scope(api, owner, "Tiệm hoa")
    bad = ['=HYPERLINK("http://example.com")', "+1", "@SUM(A1)", "-2+3", "Hoa cưới"]
    out = io.StringIO()
    csv.writer(out).writerows([["Query", "Cost"], *([text, "-5"] for text in bad)])
    made = accepted(bring(api, owner, path, out.getvalue()))
    answer = read(api, owner, path, f"/{made['id']}/revisions/1/file", kind="rows")
    table = list(csv.DictReader(io.StringIO(b64decode(answer["base64"]).decode("utf-8-sig"))))
    assert [row["query"] for row in table] == ["'" + text for text in bad[:4]] + ["Hoa cưới"] and {row["cost_vnd"] for row in table} == {"-5"}


def test_other_customers_and_roles_are_kept_out_and_a_withdrawal_ends_the_count(api):
    owner, stranger = account(api, "Rights"), account(api, "Stranger")
    path, other = scope(api, owner, "Nhà sách"), scope(api, owner, "Tiệm kính")
    editor, viewer = reader(api, owner, "editor"), reader(api, owner, "viewer")
    text = f"Day,Clicks\n{day(4)},9\n"
    made = accepted(bring(api, editor, path, text))
    item = f"/{made['id']}/revisions/1"
    for actor, place in ((stranger, path), (owner, other)):
        for suffix in (item, item + "/file"):
            assert api.get(desk(place) + suffix, headers=actor["headers"]).status_code == 404
        gone = api.post(f"{desk(place)}/{made['id']}/withdrawal", headers=actor["headers"],
                        json={"key": uuid4().hex, "revision": 1, "digest": made["digest"], "reason": "x"})
        assert gone.status_code == 404
    assert api.get(desk(path), headers=stranger["headers"]).status_code == 404 and read(api, owner, other)["items"] == []
    assert check(api, owner, other, text, corrects=pin(made)).status_code == 404 and check(api, stranger, path, text).status_code == 404
    foreign = create(api, f"/api/tenants/{stranger['tenant']}/webhooks/endpoints", stranger, {"provider": PROVIDER})
    assert api.get(f"{desk(path)}/{made['id']}/reconciliation", headers=owner["headers"],
                   params={"endpoint_id": foreign["id"], "revision": 1, "digest": made["digest"]}).status_code == 404
    assert read(api, viewer, path, item)["rows"] == 1 and check(api, viewer, path, text).status_code in (403, 404)
    end = lambda actor, **data: api.post(f"{desk(path)}/{made['id']}/withdrawal", headers=actor["headers"],  # noqa: E731
                                         json={"key": uuid4().hex, "revision": 1, "digest": made["digest"], "reason": "Nhầm tài khoản", **data})
    assert end(editor).status_code == 403 and end(owner, digest="0" * 64).status_code == 409
    accepted(end(owner))
    assert week(api, owner, path)["entries"] == [] and read(api, viewer, path, item)["withdrawn"]["reason"] == "Nhầm tài khoản"
    fresh = accepted(bring(api, editor, path, text, account="right account"))
    assert fresh["id"] != made["id"] and not fresh["already_recorded"]


def test_a_correction_is_compared_the_same_way_whatever_order_the_database_keeps(api):
    """PostgreSQL gives the names inside a stored row back in an order of its own."""
    owner = account(api, "Order")
    path = scope(api, owner, "Xưởng mộc")
    text = f"Ngày,Tên chiến dịch,Nhóm quảng cáo,Lượt nhấp\n{day(5)},Tủ bếp,Gỗ sồi,10\n{day(4)},Tủ bếp,Gỗ thông,20\n"
    made = accepted(bring(api, owner, path, text))
    seen = accepted(check(api, owner, path, text.replace(",20", ",21"), corrects=pin(made)))["changes"]
    assert seen["counts"] == {"changed": 1, "added": 0, "removed": 0} and seen["changed"][0]["values"] == {"clicks": [20, 21]}
    row = {"line": 2, "day": None, "of": {"campaign": "a", "ad_group": "b"}, "v": {"clicks": 1}}
    meta = read(api, owner, path)["items"][0]
    turned = {**row, "of": {"ad_group": "b", "campaign": "a"}}
    assert figure_snapshots.changes({"meta": meta, "rows": [turned]}, {"meta": meta, "rows": [row]})["counts"] == {"changed": 0, "added": 0, "removed": 0}


def test_two_people_who_save_the_same_file_together_make_one_snapshot(api):
    owner = account(api, "Together")
    path = scope(api, owner, "Quán phở")
    people, text = (owner, reader(api, owner, "editor")), f"Day,Clicks\n{day(4)},9\n"
    body = terms(text)
    seen = accepted(api.post(desk(path) + "/check", headers=owner["headers"], json=body))

    def save(actor):
        return accepted(api.post(desk(path), headers=actor["headers"], json={**body, "key": uuid4().hex, "digest": seen["digest"]}))

    with ThreadPoolExecutor(2) as pool:  # the SQLite arm holds one connection, so it takes them in turn
        made = list((map if isinstance(api, TestClient) else pool.map)(save, people))
    assert made[0]["id"] == made[1]["id"] and sorted(item["already_recorded"] for item in made) == [False, True]
    assert len(read(api, owner, path)["items"]) == 1


def test_an_unchanged_file_taken_again_after_the_period_ends_the_provisional_state(api):
    owner = account(api, "Final")
    path = scope(api, owner, "Lò bánh")
    text = f"Day,Clicks\n{day(4)},9\n"
    early = (datetime.now(timezone.utc) - timedelta(days=3, hours=1)).isoformat()
    first = accepted(bring(api, owner, path, text, retrieved_at=early, to_day=day(2).isoformat()))
    assert week(api, owner, path)["entries"][0]["provisional"]
    second = accepted(bring(api, owner, path, text, to_day=day(2).isoformat(), corrects=pin(first)))
    entry, = week(api, owner, path)["entries"]
    assert second["revision"] == entry["revision"] == 2 and not entry["provisional"]
    assert accepted(check(api, owner, path, text, to_day=day(2).isoformat()))["state"] == "already_recorded"


def test_accounts_that_differ_by_a_hyphen_are_two_sites_but_one_ad_number(api):
    owner = account(api, "Hyphen")
    path = scope(api, owner, "Chuỗi cà phê")
    accepted(bring(api, owner, path, f"Day,Clicks\n{day(4)},9\n", source="analytics", account="ca-phe.example"))
    assert accepted(check(api, owner, path, f"Day,Clicks\n{day(4)},7\n", source="analytics", account="caphe.example"))["state"] == "new"
    accepted(bring(api, owner, path, f"Day,Clicks\n{day(4)},9000\n", account="123-456-7890"))
    assert accepted(check(api, owner, path, f"Day,Clicks\n{day(4)},8000\n", account="123 456 7890"))["state"] == "needs_correction"


def test_odd_input_is_answered_and_never_an_error_of_the_server(api):
    owner = account(api, "Odd")
    path = scope(api, owner, "Trại nấm")
    # A line that holds nothing but an id written as ="" is an empty line; Excel's own first line names the separator.
    seen = accepted(check(api, owner, path, 'sep=;\r\nEvent ID;Clicks\r\n="";\r\n="07";3\r\n'))
    assert [(row["line"], row["of"], row["v"]) for row in seen["rows"]] == [(4, {"event_id": "07"}, {"clicks": 3})] and seen["left_out"] == []
    ancient = dict(from_day="0001-01-01", to_day="0001-01-02", retrieved_at="0001-01-01T00:00:00+00:00", time_zone="America/Los_Angeles")
    for wrong in (ancient, {**ancient, "from_day": day(9).isoformat(), "to_day": day(3).isoformat()}, dict(time_zone="Mars/Olympus"), dict(time_zone="America"), dict(from_day=day(1).isoformat()), dict(content="===="), dict(content="ngày"),
                  dict(from_day=day(500).isoformat()), dict(retrieved_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat())):
        answer = check(api, owner, path, "Page,Clicks\n/a,1\n", **wrong)
        assert answer.status_code == 422, (wrong, answer.text)
    made = accepted(bring(api, owner, path, "Page,Clicks\n/a,1\n", name="report.hta"))
    assert read(api, owner, path, f"/{made['id']}/revisions/1/file")["name"] == "report.hta.csv"
    for number, status in ((2, 404), (2**31 - 1, 404), (10**18, 422)):  # past the integer column it is refused like everywhere else
        assert api.get(f"{desk(path)}/{made['id']}/revisions/{number}", headers=owner["headers"]).status_code == status


def test_a_colleague_who_left_and_a_customer_contact_read_nothing(api):
    if not isinstance(api, TestClient):
        pytest.skip("The membership is removed in the database, which the runtime login of PostgreSQL may not do")
    owner = account(api, "Left")
    path = scope(api, owner, "Nhà may")
    editor = reader(api, owner, "editor")
    made = accepted(bring(api, editor, path, f"Day,Clicks\n{day(4)},9\n"))
    paths = [desk(path) + suffix for suffix in ("", f"/{made['id']}/revisions/1", f"/{made['id']}/revisions/1/file", f"/period?from_day={day(9)}&to_day={day(3)}")]
    assert [api.get(url, headers=editor["headers"]).status_code for url in paths] == [200] * 4
    session = next(app.dependency_overrides[get_db]())
    assert isinstance(session, Session)
    member = session.get(Membership, (owner["tenant"], editor["id"]))
    member.role, member.client_id = "client_viewer", path.split("/")[5]
    session.commit()
    assert [api.get(url, headers=editor["headers"]).status_code for url in paths] == [404] * 4
    session.delete(member)
    session.commit()
    assert [api.get(url, headers=editor["headers"]).status_code for url in paths] == [404] * 4 and check(api, editor, path, "Page,Clicks\n/a,1\n").status_code == 404
