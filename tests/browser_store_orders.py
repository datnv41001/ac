"""The section «Đơn từ cửa hàng»: an admin imports the orders of a shop, says what a status means, compares what a newer file changes, decides
about what stands apart, and leaves nothing on the page when the right is gone."""
import json
import os

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import account, api, create  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_knowledge_watch import choose, sign_in
from browser_visual_checks import contrast
from knowledge_fixtures import scope
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_store_orders import HEAD

SQLITE = pytest.mark.parametrize("api", ["sqlite"], indirect=True)
ODD = "Giao xong <img src=x onerror='window.ran=1'>"
FIRST = HEAD + f"DH1,20/01/2026,{ODD},500.000,100.000,05/02/2026,SR-99,\nDH2,21/01/2026,Chờ,200.000,,,,\nDH3,,Trả,,50.000,,,\nDH4,31/02/2026,Chờ,1,,,,\n"
SECOND = HEAD + f"DH1,20/01/2026,{ODD},450.000,100.000,05/02/2026,SR-99,\nDH2,21/01/2026,{ODD},200.000,,,,\n"


def looks_right(page, stage, width):
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme)
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        seen = contrast(page, "#store-orders", theme)
        assert not seen["failed"], json.dumps([theme, seen["failed"]])
        if shots := os.getenv("STORE_SHOTS"):
            page.locator("#store-orders").screenshot(path=f"{shots}/{stage}-{width}-{theme}.png")
    for control in page.locator("#store-orders :is(button,summary,select,input:not([type=checkbox]),label.store-tick)").all():
        if control.is_visible():
            assert control.bounding_box()["height"] >= 44, control.evaluate("node => node.outerHTML")


@SQLITE
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_an_admin_imports_compares_and_decides_about_shop_orders(api, width):  # noqa: F811
    owner = account(api, "ShopScreen")
    parts = scope(api, owner, "Tiệm bánh mì").split("/")
    client_id, brand = parts[5], parts[7]
    sister = create(api, f"/api/tenants/{owner['tenant']}/brands", owner, {"client_id": client_id, "name": "Bánh kem"})["id"]
    admin, editor = reader(api, owner, "admin"), reader(api, owner, "editor")
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce", timezone_id="Asia/Ho_Chi_Minh").new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            sign_in(page, origin, admin, owner["tenant"])
            desk, notice = page.locator("#store-orders"), page.locator("#store-orders-notice")
            expect(desk).to_be_hidden()
            choose(page, client_id, brand)
            expect(desk.get_by_text("Chưa nhập đơn nào.")).to_be_visible()

            def check(content, taken, name="don.csv"):
                desk.get_by_label("Tệp CSV của cửa hàng").set_input_files({"name": name, "mimeType": "text/csv", "buffer": content.encode()})
                desk.get_by_label("Lúc xuất tệp").fill(taken)
                desk.get_by_role("button", name="Kiểm tra tệp").press("Enter")

            # A column with names is refused by its heading; what stands in it is on no screen.
            check(HEAD.replace("\n", ",Tên khách\n") + "DH1,20/01/2026,Chờ,1,,,,,Người Mẫu\n", "2026-02-28T09:00")
            expect(notice).to_contain_text("Hãy xóa các cột này rồi chọn lại tệp: cột 9 «Tên khách».")
            assert "Người Mẫu" not in page.content()

            check(FIRST, "2026-02-28T09:00", "tệp <b>một</b>.csv")
            expect(desk.get_by_role("heading", name="Hệ thống đọc tệp này như sau")).to_be_focused()
            expect(desk.get_by_role("group", name="Cần bạn trả lời")).to_contain_text("Có trạng thái chưa rõ nghĩa")
            expect(desk.get_by_role("button", name="Lưu đơn")).to_have_count(0)
            looks_right(page, "ask", width)
            for label, state in ((ODD, "confirmed"), ("Chờ", "pending"), ("Trả", "refund")):
                desk.get_by_label(f"«{label}»").select_option(state)
            desk.get_by_role("button", name="Đọc lại theo các nghĩa này").press("Enter")
            expect(desk).to_contain_text("Tiền ròng được tính: 0 ₫ → 400.000 ₫. Để riêng: 0 → 1 đơn.")
            desk.get_by_text("1 dòng không đọc được").click()
            expect(desk).to_contain_text("Dòng 5: ngày không đọc được (ngày đơn)")
            save = desk.get_by_role("button", name="Lưu đơn")
            # Another choice is not what was read: the button goes until the file is read again.
            desk.get_by_text("Trạng thái trong tệp nghĩa là gì").click()
            desk.get_by_label("«Chờ»").select_option("cancelled")
            expect(save).to_have_count(0)
            desk.get_by_label("«Chờ»").select_option("pending")
            desk.get_by_role("button", name="Đọc lại theo các nghĩa này").click()
            save.press("Enter")
            expect(notice).to_have_text("Đã lưu tệp đơn.")
            expect(desk.locator(".metric").filter(has_text="Tiền ròng được tính")).to_contain_text("400.000 ₫")
            desk.get_by_text("Tiền theo tháng").click()
            expect(desk).to_contain_text("tháng 02/2026: bán 0 ₫, hoàn 100.000 ₫")
            waiting = desk.locator("h3:has-text('Cần bạn xem') + ul")
            waiting.locator("summary").filter(has_text="DH3").click()
            expect(waiting).to_contain_text("có dòng hoàn nhưng chưa có đơn gốc")
            expect(waiting).to_contain_text("Chưa trừ: hoàn 50.000 ₫, chưa rõ kỳ.")

            check(FIRST, "2026-02-28T09:00")  # the same file again
            desk.get_by_role("button", name="Ngày trước, tháng sau").or_(desk.get_by_text("Tệp này đã nhập")).first.wait_for()
            expect(desk).to_contain_text("Tệp này đã nhập")
            expect(save).to_have_count(0)

            # A newer file changes two orders: only the one the person takes counts.
            check(SECOND, "2026-03-31T09:00")
            expect(desk).to_contain_text("DH1: 20/01/2026 · xác nhận · tổng 500.000 ₫ · hoàn 100.000 ₫ ngày 05/02/2026 · nơi SR-99 → 20/01/2026 · xác nhận · tổng 450.000 ₫")
            expect(desk).to_contain_text("400.000 ₫ → 400.000 ₫")
            looks_right(page, "compare", width)
            tick = desk.get_by_label("Tôi đã đối chiếu")
            tick.press("Space")
            expect(desk).to_contain_text("400.000 ₫ → 550.000 ₫")
            desk.get_by_label("Tôi đã đối chiếu").press("Space")
            expect(desk).to_contain_text("400.000 ₫ → 400.000 ₫")
            save.click()
            expect(notice).to_have_text("Đã lưu tệp đơn.")
            waiting.locator("summary").filter(has_text="DH2").click()
            waiting.get_by_role("group", name="Chọn nội dung đúng của DH2").get_by_role("button", name="xác nhận").press("Enter")
            expect(notice).to_have_text("Đã ghi lựa chọn.")
            expect(desk.locator(".metric").filter(has_text="Tiền ròng được tính")).to_contain_text("600.000 ₫")
            everything = desk.locator("h3:has-text('Mọi đơn') + ul > li").filter(has_text="DH2")
            everything.locator("summary").click()
            everything.get_by_role("button", name="Xem lịch sử").click()
            expect(everything).to_contain_text("người đã chọn: 21/01/2026 · xác nhận · tổng 200.000 ₫")
            looks_right(page, "list", width)

            desk.locator("summary").filter(has_text="tệp <b>một</b>.csv").click()
            desk.get_by_role("button", name="Rút tệp này").click()
            desk.get_by_label("Vì sao rút?").fill("Nhầm kỳ")
            desk.get_by_role("button", name="Xác nhận rút").click()
            expect(notice).to_have_text("Đã rút tệp.")
            expect(desk).to_contain_text("Đã rút: Nhầm kỳ")
            assert not errors and page.evaluate("window.ran") is None

            # More changes than one screen holds: nobody confirms the file before the last one was shown.
            many = lambda total: HEAD + "".join(f"DX{n:03},20/01/2026,{ODD},{total + n},,,,\n" for n in range(1, 206))  # noqa: E731
            check(many(1000), "2026-04-30T09:00")
            save.click()
            expect(notice).to_have_text("Đã lưu tệp đơn.")
            check(many(5000), "2026-05-31T09:00")
            tick, further = desk.get_by_label("Tôi đã đối chiếu"), desk.get_by_role("button", name="Xem tiếp")
            for shown in (100, 200):
                expect(desk).to_contain_text(f"Đang hiện {shown} trên 205 đơn. Xem hết rồi mới xác nhận đối chiếu được.")
                expect(tick).to_be_disabled()
                further.press("Enter")
            expect(desk.get_by_text("DX205:")).to_be_visible()
            expect(further).to_be_hidden()
            tick.press("Space")
            expect(tick).to_be_checked()
            expect(tick).to_be_enabled()
            expect(save).to_have_count(1)

            # While a new reading is on its way nothing can be saved, and another meaning of a status takes the tick back.
            waits = []
            page.route("**/store-orders/check", lambda route: waits.append(route))
            tick.press("Space")
            expect(save).to_have_count(0)
            page.wait_for_timeout(200)
            page.unroute("**/store-orders/check")
            assert waits.pop().request.post_data_json["reconciled"] is False
            check(many(5000), "2026-05-31T09:00")
            for _ in range(2):
                further.press("Enter")
            tick.press("Space")
            expect(tick).to_be_checked()
            expect(save).to_have_count(1)  # the new reading is on the screen
            desk.locator("summary").filter(has_text="Trạng thái trong tệp nghĩa là gì").press("Enter")
            desk.get_by_role("button", name="Đọc lại theo các nghĩa này").press("Enter")
            expect(tick).not_to_be_checked()
            expect(tick).to_be_disabled()

            # A suspected pair is a question with two answers. The server side of it is tests/test_store_orders.py; here the answer is only shown and sent.
            pair, sent = {"campaign_id": "0" * 36, "rfq_id": "don-amc-1"}, []

            def suspected(route):
                answer = route.fetch(url=route.request.url.partition("?")[0])
                body = answer.json()
                body["items"][0] |= {"questions": [], "suspects": [pair | {"state": "confirmed", "day": "2026-01-22", "total_vnd": 450000, "net_vnd": 450000}]}
                route.fulfill(response=answer, json=body)

            page.route("**/store-orders?waiting=true", suspected)
            page.route("**/store-orders/matches", lambda route: (sent.append(route.request.post_data_json), route.fulfill(status=201, json={})))
            desk.get_by_role("button", name="Tải lại").click()
            expect(notice).to_have_text("")
            waiting.locator("summary").first.click()
            asked = waiting.get_by_role("group", name="Nghi trùng với don-amc-1")
            expect(asked).to_contain_text("Đơn AMC don-amc-1 ngày 22/01/2026, 450.000 ₫. Có phải cùng một đơn không?")
            asked.get_by_role("button", name="Hai đơn khác nhau").press("Enter")
            expect(notice).to_have_text("Đã ghi quyết định.")
            assert [{name: said[name] for name in ("campaign_id", "rfq_id", "same")} for said in sent] == [pair | {"same": False}]
            page.unroute_all()
            assert not errors

            # Another brand shows nothing of this one; an admin who lost the right keeps no order on the screen.
            page.locator("#knowledge-brand").select_option(sister)
            expect(desk.get_by_text("Chưa nhập đơn nào.")).to_be_visible()
            expect(desk).not_to_contain_text("DH1")
            page.locator("#knowledge-brand").select_option(brand)
            expect(desk.locator("summary").filter(has_text="DH1").first).to_be_visible()
            change_fixture_membership(api, owner["tenant"], admin["id"], "editor")
            desk.get_by_role("button", name="Tải lại").click()
            expect(notice).to_contain_text("Bạn không có quyền")
            expect(page.locator("#store-orders-board")).to_be_empty()

            page = browser.new_context(viewport={"width": width, "height": 900}).new_page()
            sign_in(page, origin, editor, owner["tenant"])
            choose(page, client_id, brand)
            expect(page.locator("#figures-board form")).to_be_visible()
            expect(page.locator("#store-orders")).to_be_hidden()
            assert not page.evaluate("performance.getEntriesByType('resource').some(e => e.name.includes('/clients/') && e.name.includes('/store-orders'))")
        finally:
            browser.close()
