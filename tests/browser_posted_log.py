"""C2 in the browser: a week is laid beside what went out, by hand and from a file; the person joins a card, closes the week, takes an entry out,
and nothing stays on the page after the right is lost. The browser stands in New York; every hour is the hour of Vietnam."""
import json
import os
from datetime import timedelta

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast
from test_posted_log import MONDAY, Log, hour
from test_skill_packages import remove


@pytest.fixture
def desk(api, agency):
    return Log(api, agency)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_a_week_is_compared_with_what_went_out(api, desk, width, monkeypatch, tmp_path):  # noqa: F811
    errors, odd = [], '<img src=x onerror="window.ran=1">'
    desk.planned(monkeypatch, hour(0, 19), title="Ghế gỗ sồi")
    desk.planned(monkeypatch, hour(2, 19), title="Bài bị quên " + odd)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_context(viewport={"width": width, "height": 900}, timezone_id="America/New_York", reduced_motion="reduce").new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"{origin}/?workspace={desk.owner['tenant']}#/campaigns")
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(desk.lan["email"])
            login.get_by_label("Mật khẩu").fill(desk.lan["password"])
            login.get_by_label("Mật khẩu").press("Enter")
            block, notice, view = page.locator("#posted-log"), page.locator("#posted-notice"), page.locator("#posted-view")
            block.get_by_label("Thương hiệu của sổ").select_option(desk.brand)
            expect(view).to_contain_text("Chưa có bài nào trong sổ. Lập ở Ghi bài đã đăng.")
            view.get_by_role("button", name="Lùi một tuần").click()
            expect(view).to_contain_text("Chưa biết: 2")

            block.locator("summary", has_text="Ghi bài đã đăng").focus()
            page.keyboard.press("Enter")
            form = page.locator("#posted-form")
            form.get_by_label("Giờ đăng").fill((hour(0, 20, 30)).strftime("%Y-%m-%dT%H:%M"))
            form.get_by_label("Liên kết của bài").fill("https://youtube.com/watch?v=a")
            form.get_by_label("Liên kết của bài").press("Enter")
            expect(notice).to_contain_text("không phải địa chỉ của một bài")
            expect(form.get_by_label("Liên kết của bài")).to_have_value("https://youtube.com/watch?v=a")
            form.get_by_label("Liên kết của bài").fill("https://www.facebook.com/p/posts/1?fbclid=zz")
            form.get_by_label("Liên kết của bài").press("Enter")
            expect(notice).to_have_text("Đã ghi vào sổ.")
            item = view.locator("li").filter(has_text="https://facebook.com/p/posts/1")
            expect(item).to_contain_text("đăng 20:30 " + MONDAY.strftime("%d/%m"))
            item.get_by_label("Thẻ trong lịch").select_option(label="Ghế gỗ sồi · hẹn 19:00 " + MONDAY.strftime("%d/%m"))
            item.get_by_role("button", name="Gắn thẻ").press("Enter")
            expect(notice).to_have_text("Đã gắn bài với thẻ.")
            expect(view).to_contain_text("Đăng trễ: 1")
            page.get_by_label("Thương hiệu của lịch").select_option(desk.brand)
            page.locator("#post-board-reload").click()
            expect(page.locator(".post-tile").filter(has_text="Ghế gỗ sồi")).to_contain_text("Đã đăng 20:30 " + MONDAY.strftime("%d/%m"))
            expect(view).to_contain_text("90 phút sau giờ hẹn")
            block.get_by_label("Tính là trễ sau").fill("120")
            block.get_by_label("Tính là trễ sau").press("Tab")
            expect(view).to_contain_text("Đúng kế hoạch: 1")

            day = (MONDAY + timedelta(days=3)).strftime("%d/%m/%Y")
            sheet = tmp_path / "posts.csv"
            sheet.write_text(f"Kênh,Ngày đăng,Giờ đăng,Liên kết,Tiêu đề\nFacebook,{day},09:00,https://facebook.com/p/posts/7,Bài từ tệp\n"
                             f"Facebook,{day},,https://facebook.com/p/posts/8,Thiếu giờ\n", encoding="utf-8")
            block.locator("summary", has_text="Nhập từ tệp CSV").click()
            block.get_by_label("Chọn tệp CSV").set_input_files(sheet)
            reading = page.locator("#posted-import")
            expect(reading).not_to_be_empty()
            if "theo hai cách" in reading.inner_text():
                reading.get_by_role("button", name="Ngày 3 tháng 4").click()
            expect(reading).to_contain_text("dòng 3 không có giờ đăng")
            expect(view).not_to_contain_text("Bài từ tệp")
            reading.get_by_role("button", name="Lưu các bài đã chọn").click()
            expect(notice).to_have_text("Đã lưu 1 bài.")
            expect(view).to_contain_text("Ngoài kế hoạch: 1")

            view.get_by_role("button", name="Xác nhận đã nhập đủ Facebook").click()
            expect(view).to_contain_text("Thiếu: 1")
            lost = view.locator("li").filter(has_text="Bài từ tệp")
            lost.locator("summary").click()
            lost.get_by_label("Lý do gỡ").fill("Nhập nhầm trang")
            lost.get_by_role("button", name="Gỡ khỏi sổ").click()
            expect(view).to_contain_text("Đã gỡ khỏi sổ: 1")
            expect(view).to_contain_text("Ngoài kế hoạch: 0")
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                seen = contrast(page, "#posted-log", theme)
                assert not seen["failed"], json.dumps([theme, seen["failed"]])
            for control in block.locator(":is(button,summary,select,input:not([type=checkbox]))").all():
                if control.is_visible():
                    assert control.bounding_box()["height"] >= 43.5, control.evaluate("el => el.outerHTML")
            block.screenshot(path=os.path.join(os.getenv("AMC_POSTED_SCREENS") or str(tmp_path), f"posted-{width}.png"))
            remove(api, desk.owner["tenant"], desk.lan)
            page.locator("#refresh").click()
            expect(view).to_be_empty()
            assert page.evaluate("window.ran") is None and not errors, errors
        finally:
            browser.close()
