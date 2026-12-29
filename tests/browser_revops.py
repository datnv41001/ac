"""V2-W06. Two campaign approver reports, a cross-month refund and an empty period in Chromium."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from app.knowledge_store import Store
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from test_channel_editions import workforce as workforce_fixture
from test_claim_desk import reader
from test_revops import advance_month
from test_rfq_aftercare import lose, settle, win
from test_rfq_quotes import OWNER, ROUTE, sqlite_quotes


workforce = workforce_fixture
PANEL = "#desk-revops"


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_revops_reconciles_two_months_and_respects_campaign_access(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "revops"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors = [], {}, []

    def capture(page, stage):
        panel = page.locator(PANEL)
        for width, height in ((1440, 900), (820, 1180), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                panel.evaluate("e => e.scrollIntoView({block:'center'})")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert panel.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                label = f"{stage}-{width}-{theme}"
                audit = contrast(page, PANEL, label)
                assert not audit["failed"] and not audit["unresolved"], audit
                assert not no_motion(page)
                views.append(dict(stage=stage, width=width, height=height, theme=theme,
                                  checked=audit["checked"], minimum_ratio=audit["minimum_ratio"]))
                panel.screenshot(path=out / f"{label}.png", animations="disabled")

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        unassigned = reader(api, owner, "viewer")
        root = base + "/campaigns/" + plan["campaign_id"]
        report = root + "/revops"
        won = win(api, owner, sales, base, plan, first)
        settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000)
        reason = "Khách cần thêm thời gian."
        lose(api, sales, base, plan, second, reason)
        this_month = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=7)))
        sale_month = this_month.strftime("%Y-%m")
        empty_month = (this_month.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")

        def enter(page, actor, role):
            page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
            form = page.locator("#login-form")
            form.get_by_label("Email").fill(actor["email"])
            form.get_by_label("Mật khẩu").fill(actor["password"])
            form.get_by_label("Mật khẩu").press("Enter")
            panel = page.locator("#campaign-role-desk")
            if role is None:
                panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
                expect(panel.locator("#desk-notice")).to_contain_text("chưa được giao vai trò")
                return
            with page.expect_response(lambda r: r.url.endswith(root + "/business-desk/" + role + "/inbox")):
                panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
            expect(panel.get_by_label("Vai trò đang làm việc")).to_have_value(role)

        def check(label, value):
            expect(box.locator(f'[data-metric="{label}"] dd span')).to_have_text(value)

        def read(month, stage, mode):
            if mode != "open":
                year, number = month.split("-")
                box.get_by_label("Năm đối soát").select_option(year)
                box.get_by_label("Tháng đối soát").select_option(number)
                expect(box.locator("[data-metric]")).to_have_count(0)
            started = monotonic()
            with manager.expect_response(lambda r: report in r.url) as received:
                if mode == "open":
                    summary.press("Enter")
                    expect(summary).to_be_focused()
                elif mode == "touch":
                    submit.tap()
                else:
                    submit.click()
            response = received.value
            assert response.ok and response.request.method == "GET"
            data = response.json()
            assert data["month"] == month and data["campaign_id"] == plan["campaign_id"]
            expect(box).to_have_attribute("data-month", month)
            expect(box).to_have_attribute("data-state", "ready")
            expect(box.get_by_label("Năm đối soát")).to_have_value(month[:4])
            expect(box.get_by_label("Tháng đối soát")).to_have_value(month[-2:])
            for sensitive in (first["entity_id"], won["opportunity"]["order_id"], reason):
                expect(box).not_to_contain_text(sensitive)
            timings[stage + "_ms"] = round((monotonic() - started) * 1000)
            return data

        # Shift only the synthetic journal clock. The browser reads the real API with no mocked responses.
        with monkeypatch.context() as clock, local_api() as origin, sync_playwright() as pw:
            later = advance_month(clock, this_month)
            refund_month = later.strftime("%Y-%m")
            settle(api, owner, base, plan, first, "refund", 7, amount_vnd=150_000, reason="Hoàn một phần.",
                   occurred_at=later.isoformat())
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                requests = []
                manager = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                manager.on("pageerror", lambda error: errors.append(str(error)))
                manager.on("request", lambda req: requests.append(req.url) if report in req.url else None)
                enter(manager, owner, OWNER)
                box = manager.locator(PANEL)
                summary = box.locator(":scope > summary")
                expect(summary).to_contain_text("Đối soát doanh thu")
                assert not requests
                submit = box.get_by_role("button", name="Xem báo cáo", exact=True)
                skip = manager.locator(".skip-link")
                skip.focus()
                expect(skip).to_be_focused()
                expect(skip).to_have_css("clip-path", "none")
                expect(skip).to_be_in_viewport()
                running = read(refund_month, "open", "open")
                expect(skip).to_have_css("clip-path", "inset(50%)")
                assert running["forecast"]["forecast_vnd"] == 2_150_000 and running["closed"] == 0
                check("win_rate", "—")
                check("refunds_vnd", "150.000 VND")
                check("net_vnd", "-150.000 VND")
                check("unattributed_entries", "1")
                check("forecast_vnd", "2.150.000 VND")
                check("variance_vnd", "-2.300.000 VND")
                assert submit.bounding_box()["height"] >= 44
                capture(manager, "refund")
                sale = read(sale_month, "previous", "touch")
                assert sale["status"] == "ended" and sale["win_rate"] == 0.5
                check("win_rate", "50%")
                check("net_vnd", "2.150.000 VND")
                check("unattributed_vnd", "2.150.000 VND")
                check("unattributed_entries", "1")
                expect(box).to_contain_text("1 thắng · 1 thua")
                capture(manager, "sale")
                manager.set_viewport_size({"width": 1440, "height": 900})
                empty = read(empty_month, "empty", "mouse")
                assert empty["figures"]["net_vnd"] is None and empty["win_rate"] is None
                check("net_vnd", "—")
                check("win_rate", "—")
                check("unattributed_entries", "0")
                capture(manager, "empty")
                manager.set_viewport_size({"width": 320, "height": 740})
                assert manager.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

                # Network loss clears the old numbers. Retry keeps the selection and never performs a write.
                manager.context.set_offline(True)
                submit.press("Enter")
                expect(box).to_have_attribute("data-state", "error")
                expect(box.locator("[data-metric]")).to_have_count(0)
                manager.context.set_offline(False)
                submit.press("Enter")
                expect(box).to_have_attribute("data-month", empty_month)
                expect(box).to_have_attribute("data-state", "ready")
                viewer = browser.new_page()
                forbidden = []
                viewer.on("pageerror", lambda error: errors.append(str(error)))
                viewer.on("request", lambda req: forbidden.append(req.url) if report in req.url else None)
                enter(viewer, operator, ROUTE)
                expect(viewer.locator(PANEL)).to_have_count(0)
                outcomes = viewer.locator("#desk-outcomes")
                heading = outcomes.locator(":scope > summary")
                expect(heading).to_have_text("Kết quả cơ hội")
                with viewer.expect_response(lambda r: r.url.endswith(root + "/business-desk/" + ROUTE + "/revops")) as first_read:
                    heading.press("Enter")
                assert first_read.value.ok
                expect(outcomes).to_have_attribute("data-month", refund_month)
                year, number = sale_month.split("-")
                outcomes.get_by_label("Năm đối soát").select_option(year)
                outcomes.get_by_label("Tháng đối soát").select_option(number)
                outcomes.get_by_role("button", name="Xem báo cáo", exact=True).click()
                expect(outcomes).to_have_attribute("data-month", sale_month)
                expect(outcomes).to_contain_text("1 thắng · 1 thua")
                expect(outcomes).to_contain_text("50%")
                expect(outcomes).not_to_contain_text("VND")
                expect(outcomes.locator('[data-metric="net_vnd"]')).to_have_count(0)

                outsider = browser.new_page()
                outsider.on("request", lambda req: forbidden.append(req.url) if "/revops" in req.url else None)
                enter(outsider, unassigned, None)
                expect(outsider.locator("#desk-revops,#desk-outcomes")).to_have_count(0)
                # A report left open across New Year keeps the chosen historical month.
                # January becomes selectable from the server clock, even before midnight UTC.
                january = later.replace(year=later.year + 1, month=1, day=1)
                clock.setattr(Store, "now", lambda self: january.astimezone(timezone.utc))
                with manager.expect_response(lambda r: r.url.endswith(report + "?month=" + empty_month)):
                    submit.press("Enter")
                years = box.get_by_label("Năm đối soát")
                months = box.get_by_label("Tháng đối soát")
                expect(years.locator("option").first).to_have_attribute("value", str(january.year))
                expect(years).to_have_value(empty_month[:4])
                expect(months).to_have_value(empty_month[-2:])
                years.select_option(str(january.year))
                expect(months.locator('[value="01"]')).to_be_enabled()
                expect(months.locator('[value="02"]')).to_be_disabled()
                read(january.strftime("%Y-%m"), "rollover", "touch")
                manager.locator("#desk-campaign").select_option("")
                expect(box).to_have_count(0)
                assert not forbidden and not errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite", "clock_advanced": True,
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
