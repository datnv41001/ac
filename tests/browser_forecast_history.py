"""V2-M06. Read the campaign forecast history without exposing proposed amounts to the team."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from test_channel_editions import workforce as workforce_fixture
from test_rfq_quotes import OWNER, ROUTE, sqlite_quotes
from test_claim_desk import reader
from test_revops import advance_month
from test_revops_forecast import preview, propose, review, save
from test_rfq_aftercare import settle, win

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_forecast_history_for_selected_period_and_late_read(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "forecast-history"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors = [], {}, []

    def capture(page, stage, selector):
        section = page.locator(selector)
        for width, height in ((1440, 900), (820, 1180), (390, 844), (320, 740)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                section.evaluate("e => e.scrollIntoView({block:'center'})")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                for control in section.locator("summary,button:visible,input:visible,select:visible").all():
                    assert control.bounding_box()["height"] >= 44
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
        root = base + "/campaigns/" + plan["campaign_id"]
        desk, report, path = root + "/business-desk", root + "/revops", root + "/revops/forecast"
        admin = reader(api, owner, "admin")
        win(api, owner, sales, base, plan, first)
        target = "#desk-revops .forecast-history"
        history = path + "/history?analysis=true&trend=true&compare_periods=true&month="

        def enter(page, actor, role):
            form = page.locator("#login-form")
            form.get_by_label("Email").fill(actor["email"])
            form.get_by_label("Mật khẩu").fill(actor["password"])
            form.get_by_label("Mật khẩu").press("Enter")
            panel = page.locator("#campaign-role-desk")
            if role is None:
                panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
                expect(panel.locator("#desk-notice")).to_contain_text("chưa được giao vai trò")
                return
            with page.expect_response(lambda r: r.url.endswith(desk + "/" + role + "/inbox")):
                panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
            expect(panel.get_by_label("Vai trò đang làm việc")).to_have_value(role)

        with monkeypatch.context() as clock, local_api() as origin, sync_playwright() as pw:
            # Four real VN month transitions. Authentication keeps the original clock.
            def proposal(amount, basis, decision=None):
                draft = preview(api, root, owner)
                save(api, root, owner, propose(draft, amount, basis), "pending")
                if decision:
                    save(api, root, admin, review(preview(api, root, admin), decision),
                         "approved" if decision == "approve" else "rejected")
                return draft["month"]

            sale = proposal(2_300_000, "contracts", "approve")
            later = advance_month(clock, datetime.now(timezone.utc))
            settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000, occurred_at=later.isoformat())
            refund = proposal(0, "trend", "reject")
            later = advance_month(clock, later)
            settle(api, owner, base, plan, first, "refund", 7, amount_vnd=150_000,
                   reason="Hoàn một phần.", occurred_at=later.isoformat())
            expired = proposal(9_000_000_000_000, "pipeline")
            later = advance_month(clock, later)
            current = proposal(0, "contracts", "approve")
            later = advance_month(clock, later)
            assert later.strftime("%Y-%m") == current

            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                def workspace(actor, role):
                    page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                    if actor is operator:
                        page.on("request", lambda req: errors.append("team requested finance") if report in req.url else None)
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                    enter(page, actor, role)
                    return page

                viewer = workspace(operator, ROUTE)
                expect(viewer.locator("#desk-revops,#desk-forecast")).to_have_count(0)
                team = viewer.locator("#desk-outcomes")
                with viewer.expect_response(lambda r: r.url.endswith(desk + "/" + ROUTE + "/revops")) as team_read:
                    team.locator(":scope > summary").press("Enter")
                assert "opening_forecast" not in team_read.value.json()
                expect(team).to_have_attribute("data-state", "ready")
                expect(team).not_to_contain_text("VND")
                expect(viewer.locator(".forecast-history")).to_have_count(0)
                viewer.locator("#section-trigger").press("Enter")
                expect(viewer.locator("#section-menu")).to_be_visible()
                expect(viewer.locator("#section-menu")).not_to_contain_text("Đối soát doanh thu")
                expect(viewer.locator("#section-menu")).not_to_contain_text("Dự báo doanh thu")
                viewer.close()

                page = workspace(owner, OWNER)
                requests = []
                page.on("request", lambda req: requests.append(req) if history in req.url else None)
                report_box = page.locator("#desk-revops")
                section = page.locator(target)
                top = section.locator(":scope > summary")
                rows = section.locator("tbody tr")
                jump = page.locator("#section-trigger")
                jump.press("Enter")
                menu = page.locator("#section-menu")
                shortcut = menu.get_by_role("button", name="Đối soát doanh thu theo tháng", exact=True)
                expect(shortcut).to_be_visible()
                search = menu.get_by_role("searchbox")
                search.fill("doi soat")
                expect(shortcut).to_be_visible()
                expect(menu.locator("button:visible")).to_have_count(1)
                search.press("Enter")
                expect(report_box.locator(":scope > summary")).to_be_focused()
                expect(report_box).not_to_have_attribute("open", "")
                with page.expect_response(lambda r: r.url.endswith(report)):
                    report_box.locator(":scope > summary").press("Enter")
                expect(report_box).to_have_attribute("data-month", current)
                expect(top).to_be_visible()
                assert not requests

                def read(period, action, stage):
                    start = monotonic()
                    with page.expect_response(lambda r: r.url.endswith(history + period)) as received:
                        action.press("Enter")
                    response = received.value
                    assert response.ok and "no-store" in response.headers["cache-control"]
                    payload = response.json()
                    assert payload["month"] == period
                    expect(section).to_have_attribute("data-state", "ready")
                    timings[stage + "_ms"] = round((monotonic() - start) * 1000)
                    expect(rows).to_have_count(len(payload["months"]))
                    for index, entry in enumerate(payload["months"]):
                        row = rows.nth(index)
                        expect(row).to_have_attribute("data-month", entry["month"])
                        expect(row).to_have_attribute("data-status", entry["status"])
                        for key in ("amount_vnd", "net_vnd", "variance_vnd"):
                            value = entry[key]
                            expected = "—" if value is None else f"{value:,}".replace(",", ".") + " VND"
                            if key == "variance_vnd" and value is not None and value > 0:
                                expected = "+" + expected
                            expect(row.locator(f'[data-value="{key}"] bdi')).to_have_text(expected)
                    return payload["months"]

                def select(period):
                    year, month = period.split("-")
                    report_box.get_by_label("Năm đối soát").select_option(year)
                    report_box.get_by_label("Tháng đối soát").select_option(month)
                    expect(section).to_have_count(0)
                    submit = report_box.get_by_role("button", name="Xem báo cáo", exact=True)
                    with page.expect_response(lambda r: r.url.endswith(report + "?month=" + period)):
                        submit.press("Enter")
                    expect(report_box).to_have_attribute("data-month", period)
                    expect(rows).to_have_count(0)

                page.route("**" + history + current, lambda r: r.fulfill(status=409, json={"detail": "Conflict"}), times=1)
                top.press("Enter")
                expect(section.get_by_role("status")).to_contain_text("Không thể xác minh")
                expect(rows).to_have_count(0)
                top.press("Enter")
                expect(section).to_have_attribute("data-state", "idle")
                def mismatched(route):
                    response = route.fetch()
                    route.fulfill(response=response, json=dict(response.json(), campaign_id="different"))
                page.route("**" + history + current, mismatched, times=1)
                top.press("Enter")
                expect(section.get_by_role("status")).to_contain_text("đúng chiến dịch")
                expect(rows).to_have_count(0)
                top.press("Enter")
                expect(section).to_have_attribute("data-state", "idle")
                page.context.set_offline(True)
                top.press("Enter")
                expect(section).to_have_attribute("data-state", "error")
                expect(section.get_by_role("status")).to_contain_text("Kiểm tra kết nối")
                expect(rows).to_have_count(0)
                page.context.set_offline(False)
                result = read(current, section.get_by_role("button", name="Thử lại"), "retry")
                assert [r["month"] for r in result[:4]] == [current, expired, refund, sale]
                assert [r["status"] for r in result] == [
                    "approved", "expired", "rejected", "approved", "missing", "missing"]
                assert result[0]["amount_vnd"] == 0 and result[0]["variance_vnd"] is None
                assert result[2]["net_vnd"] == -150_000 and result[2]["variance_vnd"] is None
                assert result[3]["variance_vnd"] == -150_000
                expect(rows.first).to_contain_text("Tạm tính")
                expect(rows.nth(1)).to_contain_text("Quá hạn")
                expect(rows.nth(2)).to_contain_text("Từ chối")
                expect(rows.last).to_contain_text("Chưa đề xuất")
                expect(section.get_by_role("table")).to_be_visible()
                expect(top).to_be_focused()
                page.keyboard.press("Tab")
                evidence = rows.first.locator("summary")
                expect(evidence).to_be_focused()
                assert evidence.evaluate("e => parseFloat(getComputedStyle(e).outlineWidth) >= 2")
                page.keyboard.press("Enter")
                expect(rows.first.get_by_text("Hợp đồng", exact=True)).to_be_visible()
                expect(rows.first.get_by_text("Duyệt lúc", exact=False)).to_be_visible()
                evidence.press("Enter")
                capture(page, "history", target)
                page.set_viewport_size({"width": 390, "height": 844})
                original = page.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)")
                page.evaluate("px => document.documentElement.style.fontSize = px + 'px'", original * 2)
                assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                page.evaluate("document.documentElement.style.removeProperty('font-size')")

                # Hold a real response across a period change. The previous table must stay cleared.
                page.set_viewport_size({"width": 1440, "height": 900})
                top.press("Enter")
                expect(rows).to_have_count(0)
                held = []
                page.route("**" + history + current, lambda route: held.append(route), times=1)
                with page.expect_request(lambda req: req.url.endswith(history + current)):
                    top.press("Enter")
                expect(section).to_have_attribute("data-state", "loading")
                late = held[0].fetch()
                assert late.ok and late.json()["month"] == current
                select(sale)
                past = read(sale, top, "historical")
                held[0].fulfill(response=late)
                expect(rows.first).to_have_attribute("data-month", sale)
                expect(section).not_to_contain_text("Tạm tính")
                expect(section).not_to_contain_text("9.000.000.000.000 VND")
                assert past[0] == result[3]
                select("2000-01")
                assert len(read("2000-01", top, "lower_bound")) == 1
                assert requests and all(req.method == "GET" for req in requests)
                page.locator("#desk-campaign").select_option("")
                expect(section).to_have_count(0)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views, "clock_advanced": True, "font_scale": 2,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
