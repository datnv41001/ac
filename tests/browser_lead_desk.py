"""The section «Khách gửi biểu mẫu» of the screen «Hợp đồng phạm vi công việc»: two forms, one person, the split, the chain and the masks."""
import json
import os
from pathlib import Path
from time import monotonic
from datetime import datetime, timedelta

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_visual_checks import contrast
from test_lead_desk import TILES, Desk, accepted

ODD = 'Trần <img src=x onerror="window.ran=1"> Mai'


def enter(page, origin, person, tenant):
    page.goto(origin + "/?workspace=" + tenant + "#/commercial")
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(person["email"])
    login.get_by_label("Mật khẩu").fill(person["password"])
    login.get_by_role("button").click()
    expect(page.locator("#commercial-title")).to_be_visible()


def looks_right(page):
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme, reduced_motion="reduce")
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        seen = contrast(page, "#lead-desk", theme)
        assert not seen["failed"], json.dumps([theme, seen["failed"]])
    for control in page.locator("#lead-desk :is(button,summary,select,textarea,label.lead-check,input:not([type=checkbox]))").all():
        if control.is_visible():
            assert control.bounding_box()["height"] >= 43.5, control.evaluate("el => el.outerHTML")


def send(page, name, phone, form, purpose):
    fields = page.locator("#lead-form")
    fields.get_by_label("Họ tên người gửi").fill(name)
    fields.get_by_label("Số điện thoại").fill(phone)
    fields.get_by_label("Khách cần gì").fill(TILES["need"])
    fields.get_by_label("Tên biểu mẫu").fill(form)
    fields.get_by_label("Trang có biểu mẫu").fill("/bao-gia")
    fields.get_by_label("Khách gửi lúc").fill((datetime.now() - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M"))
    fields.get_by_label(purpose).check()
    fields.get_by_label("Nguyên văn câu đồng ý").fill("Tôi đồng ý được liên hệ")
    fields.get_by_label("Đây là dữ liệu thử").check()
    fields.get_by_role("button", name="Ghi biểu mẫu").press("Enter")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_a_person_brings_a_lead_from_two_forms_to_onboarding(api, width):  # noqa: F811
    desk = Desk(api)
    sow = desk.sow()
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def fresh(person):
                page = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce").new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                enter(page, origin, person, desk.owner["tenant"])
                return page

            errors, tokens = [], []
            page = fresh(desk.owner)
            page.on("request", lambda request: tokens.append(request.headers["authorization"]) if "authorization" in request.headers else None)
            root, notice, cards = page.locator("#lead-desk"), page.locator("#lead-notice"), page.locator("#lead-list article")
            expect(root).to_contain_text("Chưa có ai gửi biểu mẫu cho khách hàng này.")
            # Two forms of one person, the number written in two ways: one card with both forms and both consents.
            root.get_by_text("Ghi biểu mẫu mới").press("Enter")
            send(page, ODD, TILES["phones"][0], "Biểu mẫu báo giá", "Nhận báo giá")
            expect(notice).to_have_text("Đã ghi khách mới.")
            looks_right(page)
            send(page, "Chị Mai", TILES["phones"][1], "Biểu mẫu tải tài liệu", "Nhận bản tin")
            expect(notice).to_have_text("Đã thêm biểu mẫu vào khách đã có, vì trùng số điện thoại.")
            expect(cards).to_have_count(1)
            expect(cards.get_by_role("heading", level=3)).to_have_text("T. <. S. O. M.")
            expect(cards).to_contain_text("••• 678")
            for private in (ODD, *TILES["phones"]):
                assert private not in cards.text_content()
            expect(cards.get_by_role("heading", level=3)).to_be_focused()
            cards.get_by_text("Lời đồng ý: 2").press("Enter")
            expect(cards).to_contain_text("Nhận báo giá · Biểu mẫu báo giá")
            expect(cards).to_contain_text("Nhận bản tin · Biểu mẫu tải tài liệu")
            # «Not the same person», with the keyboard. What is typed survives a reload of the list.
            cards.get_by_text("Biểu mẫu đã gửi: 2").press("Enter")
            second = cards.locator("li").filter(has_text="Biểu mẫu tải tài liệu").filter(has=page.locator("details"))
            second.get_by_text("Không phải cùng một người?").press("Enter")
            second.get_by_label("Vì sao").fill("Hai chị em dùng chung số")
            root.get_by_role("button", name="Đọc lại").press("Enter")
            expect(notice).to_have_text("")
            expect(second.get_by_label("Vì sao")).to_have_value("Hai chị em dùng chung số")
            looks_right(page)
            second.get_by_role("button", name="Lưu").press("Enter")
            expect(cards).to_have_count(2)
            other = cards.filter(has_text="Biểu mẫu tải tài liệu")
            expect(other.get_by_role("heading", level=3)).to_have_text("C. M.")
            expect(other).not_to_contain_text("Ghép vào khách này")
            # The statement of work of this customer, signed by its contact, then onboarding.
            first = cards.filter(has=page.get_by_role("heading", name="T. <. S. O. M.", exact=True))
            # Linked to the wrong person first: taken off again, then given to the right one.
            other.get_by_role("button", name="Gắn hợp đồng").press("Enter")
            expect(first).to_contain_text("Chưa có hợp đồng nào để gắn.")
            other.get_by_label("Gắn nhầm hợp đồng?").select_option(label="Gỡ hợp đồng khỏi khách này")
            other.get_by_role("button", name="Đổi hợp đồng").press("Enter")
            first.get_by_role("button", name="Gắn hợp đồng").press("Enter")
            expect(first).to_contain_text("Đang chờ khách ký bản 1.")
            expect(first.get_by_role("button", name="Mở bước khởi động")).to_have_count(0)
            accepted(desk.sign(sow))
            root.get_by_role("button", name="Đọc lại").press("Enter")
            first.get_by_role("button", name="Mở bước khởi động").press("Enter")
            expect(first.locator(".state-chip")).to_have_text("Đang khởi động")
            expect(first.get_by_role("button", name="Đổi thương hiệu")).to_have_count(0)  # this customer has one brand
            # A new price stops it until the customer signs again.
            dearer = desk.revise(sow, "15500000")
            root.get_by_role("button", name="Đọc lại").press("Enter")
            expect(first).to_contain_text("Giá hoặc phạm vi đã đổi sau khi ký. Khách cần ký lại bản 2.")
            expect(first).to_contain_text("Tạm dừng: hợp đồng đã có bản mới.")
            looks_right(page)
            accepted(desk.sign(dearer))
            root.get_by_role("button", name="Đọc lại").press("Enter")
            first.get_by_role("button", name="Xác nhận theo bản 2").press("Enter")
            expect(first.locator(".state-chip")).to_have_text("Đang khởi động")
            # A session that ended leaves no contact behind, not even in the hidden page.
            assert api.post("/api/auth/logout", headers={"Authorization": tokens[-1]}).is_success
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            expect(page.locator("#login-form")).to_be_visible()
            expect(cards).to_have_count(0)
            # An editor works with the same cards, but reads no contact and records none; the customer's contact sees no such section.
            page = fresh(desk.editor)
            expect(page.locator("#lead-list article")).to_have_count(2)
            seen = page.locator("#lead-list").text_content()  # not the HTML: an identifier in it may hold the same digits
            assert "0900" not in seen and "900 000" not in seen and "900.000" not in seen and "Mai" not in seen, seen
            expect(page.locator("#lead-new")).to_be_hidden()
            page = fresh(desk.viewer)
            expect(page.locator("#lead-list article")).to_have_count(2)
            expect(page.locator("#lead-empty")).to_be_hidden()
            assert "Mai" not in page.locator("#lead-list").text_content()
            expect(page.locator("#lead-list button")).to_have_count(0)
            page = fresh(desk.contact)
            expect(page.locator("#commercial-list article")).to_have_count(1)
            expect(page.locator("#lead-desk")).to_be_hidden()
            assert not errors and page.evaluate("window.ran") is None
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_the_wrong_customer_is_corrected_without_typing_again(api):  # noqa: F811
    desk = Desk(api)
    second, brand, _ = desk.customer("Khách hàng thứ hai")
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_context(viewport={"width": 1440, "height": 900}).new_page()
            enter(page, origin, desk.owner, desk.owner["tenant"])
            root, picker = page.locator("#lead-desk"), page.locator("#lead-client")
            picker.select_option(desk.client)
            expect(root).to_contain_text("Chưa có ai gửi biểu mẫu cho khách hàng này.")
            root.get_by_text("Ghi biểu mẫu mới").press("Enter")
            fields = page.locator("#lead-form")
            fields.get_by_label("Trang có biểu mẫu").fill("/bao-gia?utm_source=thu-nghiem")
            fields.get_by_label("Họ tên người gửi").fill("Chị Mai")
            picker.select_option(second)
            expect(fields.get_by_label("Họ tên người gửi")).to_have_value("Chị Mai")
            expect(fields.get_by_label("Gửi cho thương hiệu")).to_have_value(brand)
            expect(root).to_contain_text("Chưa có ai gửi biểu mẫu cho khách hàng này.")
            # The refusal of a link with parameters says what to remove.
            fields.get_by_label("Số điện thoại").fill(TILES["phones"][0])
            fields.get_by_label("Khách cần gì").fill(TILES["need"])
            fields.get_by_label("Tên biểu mẫu").fill("Biểu mẫu báo giá")
            fields.get_by_label("Khách gửi lúc").fill((datetime.now() - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M"))
            fields.get_by_label("Đây là dữ liệu thử").check()
            fields.get_by_role("button", name="Ghi biểu mẫu").click()
            expect(page.locator("#lead-notice")).to_contain_text("phần sau dấu hỏi của đường dẫn")
            fields.get_by_label("Trang có biểu mẫu").fill("/bao-gia")
            fields.get_by_role("button", name="Ghi biểu mẫu").click()
            expect(page.locator("#lead-notice")).to_have_text("Đã ghi khách mới.")
            assert len(desk.leads(base=f"{desk.tenant}/clients/{second}/leads")) == 1 and desk.leads() == []
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_an_older_person_and_a_waiting_form_are_reached_on_the_screen(api):  # noqa: F811
    desk = Desk(api)
    sister = desk.new_brand(desk.client, "Gạch cao cấp")
    first = accepted(desk.form(0, name="Chị Mai"))
    second = accepted(desk.form(0, name="Anh Bình"))
    accepted(desk.act(desk.lead(first["lead_id"]), "placements", {"form_id": second["form_id"], "to_lead": None, "reason": "Hai người dùng chung số"}))
    sow = desk.sow()
    accepted(desk.act(desk.lead(first["lead_id"]), "scope", {"sow_id": sow["id"]}))
    accepted(desk.sign(sow))
    accepted(desk.open(desk.lead(first["lead_id"]), sow))
    accepted(desk.form(0, name="Cô Lan", phone="0900 000 111"))
    accepted(desk.form(0, name="Người gọi lại"))
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_context(viewport={"width": 390, "height": 900}).new_page()
            page.route("**/leads?limit=100*", lambda route: route.continue_(url=route.request.url.replace("limit=100", "limit=2")))  # real pages, only shorter
            enter(page, origin, desk.owner, desk.owner["tenant"])
            page.locator("#lead-client").select_option(desk.client)
            cards, more = page.locator("#lead-list article"), page.get_by_role("button", name="Hiện khách cũ hơn")
            expect(cards).to_have_count(2)
            waiting = cards.filter(has=page.get_by_role("heading", name="N. G. L.", exact=True))
            expect(waiting).to_contain_text("Có người chưa hiện trong danh sách")
            more.press("Enter")
            expect(cards).to_have_count(4)
            expect(more).to_have_count(0)
            expect(waiting).not_to_contain_text("Có người chưa hiện trong danh sách")
            # The person that was on the second page is chosen; the list stays as long as it was opened.
            waiting.get_by_label("Biểu mẫu này là của").select_option(label="Cùng người với C. M. (1 biểu mẫu, ••• 678)")
            waiting.get_by_label("Vì sao").fill("Khách xác nhận qua điện thoại")
            waiting.get_by_role("button", name="Lưu").press("Enter")
            expect(cards).to_have_count(3)
            mai = cards.filter(has=page.get_by_role("heading", name="C. M.", exact=True))
            expect(mai).to_contain_text("Biểu mẫu đã gửi: 2")
            # Onboarding was opened for the wrong brand.
            mai.get_by_label("Chọn nhầm thương hiệu?").select_option(sister)
            mai.get_by_role("button", name="Đổi thương hiệu").press("Enter")
            expect(mai).to_contain_text("cho Gạch cao cấp, theo bản 1 của hợp đồng.")
        finally:
            browser.close()

@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_withdraw_one_purpose_and_read_it_as_an_editor(api, width, tmp_path):  # noqa: F811
    desk = Desk(api)
    accepted(desk.form(consents=[{"purpose": p, "wording": "Tôi đồng ý"} for p in ("quote_request", "newsletter")]))
    folder = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "consent"
    folder.mkdir(parents=True, exist_ok=True)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": width, "height": 900}, has_touch=width < 1440, reduced_motion="reduce")
            enter(page, origin, desk.owner, desk.owner["tenant"])
            card = page.locator("#lead-list article")
            card.get_by_text("Lời đồng ý: 2").press("Enter")
            row = card.locator("li").filter(has_text="Nhận bản tin")
            choice = row.get_by_label("Khách đã rút đồng ý")
            expect(choice).to_have_count(1)
            button = row.get_by_role("button", name="Ghi nhận đã rút")
            button.press("Enter")
            expect(choice).to_be_focused()
            choice.select_option("withdraw")
            choice.press("Tab")
            expect(button).to_be_focused()
            start = monotonic()
            page.keyboard.press("Enter")
            expect(page.locator("#lead-notice")).to_contain_text("Đã ghi nhận khách rút đồng ý")
            elapsed = round((monotonic() - start) * 1000)
            expect(card.get_by_text("Đã rút · Nhận bản tin", exact=False)).to_be_visible()
            expect(card).to_contain_text("Nhận báo giá · Biểu mẫu báo giá")
            looks_right(page)
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme)
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                card.screenshot(path=folder / f"{width}-{theme}.png", animations="disabled")
            (folder / f"{width}.json").write_text(json.dumps({"withdraw_reload_ms": elapsed}))
            page.close()
            other = browser.new_page(viewport={"width": width, "height": 900})
            enter(other, origin, desk.editor, desk.owner["tenant"])
            other.locator("#lead-list").get_by_text("Lời đồng ý: 1").press("Enter")
            expect(other.get_by_text("Đã rút · Nhận bản tin", exact=False)).to_be_visible()
            expect(other.get_by_role("button", name="Ghi nhận đã rút")).to_have_count(0)
            expect(other.locator("#lead-list")).not_to_contain_text(TILES["name"])
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_reload_stale_person_twice(api):  # noqa: F811
    desk = Desk(api)
    a = accepted(desk.form(name="Mai"))
    b = accepted(desk.form(name="Bình", phone="0900 000 111"))
    accepted(desk.form(name="Khánh", phone="0900 000 222"))
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page()
            enter(page, origin, desk.owner, desk.owner["tenant"])
            card = page.locator("#lead-list article").filter(has=page.get_by_role("heading", name="M.", exact=True))
            card.get_by_text("Biểu mẫu đã gửi: 1").press("Enter")
            card.get_by_text("Cùng người với một khách khác?").press("Enter")
            pick = card.get_by_label("Biểu mẫu này là của")
            pick.select_option(b["lead_id"])
            card.get_by_label("Vì sao").fill("Đang đối chiếu")
            accepted(desk.form(name="Bình", phone="0900 000 111"))
            for _ in range(2):
                with page.expect_response("**/leads?limit=*"):
                    page.locator("#lead-reload").click()
                expect(card.get_by_text("Thẻ đích đã thay đổi", exact=False)).to_be_visible()
                expect(pick).to_have_value("")
                assert not pick.evaluate("el => el.validity.valid")
            expect(card.get_by_label("Vì sao")).to_have_value("Đang đối chiếu")
            pick.select_option(b["lead_id"])
            assert pick.evaluate("el => el.validity.valid")
            assert desk.lead(a["lead_id"])["placements"] == []
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_owner_opens_only_for_a_reason_and_the_call_result_blocks_the_number(api, tmp_path):  # noqa: F811
    """B4 · A service request, independent of the advertising clock. The test never calls anyone."""
    desk = Desk(api)
    accepted(desk.form())
    folder = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "contact"
    folder.mkdir(parents=True, exist_ok=True)
    errors, actions = [], []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def opened(who):
                page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("request", lambda r: actions.append(r.post_data_json["action"])
                        if r.method == "POST" and r.url.endswith("/contact") else None)
                enter(page, origin, who, desk.owner["tenant"])
                panel = page.locator("#lead-list article [data-contact]")
                panel.locator("summary").press("Enter")
                return page, panel

            staff, limited = opened(desk.editor)
            expect(limited.get_by_role("button", name="Chặn liên hệ", exact=True)).to_be_visible()
            for action in ("Xem liên hệ", "Chuẩn bị gọi", "Duyệt gỡ chặn"):
                expect(limited.get_by_role("button", name=action)).to_have_count(0)
            staff.close()

            page, panel = opened(desk.owner)
            phone = TILES["phones"][0]
            card = page.locator("#lead-list article")
            expect(card).to_contain_text("••• 678")
            assert TILES["name"] not in card.text_content() and phone not in card.text_content()
            reason = panel.get_by_label("Lý do")
            view = panel.get_by_role("button", name="Xem liên hệ")
            view.press("Enter")
            expect(reason).to_be_focused()
            assert not actions
            reason.fill("Kiểm tra yêu cầu báo giá")
            view.press("Enter")
            number = panel.locator("[data-contact-value]")
            expect(number).to_contain_text(phone)
            expect(number).to_contain_text(TILES["name"])
            expect(panel.locator("[data-contact-notice]")).to_be_focused()
            panel.get_by_role("button", name="Ẩn liên hệ").press("Enter")
            expect(card).not_to_contain_text(phone)
            expect(card).not_to_contain_text(TILES["name"])
            expect(panel.get_by_label("Kết quả cuộc gọi")).to_have_count(0)

            reason.fill("Xác nhận quy cách trong yêu cầu")
            panel.get_by_role("button", name="Chuẩn bị gọi").press("Enter")
            expect(number).to_contain_text(phone)
            panel.get_by_role("button", name="Ẩn liên hệ").press("Enter")
            expect(card).not_to_contain_text(phone)
            result = panel.get_by_label("Kết quả cuộc gọi")
            result.select_option("do_not_call")
            reason.fill("Khách yêu cầu ngừng gọi")
            for width in (1440, 820, 390):
                page.set_viewport_size({"width": width, "height": 900})
                looks_right(page)
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    panel.screenshot(path=folder / f"{width}-{theme}.png", animations="disabled")
            panel.get_by_role("button", name="Ghi kết quả").press("Enter")
            expect(panel.locator("[data-contact-notice]")).to_contain_text("Đã ghi kết quả.")
            expect(panel).to_contain_text("Đã chặn liên hệ.")
            expect(panel.get_by_role("button", name="Duyệt gỡ chặn")).to_be_visible()
            expect(panel.get_by_role("button", name="Chuẩn bị gọi")).to_have_count(0)
            assert phone not in card.text_content()
            assert actions == ["view", "prepare", "result"]
            assert not errors, errors
        finally:
            browser.close()
