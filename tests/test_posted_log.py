"""C2 · The log of posts that went out, beside the plan: on time, late, missing, not in the plan, and unknown while nobody closed the week."""
import base64
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from knowledge_fixtures import accepted
from test_post_board import TEXT, Board

ZONE = timezone(timedelta(hours=7))
NOW = datetime.now(ZONE)
MONDAY = (NOW - timedelta(days=NOW.weekday() + 7)).replace(hour=0, minute=0, second=0, microsecond=0)  # the week before this one


class Log(Board):
    def __init__(self, api, agency):
        super().__init__(api, agency)
        self.log, self.other_log = (path.replace("/post-board", "/posted-log") for path in (self.path, self.other))

    def write(self, who, *entries, route="", path=None, **body):
        return self.post(who, route, ({"entries": list(entries)} if entries else {}) | body, path=path or self.log)

    def week(self, who=None, **query):
        return accepted(self.api.get(self.log, headers=(who or self.owner)["headers"], params={"week": MONDAY.date().isoformat()} | query))

    def planned(self, monkeypatch, at, **fields):
        """A card that was approved and put on the plan for a time which lies behind us now."""
        card = self.approved(publish_at=(NOW + timedelta(days=3)).isoformat(), **fields)
        accepted(self.move(self.lan, card, "scheduled"))
        with monkeypatch.context() as patch:
            patch.setattr("app.post_board._goes_out", lambda *_: None)
            accepted(self.move(self.lan, self.read(card), publish_at=at.isoformat()))
        return self.read(card)


def post(at, link, channel="facebook", **more):
    return {"channel": channel, "posted_at": at.isoformat(), "link": link} | more


@pytest.fixture
def desk(api, agency):
    return Log(api, agency)


def hour(day, hours, minutes=0):
    return MONDAY + timedelta(days=day, hours=hours, minutes=minutes)


def test_a_sample_week_has_the_four_kinds_and_says_unknown_until_it_is_closed(desk, monkeypatch):
    fine, late, gone, quiet = (desk.planned(monkeypatch, hour(day, 19), channel=channel)
                               for day, channel in ((0, "facebook"), (1, "facebook"), (2, "facebook"), (3, "zalo")))
    accepted(desk.write(desk.lan, post(hour(0, 19, 60), "https://facebook.com/p/posts/1", card_id=fine["card_id"]),
                        post(hour(1, 20, 1), "https://facebook.com/p/posts/2", card_id=late["card_id"]),
                        post(hour(4, 9), "https://facebook.com/p/posts/3", title="Bài tự phát")))
    week = desk.week(desk.viewer)
    assert week["counts"] == {"on_time": 1, "late": 1, "missing": 0, "unplanned": 1, "unknown": 2, "upcoming": 0} and week["without_approval"] == 1
    closed = {"channel": "facebook", "week": MONDAY.date().isoformat()}
    accepted(desk.write(desk.lan, route="/weeks", **closed))
    assert desk.write(desk.lan, route="/weeks", **closed).status_code == 409 or MONDAY + timedelta(days=8) > NOW
    week = desk.week()
    assert week["counts"] == {"on_time": 1, "late": 1, "missing": 1, "unplanned": 1, "unknown": 1, "upcoming": 0}
    assert {row["card"]["card_id"]: row["kind"] for row in week["rows"] if row["card"]} == {
        fine["card_id"]: "on_time", late["card_id"]: "late", gone["card_id"]: "missing", quiet["card_id"]: "unknown"}
    assert [row["minutes"] for row in week["rows"] if row["card"]] == [60, 61, None, None]
    assert {item["channel"]: bool(item["closed"]) for item in week["channels"]} == {"facebook": True, "zalo": False}
    assert desk.week(late_after=61)["counts"]["late"] == 0
    assert desk.api.get(desk.log, headers=desk.owner["headers"], params={"week": "2026-12-29"}).status_code == 422  # a Tuesday


def test_the_same_link_counts_once_and_twins_stand_apart(desk):
    accepted(desk.write(desk.lan, post(hour(0, 9), "https://www.facebook.com/p/posts/1/?fbclid=Ab1&utm_source=x")))
    again = desk.write(desk.binh, post(hour(0, 10), "https://m.facebook.com/p/posts/1"))
    assert (again.status_code, again.json()["detail"]) == (409, "The log has this link already")
    made = accepted(desk.write(desk.binh, post(hour(0, 10), "https://m.facebook.com/p/posts/1"), post(hour(0, 9, 5), "https://facebook.com/share/p/Xy"),
                               post(hour(0, 9, 6), "https://facebook.com/share/p/Xy")))
    assert len(made["entries"]) == 1 and len(made["skipped"]) == 2
    week = desk.week()
    assert week["counts"]["unplanned"] == 2 and len(week["maybe_twice"]) == 1
    assert {row["entry"]["link"] for row in week["rows"]} == {"https://facebook.com/p/posts/1", "https://facebook.com/share/p/Xy"}


def test_what_cannot_have_happened_is_refused(desk):
    for entry, status in ((post(NOW + timedelta(hours=1), "https://facebook.com/p/posts/1"), 409),
                          (post(hour(0, 9), "https://youtube.com/watch?v=a"), 422), (post(hour(0, 9), "https://facebook.com/p/1", "website"), 422),
                          (post(hour(0, 9), "https://facebook.com/"), 422), (post(hour(0, 9), "javascript:alert(1)"), 422),
                          (post(hour(0, 9), "https://me:secret@facebook.com/p/1"), 422)):
        refused = desk.write(desk.lan, entry)
        assert refused.status_code == status and "secret" not in refused.text, entry
    card = desk.add(desk.lan, channel="zalo")
    assert desk.write(desk.lan, post(hour(0, 9), "https://facebook.com/p/1", card_id=card["card_id"])).status_code == 409  # another channel
    assert desk.write(desk.lan, post(hour(0, 9), "https://facebook.com/p/1", card_id=str(uuid4()))).status_code == 404
    assert desk.week()["rows"] == []


def test_a_person_takes_the_card_the_machine_names_and_a_later_plan_rewrites_nothing(desk, monkeypatch):
    near, far = (desk.planned(monkeypatch, hour(2, at), title=title) for at, title in ((19, "Gần"), (8, "Xa")))
    entry, = accepted(desk.write(desk.lan, post(hour(2, 18, 30), "https://facebook.com/p/posts/9")))["entries"]
    row = next(row for row in desk.week()["rows"] if row["entry"])
    assert (row["kind"], [card["card_id"] for card in row["fits"]]) == ("unplanned", [near["card_id"], far["card_id"]])
    route = f"/{entry['entry_id']}/card"
    accepted(desk.write(desk.binh, route=route, card_id=near["card_id"], expected_card_id=None))
    assert desk.write(desk.lan, route=route, card_id=far["card_id"], expected_card_id=None).status_code == 409  # somebody was faster
    second, = accepted(desk.write(desk.lan, post(hour(2, 20), "https://facebook.com/p/posts/10")))["entries"]
    assert desk.write(desk.lan, route=f"/{second['entry_id']}/card", card_id=near["card_id"], expected_card_id=None).status_code == 409
    before = desk.week()["counts"]
    assert before["on_time"] == 1
    board = {card["card_id"]: card["posted_at"] for card in accepted(desk.get(desk.viewer))["cards"]}
    assert board == {near["card_id"]: entry["posted_at"], far["card_id"]: None}
    accepted(desk.move(desk.lan, desk.read(near), publish_at=(NOW + timedelta(days=2)).isoformat()))
    assert desk.week()["counts"] == before
    accepted(desk.write(desk.binh, route=route, card_id=None, expected_card_id=near["card_id"]))
    assert desk.week()["counts"]["on_time"] == 0


def test_a_wrong_entry_goes_with_its_reason_and_frees_its_link(desk):
    entry, = accepted(desk.write(desk.lan, post(hour(0, 9), "https://facebook.com/p/posts/1")))["entries"]
    route = f"/{entry['entry_id']}/end"
    assert desk.write(desk.lan, route=route, reason="").status_code == 422
    accepted(desk.write(desk.lan, route=route, reason="Nhập nhầm trang"))
    assert desk.write(desk.lan, route=route, reason="Lần nữa").status_code == 409
    week = desk.week()
    assert week["rows"] == [] and week["removed"][0]["end"]["reason"] == "Nhập nhầm trang"
    accepted(desk.write(desk.lan, post(hour(0, 9), "https://facebook.com/p/posts/1")))
    assert desk.week()["counts"]["unplanned"] == 1


def test_a_file_is_read_line_by_line_and_saves_nothing(desk, monkeypatch):
    card = desk.planned(monkeypatch, hour(0, 19))
    day = MONDAY.strftime("%d/%m/%Y")
    accepted(desk.write(desk.lan, post(hour(0, 7), "https://facebook.com/p/posts/old")))
    text = ("Kênh;Ngày đăng;Giờ đăng;Liên kết;Tiêu đề\n"
            f"Facebook;{day};19:05;https://facebook.com/p/posts/1?fbclid=q;=HYPERLINK(1)\n"
            f";{day};20h15;https://youtu.be/abc;\n"
            f"Facebook;{day};19:30;https://www.facebook.com/p/posts/1;\n"
            f"Facebook;{day};;https://facebook.com/p/posts/2;\n"
            f"Zalo;{day};09:00;https://facebook.com/p/posts/3;\n"
            f"Báo giấy;{day};09:00;https://facebook.com/p/posts/4;\n"
            f"Facebook;{day};09:00;không có;\n"
            f"Facebook;{day};07:00;https://facebook.com/p/posts/old;\n"
            f"Facebook;{(NOW + timedelta(days=2)).strftime('%d/%m/%Y')};09:00;https://facebook.com/p/posts/5;\n"
            f"Facebook;{day};09:00;https://facebook.com/p/posts/{'6' * 1000};\n")
    content = {"content": base64.b64encode(text.encode()).decode(), "dates": "dmy"}
    send = lambda who, **body: desk.api.post(desk.log + "/file", headers=who["headers"], json=body)  # noqa: E731
    seen = accepted(send(desk.lan, **content))
    assert [(row["line"], row["channel"], row["link"]) for row in seen["lines"]] == [
        (2, "facebook", "https://facebook.com/p/posts/1"), (3, "youtube", "https://youtube.com/watch?v=abc")]
    assert seen["lines"][0]["fits"][0]["card_id"] == card["card_id"] and seen["lines"][0]["posted_at"] == hour(0, 19, 5).isoformat()
    assert [(row["line"], row["reason"]) for row in seen["left_out"]] == [
        (4, "repeated"), (5, "no_hour"), (6, "other_channel"), (7, "unknown_channel"), (8, "bad_link"), (9, "repeated"), (10, "future"), (11, "bad_link")]
    assert desk.week()["counts"]["unplanned"] == 1  # only the one written by hand
    accepted(desk.write(desk.lan, *({k: row[k] for k in ("channel", "posted_at", "link", "title")} for row in seen["lines"])))
    assert desk.week()["counts"]["unplanned"] == 3
    for bad in ("Kênh,Ngày đăng\nFacebook,1/1/2027\n", "Kênh,Ngày đăng,Liên kết,Điện thoại\nFacebook,1/1/2027,x,0900\n"):
        assert send(desk.lan, content=base64.b64encode(bad.encode()).decode()).status_code == 422
    assert send(desk.viewer, **content).status_code in (403, 404)


def test_a_time_zone_and_the_seconds_of_a_file_count(desk):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    soon, past = now + timedelta(minutes=2), now - timedelta(hours=1)
    stamp, clock, here = "%Y-%m-%dT%H:%M:%SZ", "%H:%M:%SZ", past.astimezone(ZONE)
    rows = [(soon.strftime("%Y-%m-%d"), soon.strftime(clock)), (soon.strftime(stamp), ""), (soon.strftime(stamp), soon.strftime("%H:%M")),
            (past.strftime("%Y-%m-%d"), past.strftime(clock)), (past.strftime("%d/%m/%Y"), past.strftime(clock)), (past.strftime(stamp), ""),
            (here.strftime("%Y-%m-%d"), here.strftime("%H:%M:%S+07:00")), (here.strftime("%Y-%m-%dT00:00:00+07:00"), here.strftime("%H:%M:%S"))]
    text = "Date,Time,Link\n" + "".join(f"{day},{hour},https://facebook.com/p/posts/{n}\n" for n, (day, hour) in enumerate(rows))
    seen = accepted(desk.api.post(desk.log + "/file", headers=desk.lan["headers"], json={"content": base64.b64encode(text.encode()).decode(), "dates": "dmy"}))
    assert [(row["line"], row["reason"]) for row in seen["left_out"]] == [(2, "future"), (3, "future"), (4, "future")]
    assert [row["posted_at"] for row in seen["lines"]] == [here.isoformat()] * 5


def test_a_date_written_as_midnight_in_utc_keeps_its_own_hour():
    from app.posted_log import moment_of
    for day in ("2027-01-01T17:00:00Z", "2027-01-02T00:00:00+07:00", "2027-01-02T00:00:00Z", "2027-01-02"):
        assert moment_of(day, "22:57", "dmy").astimezone(ZONE).isoformat() in ("2027-01-02T22:57:00+07:00", "2027-01-03T05:57:00+07:00"), day
    assert moment_of("2027-01-01T17:00:00Z", "22:57", "dmy") == moment_of("2027-01-02", "22:57", "dmy")
    assert moment_of("2027-01-01T17:00:00Z", "", "dmy").astimezone(ZONE).isoformat() == "2027-01-02T00:00:00+07:00"
    assert moment_of("2027-01-01T17:00:00Z", "17:00", "dmy") == moment_of("2027-01-01T17:00:00Z", "", "dmy")  # one clock in two columns
    with pytest.raises(Exception, match="bad_day"):  # one line of the file is refused, not the file
        moment_of("9999-12-31T23:00:00Z", "08:00", "dmy")


def test_what_follows_a_person_goes_and_what_names_a_post_stays():
    from app.posted_log import link_of
    page = "https://mau.example/bai"
    for kept in ("?1", "?2", "?sid=5", "?sid=6", "?name=ghe-go", "?article=12345678901"):
        assert link_of(page + kept) == (page + kept, "website")
    for gone in ("gad_source=1", "msclkid=a", "dclid=a", "yclid=a", "srsltid=a", "fbclid=a", "sdt=0912345678", "ho_ten=Lan", "x=0912345678", "sid=9f8a7c6b5d4e3f2a", "PHPSESSID=ab1"):
        assert link_of(f"{page}?{gone}&p=7") == (page + "?p=7", "website"), gone


def test_two_posts_of_a_website_are_never_one(desk):
    links = ["https://mau.example/blog?article=1&utm_source=x&fbclid=q", "https://mau.example/blog?article=2&email=a@example.com"]
    made = accepted(desk.write(desk.lan, *(post(hour(0, 9 + n), link, "website") for n, link in enumerate(links))))
    assert [entry["link"] for entry in made["entries"]] == ["https://mau.example/blog?article=1", "https://mau.example/blog?article=2"]
    assert desk.write(desk.lan, post(hour(0, 12), "https://mau.example/blog?gclid=7&article=2", "website")).status_code == 409


def test_only_the_staff_of_this_customer_sees_and_writes(desk, api):
    entry = post(hour(0, 9), "https://facebook.com/p/posts/1")
    body = {"key": uuid4().hex, "entries": [entry]}
    first = accepted(api.post(desk.log, headers=desk.lan["headers"], json=body))
    assert accepted(api.post(desk.log, headers=desk.lan["headers"], json=body)) == first  # the answer of a lost connection
    assert desk.write(desk.viewer, post(hour(0, 9), "https://facebook.com/p/posts/2")).status_code in (403, 404)
    assert api.get(desk.log, headers=desk.contact["headers"]).status_code == 404
    assert desk.write(desk.contact, entry).status_code == 404
    there = desk.other_log
    assert accepted(api.get(there, headers=desk.owner["headers"], params={"week": MONDAY.date().isoformat()}))["rows"] == []
    entry_id = first["entries"][0]["entry_id"]
    assert desk.write(desk.owner, route=f"/{entry_id}/end", path=there, reason="Khác khách").status_code == 404
    card = desk.add(desk.lan, text=TEXT)
    assert desk.write(desk.owner, post(hour(0, 9), "https://facebook.com/p/posts/3", card_id=card["card_id"]), path=there).status_code == 404
