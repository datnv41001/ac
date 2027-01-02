"""C5 · What holds a post before it goes out: a price, unit, last day or stock that differs from the approved records, and a platform rule.

Everything goes through the API as a person uses it, on both databases. The rules of the platforms are real, the records are synthetic."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from agency_fixtures import account
from app import post_check
from app.period_report import ZONE
from knowledge_fixtures import accepted, call
from test_post_board import Board

NOW = datetime.now(timezone.utc).replace(microsecond=0)
OLD, NEW = "Ghế gỗ sồi giá 1.250.000đ/chiếc.", "Ghế gỗ sồi giá 1.350.000đ/chiếc."


def in_days(days):
    return (NOW + timedelta(days=days)).isoformat()


def vietnam(days):
    return (NOW + timedelta(days=days)).astimezone(ZONE).date()


class Desk(Board):
    """The board of C1 with approved records behind it: two goods, their market and policy, and one price for the first."""

    def __init__(self, api, agency):
        super().__init__(api, agency)
        self.knowledge, self.revisions = self.path.replace("/post-board", "/knowledge"), {}
        self.chair, self.table = (self.record(f"goods-{n}", "product", {"name": name})["id"] for n, name in enumerate(("Ghế gỗ sồi", "Bàn trà")))
        self.market = self.record("vn", "market", {"name": "Việt Nam", "locales": ["vi-VN"]})["id"]
        self.policies = {goods: self.record("policy-" + goods[:8], "policy", {"placement": self.place(goods), "warranty": "12 tháng"}) for goods in (self.chair, self.table)}

    def place(self, goods):
        return {"product": goods, "variant": None, "market": self.market, "locale": "vi-VN", "channel": "web", "region": "HN"}

    def record(self, subject, kind, data, visibility="public"):
        row = accepted(call(self.api, self.owner, self.knowledge, "/revisions", subject=subject, kind=kind, expected_revision=self.revisions.get(subject, 0),
                            visibility=visibility, data=data))
        self.revisions[subject] = row["revision"]
        return self.decide(row, "approved", 0)

    def decide(self, row, state, sequence=1):
        accepted(call(self.api, self.owner, self.knowledge, f"/revisions/{row['id']}/events", expected_digest=row["digest"], expected_sequence=sequence,
                      state=state, reason="Đối chiếu hồ sơ giả lập"))
        return row

    def offer(self, amount, goods=None, subject="price", visibility="public", unit="piece", valid_until=None, **terms):
        goods = goods or self.chair
        price = {"amount_minor": amount, "currency": "VND", "unit": unit, "basis_quantity": "1", "moq": "1", "tier_min": "1", "tax": "included", "conditions": []}
        return self.record(subject, "offer", {"placement": self.place(goods), "price": price | terms, "policy": self.policies[goods]["id"],
                                              "valid_until": valid_until}, visibility)

    def stock(self, status, subject="stock", days=9, goods=None):
        return self.record(subject, "availability", {"placement": self.place(goods or self.chair), "status": status, "observed_at": in_days(-1), "valid_until": in_days(days)})

    def check(self, card, who=None):
        return accepted(self.get(who or self.lan, f"/{card['card_id']}/check"))

    def told(self, text, **fields):
        """The findings about one new post with this text."""
        return self.check(self.add(self.lan, title="Bài mới", text=text, **fields))["records"]

    def ready(self, text, **fields):
        card = self.add(self.lan, text=text, **{"title": "Bài mới", "publish_at": in_days(3)} | fields)
        accepted(self.move(self.lan, card, "waiting"))
        accepted(self.review(self.binh, self.read(card)))
        return self.read(card)

    def answer(self, who, card, **answers):
        return self.post(who, f"/{card['card_id']}/checks", {"digest": self.check(card)["digest"], "answers": {k.replace("_", "-"): v for k, v in answers.items()}})

    def let_go(self, who, card, rule, reason="Nền tảng đã đồng ý bằng thư"):
        return self.post(who, f"/{card['card_id']}/check-passes", {"digest": self.check(card)["digest"], "rule": rule, "reason": reason})


@pytest.fixture
def desk(api, agency):
    return Desk(api, agency)


def issues(rows):
    return [(row["issue"], row["state"]) for row in rows]


def rule(view, name):
    return next(row for row in view["rules"] if row["id"] == name)


def test_an_old_price_holds_an_approved_post_until_the_text_or_the_record_is_corrected(desk):
    desk.offer(1_250_000)
    card = desk.ready(OLD)
    view = desk.check(card)
    assert (view["held"], view["checked"], issues(view["records"])) == (False, None, [("price_ok", "match")])
    # the record changes after the approval: the same approved post is held at the next reading, and names both values
    desk.offer(1_350_000)
    view = desk.check(card)
    row, = view["records"]
    assert (view["held"], row["issue"], row["state"], row["post"], row["record"], row["item"]) == (
        True, "price_differs", "held", "1.250.000đ/chiếc", "1.350.000 VND / 1 chiếc, đã gồm thuế", "Ghế gỗ sồi")
    assert row["revision"]["revision"] == 2 and desk.read(card)["state"] == "approved"
    for who in (desk.lan, desk.binh, desk.owner):  # an owner has no way around it either
        refused = desk.move(who, card, "scheduled")
        assert (refused.status_code, refused.json()["detail"]) == (409, "The post is held by the checks before it goes out")
        assert desk.let_go(who, card, "price_differs").status_code in (404, 409)
    # the text is corrected, approved again and goes out
    accepted(desk.edit(desk.lan, card, text=NEW))
    assert not desk.check(card)["held"]
    accepted(desk.move(desk.lan, desk.read(card), "waiting"))
    accepted(desk.review(desk.binh, desk.read(card)))
    accepted(desk.move(desk.lan, desk.read(card), "scheduled"))
    # or the record is: the post that already has its hour is held and released with it, and gets no other hour meanwhile
    desk.offer(1_250_000)
    now = desk.read(card)
    assert (desk.check(card)["held"], now["state"]) == (True, "scheduled")
    assert desk.move(desk.lan, now, publish_at=in_days(4)).status_code == desk.edit(desk.lan, now, publish_at=in_days(4)).status_code == 409
    desk.offer(1_350_000)
    accepted(desk.move(desk.lan, now, publish_at=in_days(4)))


def test_an_offer_that_ends_before_the_hour_of_the_post_holds_it(desk):
    desk.offer(990_000, valid_until=in_days(2))
    until = (NOW + timedelta(days=2, microseconds=-1)).astimezone(ZONE).date()
    card = desk.ready("Ưu đãi: Ghế gỗ sồi còn 990k.", publish_at=in_days(1))
    assert [row["state"] for row in desk.check(card)["records"]] == ["match", "match"]
    accepted(desk.move(desk.lan, card, "scheduled"))
    late = desk.ready("Ưu đãi: Ghế gỗ sồi còn 990k.", publish_at=in_days(3))
    row, = desk.check(late)["records"]
    assert (row["issue"], row["state"]) == ("price_expired", "held") and row["record"].endswith(f"hết hạn {until:%d/%m/%Y}")
    assert desk.move(desk.lan, late, "scheduled").status_code == 409
    # a promotion without an amount, and a last day that is over when the post goes out
    row, = desk.told("Khuyến mãi lớn cho Ghế gỗ sồi!", publish_at=in_days(3))
    assert (row["issue"], row["state"], row["item"]) == ("promotion_over", "held", "Ghế gỗ sồi")
    assert ("day_passed", "held") in issues(desk.told(f"Ưu đãi ghế gỗ sồi đến hết ngày {vietnam(-3):%d/%m/%Y}."))


def test_an_offer_of_other_goods_says_nothing_about_the_one_that_is_over(desk):
    desk.offer(990_000, valid_until=in_days(2))
    desk.offer(700_000, goods=desk.table, subject="table", valid_until=in_days(9))
    late = {"publish_at": in_days(3)}
    for text in ("Ghế gỗ sồi đang có ưu đãi. Bàn trà cũng có mẫu mới.", "Bàn trà cũng có mẫu mới. Ghế gỗ sồi đang có ưu đãi.",
                 "Ghế gỗ sồi rất đẹp. Đang có ưu đãi! Bàn trà cũng có mẫu mới.", "Ưu đãi cho Ghế gỗ sồi, Bàn trà.", "Ưu đãi lớn!\nGhế gỗ sồi và Bàn trà.",
                 "Ưu đãi lớn!\nBàn trà và Ghế gỗ sồi."):
        held = [(row["issue"], row["item"]) for row in desk.told(text, **late) if row["state"] == "held"]
        assert held == [("promotion_over", "Ghế gỗ sồi")], text
    for text in ("KHUYẾN MÃI THÁNG 1\n- Bàn trà\n- Ghế gỗ sồi", "Khuyến mãi tháng 1:\nBàn trà\nGhế gỗ sồi", "Ưu đãi cuối tuần, Ghế gỗ sồi mẫu mới rất đẹp.",
                 "Bàn trà và Ghế gỗ sồi, tất cả đang giảm giá.", "Bàn trà đã hết ưu đãi. Ghế gỗ sồi rất đẹp. Đang giảm ngay 20%!",
                 "Ghế gỗ sồi giảm 12,5%.", "Ghế gỗ sồi mua 1 tặng 1.", "Ưu đãi lớn! 🎉\n- Bàn trà\n- Ghế gỗ sồi", "Ghế gỗ sồi chưa hết ưu đãi."):
        assert ("promotion_over", "Ghế gỗ sồi") in [(row["issue"], row["item"]) for row in desk.told(text, **late) if row["state"] == "held"], text
    for text in ("Bàn trà đang ưu đãi, đặt cạnh Ghế gỗ sồi rất hợp.", "Ghế gỗ sồi đã hết ưu đãi. Bàn trà đang giảm giá.",
                 "Bàn trà đang ưu đãi.\nGhế gỗ sồi mẫu mới đã về.\n#sale", "Ghế gỗ sồi mới về.\nƯu đãi tháng này:\nBàn trà giảm 10%",
                 "Bàn trà giảm 10%, Ghế gỗ sồi mới về, ghé cửa hàng nhận ưu đãi nhé!", "Ghế gỗ sồi không giảm giá. Bàn trà giảm 10%.",
                 "Ghế gỗ sồi hết ưu đãi rồi. Bàn trà giảm 10%."):
        rows = desk.told(text, **late)
        assert "held" not in [row["state"] for row in rows] and ("promotion_ok", "match") in issues(rows), text
    card = desk.ready("Ghế gỗ sồi đang có ưu đãi. Bàn trà cũng có mẫu mới.", **late)
    assert desk.move(desk.lan, card, "scheduled").status_code == 409
    # the promotion is for the goods that still have it: the other one is only mentioned
    assert issues(desk.told("Bàn trà đang có ưu đãi. Ghế gỗ sồi cũng có mẫu mới.", **late)) == [("promotion_ok", "match")]
    # nobody can tell for whom a promotion without goods is meant, so a person looks
    assert issues(desk.told("Ưu đãi lớn!\nBàn trà mới về. Ghế gỗ sồi rất đẹp.", **late)) == [("promotion_ok", "match"), ("promotion_over", "ask")]


def test_a_price_without_a_source_is_never_fine(desk):
    assert issues(desk.told("Ghế gỗ sồi giá 1.250.000đ/chiếc.")) == [("price_without_source", "held")]
    desk.offer(1_250_000, visibility="internal")
    row, = desk.told("Ghế gỗ sồi giá 1.250.000đ/chiếc.")
    assert (row["issue"], row["state"]) == ("record_not_public", "held")
    assert desk.move(desk.owner, desk.ready(OLD), "scheduled").status_code == 409
    # a draft and a withdrawn record are no source either
    offer = desk.offer(700_000, goods=desk.table, subject="table")
    assert issues(desk.told("Bàn trà 700.000đ")) == [("price_ok", "match")]
    desk.decide(offer, "withdrawn")
    assert issues(desk.told("Bàn trà 700.000đ")) == [("price_without_source", "held")]
    # nobody is told «fine» when the text does not say which goods it means, or the machine cannot tell a price from a number
    desk.offer(700_000, goods=desk.table, subject="table-2")
    assert issues(desk.told("Giá chỉ 700.000đ.")) == [("goods_unnamed", "ask")]
    assert issues(desk.told("Mã số 1.250.000 dành cho bạn.")) == [("maybe_price", "ask")]
    assert desk.told("Đã có 10.000 khách ghé, gọi 0912345678.") == []


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_prices_are_read_the_way_people_write_them(desk):
    desk.offer(1_250_000)
    desk.offer(700_000, goods=desk.table, subject="table", unit="box")
    for text in ("Ghế gỗ sồi chỉ 1tr250", "ghế gỗ sồi 1,25 triệu đồng", "Ghế gỗ sồi: 1 triệu 250 nghìn/chiếc", "GHẾ GỖ SỒI 1.250k/cái", "Ghế gỗ sồi 1,250,000 VND per piece",
                 "Giá 1250000 cho ghế gỗ sồi", "Ghế gỗ sồi.\n\nGiá: ₫1.250.000", "Ghế gỗ sồi 1.250.000"):
        assert issues(desk.told(text)) == [("price_ok", "match")], text
    assert issues(desk.told("1.250.000đ cho ghế gỗ sồi, 700.000đ/hộp cho bàn trà")) == [("price_ok", "match")] * 2
    assert issues(desk.told("700.000đ/hộp cho ghế gỗ sồi, 1.250.000đ cho bàn trà")) == [("price_differs", "held")] * 2
    # the unit: another one holds the post and names both, a missing or unknown one is asked about
    row, = desk.told("Bàn trà 700.000đ/chiếc")
    assert (row["issue"], row["state"], row["post"], row["record"]) == ("unit_differs", "held", "700.000đ/chiếc", "700.000 VND / 1 hộp, đã gồm thuế")
    assert issues(desk.told("Bàn trà 700.000đ")) == [("unit_unstated", "ask")] and issues(desk.told("Bàn trà 700.000đ/bộ")) == [("unit_unsure", "ask")]
    # an amount that is taken off is no price of the goods; the title is read too
    assert issues(desk.told("Ghế gỗ sồi 1.250.000đ. Giảm 50.000đ khi đến cửa hàng.")) == [("price_ok", "match"), ("price_without_source", "held")]
    card = desk.add(desk.lan, title="Ghế gỗ sồi 999k", text="Mời bạn ghé xem.")
    assert issues(desk.check(card)["records"]) == [("price_differs", "held")]


def test_the_last_day_and_the_stock_named_in_the_post_are_those_of_the_record(desk):
    desk.offer(990_000, valid_until=datetime.combine(vietnam(6), datetime.min.time(), ZONE).isoformat())  # the day before is the last one
    good = f"Ghế gỗ sồi 990.000đ đến hết ngày {vietnam(5):%d/%m/%Y}."
    assert issues(desk.told(good)) == [("price_ok", "match"), ("day_ok", "match")]
    row = desk.told(good.replace(f"{vietnam(5):%d/%m/%Y}", f"{vietnam(8).day}/{vietnam(8).month}"))[1]
    assert (row["issue"], row["state"], row["record"]) == ("day_differs", "held", f"{vietnam(5):%d/%m/%Y}")
    assert ("day_without_record", "ask") in issues(desk.told(f"Ưu đãi Bàn trà đến hết ngày {vietnam(5):%d/%m/%Y}."))
    assert desk.told(f"Hội thảo mở cửa đến hết ngày {vietnam(5):%d/%m/%Y}.") == []
    # stock
    assert issues(desk.told("Ghế gỗ sồi còn hàng.")) == [("stock_without_record", "ask")]
    desk.stock("unavailable")
    row, = desk.told("Ghế gỗ sồi còn hàng.")
    assert (row["issue"], row["state"], row["post"], row["record"]) == ("stock_differs", "held", "còn hàng", "hết hàng")
    assert issues(desk.told("Ghế gỗ sồi tạm hết hàng.")) == [("stock_ok", "match")] and issues(desk.told("Ghế gỗ sồi rất êm.")) == [("stock_out_unsaid", "ask")]
    desk.stock("available")
    assert issues(desk.told("Ghế gỗ sồi còn hàng, nhanh tay kẻo hết hàng!")) == [("stock_ok", "match")]


def test_a_record_whose_own_basis_was_withdrawn_is_no_source_any_more(desk):
    desk.offer(1_250_000)
    card = desk.ready(OLD)
    desk.decide(desk.policies[desk.chair], "withdrawn")
    assert issues(desk.check(card)["records"]) == [("record_lapsed", "held")]
    assert desk.move(desk.lan, card, "scheduled").status_code == 409


def test_an_approved_public_statement_is_a_source_for_an_amount_no_offer_can_hold(desk):
    text = "Ghế gỗ sồi: giảm 50.000đ khi mua tại cửa hàng."
    assert issues(desk.told(text)) == [("price_without_source", "held")]
    said = {"placement": desk.place(desk.chair), "category": "description", "wording": "Giảm 50.000đ khi mua tại cửa hàng", "qualifiers": []}
    source = desk.record("leaflet", "source", {"publisher": "Phòng giả lập", "document": "Tờ rơi", "valid_until": in_days(30),
                                               "entries": [{"locator": "dòng 1", "excerpt": said["wording"], "assertion": said}]})
    binding = desk.record("leaflet-line", "binding", {"source": source["id"], "locator": "dòng 1", "assertion": said})
    mandate = desk.record("mandate", "qualification", {"approver_id": desk.binh["id"], "category": "unclassified", "basis": "Người duyệt giả lập", "valid_until": in_days(30)}, "restricted")
    claim = accepted(call(desk.api, desk.owner, desk.knowledge, "/revisions", subject="discount", kind="claim", expected_revision=0, visibility="public",
                          data={"binding": binding["id"], "assertion": said}))
    accepted(call(desk.api, desk.binh, desk.knowledge, f"/revisions/{claim['id']}/events", expected_digest=claim["digest"], expected_sequence=0, state="approved",
                  reason="Đối chiếu tờ rơi giả lập", qualification_revision=mandate["id"]))
    row = desk.told(text)[0]
    assert (row["issue"], row["state"], row["record"], row["revision"]["id"]) == ("price_ok", "match", said["wording"], claim["id"])
    assert desk.told(text.replace("Ghế gỗ sồi", "Bàn trà"))[0]["issue"] == "price_without_source"  # said of other goods
    desk.decide(source, "withdrawn")
    assert desk.told(text)[0]["issue"] == "price_without_source"


def test_a_basis_an_editor_may_not_read_is_never_fine_for_the_editor(desk):
    hidden = desk.record("secret-policy", "policy", {"placement": desk.place(desk.chair), "warranty": "24 tháng"}, "restricted")
    desk.policies[desk.chair] = hidden
    desk.offer(1_250_000)
    card = desk.ready(OLD)
    row, = desk.check(card)["records"]
    assert (row["issue"], row["state"]) == ("record_hidden", "held") and "24 tháng" not in str(row)
    assert desk.move(desk.lan, card, "scheduled").status_code == 409
    assert issues(desk.check(card, desk.binh)["records"]) == [("price_ok", "match")]
    accepted(desk.move(desk.binh, card, "scheduled"))


def test_a_platform_reminder_is_passed_by_an_administrator_with_a_reason_and_never_by_an_editor(desk):
    card = desk.ready("a" * 2201, channel="instagram")
    view = desk.check(card)
    length = rule(view, "instagram-length")
    assert (view["held"], view["checked"], length["state"], length["measured"], length["max"], length["by_machine"]) == (True, None, "not_met", 2201, 2200, True)
    assert desk.move(desk.lan, card, "scheduled").status_code == 409
    assert desk.let_go(desk.lan, card, "instagram-length").status_code == desk.let_go(desk.viewer, card, "instagram-length").status_code == 404
    assert desk.let_go(desk.binh, card, "instagram-length", reason=" ").status_code == 422
    assert desk.let_go(desk.binh, card, "instagram-image").status_code == desk.let_go(desk.binh, card, "tiktok-length").status_code == 409  # nothing broken there
    assert desk.check(card)["held"]
    accepted(desk.let_go(desk.binh, card, "instagram-length"))
    view = desk.check(card)
    length = rule(view, "instagram-length")
    assert (view["held"], length["state"], length["pass"]["by"], length["pass"]["reason"]) == (False, "passed", desk.binh["id"], "Nền tảng đã đồng ý bằng thư")
    accepted(desk.answer(desk.lan, card, instagram_image="met"))
    accepted(desk.move(desk.lan, card, "scheduled"))
    # the pass was for that text: another one, still too long, is held again
    accepted(desk.edit(desk.lan, desk.read(card), text="a" * 2202))
    assert rule(desk.check(card), "instagram-length")["state"] == "not_met"
    short = desk.add(desk.lan, channel="instagram", text=" ".join(f"#so{n}" for n in range(31)))
    assert [r["id"] for r in desk.check(short)["rules"] if r["state"] == "not_met"] == ["instagram-hashtags"]


def test_what_a_machine_cannot_see_is_asked_of_a_person_for_exactly_this_text(desk):
    card = desk.ready("Ghế mới về.")
    view = desk.check(card)
    assert view["checked"] is None and not view["held"] and view["open"] == 3 == len(view["rules"]) and {r["state"] for r in view["rules"]} == {"ask"}
    assert desk.answer(desk.viewer, card, facebook_image="met").status_code == 404
    assert desk.answer(desk.lan, card, tiktok_ad_label="met").status_code == 409  # not a question of this post
    assert desk.post(desk.lan, f"/{card['card_id']}/checks", {"digest": view["digest"], "answers": {"facebook-image": "perhaps"}}).status_code == 422
    assert desk.post(desk.lan, f"/{card['card_id']}/checks", {"digest": "0" * 64, "answers": {"facebook-image": "met"}}).status_code == 409
    accepted(desk.answer(desk.lan, card, facebook_image="met", facebook_ai_label="not_met", facebook_ad_label="not_applicable"))
    view = desk.check(card)
    assert (view["checked"]["by"], view["open"], view["held"]) == (desk.lan["id"], 0, True)
    assert {r["id"]: r["state"] for r in view["rules"]} == {"facebook-image": "met", "facebook-ai-label": "not_met", "facebook-ad-label": "not_applicable"}
    assert desk.move(desk.lan, card, "scheduled").status_code == 409
    accepted(desk.answer(desk.lan, card, facebook_ai_label="met"))  # the label was added; the other answers stand
    assert (desk.check(card)["held"], desk.check(card)["open"]) == (False, 0)
    accepted(desk.move(desk.lan, card, "scheduled"))
    accepted(desk.edit(desk.lan, desk.read(card), text="Ghế mới về rồi."))
    assert desk.check(card)["checked"] is None and desk.check(card)["open"] == 3
    # the words of a label are looked for, and finding them answers nothing
    view = desk.check(desk.add(desk.lan, text="Quảng cáo: ghế mới. Hình tạo bằng AI."))
    assert (view["labels"]["advertising"]["state"], view["labels"]["ai_named"], view["open"]) == ("at_start", True, 3)
    assert "không phải kết luận pháp lý" in view["labels"]["advertising"]["basis"]
    assert not desk.check(desk.add(desk.lan, text="Đây là ai?"))["labels"]["ai_named"]


def test_a_rule_past_its_date_says_read_again_and_never_fine(desk, monkeypatch):
    today = datetime.now(ZONE).date()
    monkeypatch.setattr(post_check, "RULES", [r | {"reread_on": today.isoformat()} for r in post_check.RULES])
    card = desk.add(desk.lan, channel="linkedin", text="Ghế mới về.")
    accepted(desk.answer(desk.lan, card, linkedin_image="met", linkedin_ad_label="not_applicable"))
    view = desk.check(card)
    assert {(r["state"], r["reread"]) for r in view["rules"]} == {("reread", True)} and view["open"] == 4 and not view["held"]
    long = desk.add(desk.lan, channel="linkedin", text="a" * 3001)
    assert (rule(desk.check(long), "linkedin-length")["state"], desk.check(long)["held"]) == ("not_met", True)  # an old rule still stops what breaks it
    # once somebody read the rule again, the answers to the earlier reading are asked for anew
    monkeypatch.setattr(post_check, "RULES", [r | {"read_on": "2027-01-03", "reread_on": "2099-01-01"} for r in post_check.RULES])
    assert {r["id"]: r["state"] for r in desk.check(card)["rules"]} == {
        "linkedin-length": "met", "linkedin-image": "ask", "linkedin-ad-label": "ask", "linkedin-ai-label": "ask"}


def test_a_customer_another_client_and_another_organisation_reach_no_check(desk):
    desk.offer(1_350_000)
    card, stranger = desk.add(desk.lan, text=OLD, channel="instagram"), account(desk.api, "OtherCheck")
    view = desk.check(card, desk.viewer)
    assert view["held"]
    requests = [("get", "/check", None), ("post", "/checks", {"digest": view["digest"], "answers": {"instagram-image": "met"}}),
                ("post", "/check-passes", {"digest": view["digest"], "rule": "instagram-length", "reason": "a"})]
    for method, part, body in requests:
        route = f"/{card['card_id']}{part}"

        def ask(who, path=None):
            return desk.get(who, route, path) if method == "get" else desk.post(who, route, body, path)
        answers = [ask(desk.contact), ask(stranger), *(ask(desk.owner, path) for path in (desk.sibling, desk.other))]
        for answer in [*answers, *([ask(desk.viewer)] if method == "post" else [])]:
            assert answer.status_code == 404 and "1.350.000" not in answer.text, (method, part)
    # the records of this brand say nothing about the same words under another one
    there = accepted(desk.post(desk.owner, "", {"title": "Bài mới", "channel": "facebook", "text": NEW}, desk.sibling))
    row, = accepted(desk.get(desk.owner, f"/{there['card_id']}/check", desk.sibling))["records"]
    assert (row["issue"], row["record"]) == ("price_without_source", None)


def test_a_repeated_answer_and_a_repeated_pass_are_one_record(desk):
    card = desk.add(desk.lan, channel="instagram", text="a" * 2201)
    seen, key = desk.check(card)["digest"], uuid4().hex
    for who, part, body in ((desk.lan, "checks", {"answers": {"instagram-image": "met"}}), (desk.binh, "check-passes", {"rule": "instagram-length", "reason": "Đã hỏi"})):
        body |= {"key": key, "digest": seen}
        first = accepted(desk.post(who, f"/{card['card_id']}/{part}", body))
        assert accepted(desk.post(who, f"/{card['card_id']}/{part}", body)) == first
        assert desk.post(who, f"/{card['card_id']}/{part}", body | ({"reason": "Khác"} if "reason" in body else {"answers": {"instagram-image": "not_met"}})).status_code == 409
