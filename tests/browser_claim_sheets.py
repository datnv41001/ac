"""A8 in the browser: an approver hands the approved text to Sales, the Sales recipient reads and prints what may be said and under which
condition, a withdrawn source is shown and stops the next print, and nobody else of the workspace sees the block."""
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import create
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_visual_checks import contrast, no_motion
from c3_fixtures import withdraw
from knowledge_fixtures import accepted
from test_claim_desk import reader
from test_claim_sheets import COFFEE, lab, workforce  # noqa: F401

# Long enough to fill several lines of paper, with one word no line can hold: print may cut neither.
CONDITIONS = ["Đóng túi trong ngày rang", "Chỉ áp dụng cho lô rang trong tuần, bảo quản kín, tránh nắng và dùng trong ba mươi ngày kể từ ngày mở túi đầu tiên tại quán",
              "Mã lô " + "X" * 130 + " hết mã"]
LONG = COFFEE | {"facts": [COFFEE["facts"][0] | {"qualifiers": CONDITIONS}, COFFEE["facts"][1]]}
DENIED = "Chưa có phiếu căn cứ. Quản trị viên giao từ bài đã duyệt."
CUT = """selector => [...document.querySelectorAll(selector + ', ' + selector + ' *')].filter(e => e.scrollWidth > e.clientWidth + 1 && e.clientWidth
  || ['hidden', 'clip'].includes(getComputedStyle(e).overflowY) || getComputedStyle(e).webkitLineClamp !== 'none').map(e => e.tagName + ' ' + e.textContent.slice(0, 40))"""


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("lab", [LONG], indirect=True, ids=["coffee"])
def test_sales_reads_and_prints_the_basis_of_an_approved_text(api, lab, tmp_path):  # noqa: F811
    desk, customer, _ = lab
    cid, tenant = desk.campaign.rsplit("/", 1)[1], desk.owner["tenant"]
    sales, elsewhere, service = desk.sales(), reader(api, desk.owner, "viewer"), reader(api, desk.owner, "viewer")
    campaign = next(c for c in accepted(api.get(desk.base + "/campaigns", headers=desk.owner["headers"])) if c["id"] == cid)
    sibling = create(api, desk.base + "/campaigns", desk.owner, {
        "brand_id": campaign["brand_id"], "name": "Chiến dịch thứ hai", "brief": "Dữ liệu thử của cùng thương hiệu", "objective": "Nhận yêu cầu gửi mẫu"})["id"]
    desk.grant(elsewhere, path=desk.base + "/campaigns/" + sibling)
    desk.grant(service, role="service_assignee")
    terms = desk.edit(desk.body)
    accepted(desk.review(terms))
    out = Path(os.getenv("AMC_CLAIM_SHEET_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    readings, errors = [], []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def enter(actor, route):
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(f"{origin}/?workspace={tenant}#/{route}")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                expect(page.locator("#workspace")).to_be_visible()
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                return page

            def working_copy(page):
                work = page.locator("#review-panel")
                work.get_by_text("Soạn và bàn giao cho khách", exact=True).click()
                work.get_by_label("Bản làm việc").select_option(desk.did)
                return work

            def audit(page, selector, stage):
                block = page.locator(selector)
                for width, height in ((1440, 900), (820, 1000), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    block.scroll_into_view_if_needed()
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')")
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                        assert page.evaluate(CUT, selector + " .weekly-sheet") == []
                        report = contrast(page, selector, f"{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        small = block.locator("button:visible").evaluate_all(
                            "els => els.filter(e => e.getBoundingClientRect().height < 44).map(e => e.outerHTML.slice(0, 90))")
                        assert width != 390 or not small, small
                        readings.append({"stage": stage, "width": width, "theme": mode, "minimum_ratio": report["minimum_ratio"]})
                        block.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")
                page.set_viewport_size({"width": 1440, "height": 900})

            # 1. Before anything is handed over, Sales reads what the block is for and who fills it.
            seller = enter(sales, f"campaigns?campaign={cid}")
            block, paper = seller.locator("#claim-sheets"), seller.locator("#claim-sheets-paper")
            expect(block.locator("#claim-sheets-list")).to_have_text(DENIED)
            expect(block.get_by_role("button", name="In phiếu")).to_be_hidden()

            # 2. The text changes while the approver reads it: nothing is handed over and the approver is told to reload.
            approver = enter(desk.owner, "reviews")
            work = working_copy(approver)
            hand = work.get_by_role("button", name="Giao căn cứ cho Sales")
            expect(hand).to_be_visible()
            terms = desk.edit(desk.body + "\n" + desk.layout)
            hand.press("Enter")
            expect(approver.locator("#notice")).to_have_text("Nội dung đã thay đổi. Hãy tải lại trước khi giao cho Sales.")
            assert accepted(desk.get(desk.owner)) == []
            approver.close()
            approver = enter(desk.owner, "reviews")
            work = working_copy(approver)
            expect(work.get_by_role("button", name="QA duyệt")).to_be_visible()
            expect(work.get_by_role("button", name="Giao căn cứ cho Sales")).to_have_count(0)  # not approved yet
            accepted(desk.review(terms))
            approver.close()
            approver = enter(desk.owner, "reviews")
            work = working_copy(approver)
            hand = work.get_by_role("button", name="Giao căn cứ cho Sales")
            work.get_by_label("Nội dung khách sẽ xem").press("End")
            work.get_by_label("Nội dung khách sẽ xem").type("!")
            hand.click()
            expect(approver.locator("#notice")).to_contain_text("Hãy lưu và duyệt nội dung đã sửa")
            work.get_by_label("Nội dung khách sẽ xem").press("Backspace")
            hand.press("Enter")
            expect(approver.locator("#notice")).to_contain_text("Đã giao căn cứ cho Sales.")
            hand.press("Enter")  # pressed twice, handed over once
            expect(hand).to_be_enabled()
            made, = accepted(desk.get(desk.owner))
            assert (made["qa_revision"], made["content_digest"]) == (terms["expected_qa_revision"], terms["expected_content_digest"])
            approver.screenshot(path=out / "hand-over-1440-light.png")
            approver.close()

            # 3. Sales opens the sheet by keyboard: every sentence, its wording and conditions, and the sentences to keep to oneself.
            block.get_by_role("button", name="Tải lại").press("Enter")
            row = block.locator("#claim-sheets-list .item")
            today = datetime.now(timezone(timedelta(hours=7))).strftime("%d/%m/%Y")
            expect(row).to_contain_text("Giao ngày " + today)
            expect(row.locator(".state-chip")).to_have_text("Đang dùng")
            block.get_by_role("button", name="Tải lại").focus()
            seller.keyboard.press("Tab")
            expect(row.get_by_role("button", name=re.compile("^Mở phiếu"))).to_be_focused()
            seller.keyboard.press("Enter")
            sheet = paper.locator("article")
            expect(sheet).to_be_focused()
            promised, private = sheet.locator("ul").nth(0), sheet.locator("ul").nth(1)
            for line in desk.body.splitlines()[:-1]:
                expect(promised).to_contain_text(line)
            for fact in desk.facts:
                expect(promised).to_contain_text("Lời đã duyệt: " + fact["wording"])
                for condition in fact["qualifiers"]:
                    expect(promised).to_contain_text("Điều kiện: " + condition)
            expect(promised.get_by_text("Nguồn: Nguồn nội bộ, hỏi quản trị viên", exact=True)).to_have_count(len(desk.facts))
            expect(promised.get_by_text("Còn hiệu lực", exact=True)).to_have_count(len(desk.facts) + 1)
            expect(sheet.get_by_role("heading", name="Không dùng để cam kết với khách")).to_be_visible()
            expect(private.locator("li")).to_have_text([desk.layout] * 2)
            expect(sheet).to_contain_text("Duyệt bởi: Người duyệt nội bộ")
            words = block.inner_text()
            assert desk.layout not in promised.inner_text() and desk.owner["id"] not in words and "PRIVATE_SYNTHETIC" not in words
            audit(seller, "#claim-sheets", "open")

            # 4. The paper: the day, the state and the reminder, every sentence and condition whole, dark screen or not.
            seller.evaluate("window.printed = 0; window.print = () => { window.printed++; }; 0")  # a last value, or Playwright calls the function it gets
            block.get_by_role("button", name="In phiếu").press("Enter")
            seller.wait_for_function("() => window.printed === 1")
            seller.emulate_media(media="print", color_scheme="dark")
            assert seller.evaluate("[...document.body.children].filter(e=>e.getClientRects().length).map(e=>e.id)") == ["weekly-print"]
            # white to the end of the page, also for a reader who prints backgrounds
            assert seller.evaluate("[document.documentElement, document.body].map(e => getComputedStyle(e)).map(s => s.backgroundColor + ' ' + s.backgroundImage)"
                                   ) == ["rgb(255, 255, 255) none"] * 2
            copy = seller.locator("#weekly-print")
            printed = copy.inner_text()
            for text in ("Ngày in: ", today, "Trạng thái: Đang dùng", "Kiểm lại trước khi dùng", "Không dùng để cam kết với khách"):
                assert text in printed
            shown = sheet.locator("h4,h5,p,strong,li").evaluate_all("els => els.filter(e => !e.children.length).map(e => e.textContent)")
            assert len(shown) > 20 and [line for line in shown if line not in printed] == []
            assert all(condition in printed for fact in desk.facts for condition in fact["qualifiers"])
            seller.set_viewport_size({"width": 688, "height": 1000})  # the text width of A4 with the margins of the sheet
            assert seller.evaluate(CUT, "#weekly-print") == []
            assert copy.locator("*").evaluate_all("els => [...new Set(els.map(e => getComputedStyle(e).color))]") == ["rgb(0, 0, 0)"]
            seller.screenshot(path=out / "paper.png", full_page=True)
            seller.pdf(path=out / "paper.pdf", prefer_css_page_size=True)
            seller.emulate_media(media="screen", color_scheme="light")
            seller.evaluate("dispatchEvent(new Event('afterprint'))")
            expect(copy).to_have_count(0)
            seller.set_viewport_size({"width": 1440, "height": 900})

            # 5. The source is withdrawn while the sheet is open: the state is read again before paper, and the print is refused.
            accepted(withdraw(api, desk.owner, desk.data))
            block.get_by_role("button", name="In phiếu").press("Enter")
            expect(block.locator("#claim-sheets-notice")).to_have_text("Không in được vì có câu không còn hiệu lực. Hãy hỏi quản trị viên.")
            assert seller.evaluate("window.printed") == 1 and seller.locator("#weekly-print").count() == 0
            lost = promised.locator("li").filter(has_text=desk.facts[0]["wording"])
            expect(lost.locator(".state-chip")).to_have_text("Không còn hiệu lực")
            expect(promised.get_by_text("Không còn hiệu lực", exact=True)).to_have_count(1)
            seller.reload()
            seller.locator("#login-form").get_by_label("Email").fill(sales["email"])
            seller.locator("#login-form").get_by_label("Mật khẩu").fill(sales["password"])
            seller.locator("#login-form").get_by_label("Mật khẩu").press("Enter")
            row.get_by_role("button", name=re.compile("^Mở phiếu")).click()
            expect(lost.locator(".state-chip")).to_have_text("Không còn hiệu lực")
            expect(paper.locator(".lead-alert")).to_contain_text("Có câu không còn hiệu lực")
            audit(seller, "#claim-sheets", "withdrawn")

            approver = enter(desk.owner, "reviews")
            working_copy(approver).get_by_role("button", name="Giao căn cứ cho Sales").press("Enter")
            expect(approver.locator("#notice")).to_contain_text("Chưa giao được: phê duyệt hoặc nguồn của bài không còn hiệu lực.")
            assert len(accepted(desk.get(desk.owner))) == 1
            approver.close()

            # 6. The text is edited again: the sheet says that it is no longer the newest.
            desk.edit(desk.body.splitlines()[1])
            block.get_by_role("button", name="Tải lại").click()
            expect(row.locator(".state-chip")).to_have_text(["Đã có bản mới", "Có câu hết hiệu lực"])
            expect(sheet).to_contain_text("Trạng thái: Đã có bản mới")

            # 7. The role ends while the page is open: the block goes with it.
            desk.grant(sales, enabled=False, revision=1)
            block.get_by_role("button", name="Tải lại").click()
            expect(block).to_be_hidden()
            expect(paper).to_be_empty()
            seller.close()

            # 8. Another role, Sales of another campaign, an editor and the customer never see it, whichever way the campaign is chosen.
            for actor in (elsewhere, service, desk.editor):
                page = enter(actor, f"campaigns?campaign={cid}")
                answers = []
                page.on("response", lambda r: answers.append(r.url) if "/claim-sheets" in r.url else None)
                with page.expect_response(re.compile(cid + "/business-desk/access")):
                    page.reload()
                    page.locator("#login-form").get_by_label("Email").fill(actor["email"])
                    page.locator("#login-form").get_by_label("Mật khẩu").fill(actor["password"])
                    page.locator("#login-form").get_by_label("Mật khẩu").press("Enter")
                page.wait_for_load_state("networkidle")
                expect(page.locator("#claim-sheets")).to_be_hidden()
                page.get_by_label("Chiến dịch bàn giao").select_option(sibling)
                if actor is elsewhere:
                    expect(page.locator("#claim-sheets-list")).to_have_text(DENIED)
                with page.expect_response(re.compile(cid + "/business-desk/access")):
                    page.get_by_label("Chiến dịch bàn giao").select_option(cid)
                page.wait_for_load_state("networkidle")
                expect(page.locator("#claim-sheets")).to_be_hidden()
                assert not any(cid + "/claim-sheets" in url for url in answers), answers
                page.close()
            guest = enter(customer, "reviews")
            guest.wait_for_load_state("networkidle")
            expect(guest.locator("#claim-sheets")).to_be_hidden()
            assert not guest.evaluate("performance.getEntriesByType('resource').some(e => e.name.endsWith('/claim-sheets'))")
            assert not errors, errors
            (out / "metrics.json").write_text(json.dumps({"synthetic": True, "browser": browser.version, "readings": readings}, indent=2), encoding="utf-8")
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("lab", [COFFEE], indirect=True, ids=["coffee"])
def test_the_sheet_on_the_screen_is_the_one_that_is_printed_and_an_old_form_hands_nothing_over(api, lab):  # noqa: F811
    desk, _, _ = lab
    cid, tenant = desk.campaign.rsplit("/", 1)[1], desk.owner["tenant"]
    sales = desk.sales()
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def enter(actor, route):
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.goto(f"{origin}/?workspace={tenant}#/{route}")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                return page

            def hand_over(text):
                terms = desk.edit(text)
                accepted(desk.review(terms))
                return terms
            first = hand_over(desk.body)
            accepted(desk.issue(first))
            second = hand_over(desk.body + "\n" + desk.layout)
            approver = enter(desk.owner, "reviews")
            work = approver.locator("#review-panel")
            work.get_by_text("Soạn và bàn giao cho khách", exact=True).click()
            work.get_by_label("Bản làm việc").select_option(desk.did)
            hand = work.get_by_role("button", name="Giao căn cứ cho Sales")
            hand.click()
            expect(approver.locator("#notice")).to_contain_text("Đã giao căn cứ cho Sales.")
            old, new = (f"Lần lưu {terms['expected_qa_revision']}" for terms in (first, second))

            # The newer sheet does not arrive: the older one stays on the screen, and that one is printed.
            page = enter(sales, f"campaigns?campaign={cid}")
            block, paper = page.locator("#claim-sheets"), page.locator("#claim-sheets-paper")
            rows = block.locator("#claim-sheets-list .item")
            rows.filter(has_text=old).get_by_role("button").click()
            expect(paper).to_contain_text(old)
            latest = next(s["id"] for s in accepted(desk.get(desk.owner)) if s["qa_revision"] == second["expected_qa_revision"])
            page.route("**/claim-sheets/" + latest, lambda route: route.abort(), times=1)
            rows.filter(has_text=new).get_by_role("button").click()
            expect(block.locator("#claim-sheets-notice")).to_contain_text("Chưa đọc được phiếu căn cứ.")
            expect(paper).to_contain_text(old)
            page.evaluate("window.printed = 0; window.print = () => { window.printed++; }; 0")
            block.get_by_role("button", name="In phiếu").click()
            page.wait_for_function("() => window.printed === 1")
            expect(page.locator("#weekly-print")).to_contain_text(old)
            expect(page.locator("#weekly-print")).not_to_contain_text(new)
            page.evaluate("dispatchEvent(new Event('afterprint'))")
            rows.filter(has_text=new).get_by_role("button").click()
            expect(paper).to_contain_text(new)

            # Printed from the menu of the browser the sources are not read again, so the sheet stays off the paper.
            page.emulate_media(media="print")
            expect(paper.locator("article")).to_be_hidden()
            assert "In phiếu" in paper.evaluate("e => getComputedStyle(e, '::before').content")
            page.emulate_media(media="screen")

            # A source is withdrawn: the list says so before any sheet is opened.
            expect(rows.get_by_text("Có câu hết hiệu lực")).to_have_count(0)
            accepted(withdraw(api, desk.owner, desk.data))
            block.get_by_role("button", name="Tải lại").click()
            expect(rows.get_by_text("Có câu hết hiệu lực")).to_have_count(2)

            # The text is the same but its source is gone: the sheet made before comes back, and that is no success either.
            hand.click()
            expect(approver.locator("#notice")).to_contain_text("không còn căn cứ hiệu lực")
            assert len(accepted(desk.get(desk.owner))) == 2

            # The form of a text that was edited since: the server finds the sheet made before, which is no success.
            desk.edit(desk.body)
            hand.click()
            expect(approver.locator("#notice")).to_contain_text("Nội dung đã có bản mới")
            assert len(accepted(desk.get(desk.owner))) == 2
        finally:
            browser.close()
