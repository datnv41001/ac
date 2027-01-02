"""«Chân dung khách hàng mục tiêu»: written, approved, closed by a withdrawn source and decided by people on the screen, in Chromium."""
import json
import os

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import api, create  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_visual_checks import contrast
from test_icp_profile import Desk, because, part
from test_market_observations import change

SQLITE = pytest.mark.parametrize("api", ["sqlite"], indirect=True)
ODD = 'Khách mua gói nhỏ mang về <img src=x onerror="window.ran=1">'


def opened(browser, origin, d, person, width):
    page = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce").new_page()
    page.failures = []
    page.on("pageerror", lambda error: page.failures.append(str(error)))
    page.goto(origin + "/?workspace=" + d.owner["tenant"] + "#/knowledge")
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(person["email"])
    login.get_by_label("Mật khẩu").fill(person["password"])
    login.get_by_role("button").click()
    expect(page.locator("#workspace")).to_be_visible()
    page.locator("#knowledge-brand").select_option(d.path.split("/brands/")[1].split("/")[0])
    expect(page.locator("#icp-profile").get_by_role("heading", name="Chân dung khách hàng mục tiêu")).to_be_visible()
    return page, page.locator("#icp-profile")


def looks_right(page):
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme)
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        seen = contrast(page, "#icp-profile", theme)
        assert not seen["failed"], json.dumps([theme, seen["failed"]])
    for control in page.locator("#icp-profile :is(button,summary,select,textarea,input:not([type=checkbox]),label.icp-check)").all():
        if control.is_visible():
            assert control.bounding_box()["height"] >= 44, control.evaluate("node => node.outerHTML")


@SQLITE
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_people_write_approve_and_decide_on_a_profile(api, width):  # noqa: F811
    d = Desk(api, "Roaster", "Cà phê rang 250 g")
    panel = d.source("khao-sat-quay", ODD)
    street = d.source("ghi-chep-pho", "Văn phòng đặt hai mươi gói nhỏ một lần")
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page, desk = opened(browser, origin, d, d.author, width)
            expect(desk.get_by_label("Sản phẩm đang xem")).to_have_value("main-item")
            expect(desk).to_contain_text("Sản phẩm này chưa có chân dung khách hàng.")
            desk.locator("summary", has_text="Ghi lại một điều").press("Enter")
            source, save = desk.get_by_label("Đoạn trong nguồn"), desk.get_by_role("button", name="Lưu điều đã thấy")
            source.select_option(label="khao-sat-quay · row 1: " + ODD[:90])
            expect(desk.locator(".icp-excerpt")).to_contain_text(ODD)
            save.press("Enter")
            expect(desk.get_by_role("alert")).to_contain_text("Hãy chọn ngày quan sát")
            desk.get_by_label("Tài liệu không ghi ngày quan sát").press("Space")

            # A busy server keeps what was chosen, and the second press saves it once.
            page.route("**/market/observations", lambda route: route.fulfill(status=503, content_type="application/json", body='{"detail":"down"}'))
            save.click()
            expect(desk.get_by_role("alert")).to_contain_text("Nội dung bạn gõ vẫn còn")
            page.unroute("**/market/observations")
            # The answer redraws the forms: nothing can be typed into the old ones while it is on its way.
            held = []
            page.route("**/market/observations", lambda route: held.append(route))
            save.click()
            expect(desk.locator("#icp-status")).to_have_text("Đang lưu…")
            assert desk.locator("#icp-board").evaluate("node => node.inert")
            for _ in range(100):
                if not held:
                    page.wait_for_timeout(50)
            held[0].continue_()
            expect(desk.locator("#icp-status")).to_have_text("Đã lưu.")
            assert not desk.locator("#icp-board").evaluate("node => node.inert")
            page.unroute("**/market/observations")
            source.select_option(label="ghi-chep-pho · row 1: Văn phòng đặt hai mươi gói nhỏ một lần")
            desk.get_by_label("Ngày quan sát", exact=True).fill(page.evaluate("new Date(Date.now()-12*864e5).toLocaleDateString('sv-SE')"))
            save.click()
            expect(desk.locator("#icp-status")).to_have_text("Đã lưu.")

            desk.locator("summary", has_text="Soạn chân dung").click()
            desk.get_by_label("Tên nhóm khách hàng").fill("Người mua gói nhỏ")
            desk.get_by_label("Điều rút ra").fill("Người uống một mình mua về nhà")
            desk.get_by_role("group", name="Dựa vào").get_by_label("Khách mua gói nhỏ").check()
            desk.get_by_role("button", name="Thêm cách giải thích trái ngược").click()
            desk.get_by_label("Cách giải thích 2").fill("Văn phòng mua cho nhân viên")
            desk.get_by_role("group", name="Dựa vào").nth(1).get_by_label("Văn phòng đặt").check()
            store = desk.get_by_role("button", name="Lưu bản nháp để duyệt")
            store.click()
            expect(desk.get_by_role("alert")).to_contain_text("cần một câu hỏi còn mở")
            # Neither the refresh of the page's data nor «Tải lại» clears typed text, and leaving the brand asks first.
            page.locator("#refresh").evaluate("button => button.click()")
            desk.get_by_role("button", name="Tải lại").click()
            expect(desk.get_by_label("Cách giải thích 2")).to_have_value("Văn phòng mua cho nhân viên")
            asked = []
            page.once("dialog", lambda dialog: (asked.append(dialog.message), dialog.dismiss()))
            page.locator("#knowledge-brand").select_option("")
            assert asked and page.locator("#knowledge-brand").input_value()
            expect(desk.get_by_label("Cách giải thích 2")).to_have_value("Văn phòng mua cho nhân viên")
            desk.get_by_label("Câu hỏi còn mở").fill("Ai trả tiền: người uống hay văn phòng?")
            looks_right(page)
            store.click()
            expect(desk.locator("#icp-status")).to_have_text("Đã lưu.")
            assert desk.get_attribute("data-studio-dirty") is None
            expect(desk.get_by_label("Sản phẩm đang xem").locator("option:checked")).to_have_text("Cà phê rang 250 g · chờ duyệt")
            draft = desk.locator("article")
            expect(draft).to_contain_text("Bản 1, chờ duyệt")
            expect(draft).to_contain_text("Cần một người duyệt khác")
            expect(draft.get_by_role("button")).to_have_count(0)

            boss, theirs = opened(browser, origin, d, d.owner, width)
            card = theirs.locator("article")
            sides = card.locator(".icp-explanation")
            expect(sides).to_have_count(2)
            # Both at one moment: lists above may still load and move the card between two calls.
            first, second = sides.evaluate_all("all => all.map(one => one.getBoundingClientRect().toJSON())")
            assert (first["y"] == second["y"]) == (width > 390)  # beside each other where there is room
            expect(sides.nth(0)).to_contain_text(ODD)
            expect(sides.nth(0)).to_contain_text("Tài liệu không ghi ngày quan sát · Tài liệu lưu trong 24 giờ qua")
            expect(sides.nth(1)).to_contain_text("Quan sát 12 ngày trước")
            expect(card).to_contain_text("Câu hỏi còn mở: Ai trả tiền: người uống hay văn phòng?")
            card.get_by_role("button", name="Duyệt bản 1").press("Enter")
            expect(card).to_contain_text("Bản 1, đã duyệt")

            change(api, d.owner, d.path, street, "withdrawn")
            theirs.get_by_role("button", name="Tải lại").click()
            expect(card).to_contain_text("Phần này mất nguồn")
            expect(sides.nth(1)).to_contain_text("Nguồn đã bị thu hồi")
            expect(sides.nth(0).get_by_role("button")).to_have_count(0)
            keep = sides.nth(1).get_by_role("button", name="Giữ như giả định")
            keep.click()
            expect(sides.nth(1).get_by_role("alert")).to_have_text("Hãy ghi lý do quyết định.")
            sides.nth(1).get_by_label("Lý do quyết định").fill("Đã hỏi lại hai văn phòng")
            looks_right(boss)
            keep.click()
            expect(sides.nth(1)).to_contain_text("Chỉ là giả định, nguồn đã mất")
            expect(card).not_to_contain_text("Phần này mất nguồn")
            assert boss.evaluate("window.ran") is None and page.evaluate("window.ran") is None
            assert boss.failures == page.failures == []
        finally:
            browser.close()
    assert panel["id"] != street["id"]


@SQLITE
def test_a_reader_sees_the_profile_without_controls_and_another_brand_stays_empty(api):  # noqa: F811
    d = Desk(api, "Studio", "Lớp yoga sáng", kind="service")
    d.approved(part("need", because("Họ cần thư giãn", d.seen(d.source("khao-sat", "Học viên đến trước giờ làm")))))
    customer = d.path.split("/clients/")[1].split("/")[0]
    sister = create(api, d.base + "/brands", d.owner, {"client_id": customer, "name": "Chi nhánh hai"})["id"]
    viewer = d.join("StudioViewer", "viewer")
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page, desk = opened(browser, origin, d, viewer, 820)
            brand = page.locator("#knowledge-brand")
            expect(desk.locator("article")).to_contain_text("Họ cần thư giãn")
            expect(desk.locator("#icp-board :is(button,form)")).to_have_count(0)
            brand.select_option(sister)
            expect(desk.locator("#icp-status")).to_contain_text("Chưa có sản phẩm hoặc dịch vụ nào đã duyệt")
            expect(desk.locator("article")).to_have_count(0)
        finally:
            browser.close()


@SQLITE
def test_a_link_to_another_brand_asks_before_typed_text_is_lost(api):  # noqa: F811
    d = Desk(api, "Shop", "Áo mưa trẻ em")
    d.seen(d.source("khao-sat", "Phụ huynh mua vào mùa mưa"))
    sister = create(api, d.base + "/brands", d.owner, {"client_id": d.path.split("/clients/")[1].split("/")[0], "name": "Chi nhánh hai"})["id"]
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page, desk = opened(browser, origin, d, d.author, 820)
            shown = page.locator("#knowledge-brand").input_value()
            desk.locator("summary", has_text="Soạn chân dung").click()
            name = desk.get_by_label("Tên nhóm khách hàng")
            name.fill("Phụ huynh có con nhỏ")
            answers, asked = [False, True], []

            def answer(dialog):
                asked.append(dialog.message)
                dialog.accept() if answers.pop(0) else dialog.dismiss()

            page.on("dialog", answer)
            link = "brand => document.dispatchEvent(new CustomEvent('amc-open-brand', {detail: brand}))"  # what screens.js sends for such a link
            page.evaluate(link, sister)
            assert len(asked) == 1 and page.locator("#knowledge-brand").input_value() == shown
            expect(name).to_have_value("Phụ huynh có con nhỏ")
            page.evaluate(link, sister)
            expect(page.locator("#knowledge-brand")).to_have_value(sister)
            expect(desk.locator("#icp-status")).to_contain_text("Chưa có sản phẩm hoặc dịch vụ nào đã duyệt")
        finally:
            browser.close()
