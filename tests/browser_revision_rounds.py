"""The section «Vòng sửa của khách» of the screen «Hợp đồng phạm vi công việc»: an editor says why a version came back, the owner prices the
round beyond the agreed number, the customer signs the price, and the count is the same on the three widths."""
import json
import os

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import agency, api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_visual_checks import contrast
from test_review_changes import desk  # noqa: F401
from test_revision_rounds import CLINIC, rounds  # noqa: F401

ODD = 'Đổi màu <img src=x onerror="window.ran=1"> và thêm giá'


def enter(browser, origin, person, tenant, width):
    page = browser.new_page(viewport={"width": width, "height": 900})
    page.goto(origin + "/?workspace=" + tenant + "#/commercial")
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(person["email"])
    login.get_by_label("Mật khẩu").fill(person["password"])
    login.get_by_role("button").click()
    expect(page.locator("#commercial-title")).to_be_visible()
    return page


def looks_right(page):
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme, reduced_motion="reduce")
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        seen = contrast(page, "#rounds-desk", theme)
        assert not seen["failed"], json.dumps([theme, seen["failed"]])
        if folder := os.getenv("ROUNDS_SCREENSHOTS"):
            page.locator("#rounds-desk").screenshot(path=f"{folder}/{page.viewport_size['width']}-{theme}-{page.locator('#rounds-desk form').count()}.png")
    for control in page.locator("#rounds-desk :is(button,summary,select,textarea,input)").all():
        if control.is_visible():
            assert control.bounding_box()["height"] >= 43.5, control.evaluate("el => el.outerHTML")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_a_round_beyond_the_number_is_seen_priced_and_signed_on_the_screens(api, rounds, width):  # noqa: F811
    d = rounds
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            # The number is written with the statement of work and signed by the customer.
            boss = enter(browser, origin, d.owner, d.owner["tenant"], width)
            expect(boss.locator("#rounds-list")).to_contain_text("Chưa có hợp đồng nào nêu số vòng sửa")
            boss.locator("#commercial-new summary").click()
            form = boss.locator("#commercial-form")
            form.get_by_label("Khách hàng").select_option(d.client)
            form.get_by_label("Tiêu đề").fill("Nội dung quý")
            form.get_by_label("Phạm vi").fill("Viết bài cho trang web")
            form.get_by_label("Giá").fill("9000000")
            form.get_by_label("Tiền tệ (mã ba chữ cái)").fill("VND")
            form.get_by_label("Số vòng sửa").fill("1")
            form.get_by_role("button", name="Lập hợp đồng").press("Enter")
            expect(boss.locator("#commercial-list")).to_contain_text("Số vòng sửa đã gồm trong giá: 1 vòng cho mỗi tài liệu.")
            sow, = api.get(d.base + "/commercial/sows", headers=d.owner["headers"]).json()
            d.sign(sow)

            doc = d.used_up(CLINIC, 0)
            assert d.save(doc, "Đặt lịch trước 12 giờ.").status_code == 200
            d.ask(d.share(doc), ODD)
            worker = enter(browser, origin, d.editor, d.owner["tenant"], width)
            card = worker.locator("#rounds-list article")
            expect(card).to_contain_text("Đã đếm 1 vòng, hợp đồng gồm 1 vòng")
            last = card.locator("li").last
            expect(last).to_contain_text(ODD)
            last.get_by_label("Giải thích").fill("Khách muốn màu mới")
            worker.locator("#rounds-reload").press("Enter")  # reading again keeps what was typed
            expect(worker.locator("#rounds-list")).to_be_visible()
            worker.wait_for_load_state("networkidle")
            expect(last.get_by_label("Giải thích")).to_have_value("Khách muốn màu mới")
            looks_right(worker)
            last.get_by_label("Vì sao khách trả lại").select_option("new_wish")
            last.get_by_role("button", name="Ghi lý do").press("Enter")
            expect(worker.locator("#rounds-notice")).to_have_text("Đã ghi lý do.")
            expect(last).to_contain_text("Quản trị viên hoặc chủ sở hữu chọn")
            expect(last.get_by_role("button", name="Làm miễn phí")).to_have_count(0)
            assert worker.evaluate("window.ran") is None

            # On the screen where the text is written the refusal says in plain words what is missing and where to go; the text stays.
            writer = enter(browser, origin, d.editor, d.owner["tenant"], width)
            writer.evaluate("location.hash='#/reviews'")
            writer.get_by_text("Soạn và bàn giao cho khách").click()
            writer.get_by_label("Bản làm việc").select_option(doc.rsplit("/", 1)[1])
            writer.get_by_label("Nội dung khách sẽ xem").fill("Đặt lịch trước 6 giờ.")
            writer.get_by_role("button", name="Lưu bản sửa").press("Enter")
            expect(writer.get_by_text("vòng sửa này vượt số đã thỏa thuận")).to_contain_text("mục «Vòng sửa của khách»")
            expect(writer.get_by_label("Nội dung khách sẽ xem")).to_have_value("Đặt lịch trước 6 giờ.")

            boss.locator("#rounds-reload").press("Enter")
            line = boss.locator("#rounds-list article li").last
            expect(line).to_contain_text("Chưa được bắt đầu sửa")
            looks_right(boss)
            line.get_by_label("Hoặc tính giá (VND)").fill("500000")
            line.get_by_role("button", name="Gửi giá cho khách ký").press("Enter")
            expect(line).to_contain_text("chờ khách ký giá · 500.000 VND")
            line.get_by_role("button", name="Xem phiếu giá").press("Enter")
            order = boss.locator("#commercial-list article").filter(has_text="Vòng sửa thêm")
            expect(order.get_by_role("heading").first).to_be_focused()

            # The customer reads the reason beside the price and signs on the screen already in use; the internal section stays away.
            reader = enter(browser, origin, d.alice, d.owner["tenant"], width)
            expect(reader.locator("#rounds-desk")).to_be_hidden()
            order = reader.locator("#commercial-list article").filter(has_text="Vòng sửa thêm")
            expect(order).to_contain_text("Vì sao là yêu cầu mới: Khách muốn màu mới")
            order.get_by_role("checkbox").press("Space")
            order.get_by_role("button", name="Ký bản 1").press("Enter")
            expect(order).to_contain_text("Có hiệu lực")
            boss.locator("#rounds-reload").press("Enter")
            expect(line).to_contain_text("khách đã ký giá · 500.000 VND")
            looks_right(boss)
            assert d.save(doc, "Đặt lịch trước 6 giờ.").status_code == 200
        finally:
            browser.close()
