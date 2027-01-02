"""D4 in the browser: two members of staff open the overview and each reads the work that waits for them, with the count next to the name
of the screen. Work leaves when it is done or the right is gone, a source that failed is named, and the contact of a customer sees none of
it. Three widths, light and dark, and the whole way by keyboard."""
import json
import os
from datetime import timedelta
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright
from sqlalchemy import text

from app import my_work
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from knowledge_fixtures import accepted
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader
from test_my_work import Complaints, Document, Requests

EMPTY = "Không có việc nào chờ bạn."
MARKUP = "<img src=x onerror=document.title='x'> Tờ rơi"


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_each_person_reads_their_own_work_on_the_overview_and_follows_it(api, agency, monkeypatch, tmp_path):
    book = Requests(api, agency)
    owner, base, ((customer, _), (_, other)) = agency
    lan, minh, admin = reader(api, owner, "editor"), reader(api, owner, "editor"), reader(api, owner, "admin")
    book.grant(lan)
    book.give("rfq-101", lan, timedelta(hours=5))
    book.give("rfq-102", lan, timedelta(hours=30))
    page_desk = Complaints(api, base, owner, sorted(other["campaigns"])[0], "Trang Nha khoa")
    complaint = page_desk.name(page_desk.arrive(), minh)
    document = Document(api, base, owner, lan, customer, book.plan["campaign_id"], MARKUP).returned()
    Document(api, base, owner, admin, customer, book.plan["campaign_id"], "Bài của quản trị viên")
    campaign = next(c for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == book.plan["campaign_id"])
    tick = my_work.clock
    monkeypatch.setattr(my_work, "clock", lambda db: tick(db) + timedelta(hours=6))  # the first answer is late by now
    out = Path(os.getenv("AMC_MY_WORK_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    readings, errors = [], []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def enter(actor, screen="overview"):
                page = browser.new_context(viewport={"width": 1440, "height": 900}).new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(f"{origin}/?workspace={owner['tenant']}#/{screen}")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                expect(page.locator("#workspace")).to_be_visible()
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                return page

            def audit(page, stage):
                block = page.locator("#my-work")
                for width, height in ((1440, 900), (820, 1000), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')")
                        block.scroll_into_view_if_needed()
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                        report = contrast(page, "#my-work", f"{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        small = block.locator("button:visible,a:visible").evaluate_all(
                            "els => els.filter(e => e.getBoundingClientRect().height < 43.5).map(e => e.outerHTML.slice(0, 90))")
                        assert not small, small
                        readings.append({"stage": stage, "width": width, "theme": mode, "minimum_ratio": report["minimum_ratio"]})
                        page.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")
                page.set_viewport_size({"width": 1440, "height": 900})
                page.emulate_media(color_scheme="light")

            def rows(page):
                return page.locator("#my-work-list .item")

            # 1. Lan reads her three rows at the top of the overview, the late one first, and the count next to the name of the screen.
            lans = enter(lan)
            expect(lans.get_by_role("heading", name="Việc chờ bạn", exact=True)).to_be_visible()
            expect(rows(lans)).to_have_count(3)
            assert lans.locator("#my-work").bounding_box()["y"] < lans.locator("#command-center").bounding_box()["y"]
            late, soon, back = (rows(lans).nth(n) for n in range(3))
            expect(late).to_contain_text("Trả lời yêu cầu báo giá rfq-101")
            expect(late.locator(".state-chip")).to_contain_text("Quá hạn")
            expect(late).to_contain_text(campaign["name"] + " · Bạn phụ trách yêu cầu này")
            expect(soon.locator(".state-chip")).to_contain_text("Hạn")
            expect(back).to_contain_text(f"Sửa tài liệu «{MARKUP}» theo yêu cầu của khách")
            expect(back.locator(".state-chip")).to_have_text("Chưa đặt hạn")
            assert lans.locator("#my-work img").count() == 0
            nav = lans.locator(".sidebar [data-route=overview]")
            expect(nav.locator("#my-work-badge")).to_have_text("3")
            expect(nav).to_have_accessible_name("Tổng quan")
            expect(nav).to_have_accessible_description("3 việc chờ bạn")
            audit(lans, "list")
            # The count stays on the folded rail and in the menu of a phone, inside its link.
            inside = "(b) => {const a=b.getBoundingClientRect(),c=b.parentElement.getBoundingClientRect();return a.width>0&&a.left>=c.left&&a.right<=c.right+1&&a.top>=c.top-1&&a.bottom<=c.bottom+1;}"
            lans.locator("#rail-toggle").click()
            assert nav.locator("#my-work-badge").evaluate(inside)
            nav.scroll_into_view_if_needed()
            lans.screenshot(path=out / "rail-folded.png", animations="disabled")
            lans.locator("#rail-toggle").click()
            lans.set_viewport_size({"width": 390, "height": 844})
            lans.locator("#menu-toggle").click()
            assert nav.locator("#my-work-badge").evaluate(inside)
            report = contrast(lans, ".sidebar [data-route=overview]", "badge")
            assert not report["failed"] and not report["unresolved"], report
            lans.screenshot(path=out / "menu-phone.png", animations="disabled")
            lans.locator("#menu-close").click()
            lans.set_viewport_size({"width": 1440, "height": 900})

            # 2. By keyboard from the button to each row, and into the desk that holds the request.
            lans.locator("#my-work-reload").focus()
            for row in (late, soon, back):
                lans.keyboard.press("Tab")
                expect(row.get_by_role("link")).to_be_focused()
            expect(back.get_by_role("link")).to_have_attribute("href", f"#/deliverables?brand={campaign['brand_id']}&campaign={campaign['id']}")
            late.get_by_role("link").focus()
            lans.keyboard.press("Enter")
            expect(lans.locator("body")).to_have_attribute("data-screen", "campaigns")
            expect(lans.locator("#desk-campaign")).to_have_value(campaign["id"])
            expect(lans.locator("#campaign-role-desk")).to_contain_text("rfq-101")
            expect(nav.locator("#my-work-badge")).to_have_text("3")  # the count is read from every screen

            # 3. Minh reads only his complaint. What no screen of AMC takes yet has no link and says so.
            minhs = enter(minh)
            expect(rows(minhs)).to_have_count(1)
            expect(rows(minhs)).to_contain_text("Nhận 1 khiếu nại trên trang «Trang Nha khoa»")
            expect(rows(minhs)).to_contain_text("AMC chưa có màn để giao hoặc nhận khiếu nại này")
            expect(rows(minhs).get_by_role("link")).to_have_count(0)
            expect(minhs.locator("#my-work")).not_to_contain_text("rfq-101")

            # 4. The author is not asked to approve, the other approver is.
            admins, owners = enter(admin), enter(owner)
            expect(admins.locator("#my-work-list")).to_have_text(EMPTY)
            expect(admins.locator("#my-work-badge")).to_be_hidden()
            expect(rows(owners)).to_have_count(1)
            expect(rows(owners)).to_contain_text("Duyệt tài liệu «Bài của quản trị viên»")
            rows(owners).get_by_role("link").press("Enter")
            expect(owners.locator("body")).to_have_attribute("data-screen", "reviews")
            audit(admins, "empty")

            # 5. Work that is done leaves the list and the count; so does the work of a customer whose right was taken back.
            accepted(api.patch(document.path + "/draft", headers=lan["headers"], json={"title": "Tờ rơi", "client_preview": "Bản hai"}))
            nav.click()
            expect(rows(lans)).to_have_count(2)
            expect(nav.locator("#my-work-badge")).to_have_text("2")
            book.grant(lan, enabled=False)
            lans.locator("#my-work-reload").press("Enter")
            expect(lans.locator("#my-work-list")).to_have_text(EMPTY)
            expect(nav.locator("#my-work-badge")).to_be_hidden()
            expect(nav).to_have_accessible_description("")

            # 6. A source that fails is named. With rows left the count is a minimum; without rows nobody is told that all is done.
            monkeypatch.setitem(my_work.SOURCES, "quote", lambda desk: desk.db.execute(text("SELECT * FROM no_such_table")))
            minhs.locator("#my-work-reload").click()
            expect(minhs.locator("#my-work-notice")).to_contain_text("Chưa đọc được phần yêu cầu báo giá.")
            expect(rows(minhs)).to_have_count(1)
            expect(minhs.locator("#my-work-badge")).to_have_text("1+")
            audit(minhs, "unread")
            lans.locator("#my-work-reload").click()
            expect(lans.locator("#my-work-notice")).to_contain_text("Chưa đọc được phần yêu cầu báo giá.")
            expect(lans.locator("#my-work-list")).to_be_empty()
            expect(lans.locator("#my-work-badge")).to_have_text("?")
            monkeypatch.undo()
            # The whole answer fails: the earlier rows go, because nobody knows whether they still hold.
            minhs.route("**/my-work", lambda route: route.fulfill(status=503, json={"detail": "x"}))
            minhs.locator("#my-work-reload").click()
            expect(minhs.locator("#my-work-notice")).to_contain_text("Chưa đọc được việc chờ bạn.")
            expect(rows(minhs)).to_have_count(0)
            expect(minhs.locator("#my-work")).not_to_contain_text(EMPTY)
            minhs.unroute("**/my-work")
            page_desk.accept(complaint, minh)
            minhs.locator("#command-refresh").click()
            expect(minhs.locator("#my-work-list")).to_have_text(EMPTY)
            expect(minhs.locator("#my-work-notice")).to_have_text("")

            # 7. Who becomes a contact of a customer, or is one, has no block and asks for no list.
            guest = enter(customer, "reviews")
            expect(guest.locator("#my-work")).to_be_hidden()
            assert not guest.evaluate("performance.getEntriesByType('resource').some(e => new URL(e.name).pathname.endsWith('/my-work'))")
            change_fixture_membership(api, owner["tenant"], minh["id"], "viewer")
            minhs.get_by_role("button", name="Làm mới workspace", exact=True).click()
            expect(minhs.locator("#my-work-list")).to_have_text(EMPTY)
            assert not errors, errors
            (out / "metrics.json").write_text(json.dumps({"synthetic": True, "browser": browser.version, "readings": readings}, indent=2), encoding="utf-8")
        finally:
            browser.close()
