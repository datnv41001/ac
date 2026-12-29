"""V2-W05. Two separate purposes, a Marketing return and one order-linked service case."""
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
from test_rfq_aftercare import SERVICE, lose, settle, win, withdraw
from test_rfq_quotes import OWNER, ROUTE, sqlite_quotes
from test_sales_journey_reliability import grant

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_aftercare_order_and_return_are_separate(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "rfq-aftercare"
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
                section.screenshot(path=out / f"{label}.png", animations="disabled")

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        staff = reader(api, owner, "viewer")
        grant(api, desk, owner, staff, SERVICE)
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

        def link(page, rid, number, service):
            box = page.locator("#desk-cases article").filter(has_text=rid).locator(".rfq-link")
            box.locator(":scope > summary").click()
            box.get_by_label("Họ tên mẫu").fill("Lê An")
            box.get_by_label("Số điện thoại").fill(number)
            quote = box.get_by_label("Đã đối chiếu đồng ý nhận báo giá")
            offers = box.get_by_label("Đồng ý nhận ưu đãi")
            support = box.get_by_label("Đồng ý hỗ trợ sau bán")
            for checkbox in (quote, offers, support):
                expect(checkbox).not_to_be_checked()
            quote.check()
            offers.check()
            if service:
                support.check()
            with page.expect_response(lambda r: r.url.endswith("/leads/forms") and r.request.method == "POST") as posted:
                box.get_by_role("button", name="Ghi biểu mẫu thử").press("Enter")
            response = posted.value
            assert response.ok
            purposes = [row["purpose"] for row in response.request.post_data_json["consents"]]
            assert purposes == ["quote_request", "offers"] + (["service_follow_up"] if service else [])
            expect(box.get_by_role("button", name="Đề xuất liên kết")).to_be_visible()
            return response.json()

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
            timings[step + "_ms"] = round((monotonic() - started) * 1000)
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

                manager = workspace(owner, OWNER)
                form = link(manager, a, "0900000681", True)
                other = link(manager, b, "0900000682", False)
                won = win(api, owner, sales, base, plan, first)
                order = won["opportunity"]["order_id"]
                settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000)
                settle(api, owner, base, plan, first, "refund", 7, amount_vnd=150_000, reason="Hoàn một phần.")
                reason = "Khách cần thời gian chuẩn bị thêm diện tích."
                lose(api, sales, base, plan, second, reason)
                withdraw(api, owner, base, first, form, "offers")

                manager.get_by_role("button", name="Đọc lại bàn giao", exact=True).click()
                opened = read(manager, a, "ready")
                expect(opened).to_contain_text(order)
                expect(opened).to_contain_text("2.000.000 VND")
                opened.get_by_label("Người hỗ trợ").select_option(staff["id"])
                opened.get_by_label("Nội dung cần hỗ trợ").select_option("warranty")
                capture(manager, "assign", selector(a))
                payload = decide(manager, OWNER, a, "Giao phiếu hỗ trợ", "open", "open", "touch")
                assert (payload["order_id"], payload["assignee_id"], payload["topic"]) == (order, staff["id"], "warranty")
                expect(opened.locator("button")).to_have_count(0)

                marketing = workspace(operator, ROUTE)
                feedback = read(marketing, b, "returned")
                expect(feedback).to_contain_text(reason)
                expect(marketing.locator(selector(a))).to_have_count(0)
                expect(marketing.locator("#desk-cases")).not_to_contain_text(order)
                capture(marketing, "return", selector(b))
                marketing.set_viewport_size({"width": 1440, "height": 900})
                decide(marketing, ROUTE, b, "Ghi nhận nuôi dưỡng", "nurture", "active", "mouse")
                withdraw(api, owner, base, second, other, "offers")
                marketing.reload()
                enter(marketing, operator, ROUTE)
                stopped = read(marketing, b, "blocked")
                expect(stopped).to_contain_text("Dừng nuôi dưỡng")
                expect(stopped.locator("button")).to_have_count(0)

                service = workspace(staff, SERVICE)
                ticket = read(service, a, "open")
                expect(ticket).to_contain_text(order)
                expect(ticket).to_contain_text("Bảo hành")
                for hidden in ("VND", reason, "Phiếu khách đã gửi", "Cơ hội và báo giá"):
                    expect(service.locator("#desk-cases")).not_to_contain_text(hidden)
                # Revocation followed by a new grant is still a new assignment boundary.
                # The stale tab cannot close the ticket. The owner explicitly transfers it.
                for revision, enabled in ((1, False), (2, True)):
                    accepted(api.post(desk + "/grants", headers=owner["headers"], json={
                        "key": uuid4().hex, "subject": staff["id"], "role": SERVICE,
                        "enabled": enabled, "expected_revision": revision,
                    }))
                with service.expect_response(lambda r: r.url.endswith(desk + "/" + SERVICE + "/decisions")) as stale:
                    ticket.get_by_role("button", name="Xác nhận đã xử lý").press("Enter")
                assert stale.value.status in (404, 409)
                previous = stale.value.request.post_data_json
                assert previous["order_id"] == order
                expect(service.locator("#desk-notice")).to_contain_text("Chưa có hồ sơ được giao")
                expect(service.locator("#desk-cases")).not_to_contain_text(order)
                refresh = service.get_by_role("button", name="Đọc lại bàn giao", exact=True)
                expect(refresh).to_be_visible()

                manager.get_by_role("button", name="Đọc lại bàn giao", exact=True).click()
                expect(opened).to_contain_text("Cần giao lại")
                reopened = read(manager, a, "open")
                expect(reopened).to_contain_text("Phân công cũ không còn hiệu lực")
                reopened.get_by_label("Người hỗ trợ").select_option(staff["id"])
                sent = decide(manager, OWNER, a, "Giao lại phiếu", "transfer", "open", "touch")
                assert (sent["assignee_id"], sent["ticket_id"], sent["order_id"]) == (staff["id"], previous["ticket_id"], order)
                assert "topic" not in sent
                expect(reopened).not_to_contain_text("Cần giao lại")
                expect(reopened.get_by_role("button", name="Giao lại phiếu")).to_have_count(0)
                refresh.press("Enter")
                ticket = read(service, a, "open")
                expect(ticket).to_contain_text(previous["ticket_id"])
                expect(ticket).to_contain_text("Bảo hành")
                capture(service, "service", selector(a))
                service.set_viewport_size({"width": 820, "height": 1180})
                payload = decide(service, SERVICE, a, "Xác nhận đã xử lý", "resolve", "resolved", "keyboard")
                assert payload["order_id"] == order and payload["ticket_id"]
                service.reload()
                enter(service, staff, SERVICE)
                ticket = read(service, a, "resolved")
                expect(ticket).to_contain_text(payload["ticket_id"])
                expect(ticket.locator("button")).to_have_count(0)
                withdraw(api, owner, base, first, form, "service_follow_up")
                service.get_by_role("button", name="Đọc lại bàn giao", exact=True).click()
                expect(service.locator("#desk-notice")).to_contain_text("Chưa có hồ sơ được giao")
                expect(service.locator("#desk-cases")).not_to_contain_text(order)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
