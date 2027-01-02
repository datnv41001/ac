"""D5 in the browser: the overview reminds the person whose post is due, the link opens the card, they copy and save exactly the approved
text and paste the link, all by keyboard; an old text is refused, and what has no link is «Chưa xác nhận», never «Đã đăng»."""
from datetime import datetime
from pathlib import Path

import pytest
from playwright.sync_api import expect

from browser_c3_content_gate import client  # noqa: F401
from browser_post_board import audit, reach, screen, tile, type_time  # noqa: F401
from knowledge_fixtures import accepted
from test_claim_desk import reader
from test_manual_post import LINK, Hand
from test_post_board import TEXT
from test_posted_log import ZONE

ODD = '<img src=x onerror="window.ran=1"> Ghế'


@pytest.fixture
def desk(api, agency):
    return Hand(api, agency)


def follow(page, name):
    """From the overview through the row of the work that waits, by keyboard."""
    page.locator(".sidebar [data-route=overview]").first.click()
    row = page.locator("#my-work-list .item").filter(has_text=name)
    reach(page, row.get_by_role("link"))
    page.keyboard.press("Enter")
    block = page.locator("#post-board-card .post-manual")
    expect(page.locator("#post-board-card h3")).to_have_text(name)
    expect(block.get_by_role("heading", name="Đăng tay")).to_be_visible()
    return block



@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_due_post_is_taken_posted_and_confirmed_by_keyboard(desk, screen, monkeypatch, tmp_path):  # noqa: F811
    late, due = desk.due(monkeypatch, 90, title=ODD), desk.due(monkeypatch, 10, title="Bàn trà", channel="instagram")
    page = screen(desk.lan, "America/New_York")
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    expect(tile(page, ODD)).to_contain_text("Chưa xác nhận")
    expect(tile(page, "Bàn trà")).to_contain_text("Tới giờ đăng")
    expect(page.locator("#post-board-view")).not_to_contain_text("Đã đăng")
    page.locator(".sidebar [data-route=overview]").first.click()
    planned = datetime.fromisoformat(late["publish_at"])
    first = page.locator("#my-work-list .item").first
    expect(first).to_contain_text(f"Chưa xác nhận đã đăng «{ODD}», hẹn {planned:%H:%M} {planned:%d/%m/%Y}")
    expect(first).to_contain_text("Bạn là người đăng. Đăng xong thì dán liên kết")
    expect(first.locator(".state-chip")).to_contain_text("Quá hạn")
    block = follow(page, ODD)
    expect(page.locator("#post-board-card h3")).to_be_focused()
    expect(block.locator(".state-chip")).to_have_text("Chưa xác nhận")
    expect(block).to_contain_text("chưa biết bài đã lên hay chưa")
    expect(block).to_contain_text("Đây là lời khai của bạn")
    notice = block.locator(".post-manual-notice")

    reach(page, block.get_by_role("button", name="Chép chữ đã duyệt"))
    page.keyboard.press("Enter")
    expect(notice).to_have_text("Đã chép đúng bản được duyệt.")
    assert page.evaluate("navigator.clipboard.readText()").replace("\r\n", "\n") == TEXT
    reach(page, block.get_by_role("button", name="Tải tệp chữ"))
    with page.expect_download() as saved:
        page.keyboard.press("Enter")
    assert Path(saved.value.path()).read_bytes() == TEXT.encode() and late["digest"][:8] in saved.value.suggested_filename
    page.evaluate("() => {navigator.clipboard.writeText = () => Promise.reject(new Error('no'));}")
    block.get_by_role("button", name="Chép chữ đã duyệt").press("Enter")
    expect(block.get_by_label("Chữ đã duyệt")).to_be_focused()
    expect(block.get_by_label("Chữ đã duyệt")).to_have_value(TEXT)
    audit(page, "manual-open", tmp_path)

    link = block.get_by_label("Liên kết bài vừa đăng")
    reach(page, link)
    page.keyboard.type("https://youtube.com/watch?v=a")
    type_time(page, block.get_by_label("Giờ đã đăng"), datetime.now(ZONE))
    page.locator("#post-board-reload").click()  # another reading keeps what was typed
    expect(page.locator("#post-board-notice")).to_have_text("Đã đọc lại.")
    reach(page, block.get_by_role("button", name="Ghi liên kết"))
    page.keyboard.press("Enter")
    expect(notice).to_contain_text("không phải địa chỉ của một bài trên kênh này")
    expect(link).to_have_value("https://youtube.com/watch?v=a")
    link.fill("https://www.facebook.com/p/posts/1?fbclid=zz")
    link.press("Enter")
    expect(page.locator("#post-board-notice")).to_have_text("Đã ghi liên kết.")
    expect(block.locator(".state-chip")).to_have_text("Đã đăng, theo lời khai")
    expect(block.get_by_role("heading", name="Đăng tay")).to_be_focused()
    expect(block).to_contain_text("Đây là lời khai của người đăng. AMC không mở liên kết nên không biết bài đang công khai hay riêng tư.")
    shown = block.get_by_role("link")
    assert (shown.get_attribute("href"), shown.get_attribute("rel")) == (LINK, "noopener noreferrer")
    expect(block.locator("form,button")).to_have_count(0)
    expect(tile(page, ODD)).to_contain_text("theo lời khai")
    audit(page, "manual-told", tmp_path)
    assert desk.entries()[0]["digest"] == late["digest"]

    # the other post is changed by a colleague while its card is open: the old text is not handed out
    block = follow(page, "Bàn trà")
    expect(page.locator("#my-work-list .item").filter(has_text=ODD)).to_have_count(0)
    accepted(desk.edit(desk.binh, due, text=TEXT + " Giá mới."))
    block.get_by_role("button", name="Tải tệp chữ").press("Enter")
    expect(page.locator("#post-board-notice")).to_contain_text("không lấy bản cũ để đăng được")
    expect(block).to_be_hidden()
    page.locator(".sidebar [data-route=overview]").first.click()
    expect(page.locator("#my-work-list")).to_have_text("Không có việc nào chờ bạn.")
    assert page.evaluate("window.ran") is None


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_colleague_reads_who_posts_and_gets_no_way_to_do_it(desk, screen, monkeypatch, tmp_path):  # noqa: F811
    desk.due(monkeypatch, 90, title="Bàn trà")
    for person in (reader(desk.api, desk.owner, "editor"), desk.viewer):
        page = screen(person)
        tile(page, "Bàn trà").get_by_role("button", name="Bàn trà", exact=True).click()
        block = page.locator("#post-board-card .post-manual")
        expect(block).to_contain_text("Chỉ người này hoặc quản trị viên lấy bản đăng và ghi liên kết.")
        expect(block.locator("button,input")).to_have_count(0)
    audit(page, "manual-reader", tmp_path)
