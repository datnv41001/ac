"""«Nơi nhận khách và mã nguồn» in the lead desk: two dealers, one form each, a correction, a code called back, and a person who loses the right."""
import json
import os
import re

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_lead_desk import enter, looks_right, send
from test_lead_desk import Desk
from test_skill_packages import remove

ODD = 'Đại lý <img src=x onerror="window.ran=1">'


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_places_and_codes_are_added_counted_and_corrected(api, width, tmp_path):  # noqa: F811
    desk, errors = Desk(api), []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce").new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            enter(page, origin, desk.owner, desk.owner["tenant"])
            block = page.locator("#intake-places")
            notice = page.locator("#intake-notice")
            block.locator("summary").first.focus()
            page.keyboard.press("Enter")
            expect(block).to_contain_text("Chưa có nơi nào. Thêm showroom đầu tiên.")
            row = lambda text: block.locator(".intake-list > li").filter(has_text=text)  # noqa: E731
            for code, name in (("dl-a", ODD), ("DL-B", "Đại lý phía bắc")):
                adding = block.locator("details").filter(has_text="Thêm nơi nhận khách")
                if adding.get_attribute("open") is None:
                    adding.locator("summary").click()
                adding.get_by_label("Mã nơi").fill(code)
                adding.get_by_label("Tên nơi").fill(name)
                adding.get_by_label("Loại").select_option("dealer")
                adding.get_by_label("Tỉnh, thành").fill("Hà Nội")
                adding.get_by_label("Tỉnh, thành").press("Enter")
                expect(row(code.upper() + " · ")).to_have_count(1)
                expect(notice).to_have_text("Đã thêm nơi.")
            making = block.locator("details").filter(has_text="Tạo mã nguồn cho liên kết")
            making.locator("summary").click()
            making.get_by_label("Mã nguồn").fill("ZALO-A")
            making.get_by_label("Đối tác").fill("Đại lý A")
            making.get_by_label("Khách được tính cho nơi").select_option(label="DL-A · " + ODD)
            making.get_by_role("button", name="Tạo mã").click()
            expect(notice).to_have_text("Đã tạo mã nguồn.")
            expect(row("?nguon=ZALO-A")).to_have_count(1)

            page.locator("#lead-new > summary").click()
            fields = page.locator("#lead-form")
            fields.get_by_label("Mã nguồn trên liên kết").fill("zalo-a")
            send(page, "Trần Thị Mai", "0900 000 678", "Biểu mẫu báo giá", "Nhận báo giá")
            expect(page.locator("#lead-notice")).to_have_text("Đã ghi khách mới.")
            expect(row("DL-A · ").first).to_contain_text("1 biểu mẫu")
            card = page.locator("#lead-list article")
            card.locator("summary", has_text="Biểu mẫu đã gửi").click()
            expect(card).to_contain_text("Nơi: DL-A · " + ODD + " · Mã nguồn: ZALO-A · Đại lý A")
            # Typing a place is not lost when the list is read again.
            adding = block.locator("details").filter(has_text="Thêm nơi nhận khách")
            adding.locator("summary").click()
            adding.get_by_label("Tên nơi").fill("Đang gõ dở")
            page.locator("#lead-reload").click()
            expect(notice).to_contain_text("nhập dở")
            expect(adding.get_by_label("Tên nơi")).to_have_value("Đang gõ dở")
            adding.get_by_label("Tên nơi").fill("")

            card.locator("summary", has_text="Đặt lại nơi").click()
            change = card.locator(".intake-form")
            change.get_by_label("Khách tới từ đâu").select_option(label="DL-B · Đại lý phía bắc")
            change.get_by_label("Lý do").fill("Khách nói rõ đại lý")
            change.get_by_role("button", name="Lưu nơi mới").click()
            expect(page.locator("#lead-notice")).to_contain_text("Đã đổi nơi")
            expect(row("DL-B · ").first).to_contain_text("1 biểu mẫu")
            expect(row("DL-A · ").first).to_contain_text("0 biểu mẫu")
            expect(block.locator(".intake-total").first).to_contain_text("Tổng: 1 biểu mẫu")
            stop = row("?nguon=ZALO-A")
            stop.locator("summary").click()
            stop.get_by_label("Lý do").fill("Hết hợp tác")
            stop.get_by_role("button", name="Thu hồi mã này").click()
            expect(row("Đã thu hồi")).to_contain_text("Hết hợp tác")
            looks_right(page)
            assert page.evaluate("window.ran") is None and not errors, json.dumps(errors)
            page.screenshot(path=os.path.join(os.getenv("AMC_INTAKE_SCREENS") or str(tmp_path), f"places-{width}.png"), full_page=True)

            # The right is lost while the page is open: no name of a place stays behind, and no money was ever shown to an editor.
            page.context.close()
            page = browser.new_context(viewport={"width": width, "height": 900}).new_page()
            enter(page, origin, desk.editor, desk.owner["tenant"])
            page.locator("#intake-places > summary").click()
            expect(page.locator("#intake-body")).to_contain_text("DL-B")
            expect(page.locator("#intake-body")).not_to_contain_text(re.compile("tiền ròng|Ngừng nơi này|Yêu cầu báo giá và nơi"))
            remove(api, desk.owner["tenant"], desk.editor)
            page.locator("#refresh").click()
            expect(page.locator("#intake-body")).to_be_empty()
            assert "DL-B" not in page.locator("#lead-form").inner_html()
        finally:
            browser.close()
