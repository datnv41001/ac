"""The weekly report on the screens people already use (WF-18): an approver saves it on «Chiến dịch», the customer opens and prints it on «Phê duyệt»."""
import os
import re
from datetime import timedelta

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import agency, api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_owner_overview import MEASURE
from test_weekly_report import GOODS, Desk, at, monday, today

MARKUP = "<img src=x onerror=document.title='x'> Gọi lại khách"


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_an_approver_saves_the_week_and_the_customer_reads_and_prints_one_page(api, agency):  # noqa: F811
    desk = Desk(api, agency, GOODS)
    desk.order("first", at(2, 1), at(1, 1), 500_000)
    desk.order("second", at(1, 1), at(1, 2), 300_000)
    desk.sales("first", 6, "refund", at(1, 3), amount_vnd=120_000, reason="Trả lại một phần")
    cid = desk.root.rsplit("/", 1)[1]
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def enter(person, route, width=1440, theme="light"):
                page = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=theme).new_page()
                page.errors = []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.goto(origin + "/?workspace=" + desk.owner["tenant"] + route)
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(person["email"])
                login.get_by_label("Mật khẩu").fill(person["password"])
                login.get_by_role("button").click()
                expect(page.locator("#workspace")).to_be_visible()
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                return page

            page = enter(desk.owner, "#/campaigns?campaign=" + cid)
            box = page.locator("#weekly-report")
            box.get_by_label("Chiến dịch báo cáo").select_option(cid)
            box.get_by_label("Kỳ báo cáo").select_option(monday(1).isoformat())
            sheet = box.locator(".weekly-sheet")
            expect(sheet).to_contain_text("680.000 đ")
            expect(sheet).to_contain_text("chưa đo được, vì báo cáo chưa nối với tài khoản quảng cáo")
            # The browser asks for what is missing before anything is sent; then the whole form is done by keyboard.
            button = box.get_by_role("button", name="Lưu bản 1 và gửi duyệt")
            box.get_by_label("Việc cần làm").fill(MARKUP)
            button.click()
            assert desk.read(1)["revision"] == 0
            box.get_by_label("Người chịu trách nhiệm").select_option(desk.admin["id"])
            box.get_by_label("Tên ghi trên báo cáo").fill("Chị Lan")
            box.get_by_label("Hạn xong").fill((today() + timedelta(days=3)).isoformat())
            # A receipt of that week comes in while the person types: the save is refused, the new figures are shown, the text stays.
            desk.sales("second", 6, "correct", at(1, 4), amount_vnd=310_000, reason="Ghi nhầm")
            button.focus()
            page.keyboard.press("Enter")
            expect(box.locator(".weekly-note")).to_contain_text("vẫn còn")
            expect(sheet).to_contain_text("690.000 đ")
            expect(box.get_by_label("Việc cần làm")).to_have_value(MARKUP)
            expect(button).to_be_enabled()
            # The workspace is reloaded while the answer of the save is on its way: the person is still told how it ended.
            held = []
            page.route("**/weekly-reports", lambda route: held.append(route))
            button.focus()
            page.keyboard.press("Enter")
            expect(box.locator(".weekly-note")).to_have_text("Đang lưu…")
            with page.expect_response(lambda r: r.url.endswith("/weekly-reports/" + monday(1).isoformat())):
                page.locator("#refresh").click()
            expect(box).not_to_have_attribute("aria-busy", "true")
            expect(button).to_be_disabled()
            held[0].continue_()
            expect(box.locator(".weekly-status")).to_contain_text("Đã lưu và gửi người khác duyệt")
            expect(box.locator(".weekly-status")).to_contain_text("Bản 1: chờ người khác duyệt")
            expect(sheet).to_contain_text(MARKUP)
            assert page.locator("#weekly-report img").count() == 0 and page.errors == []
            made = desk.read(1)["revisions"][0]

            # Another approver approves this revision and sends it, on the screen where every document is approved.
            second = enter(desk.admin, "#/reviews")
            work = second.locator("#review-panel")
            work.get_by_role("button", name=made["title"]).click()
            work.get_by_label("Ghi chú QA nội bộ").fill("Đã đối chiếu với sổ")
            work.get_by_role("button", name="QA duyệt").click()
            work.get_by_label("Hạn phản hồi (giờ địa phương)").fill((today() + timedelta(days=5)).isoformat() + "T17:00")
            work.get_by_role("button", name="Chia sẻ phiên bản đã duyệt").click()
            expect(work.get_by_role("button", name=re.compile("v1 · Chờ khách duyệt"))).to_be_visible()
            assert desk.read(1)["state"] == "with_customer" and second.errors == []
            reader = enter(desk.customer, "#/reviews")
            mine = reader.locator("#weekly-report-reader")
            mine.get_by_role("button", name=re.compile("^Báo cáo tuần")).click()
            expect(mine.locator(".weekly-sheet")).to_be_focused()
            expect(mine.locator(".weekly-sheet")).to_contain_text("Người làm: Chị Lan")
            # Printed, the sheet stands alone on one page of paper.
            reader.evaluate("window.print = () => { window.printed = true; }")
            mine.get_by_role("button", name="In báo cáo").click()
            assert reader.evaluate("window.printed")
            reader.emulate_media(media="print")
            assert reader.evaluate("[...document.body.children].filter(e=>e.getClientRects().length).map(e=>e.id)") == ["weekly-print"]
            paper = reader.pdf(prefer_css_page_size=True)
            assert len(re.findall(rb"/Type\s*/Page\b", paper)) == 1
            reader.emulate_media(media="screen")
            reader.evaluate("dispatchEvent(new Event('afterprint'))")
            expect(reader.locator("#weekly-print")).to_have_count(0)
            expect(reader.locator("#workspace")).to_be_visible()
            assert reader.errors == []

            # A late correction: the desk names what changed and asks why before it makes revision two.
            desk.sales("second", 7, "correct", at(1, 5), amount_vnd=250_000, reason="Ghi nhầm lần nữa")
            for width in (1440, 820, 390):
                for theme in ("light", "dark"):
                    view = enter(desk.owner, "#/campaigns?campaign=" + cid, width, theme)
                    box = view.locator("#weekly-report")
                    box.get_by_label("Chiến dịch báo cáo").select_option(cid)
                    expect(box.locator(".weekly-status")).to_contain_text("690.000 đ")
                    expect(box.locator(".weekly-status")).to_contain_text("630.000 đ")
                    expect(box.get_by_label("Vì sao cần bản mới")).to_be_visible()
                    found = view.evaluate(MEASURE.replace("#owner-overview", "#weekly-report"))
                    assert found == {"wide": 0, "low": [], "pale": []}, (width, theme, found)
                    if folder := os.getenv("WEEKLY_SHOTS"):
                        box.screenshot(path=f"{folder}/weekly-{width}-{theme}.png")
                    assert view.errors == []
                    view.context.close()
                    guest = enter(desk.customer, "#/reviews", width, theme)
                    guest.locator("#weekly-report-reader li button").first.click()
                    expect(guest.locator("#weekly-report-reader .weekly-sheet")).to_be_visible()
                    found = guest.evaluate(MEASURE.replace("#owner-overview", "#weekly-report-reader"))
                    assert found == {"wide": 0, "low": [], "pale": []}, (width, theme, found)
                    guest.context.close()
            # The owner saves revision two on the screen. The customer's list never shows the old copy as if it still held.
            page = enter(desk.owner, "#/campaigns?campaign=" + cid)
            box = page.locator("#weekly-report")
            box.get_by_label("Chiến dịch báo cáo").select_option(cid)
            box.get_by_label("Vì sao cần bản mới").fill("Đơn thứ hai ghi nhầm số tiền")
            box.get_by_role("button", name="Lưu bản 2 và gửi duyệt").click()
            expect(box.locator(".weekly-status")).to_contain_text("Bản 2: chờ người khác duyệt")
            copies = enter(desk.customer, "#/reviews").locator("#weekly-report-reader li button")
            expect(copies).to_have_text([re.compile("phiên bản 1 .đã rút lại, chờ bản mới.$")])
            made = desk.read(1)["revisions"][0]
            desk.approve(made)
            desk.share(made)
            reader = enter(desk.customer, "#/reviews")
            copies = reader.locator("#weekly-report-reader li button")
            expect(copies).to_have_text([re.compile("phiên bản 2$"), re.compile("phiên bản 1 .đã có bản mới.$")])
            copies.first.click()
            expect(reader.locator("#weekly-report-reader .weekly-sheet")).to_contain_text("Lý do làm bản mới: Đơn thứ hai ghi nhầm số tiền")
            worker = enter(desk.stranger, "#/reviews")
            expect(worker.locator("#weekly-report-reader")).to_contain_text("Chưa có báo cáo tuần nào")
        finally:
            browser.close()
