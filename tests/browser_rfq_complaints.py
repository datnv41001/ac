"""V2-M05. Process a complaint against its confirmed order in the scoped service queue."""
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from test_channel_editions import workforce as workforce_fixture
from test_claim_desk import reader
from test_rfq_aftercare import SERVICE, withdraw
from test_rfq_quotes import OWNER, ROUTE, SALES, sqlite_quotes
from test_rfq_support_queue import open_ticket, orders
from test_sales_journey_reliability import grant

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_order_complaint_uses_current_permissions_and_assignment(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "rfq-complaints"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors = [], {}, []

    def capture(page, stage, selector):
        section = page.locator(selector)
        for width, height in ((1440, 900), (820, 1180), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                section.evaluate("e => e.scrollIntoView({block:'center'})")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                label = f"{stage}-{width}-{theme}"
                audit = contrast(page, selector, label)
                assert not audit["failed"] and not audit["unresolved"], audit
                assert not no_motion(page)
                views.append(dict(stage=stage, width=width, height=height, theme=theme,
                                  checked=audit["checked"], minimum_ratio=audit["minimum_ratio"]))
                # Fit tall panels only after measuring the real viewport, so fixed navigation cannot obscure a card.
                height_needed = max(height, section.evaluate("e => e.offsetHeight + 40"))
                page.set_viewport_size({"width": width, "height": height_needed})
                section.screenshot(path=out / f"{label}.png", animations="disabled")
                page.set_viewport_size({"width": width, "height": height})

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        forms, ids = orders(api, owner, sales, base, plan, first, second)
        staff, backup = (reader(api, owner, "viewer") for _ in range(2))
        for person in (staff, backup):
            grant(api, desk, owner, person, SERVICE)
        a, b = first["entity_id"], second["entity_id"]
        one = open_ticket(api, desk, owner, plan, first, ids[0], staff, "delivery")
        two = open_ticket(api, desk, owner, plan, second, ids[1], staff, "usage")

        def selector(rid):
            return f'#desk-cases .rfq-aftercare[data-rfq="{rid}"]'

        def enter(page, actor, role):
            form = page.locator("#login-form")
            form.get_by_label("Email").fill(actor["email"])
            form.get_by_label("Mật khẩu").fill(actor["password"])
            form.get_by_label("Mật khẩu").press("Enter")
            panel = page.locator("#campaign-role-desk")
            with page.expect_response(lambda r: r.url.endswith(desk + "/" + role + "/inbox")):
                panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
            expect(panel.get_by_label("Vai trò đang làm việc")).to_have_value(role)

        def read(page, rid, state):
            box = page.locator(selector(rid))
            expect(box).to_have_attribute("data-state", state)
            summary = box.locator(":scope > summary")
            summary.press("Enter")
            expect(summary).to_be_focused()
            expect(box).to_have_js_property("open", True)
            return box

        def decide(page, role, rid, label, step, state, mode):
            section = page.locator(selector(rid))
            button = section.get_by_role("button", name=label, exact=True)
            expect(button).to_be_enabled()
            assert button.bounding_box()["height"] >= 44
            started = monotonic()
            with page.expect_response(lambda r: r.url.endswith(desk + "/" + role + "/decisions")) as posted:
                if mode == "touch":
                    button.tap()
                elif mode == "keyboard":
                    button.press("Enter")
                else:
                    button.click()
            response = posted.value
            assert response.ok, response.status
            payload = response.request.post_data_json
            assert (payload["kind"], payload["rfq_id"], payload["step"]) == ("aftercare", rid, step)
            expect(section).to_have_attribute("data-state", state)
            expect(section.locator(":scope > summary")).to_be_focused()
            expect(section).to_have_js_property("open", True)
            timings[f"{step}_{len(timings)}_ms"] = round((monotonic() - started) * 1000)
            return payload, response.json()["value"]["support"]

        with local_api() as origin, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                def workspace(actor, role):
                    page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                    enter(page, actor, role)
                    return page

                def refresh(page):
                    return page.get_by_role("button", name="Đọc lại bàn giao", exact=True)

                def card(page, rid):
                    return page.locator("#desk-cases article").filter(has=page.locator(f'.rfq-aftercare[data-rfq="{rid}"]'))

                service = workspace(staff, SERVICE)
                ticket = read(service, a, "open")
                group = ticket.get_by_label("Nhóm khiếu nại")
                expect(group).to_have_value("")
                assert not group.evaluate("el => el.checkValidity()")
                expect(ticket.locator(".rfq-complaint input,.rfq-complaint textarea")).to_have_count(0)
                resolve = ticket.get_by_role("button", name="Xác nhận đã xử lý", exact=True)
                expect(resolve).to_be_enabled()
                group.select_option("billing")
                expect(resolve).to_be_disabled()
                group.select_option("")
                expect(resolve).to_be_enabled()
                group.select_option("quality")
                capture(service, "report", selector(a))
                report, pending = decide(service, SERVICE, a, "Ghi nhận khiếu nại", "complain", "complaint", "keyboard")
                complaint = pending["complaint"]["id"]
                assert (report["ticket_id"], report["order_id"], report["category"]) == (one["id"], ids[0], "quality")
                assert report["expected_revision"] == 8 and "complaint_id" not in report
                expect(ticket.locator("button")).to_have_count(0)
                expect(ticket).to_contain_text("Chất lượng")
                expect(ticket).to_contain_text(complaint)
                expect(card(service, a).locator(".support-step")).to_have_attribute("data-step", "await_review")
                expect(card(service, b).locator(".support-step")).to_have_attribute("data-step", "resolve")
                expect(service.locator(".desk-support")).to_contain_text("1 khiếu nại chờ xem xét")
                for hidden in ("VND", "Phiếu khách đã gửi", "Cơ hội và báo giá", "0900 000 681", staff["email"]):
                    expect(service.locator("#campaign-role-desk")).not_to_contain_text(hidden)
                search = service.locator("[data-support-search]")
                search.fill(complaint)
                expect(card(service, b)).to_be_hidden()
                expect(card(service, a)).to_be_visible()
                search.fill("")
                expect(card(service, b)).to_be_visible()
                service.get_by_label("Lọc phiếu hỗ trợ").select_option("support_complaint")
                expect(card(service, b)).to_be_hidden()
                expect(card(service, a)).to_be_visible()

                for actor, role in ((sales, SALES), (operator, ROUTE)):
                    other = workspace(actor, role)
                    expect(other.locator("#desk-notice")).to_contain_text("hồ sơ")
                    expect(other.locator("#desk-cases")).not_to_contain_text(complaint)
                    expect(other.locator(".rfq-complaint,.desk-support")).to_have_count(0)
                    other.close()

                # A second role cannot convert the reporting user's own complaint into a review.
                grant(api, desk, owner, staff, OWNER)
                refresh(service).click()
                roles = service.locator("#campaign-role-desk").get_by_label("Vai trò đang làm việc")
                roles.select_option(OWNER)
                expect(card(service, a).locator(".support-step")).to_have_attribute("data-step", "review")
                mine = read(service, a, "complaint")
                expect(mine.locator(".rfq-stop")).to_contain_text("khác có quyền")
                expect(mine.get_by_label("Kết quả xem xét")).to_have_count(0)
                roles.select_option(SERVICE)
                expect(card(service, a).locator(".support-step")).to_have_attribute("data-step", "await_review")

                manager = workspace(owner, OWNER)
                owner_sheet = read(manager, a, "complaint")
                owner_sheet.get_by_text("Chuyển người hỗ trợ", exact=True).press("Enter")
                owner_sheet.get_by_role("combobox", name="Người hỗ trợ", exact=True).select_option(backup["id"])
                moved, updated = decide(manager, OWNER, a, "Giao lại phiếu", "transfer", "complaint", "mouse")
                assert moved["ticket_id"] == one["id"] and updated["complaint"] == pending["complaint"]
                refresh(service).click()
                expect(service.locator(".desk-support")).to_contain_text("1 đang mở")
                expect(card(service, a)).to_have_count(0)
                expect(service.locator("#desk-cases")).not_to_contain_text(complaint)
                manager.get_by_label("Lọc hồ sơ bàn giao").select_option("support_complaint")
                expect(card(manager, b)).to_be_hidden()
                result = owner_sheet.get_by_label("Kết quả xem xét")
                expect(result).to_have_value("")
                assert not result.evaluate("el => el.checkValidity()")
                expect(owner_sheet).to_contain_text(complaint)
                expect(owner_sheet).to_contain_text("giờ Việt Nam")
                result.select_option("remedied")
                capture(manager, "review", selector(a))
                save = "Lưu kết quả và đóng phiếu"
                payload, closed = decide(manager, OWNER, a, save, "review", "resolved", "touch")
                assert (payload["order_id"], payload["ticket_id"], payload["complaint_id"]) == (ids[0], one["id"], complaint)
                assert payload["expected_revision"] == 10 and payload["outcome"] == "remedied"
                assert not {"category", "note", "amount_vnd", "reason"}.intersection(payload)
                assert closed["status"] == "resolved" and closed["complaint"]["outcome"] == "remedied"
                expect(owner_sheet).to_contain_text("2.150.000 VND")
                expect(owner_sheet.locator("button")).to_have_count(0)
                expect(manager.locator(".desk-support")).not_to_contain_text("chờ xem xét")
                final = workspace(backup, SERVICE)
                completed = read(final, a, "resolved")
                expect(completed).to_contain_text("Đã khắc phục")
                expect(completed).to_contain_text("Đã xem xét lúc")
                expect(completed).to_contain_text(complaint)
                expect(completed).not_to_contain_text("VND")
                expect(completed.locator("button")).to_have_count(0)
                expect(card(final, a).locator(".support-step")).to_have_attribute("data-step", "done")
                capture(final, "resolved", "#campaign-role-desk")

                # Withdraw the second order's service permission while the manager has a pending review.
                other_ticket = read(service, b, "open")
                other_ticket.get_by_label("Nhóm khiếu nại").select_option("delivery")
                next_report, second_pending = decide(service, SERVICE, b, "Ghi nhận khiếu nại", "complain", "complaint", "touch")
                assert next_report["ticket_id"] == two["id"]
                refresh(manager).click()
                stale = read(manager, b, "complaint")
                stale.get_by_label("Kết quả xem xét").select_option("explained")
                withdraw(api, owner, base, second, forms[1], "service_follow_up")
                with manager.expect_response(lambda r: r.url.endswith(desk + "/" + OWNER + "/decisions")) as denied:
                    stale.get_by_role("button", name=save, exact=True).press("Enter")
                assert denied.value.status in (404, 409)
                expect(stale).to_have_attribute("data-state", "blocked")
                expect(stale.locator(".rfq-complaint,button")).to_have_count(0)
                expect(stale).not_to_contain_text(second_pending["complaint"]["id"])
                refresh(service).click()
                expect(service.locator("#desk-cases article")).to_have_count(0)
                expect(service.locator("#desk-notice")).to_contain_text("Chưa có hồ sơ được giao")
                expect(owner_sheet).to_contain_text(complaint)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
