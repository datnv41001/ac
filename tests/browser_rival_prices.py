"""Two approvers put a competitor quote on the battlecard on the campaign screen, the sales staff read it, and a new unit ends it (WF-05)."""
import os

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import agency, api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from test_claim_desk import reader
from test_rival_prices import TILES, Desk, day

FITS = """() => { const panel=document.querySelector('#rival-prices');
  const seen=[...panel.querySelectorAll('button,select,summary,input:not([type=checkbox]),.rival-check')].filter(e=>e.checkVisibility());
  return {wide:document.documentElement.scrollWidth-document.documentElement.clientWidth,
    small:seen.filter(e=>e.getBoundingClientRect().height<43.5).map(e=>e.outerHTML.slice(0,120)), seen:seen.length}; }"""

SHIFTS = """window.shifts=[];new PerformanceObserver(list=>{for(const e of list.getEntries())if(!e.hadRecentInput)
  window.shifts.push([e.value,...(e.sources||[]).map(s=>s.node?.id||s.node?.className||s.node?.nodeName)]);})
  .observe({type:'layout-shift',buffered:false});"""


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_quote_is_normalised_approved_read_and_ended_on_the_campaign_screen(api, agency):  # noqa: F811
    desk = Desk(api, agency, TILES)
    viewer = reader(api, desk.owner, "viewer")
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        errors = []
        try:
            def screen(person, width, scheme="light"):
                page = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme).new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.add_init_script(SHIFTS)
                page.goto(origin + "/?workspace=" + desk.owner["tenant"] + "#/campaigns")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(person["email"])
                login.get_by_label("Mật khẩu").fill(person["password"])
                login.get_by_role("button").click()
                panel = page.locator("#rival-prices")
                panel.locator("#rival-campaign").select_option(desk.cid)
                expect(panel.locator(".state-chip").first).to_be_visible()
                page.evaluate("window.shifts=[]")  # the start page has its own checks
                return panel

            def fits(panel):
                found = panel.page.evaluate(FITS)
                assert found["wide"] <= 0 and found["small"] == [] and found["seen"] > 0, found

            def again(panel):
                panel.get_by_role("button", name="Đọc lại", exact=True).click()

            mine = screen(desk.owner, 390)
            expect(mine).to_contain_text("Chưa so giá")
            mine.get_by_text("Viết câu định vị", exact=True).click()
            mine.get_by_label("Câu định vị", exact=True).fill("Câu đang viết dở")  # another form, kept while the quote is saved
            mine.get_by_text("Thêm báo giá", exact=True).focus()
            mine.page.keyboard.press("Enter")
            form = mine.locator('form[data-form="quote:new"]')
            for label, value in (("Đối thủ", "Gạch Bắc Hà <b>x</b>"), ("Sản phẩm và quy cách của họ", "Gạch 60x60, hộp 4 viên"), ("Nguồn (đường dẫn hoặc tên tài liệu)", "Báo giá số 118"),
                                 ("Ngày xem giá", day(3)), ("Giá", "24.00"), ("Thuế suất (%), nếu biết", "8")):
                form.get_by_label(label, exact=True).fill(value)
            form.get_by_label("Đơn vị", exact=True).select_option("box")
            form.get_by_label("Thuế trong giá", exact=True).select_option("excluded")
            fits(mine)
            form.get_by_role("button", name="Lưu báo giá").click()
            expect(form).to_contain_text("Nhập giá bằng số nguyên")  # an ambiguous amount is not guessed
            form.get_by_label("Giá", exact=True).fill("240.000")
            form.get_by_label("Giá", exact=True).press("Enter")
            expect(mine).to_contain_text("Gạch Bắc Hà <b>x</b> · Gạch 60x60, hộp 4 viên")
            expect(mine.get_by_label("Câu định vị", exact=True)).to_have_value("Câu đang viết dở")
            expect(mine).to_contain_text("Chưa có hệ số được duyệt từ hộp sang m².")
            mine.get_by_text("Đề xuất hệ số sang m²", exact=True).click()
            form = mine.locator('form[data-form^="factor:"]')
            form.get_by_label("Bằng bao nhiêu m²", exact=True).press_sequentially("1.440")  # could be one thousand four hundred and forty
            form.get_by_label("Căn cứ (nhãn, tài liệu, phép đo)", exact=True).fill("Nhãn hộp")
            form.get_by_role("button").click()
            expect(form).to_contain_text("dùng dấu phẩy cho phần lẻ")
            form.get_by_label("Bằng bao nhiêu m²", exact=True).fill("")
            form.get_by_label("Bằng bao nhiêu m²", exact=True).press_sequentially("1,44")  # as it is written in Vietnamese, in an English browser
            form.get_by_role("button").click()
            expect(mine).to_contain_text("Hệ số chờ duyệt: 1 hộp = 1,44 m² (Nhãn hộp)")
            expect(mine.get_by_role("button", name="Duyệt hệ số")).to_have_count(0)

            theirs = screen(desk.admin, 1440, "dark")
            theirs.get_by_text("Quy đổi và so giá", exact=True).first.click()
            form = theirs.locator('form[data-form^="prices:"]')
            form.get_by_role("checkbox").check()
            form.get_by_role("button").click()
            expect(form).to_contain_text("chưa có hệ số quy đổi được duyệt")
            theirs.get_by_role("button", name="Duyệt hệ số").click()
            expect(theirs).to_contain_text("Hệ số đang dùng: 1 hộp = 1,44 m²")
            expect(form.get_by_role("checkbox")).to_be_checked()  # still chosen after the panel was read again
            form.get_by_role("button").click()
            expect(theirs).to_contain_text("Thấp hơn giá của mình 5.000")
            expect(theirs).to_contain_text("Cần một người duyệt khác")
            expect(theirs.get_by_role("button", name="Duyệt thẻ với bảng giá này")).to_have_count(0)
            fits(theirs)

            again(mine)
            mine.get_by_role("button", name="Duyệt thẻ với bảng giá này").click()
            expect(mine.locator(".state-chip").first).to_have_text("Đang hiệu lực")

            sales = screen(viewer, 820, "dark")
            expect(sales.locator(".state-chip").first).to_have_text("Đang hiệu lực")
            for words in ("180.000", "Báo giá số 118", "1 hộp = 1,44 m² (Nhãn hộp)", "chưa gồm thuế (8%)", "Tài khoản này không đọc được nguồn giá"):
                expect(sales).to_contain_text(words)
            expect(sales.locator("form")).to_have_count(0)
            fits(sales)

            mine.get_by_text("Sửa báo giá", exact=True).click()
            form = mine.locator('form[data-form^="quote:"]').first
            expect(form.get_by_label("Giá", exact=True)).to_have_value("240000")
            form.get_by_label("Đơn vị", exact=True).select_option("piece")
            form.get_by_role("button", name="Lưu bản sửa").click()
            expect(mine.locator(".state-chip").first).to_have_text("Hết hiệu lực")
            again(sales)
            expect(sales.locator(".state-chip").first).to_have_text("Hết hiệu lực")
            expect(sales).to_contain_text("không còn hiệu lực: Gạch Bắc Hà <b>x</b> (báo giá đã đổi)")
            fits(mine)
            # a refused reading keeps what is on the screen and what was typed
            mine.get_by_text("Thêm báo giá", exact=True).click()
            form = mine.locator('form[data-form="quote:new"]')
            form.get_by_label("Đối thủ", exact=True).fill("Gạch Nam Sơn")
            mine.page.route("**/gtm/rival-prices", lambda route: route.fulfill(status=429, json={"detail": "Too many requests"}))
            mine.get_by_text("Đề xuất hệ số sang m²", exact=True).click()
            factor = mine.locator('form[data-form^="factor:"]')
            factor.get_by_label("Bằng bao nhiêu m²", exact=True).fill("0.36")
            factor.get_by_label("Căn cứ (nhãn, tài liệu, phép đo)", exact=True).fill("Đo viên gạch")
            factor.get_by_role("button").click()
            expect(mine.locator("#rival-status")).to_contain_text("Đã lưu. Chưa đọc lại được")
            expect(form.get_by_label("Đối thủ", exact=True)).to_have_value("Gạch Nam Sơn")
            mine.page.unroute("**/gtm/rival-prices")
            factor.get_by_role("button").click()  # the forms on the screen still answer; the same values are the same request
            expect(mine).to_contain_text("Hệ số chờ duyệt: 1 cái = 0,36 m²")
            assert len(desk.quotes()[0]["factors"]) == 1
            expect(form.get_by_label("Đối thủ", exact=True)).to_have_value("Gạch Nam Sơn")
            # the whole way to another battlecard: two sentences, their approval by another person, the card
            texts = ("Gạch lát cho chủ nhà đang sửa phòng tắm.", "Gạch lát Mộc 60x60 xem mẫu tại kho.")
            expect(mine.get_by_label("Câu định vị", exact=True)).to_have_value("Câu đang viết dở")  # open and kept through every reading
            for text in texts:
                if not mine.get_by_label("Câu định vị", exact=True).is_visible():
                    mine.get_by_text("Viết câu định vị", exact=True).click()
                mine.get_by_label("Câu định vị", exact=True).fill(text)
                mine.get_by_role("button", name="Gửi câu định vị").click()
                expect(mine.locator(".rival-item", has_text=text)).to_contain_text("Chờ một người khác duyệt.")
            again(theirs)
            for left in (2, 1):
                expect(theirs.get_by_role("button", name="Duyệt câu định vị")).to_have_count(left)
                theirs.get_by_role("button", name="Duyệt câu định vị").first.click()
            theirs.get_by_text("Lập thẻ từ hai câu đã duyệt", exact=True).click()
            for side, text in zip(("Câu thứ nhất", "Câu thứ hai"), texts, strict=True):
                theirs.get_by_label(side, exact=True).select_option(label=text)
            theirs.get_by_role("button", name="Lập thẻ", exact=True).click()
            expect(theirs.locator("h4", has_text=TILES["product"])).to_have_count(2)
            expect(theirs.locator(".state-chip").first).to_have_text("Chưa so giá")
            for panel in (mine, theirs, sales):
                shifts = panel.page.evaluate("window.shifts")
                assert sum(shift[0] for shift in shifts) < 0.1, shifts
            assert errors == []
        finally:
            browser.close()
    assert desk.prices()["status"] == "outdated"
