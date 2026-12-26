"""The section «Số liệu đã nhập»: a person imports a file, answers what it leaves open, corrects it, compares it with events and withdraws it."""
import json
import os

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import account, api, create  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_knowledge_watch import choose, sign_in
from browser_visual_checks import contrast
from knowledge_fixtures import scope
from test_claim_desk import reader
from test_figure_snapshots import day
from test_webhooks import PROVIDER, deliver, event

SQLITE = pytest.mark.parametrize("api", ["sqlite"], indirect=True)
ODD = 'Khai trương <img src=x onerror="window.ran=1">'


def looks_right(page):
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme)
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        seen = contrast(page, "#figures", theme)
        assert not seen["failed"], json.dumps([theme, seen["failed"]])
    for control in page.locator("#figures :is(button,summary,input,select)").all():
        if control.is_visible():
            assert control.bounding_box()["height"] >= 44, control.evaluate("node => node.outerHTML")


@SQLITE
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_a_person_imports_corrects_compares_and_withdraws(api, width):  # noqa: F811
    owner = account(api, "FigureScreen")
    path = scope(api, owner, "Tiệm bánh mì")
    parts = path.split("/")
    client_id, brand = parts[5], parts[7]
    sister = create(api, f"/api/tenants/{owner['tenant']}/brands", owner, {"client_id": client_id, "name": "Bánh kem"})["id"]
    viewer = reader(api, owner, "viewer")
    ends = create(api, f"/api/tenants/{owner['tenant']}/webhooks/endpoints", owner, {"provider": PROVIDER})
    sent = event("spend", campaign_ref="Khai trương", amount=2000000, currency="VND")
    assert deliver(api, sent, endpoint=ends["id"], secret=ends["secret"]).status_code == 201

    def text(cost):
        return f"Mã sự kiện;Ngày;Chiến dịch;Chi phí\r\n{sent['id']};{day(0)};Khai trương;{cost}\r\nma-2;{day(0)};{ODD.replace(chr(34), chr(39))};1.500\r\nTổng;;;9\r\n"

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce", timezone_id="Asia/Ho_Chi_Minh", accept_downloads=True).new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            sign_in(page, origin, owner, owner["tenant"])
            desk, status = page.locator("#figures"), page.locator("#figures-status")
            expect(desk).to_be_hidden()
            choose(page, client_id, brand)
            expect(desk.get_by_text("Chưa có tệp nào.")).to_be_visible()

            def fill(content):
                desk.get_by_label("Tệp CSV").set_input_files({"name": "ads.csv", "mimeType": "text/csv", "buffer": content.encode()})
                desk.get_by_label("Tệp này lấy từ đâu").select_option("google_ads")
                desk.get_by_label("Tài khoản hoặc trang web").fill("123-456")
                desk.get_by_label("Loại tiền trong tệp").select_option("VND")
                desk.get_by_label("Số liệu từ ngày").fill(day(40).isoformat())
                desk.get_by_label("Đến hết ngày").fill(day(0).isoformat())

            fill(text("1.250.000"))
            # A profile that is drawn again keeps what was typed.
            page.locator("#refresh").click()
            stay = page.get_by_role("button", name="Ở lại")
            if stay.is_visible():
                stay.click()
            expect(desk.get_by_label("Tài khoản hoặc trang web")).to_have_value("123-456")
            desk.get_by_role("button", name="Kiểm tra tệp").press("Enter")
            heading = desk.get_by_role("heading", name="Hệ thống đọc tệp này như sau")
            expect(heading).to_be_focused()
            saving = desk.get_by_role("button", name="Lưu số liệu")
            expect(saving).to_be_visible()
            expect(desk).to_contain_text("2 dòng tính được. Chi phí: 1.251.500 ₫")
            expect(desk).to_contain_text("múi giờ: Việt Nam")
            desk.get_by_text("1 dòng không tính được").click()
            expect(desk).to_contain_text("dòng tổng, không cộng lần hai")
            looks_right(page)
            # Another answer in the form takes the save button away.
            desk.get_by_label("Tài khoản hoặc trang web").fill("123-4567")
            expect(saving).to_have_count(0)
            desk.get_by_role("button", name="Kiểm tra tệp").click()
            saving.click()
            expect(status).to_have_text("Đã lưu bản 1.")
            item = desk.locator("summary").filter(has_text="Google Ads · 123-4567")
            expect(item).to_contain_text("bản 1 · còn có thể đổi")

            # The corrected file: what changes is shown before it is saved.
            fill(text("2.000.001"))
            desk.get_by_label("Tài khoản hoặc trang web").fill("1234567")
            desk.get_by_role("button", name="Kiểm tra tệp").click()
            fix = desk.get_by_role("button", name="Lưu thành bản sửa số 2")
            expect(desk).to_contain_text("Tổng chi phí: 1.251.500 ₫ → 2.001.501 ₫")
            looks_right(page)
            fix.click()
            expect(status).to_have_text("Đã lưu bản 2.")
            expect(item).to_have_count(0)
            item = desk.locator("summary").filter(has_text="Google Ads · 1234567")
            item.press("Enter")
            desk.get_by_role("button", name="Xem thay đổi của bản 2").click()
            expect(desk).to_contain_text("1 dòng đổi số")
            with page.expect_download() as got:
                desk.get_by_role("button", name="Tải tệp gốc").click()
            with open(got.value.path(), "rb") as handle:
                assert handle.read() == text("2.000.001").encode()

            desk.get_by_role("button", name="Đối chiếu với sự kiện").click()
            desk.get_by_role("button", name="So từng mã sự kiện").click()
            expect(desk).to_contain_text("Số tiền khác nhau · mã " + sent["id"] + " · dòng 2 · tệp: 2.000.001 · sự kiện: 2.000.000")
            expect(desk).to_contain_text("Có dòng trong tệp, không có sự kiện · mã ma-2")
            looks_right(page)

            desk.get_by_role("button", name="Rút số liệu này").click()
            desk.get_by_label("Vì sao rút?").fill("Nhầm tài khoản")
            desk.get_by_role("button", name="Xác nhận rút").click()
            expect(status).to_have_text("Đã rút số liệu.")
            expect(item).to_contain_text("Đã rút: Nhầm tài khoản")
            # A day that can be read in two ways is asked; nothing can be saved before the answer.
            fill("Ngày,Lượt nhấp\n04/05/2026,7\n")
            desk.get_by_label("Số liệu từ ngày").fill("2026-01-01")
            desk.get_by_label("Đến hết ngày").fill("2026-06-30")
            desk.get_by_role("button", name="Kiểm tra tệp").click()
            expect(desk.get_by_role("group", name="Cần bạn trả lời")).to_contain_text("Ngày «04/05/2026» có thể đọc theo hai cách")
            expect(desk.locator(".figures-save")).to_have_count(0)
            looks_right(page)
            desk.get_by_role("button", name="Ngày trước, tháng sau").click()
            expect(desk).to_contain_text("Dòng 2: 04/05/2026 · Lượt nhấp 7")
            if shots := os.getenv("FIGURE_SHOTS"):
                desk.screenshot(path=f"{shots}/figures-{width}.png")
            # Another brand starts with an empty form and its own list.
            desk.get_by_label("Tài khoản hoặc trang web").fill("của tiệm bánh mì")
            page.locator("#knowledge-brand").select_option(sister)
            expect(desk.get_by_text("Chưa có tệp nào.")).to_be_visible()
            expect(desk.get_by_label("Tài khoản hoặc trang web")).to_have_value("")
            assert not errors and page.evaluate("window.ran") is None

            page = browser.new_context(viewport={"width": width, "height": 900}).new_page()
            sign_in(page, origin, viewer, owner["tenant"])
            choose(page, client_id, brand)
            expect(page.locator("#figures summary")).to_have_count(1)
            expect(page.locator("#figures form")).to_have_count(0)
        finally:
            browser.close()
