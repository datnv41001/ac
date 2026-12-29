"""V2-M02. Explicit qualification for two live landing requests in separate browser sessions."""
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
from test_rfq_consultation import ROUTE, SALES, sqlite_consultation, stop_consent
from test_rfq_coordination import revoke
from test_sales_journey_reliability import grant

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_sales_qualification_follows_verified_handoffs_and_permissions(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "rfq-qualification"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors = [], {}, []

    def capture(page, stage, target):
        section = page.locator(target)
        for width, height in ((1440, 900), (820, 1180), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                section.evaluate("e => e.scrollIntoView({block:'center'})")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                label = f"{stage}-{width}-{theme}"
                audit = contrast(page, target, label)
                assert not audit["failed"] and not audit["unresolved"], audit
                assert not no_motion(page)
                views.append(dict(stage=stage, width=width, height=height, theme=theme,
                                  checked=audit["checked"], minimum_ratio=audit["minimum_ratio"]))
                section.screenshot(path=out / f"{label}.png", animations="disabled")

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        def selector(receipt):
            return f'#desk-cases article:has(h4:text-is("Yêu cầu báo giá · {receipt["entity_id"]}"))'

        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        rid = second["entity_id"]
        left, right = selector(first), selector(second)
        observer = reader(api, owner, "viewer")
        grant(api, desk, owner, observer, "reviewer")
        with local_api() as origin, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)

            def enter(actor, role):
                page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                panel = page.locator("#campaign-role-desk")
                with page.expect_response(lambda r: r.url.endswith(desk + "/" + role + "/inbox")) as loaded:
                    panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
                assert loaded.value.ok
                expect(panel.get_by_label("Vai trò đang làm việc")).to_have_value(role)
                return page, panel

            def decide(page, role, action, revision):
                card = page.locator(right)
                endpoint = desk + "/" + role + "/decisions"
                started = monotonic()
                with page.expect_response(lambda r: r.url.endswith(endpoint) and r.request.method == "POST") as receipt:
                    button = card.get_by_role("button", name="Ghi nhận", exact=True)
                    if action == "accept":
                        button.tap()
                    else:
                        button.press("Enter")
                response = receipt.value
                assert response.ok, response.status
                body = response.request.post_data_json
                assert body["rfq_id"] == rid and body["expected_revision"] == revision
                assert body.get("step", body["kind"]) == action
                assert "qualification" not in body and "qualification" not in response.json()
                timings[action + "_ms"] = round((monotonic() - started) * 1000)

            def check(card, stage, reason):
                status = card.locator(".rfq-qualification")
                expect(status).to_have_attribute("data-stage", stage)
                expect(status).to_have_attribute("data-reason", reason)
                for sensitive in (sales["id"], first["id"], second["id"], "0900 000 681", "VND"):
                    expect(status).not_to_contain_text(sensitive)

            try:
                page, panel = enter(sales, SALES)
                lead, deal = page.locator(left), page.locator(right)
                totals = panel.locator(".desk-qualification")
                filters = panel.get_by_label("Lọc cơ hội Sales")
                reload = panel.get_by_role("button", name="Đọc lại bàn giao", exact=True)
                check(lead, "lead", "needs_details")
                check(deal, "lead", "needs_details")
                expect(totals).to_contain_text("2 Lead · 0 MQL · 0 SQL")
                expect(totals).to_contain_text("mức đặt tối thiểu")
                expect(totals).to_contain_text("quyền liên hệ")
                expect(lead.locator(".rfq-gap")).to_contain_text("số lượng đặt tối thiểu")
                capture(page, "lead", left)

                # In-flight cached responses with a missing RFQ cannot be counted as a smaller cohort.
                def inconsistent(response):
                    original = response.fetch()
                    data = original.json()
                    data["coordination"]["entries"].pop()
                    response.fulfill(response=original, json=data)

                page.route("**/sales_recipient/inbox", inconsistent, times=1)
                reload.click()
                expect(panel).to_contain_text("Phân loại chưa khớp với phiếu")
                expect(panel.locator(".rfq-qualification,.desk-qualification")).to_have_count(0)
                reload.click()
                expect(totals).to_contain_text("2 Lead · 0 MQL · 0 SQL")
                check(deal, "lead", "needs_details")
                deal.get_by_label("Nội dung tư vấn").fill("Đã xác minh nhu cầu năm hộp.")
                deal.get_by_label("Số lượng khách bổ sung").fill("5")
                decide(page, SALES, "consultation", 2)
                check(deal, "mql", "ready_to_assign")
                expect(deal.locator(".rfq-coordination")).to_contain_text("Chờ điều phối viên")
                expect(totals).to_contain_text("1 Lead · 1 MQL · 0 SQL")

                route, office = enter(operator, ROUTE)
                assign = route.locator(right)
                choice = office.get_by_label("Lọc hồ sơ bàn giao")
                summary = office.locator(".desk-qualification")
                refresh = office.get_by_role("button", name="Đọc lại bàn giao", exact=True)
                check(assign, "mql", "ready_to_assign")
                choice.select_option("mql")
                expect(route.locator(left)).to_be_hidden()
                expect(assign).to_be_visible()
                expect(assign.locator(".rfq-gap")).to_have_count(0)
                capture(route, "mql", right)
                assign.get_by_label("Mã người nhận có quyền").fill(sales["id"])
                decide(route, ROUTE, "assign", 3)
                check(assign, "mql", "awaiting_sales")
                reload.press("Enter")
                check(deal, "mql", "awaiting_sales")
                expect(reload).to_be_focused()
                filters.select_option("sql")
                expect(panel.locator("#desk-cases article:visible")).to_have_count(0)
                filters.select_option("mql")
                expect(lead).to_be_hidden()
                deal.get_by_label("Thao tác").select_option("accept")
                note = "Đã rà lại yêu cầu và nhận xử lý."
                reason = deal.get_by_label("Nhận xét và lý do")
                reason.fill(note)
                filters.select_option("lead")
                expect(deal).to_be_hidden()
                reload.click()
                page.locator(".unsaved-dialog").get_by_role("button", name="Ở lại").click()
                expect(filters).to_have_value("all")
                expect(reason).to_have_value(note)
                decide(page, SALES, "accept", 4)
                check(deal, "sql", "accepted_by_sales")
                expect(deal.locator(".rfq-qualification")).not_to_contain_text(note)
                expect(deal.locator(".rfq-coordination")).to_have_attribute("data-step", "draft_quote")
                expect(totals).to_contain_text("1 Lead · 0 MQL · 1 SQL")
                filters.select_option("sql")
                expect(deal).to_be_visible()
                expect(lead).to_be_hidden()
                capture(page, "sql", right)
                refresh.press("Enter")
                check(assign, "sql", "accepted_by_sales")
                expect(assign.locator(".rfq-coordination")).to_have_attribute("data-step", "follow_up")
                expect(office.locator(".rfq-quote")).to_have_count(0)
                expect(summary).to_contain_text("1 Lead · 0 MQL · 1 SQL")
                reviewer, readonly = enter(observer, "reviewer")
                expect(readonly.locator(".rfq-qualification,.desk-qualification")).to_have_count(0)
                reviewer.close()

                # A recheck inside one open card must remove its badges and counts before an inbox refresh.
                stop_consent(api, owner, base, first)
                filters.select_option("lead")
                lead.locator(".rfq-advice > summary").press("Enter")
                expect(lead.locator(".rfq-qualification")).to_have_count(0)
                expect(totals).to_contain_text("0 Lead · 0 MQL · 1 SQL")
                expect(filters).to_have_value("all")

                revoke(api, desk, owner, sales)
                refresh.click()
                check(assign, "review", "verify_acceptance")
                expect(assign.locator(".rfq-coordination")).to_have_attribute("data-step", "follow_up")
                expect(assign.locator(".rfq-coordination")).not_to_contain_text("quyền xử lý")
                choice.select_option("review")
                expect(assign).to_be_visible()
                expect(summary).to_contain_text("0 SQL · 1 cần đối chiếu")
                reload.press("Enter")
                expect(panel).to_contain_text("Tài khoản chưa được giao vai trò")
                expect(panel.locator(".rfq-qualification,.desk-qualification")).to_have_count(0)
                stop_consent(api, owner, base, second)
                refresh.press("Enter")
                expect(office.locator('article[data-quote-blocked="true"]')).to_have_count(2)
                expect(office.locator(".rfq-qualification,.desk-qualification")).to_have_count(0)
                expect(choice.locator('option[value="sql"]')).to_have_count(0)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_consultation(api, workforce, monkeypatch, inspect)
