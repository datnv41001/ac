"""B9 on the screen «Hợp đồng phạm vi công việc»: one administrator asks to erase a contact, another one decides, and the card stays."""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import api  # noqa: F401
from app import lead_desk
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_lead_desk import enter, looks_right
from test_contact_erasure import OTHER, Office, recorded_before
from test_intake_places import DAY
from test_lead_desk import accepted


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_one_administrator_asks_and_another_one_erases(api, width, tmp_path):  # noqa: F811
    desk = Office(api)
    row, twin = desk.written(), desk.written(n=1)
    accepted(desk.act(desk.lead(row["lead_id"]), "contact", {"form_id": row["form_id"], "channel": "phone", "action": "block", "reason": "Khách xin đừng gọi"}))
    folder = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "erasure"
    folder.mkdir(parents=True, exist_ok=True)
    errors = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def opened(who):
                page = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce").new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))
                enter(page, origin, who, desk.owner["tenant"])
                expect(page.locator("#lead-list article")).to_have_count(1)
                return page, page.locator("#lead-list article"), page.locator("#lead-notice")

            def picture(page, part, name):
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    part.screenshot(path=folder / f"{name}-{width}-{theme}.png", animations="disabled")

            page, card, notice = opened(desk.owner)
            panel = card.locator("[data-erasure]")
            panel.locator("summary").press("Enter")
            expect(panel).to_contain_text("Các bản sao lưu vẫn còn thông tin này cho đến khi hết hạn lưu.")
            reason, send = panel.get_by_label("Căn cứ"), panel.get_by_role("button", name="Đề nghị xóa")
            reason.fill("Khách Diễm gửi yêu cầu")
            send.press("Enter")  # no form is chosen
            expect(panel.get_by_label("Phiếu 1 ·")).to_be_focused()
            page.keyboard.press("Space")
            send.press("Enter")
            expect(panel.get_by_role("alert")).to_contain_text("đừng ghi tên khách")
            reason.fill("Khách gửi yêu cầu xóa")
            page.evaluate("document.querySelector('#lead-list article').dataset.before = '1'")
            page.locator("#lead-reload").press("Enter")  # what is typed survives a reload
            expect(page.locator("#lead-list article[data-before]")).to_have_count(0)
            expect(reason).to_have_value("Khách gửi yêu cầu xóa")
            expect(panel.get_by_label("Phiếu 1 ·")).to_be_checked()
            for line in panel.locator("label.lead-check").all():  # a box and its words stand on one or two lines
                assert line.bounding_box()["height"] < 80 and line.locator("input").bounding_box()["width"] < 30
            looks_right(page)
            picture(page, panel, "ask")
            send.press("Enter")
            expect(notice).to_contain_text("Chưa xóa gì cho đến khi một quản trị viên khác duyệt.")
            expect(card.get_by_role("heading", level=3)).to_be_focused()
            # The person who asked reads who can decide, and is offered no approval.
            expect(panel).to_contain_text("Cần một người khác duyệt: Bình · Quản trị viên.")
            assert panel.get_by_label("Quyết định").locator("option").all_text_contents() == ["Chọn", "Rút đề nghị"]
            expect(card).to_contain_text("••• 345")
            expect(page.locator("[data-reminder]")).to_contain_text("1 đề nghị xóa chờ duyệt")
            page.close()

            page, card, notice = opened(desk.second)
            panel = card.locator("[data-erasure]")
            expect(panel).to_contain_text("Đề nghị xóa thông tin của phiếu 1 ·")
            expect(panel).to_contain_text("Căn cứ: Khách gửi yêu cầu xóa")
            pick = panel.get_by_label("Quyết định")
            panel.get_by_role("button", name="Ghi quyết định").press("Enter")
            expect(pick).to_be_focused()
            pick.select_option(label="Đồng ý xóa, không lấy lại được")
            looks_right(page)
            picture(page, panel, "decide")
            pick.press("Tab")
            page.keyboard.press("Enter")
            expect(notice).to_have_text("Đã xóa thông tin. Phiếu vẫn được đếm trong báo cáo.")
            expect(card.get_by_role("heading", level=3)).to_have_text("P. T. D.")  # the other form of the card was not named
            card.get_by_text("Biểu mẫu đã gửi: 2").press("Enter")
            gone = card.locator("li").filter(has_text="Phiếu 1 · Biểu mẫu báo giá")
            expect(gone.first).to_contain_text("Đã xóa thông tin lúc")
            expect(gone.first).to_contain_text("Vẫn chặn liên hệ theo số điện thoại")
            expect(gone.first).not_to_contain_text("••• 345")
            looks_right(page)
            picture(page, card, "erased")
            # Whoever was called can still ask for no more calls: the card keeps that answer, and opens nothing.
            contact = card.locator("[data-contact]")
            contact.locator("summary").press("Enter")
            erased = contact.get_by_label("Phiếu và kênh").locator("option").filter(has_text="Phiếu 1 ·").filter(has_text="thư")
            contact.get_by_label("Phiếu và kênh").select_option(value=erased.first.get_attribute("value"))
            expect(contact.get_by_role("button", name="Xem liên hệ")).to_have_count(0)
            expect(contact.get_by_role("button", name="Chuẩn bị gọi")).to_have_count(0)
            expect(contact.get_by_role("button", name="Chặn liên hệ")).to_be_visible()
            looks_right(page)
            page.close()

            # The last form goes too: the card has no name any more, and the staff reads why.
            desk.erase(twin)
            page, card, _ = opened(desk.viewer)
            expect(card.get_by_role("heading", level=3)).to_have_text("Đã xóa thông tin")
            expect(card).to_contain_text("Biểu mẫu đã gửi: 2")
            expect(card.locator("[data-erasure]")).to_have_count(0)
            expect(page.locator("#lead-list button")).to_have_count(0)
            assert "345" not in card.inner_text()
            assert not errors, errors
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_the_screen_reminds_and_says_what_cannot_be_erased(api, monkeypatch):  # noqa: F811
    desk = Office(api)
    late, old = desk.written(OTHER, keep_until=DAY(0)), recorded_before(desk)
    desk.written({**OTHER, "name": "Cô Lan", "phone": "0900 000 811"})
    later = datetime.now(timezone.utc) + timedelta(days=1)
    monkeypatch.setattr(lead_desk.Desk, "now", lambda self: later)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": 390, "height": 900}, reduced_motion="reduce")
            enter(page, origin, desk.owner, desk.owner["tenant"])
            cards, reminder = page.locator("#lead-list article"), page.locator("[data-reminder]")
            expect(cards).to_have_count(3)
            expect(reminder).to_contain_text("1 phiếu đã quá ngày giữ thông tin. Hệ thống chỉ nhắc, không tự xóa.")
            before = page.locator(f"article[data-id='{old['lead_id']}'] [data-erasure]")
            before.locator("summary").press("Enter")
            expect(before).to_contain_text("Chưa xóa được theo cách này.")
            expect(before.get_by_role("button")).to_have_count(0)
            reminder.get_by_role("button", name="Chỉ xem các thẻ này").press("Enter")
            expect(cards).to_have_count(1)
            expect(cards).to_have_attribute("data-id", late["lead_id"])
            expect(cards.locator("[data-erasure] summary")).to_contain_text("có phiếu quá ngày giữ")
            looks_right(page)
            expect(reminder.get_by_role("button")).to_be_focused()
            reminder.get_by_role("button", name="Hiện tất cả khách").press("Enter")
            expect(cards).to_have_count(3)
            assert json.dumps([f["erasure"]["state"] for lead in desk.leads() for f in lead["forms"]]).count("erased") == 0
        finally:
            browser.close()
