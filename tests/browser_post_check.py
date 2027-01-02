"""C5 in the browser: a held post names both values and gets no hour, an editor answers by keyboard and finds no way to let a reminder go,
an administrator lets it go with a reason, and a record that changes holds the approved post at the next reading."""
import pytest
from playwright.sync_api import expect

from browser_c3_content_gate import client  # noqa: F401
from browser_post_board import audit, choose, move, reach, screen, tile  # noqa: F401
from test_post_check import Desk, in_days

NOTE = "Đây là lời nhắc, không phải kết luận pháp lý."


@pytest.fixture
def desk(api, agency):
    return Desk(api, agency)


def opened(page, title="Bài mới"):
    tile(page, title).get_by_role("button", name=title, exact=True).click()
    block = page.locator("#post-board-card .post-check")
    expect(block).to_contain_text(NOTE)
    return block


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_held_post_is_corrected_answered_and_passed(desk, screen, tmp_path):  # noqa: F811
    desk.offer(1_350_000)
    card = desk.ready("Ghế gỗ sồi giá 1.250.000đ/chiếc.\n" + "#ghe " * 31, channel="instagram", publish_at=in_days(3))
    page = screen(desk.lan)
    notice, block = page.locator("#post-board-notice"), opened(page)
    chips = block.locator(".post-check-head .state-chip")
    expect(chips).to_have_text(["Bị giữ", "Chưa kiểm"])
    expect(block).to_contain_text("Ghế gỗ sồi: bài ghi «1.250.000đ/chiếc», hồ sơ ghi «1.350.000 VND / 1 chiếc, đã gồm thuế». Sửa bài hoặc sửa hồ sơ.")
    expect(block).to_contain_text("Tối đa 30 thẻ # trong chú thích. Bài có 31.")
    expect(block).to_contain_text("nhờ quản trị viên cho qua kèm lý do")
    expect(block.get_by_role("button", name="Cho qua")).to_have_count(0)
    audit(page, "check-held", tmp_path)
    # no hour for a held post, by keyboard
    reach(page, page.locator("#post-board-card h3"), back=True)
    move(page, "scheduled")
    expect(notice).to_contain_text("Bài đang bị giữ nên chưa lên giờ được.")
    assert desk.read(card)["state"] == "approved"
    # the questions a machine cannot answer, by keyboard
    choose(page, block.get_by_label("Trả lời về Hình"), "met")
    choose(page, block.get_by_label("Trả lời về Nhãn AI"), "not_applicable")
    reach(page, block.get_by_role("button", name="Lưu câu trả lời"))
    page.keyboard.press("Enter")
    expect(block.locator(".post-check-notice")).to_have_text("Đã lưu câu trả lời.")
    expect(block.get_by_role("heading", name="Kiểm trước khi đăng")).to_be_focused()
    expect(chips).to_have_text(["Bị giữ"])
    expect(block.get_by_label("Trả lời về Hình")).to_have_value("met")
    # what somebody chose and did not save yet outlives another reading
    block.get_by_label("Trả lời về Nhãn quảng cáo").select_option("met")
    page.locator("#post-board-reload").click()
    expect(notice).to_have_text("Đã đọc lại.")
    expect(block.get_by_label("Trả lời về Nhãn quảng cáo")).to_have_value("met")
    source = block.get_by_text("Nguồn, đọc ngày").first
    source.click()
    link = block.get_by_role("link", name="Mở trang gốc").first
    expect(link).to_have_attribute("rel", "noopener noreferrer")
    assert link.get_attribute("href").startswith("https://")
    # the record is corrected, and an administrator lets the reminder of the platform go
    desk.offer(1_250_000)
    boss = screen(desk.binh)
    block, notice = opened(boss), boss.locator("#post-board-notice")
    expect(block).to_contain_text("khớp hồ sơ: 1.250.000 VND / 1 chiếc")
    reason = block.get_by_label("Lý do cho qua: Số thẻ #")
    reach(boss, reason)
    boss.keyboard.type("Chỉ dùng cho bài này")
    reach(boss, block.get_by_role("button", name="Cho qua: Số thẻ #"))
    audit(boss, "check-pass", tmp_path)
    boss.keyboard.press("Enter")
    expect(block.locator(".post-check-notice")).to_have_text("Đã cho qua lời nhắc «Số thẻ #».")
    expect(block).to_contain_text("Chỉ dùng cho bài này")
    expect(block.locator(".post-check-head .state-chip")).to_have_text(["Còn 1 điều cần xem"])
    move(boss, "scheduled")
    expect(notice).to_contain_text("sang «Đã lên giờ»")
    # the record changes again: the scheduled post is held as soon as somebody reads it
    desk.offer(1_400_000)
    boss.locator("#post-board-reload").click()
    expect(block.locator(".post-check-head .state-chip")).to_have_text(["Bị giữ"])


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_reader_sees_the_checks_and_answers_nothing_and_a_failed_reading_says_so(desk, screen):  # noqa: F811
    desk.add(desk.lan, title="Bài mới", text="Ghế mới về.")
    page = screen(desk.viewer)
    block = opened(page)
    chips = block.locator(".post-check-head .state-chip")
    expect(chips).to_have_text(["Chưa kiểm"])
    expect(block).to_contain_text("Máy không thấy giá, hạn ưu đãi hay tình trạng hàng trong bài.")
    rules = block.get_by_text("Luật của nền tảng (3), cần xem 3")
    expect(block.get_by_text("Nhãn AI.")).to_be_hidden()
    rules.click()
    expect(block.get_by_text("Nhãn AI.")).to_be_visible()
    expect(block.locator("select,textarea,button")).to_have_count(0)
    page.route("**/check", lambda route: route.fulfill(status=503, json={"detail": "busy"}))
    page.locator("#post-board-reload").click()
    expect(block.locator(".post-check-notice")).to_contain_text("Không làm được")
    expect(chips).to_have_text(["Chưa kiểm"])
    expect(block.locator("li")).to_have_count(0)
