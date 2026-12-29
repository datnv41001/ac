"""V2-R04. A service queue follows order-linked work, consent and current assignments."""
import json
import os
from pathlib import Path
from time import monotonic
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from knowledge_fixtures import accepted
from test_channel_editions import workforce as workforce_fixture
from test_claim_desk import reader
from test_rfq_aftercare import SERVICE, withdraw
from test_rfq_quotes import OWNER, sqlite_quotes
from test_rfq_support_queue import orders
from test_sales_journey_reliability import grant

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_open_orders_transfer_and_leave_the_service_queue(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "support-queue"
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
            return payload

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

                def search(page):
                    return page.get_by_role("searchbox", name="Tìm mã đơn hoặc mã phiếu hỗ trợ", exact=True)

                manager = workspace(owner, OWNER)
                for rid, topic in ((a, "delivery"), (b, "warranty")):
                    sheet = read(manager, rid, "ready")
                    sheet.get_by_label("Người hỗ trợ").select_option(staff["id"])
                    sheet.get_by_label("Nội dung cần hỗ trợ").select_option(topic)
                    decide(manager, OWNER, rid, "Giao phiếu hỗ trợ", "open", "open", "keyboard")
                expect(manager.locator(".desk-support")).to_contain_text("2 đang mở")
                expect(manager.locator(".support-step[data-step=monitor]")).to_have_count(2)

                service = workspace(staff, SERVICE)
                queue = service.locator(".desk-support")
                choice = service.get_by_role("combobox", name="Lọc phiếu hỗ trợ", exact=True)
                expect(queue).to_contain_text("2 đang mở")
                expect(service.locator(".support-step[data-step=resolve]")).to_have_count(2)
                expect(service.locator("#desk-cases article").first).to_contain_text(ids[0])
                expect(card(service, a).locator(".support-step")).to_contain_text("Giao hàng")
                expect(card(service, a).locator(".support-step")).to_contain_text("giờ Việt Nam")
                expect(card(service, b).locator(".support-step")).to_contain_text("Bảo hành")
                for hidden in ("VND", "Phiếu khách đã gửi", "Cơ hội và báo giá", "0900 000 681", staff["email"]):
                    expect(service.locator("#campaign-role-desk")).not_to_contain_text(hidden)
                capture(service, "open", "#campaign-role-desk")

                def stale_snapshot(route):
                    response = route.fetch()
                    payload = response.json()
                    payload["support_queue"]["entries"][0]["revision"] -= 1
                    route.fulfill(response=response, json=payload)

                service.route("**" + desk + "/" + SERVICE + "/inbox", stale_snapshot, times=1)
                refresh(service).click()
                expect(service.get_by_text("Danh sách hỗ trợ chưa khớp", exact=False)).to_be_visible()
                expect(service.locator(".desk-support, .rfq-aftercare, .support-step")).to_have_count(0)
                refresh(service).click()
                expect(queue).to_contain_text("2 đang mở")
                choice.select_option("support_done")
                expect(service.locator("#desk-cases article:visible")).to_have_count(0)
                choice.select_option("support_open")
                search(service).fill(ids[1])
                expect(card(service, a)).to_be_hidden()
                expect(card(service, b)).to_be_visible()
                search(service).fill("")
                first_ticket = read(service, a, "open")

                # A manager can search a different order without losing a transfer in progress.
                source = read(manager, a, "open")
                source.get_by_text("Chuyển người hỗ trợ", exact=True).press("Enter")
                assignee = source.get_by_role("combobox", name="Người hỗ trợ", exact=True)
                assignee.select_option(backup["id"])
                search(manager).fill(ids[1])
                expect(source).to_be_hidden()
                refresh(manager).click()
                manager.locator(".unsaved-dialog").get_by_role("button", name="Ở lại").click()
                expect(assignee).to_be_visible()
                expect(assignee).to_have_value(backup["id"])
                expect(search(manager)).to_have_value("")
                moved = decide(manager, OWNER, a, "Giao lại phiếu", "transfer", "open", "mouse")
                assert moved["order_id"] == ids[0]
                with service.expect_response(lambda r: r.url.endswith(desk + "/" + SERVICE + "/decisions")) as stale:
                    first_ticket.get_by_role("button", name="Xác nhận đã xử lý").tap()
                assert stale.value.status in (404, 409)
                expect(card(service, a)).to_have_count(0)
                expect(queue).to_contain_text("1 đang mở")
                expect(service.locator("#campaign-role-desk")).not_to_contain_text(ids[0])
                expect(service.locator("#campaign-role-desk")).not_to_contain_text(moved["ticket_id"])

                accepted(api.post(desk + "/grants", headers=owner["headers"], json={
                    "key": uuid4().hex, "subject": backup["id"], "role": SERVICE,
                    "enabled": False, "expected_revision": 1,
                }))
                refresh(manager).click()
                expect(manager.locator(".desk-support")).to_contain_text("1 cần giao lại")
                manager.get_by_label("Lọc hồ sơ bàn giao").select_option("support_reassign")
                expect(card(manager, b)).to_be_hidden()
                expect(card(manager, a).locator(".support-step")).to_have_attribute("data-step", "reassign")
                read(manager, a, "open")
                order_action = card(manager, a).locator(":scope > form").get_by_role("combobox", name="Thao tác", exact=True)
                expect(order_action).to_have_value("")
                assert not order_action.evaluate("el => el.checkValidity()")
                expect(order_action.locator("option[value=cancel]")).to_have_text("Hủy đơn hàng")
                capture(manager, "transfer", "#desk-cases article:visible")
                assignee.select_option(staff["id"])
                restored = decide(manager, OWNER, a, "Giao lại phiếu", "transfer", "open", "touch")
                assert restored["ticket_id"] == moved["ticket_id"]
                refresh(service).press("Enter")
                expect(queue).to_contain_text("2 đang mở")
                search(service).fill(moved["ticket_id"])
                expect(card(service, b)).to_be_hidden()
                read(service, a, "open")
                closed = decide(service, SERVICE, a, "Xác nhận đã xử lý", "resolve", "resolved", "keyboard")
                assert closed["ticket_id"] == moved["ticket_id"]
                expect(queue).to_contain_text("1 đã xử lý")
                expect(queue).to_contain_text("1 đang mở")
                choice.select_option("support_done")
                expect(card(service, b)).to_be_hidden()
                expect(card(service, a).locator(".support-step")).to_have_attribute("data-step", "done")
                capture(service, "resolved", "#campaign-role-desk")

                # A withdrawn permission removes even a resolved ticket and its search match.
                withdraw(api, owner, base, first, forms[0], "service_follow_up")
                refresh(service).click()
                expect(card(service, a)).to_have_count(0)
                expect(card(service, b)).to_be_visible()
                search(service).fill(ids[0])
                expect(service.locator("#desk-cases article:visible")).to_have_count(0)
                search(service).fill("")
                expect(queue).not_to_contain_text("1 đã xử lý")
                expect(queue).to_contain_text("1 đang mở")
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
