"""The reminder about the advertising notice of a paid statement: what it finds, where it shows, and that it decides nothing."""
import pytest
from agency_fixtures import create
from test_influence import PATH, item_of, key

from app.ad_notice import BASIS, TEXTS, notice, state_of


@pytest.mark.parametrize(("text", "state"), [
    ("Mình dùng ghế này ba tháng rồi, rất êm.", "missing"),
    ("[QC] Mình dùng ghế này ba tháng rồi.", "at_start"),
    ("#quangcao Ghế này mình dùng ba tháng rồi.", "at_start"),
    ("Video này là quảng cáo. Ghế êm, mình ngồi cả ngày.", "at_start"),
    ("Clip được xưởng gỗ tài trợ. Ghế êm.", "at_start"),
    ("Video nay la quang cao. Ghe em lam.", "at_start"),
    # A notice at the end is the common mistake: the law asks for it right before and during the advertising.
    ("Ghế êm, mình ngồi cả ngày.\nMua ở link dưới nha. #quangcao", "later"),
    # Denied, or a word that only looks alike.
    ("Đây không phải bài quảng cáo, mình tự mua.", "missing"),
    ("Mình không nhận tiền từ xưởng.", "missing"),
    ("Không quảng cáo quá lời đâu, ghế êm thật.", "missing"),
    ("Giày #adidas hợp với quần này.", "missing"),
    # A sponsor, a gift or a payment that is not about this content: the question must stay on the screen.
    ("Giải chạy được xưởng gỗ tài trợ, mình tham gia rất vui.", "missing"),
    ("Mình nhận quà của mẹ là chiếc ghế này.", "missing"),
    ("Mình nhận tiền từ khách rồi mới giao ghế.", "missing"),
    ("Không chê được, đây là quảng cáo nhé.", "at_start"),
    # A hidden character must not hide the notice from the reader of this line.
    ("[Q\u200bC] Ghế êm lắm.", "at_start"),
])
def test_the_reminder_finds_the_notice_and_its_place(text, state):
    assert state_of(text) == state


def test_only_a_statement_is_asked_about_and_no_line_reads_as_cleared():
    assert notice("claim", "Ghế êm") is None and notice("image", "Ảnh xưởng") is None
    for state, text in TEXTS.items():
        assert "đúng luật" not in text and "hợp lệ" not in text and "đạt" not in text.split(), state
        # Every state asks, also about the time while the advertising runs, and shows where the rule stands.
        assert "?" in text and "trong khi quảng cáo" in text.lower(), state
    # AMC does not know whether this is advertising; a gift or any other form of sponsorship counts as well as pay.
    assert all(TEXTS[state].startswith("Nếu đây là quảng cáo") and "tài trợ dưới hình thức khác" in TEXTS[state] for state in ("missing", "later"))
    assert "Luật không nói rõ chỉ dùng nhãn của nền tảng là đủ" in TEXTS["missing"] and "đọc lại" in TEXTS["at_start"]
    assert {notice("statement", text)["basis"] for text in ("Ghế êm.", "[QC] Ghế êm.", "Ghế êm. [QC]")} == {BASIS}
    # The line names who is bound by which rule, since when, and the day it was read.
    for part in ("không phải kết luận pháp lý", "người có ảnh hưởng phải báo ngay trước và trong khi quảng cáo (Điều 15a khoản 3)",
                 "quảng cáo trên mạng phải có dấu hiệu phân biệt (Điều 23 khoản 2)", "từ 01/01/2026", "225/2026/VBHN-LQ-VPQH", "đọc ngày 02/01/2027"):
        assert part in BASIS


def test_writer_and_client_read_the_same_reminder_and_it_stops_nothing(api, agency):
    owner, base, ((alice, a), _) = agency
    brief = create(api, base + PATH, owner, {"request_key": key("ad"), "client_id": next(iter(a["clients"])), "title": "Ghế mới"})
    path = base + PATH + "/" + brief["id"]
    for kind, content in (("statement", "Mình dùng ghế này ba tháng rồi."), ("claim", "Chịu tải 120 kg")):
        create(api, path + "/items", owner, {"kind": kind, "content": content})
    written, read = (api.get(path, headers=person["headers"]).json() for person in (owner, alice))
    assert item_of(written, "claim")["ad_notice"] is None
    assert item_of(written, "statement")["ad_notice"] == item_of(read, "statement")["ad_notice"] == {"state": "missing", "text": TEXTS["missing"], "basis": BASIS}
    # The approval and the handover do not look at it.
    for row in read["items"]:
        done = api.post(f"{path}/items/{row['id']}/approvals", json={"revision": 1, "digest": row["revisions"][0]["digest"]}, headers=alice["headers"])
        assert done.status_code in (200, 201), done.text
    assert api.post(path + "/handover", headers=owner["headers"]).status_code == 200


def test_the_reminder_follows_the_revision_that_is_current(api, agency):
    owner, base, ((_, a), _) = agency
    brief = create(api, base + PATH, owner, {"request_key": key("ad"), "client_id": next(iter(a["clients"])), "title": "Ghế mới"})
    path = base + PATH + "/" + brief["id"]
    row = item_of(create(api, path + "/items", owner, {"kind": "statement", "content": "Ghế êm lắm."}), "statement")
    changed = api.post(f"{path}/items/{row['id']}/revisions", json={"base_revision": 1, "content": "[QC] Ghế êm lắm."}, headers=owner["headers"])
    assert item_of(changed.json(), "statement")["ad_notice"]["state"] == "at_start"
