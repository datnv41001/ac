"""MS178. One authenticated workspace from the command center to the finance report."""
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from knowledge_fixtures import accepted
from test_channel_editions import workforce as workforce_fixture
from test_rfq_aftercare import lose, settle, win
from test_rfq_quotes import OWNER, sqlite_quotes


workforce = workforce_fixture
SIZES = ((1440, 900), (820, 1180), (390, 844), (320, 740))


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_workspace_palette_and_financial_review_by_keyboard(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "amc-workspace"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, palette, errors = [], {}, {}, []

    def capture(page, stage, selector):
        section = page.locator(selector)
        for width, height in SIZES:
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                if stage == "overview":
                    page.evaluate("scrollTo(0,0)")
                else:
                    section.evaluate("e => e.scrollIntoView({block:'start'})")
                page.evaluate("()=>document.fonts.ready.then(()=>new Promise(resolve=>requestAnimationFrame(()=>resolve(true))))")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                colors = page.evaluate("""() => {
                  const css = getComputedStyle(document.documentElement);
                  const names = ['canvas','paper','hero','ink','muted','accent','signal','focus','sidebar'];
                  return Object.fromEntries(names.map(k => [k, css.getPropertyValue('--'+k).trim()]));
                }""")
                assert all(colors.values()) and colors == palette.setdefault(theme, colors)
                label = f"{stage}-{width}-{theme}"
                sources = [selector]
                if width == 1440:
                    sources.append("#workspace-sidebar")
                audits = [contrast(page, root, label) for root in sources]
                for audit in audits:
                    assert not audit["failed"] and not audit["unresolved"], audit
                assert not no_motion(page)
                views.append(dict(stage=stage, width=width, height=height, theme=theme,
                                  checked=sum(item["checked"] for item in audits),
                                  minimum_ratio=min(item["minimum_ratio"] for item in audits), surfaces=sources))
                # Save an actual viewport, including navigation and adjacent workspace context.
                page.screenshot(path=out / f"{label}.png", animations="disabled")

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        cid = plan["campaign_id"]
        root = base + "/campaigns/" + cid
        win(api, owner, sales, base, plan, first)
        settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000)
        lose(api, sales, base, plan, second, "Khách cần thay đổi thời điểm đặt hàng.")
        campaigns = accepted(api.get(base + "/campaigns", headers=owner["headers"]))
        selected = next(c for c in campaigns if c["id"] == cid)

        with local_api() as origin, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="vi-VN",
                                        timezone_id="Asia/Ho_Chi_Minh", reduced_motion="reduce")
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/overview")
                form = page.locator("#login-form")
                form.get_by_label("Email").fill(owner["email"])
                form.get_by_label("Mật khẩu").fill(owner["password"])
                start = monotonic()
                form.get_by_label("Mật khẩu").press("Enter")
                dashboard = page.locator("#command-center")
                expect(dashboard).to_be_visible()
                expect(page.locator("#command-campaign-count")).to_have_text(str(len(campaigns)))
                chooser = page.locator("#command-campaign")
                chooser.select_option(cid)
                expect(chooser).to_have_value(cid)
                expect(page.locator("#command-objective")).to_have_text(selected["objective"])
                expect(dashboard).not_to_have_attribute("aria-busy", "true")
                expect(page.locator("#command-status")).to_have_text("")
                timings["login_to_overview_ms"] = round((monotonic() - start) * 1000)
                page.locator("#command-refresh").focus()
                page.keyboard.press("Tab")
                expect(chooser).to_be_focused()
                assert chooser.evaluate("e => e.matches(':focus-visible') && parseFloat(getComputedStyle(e).outlineWidth) >= 2")
                assert chooser.bounding_box()["height"] >= 44
                capture(page, "overview", "#command-center")

                # The last viewport has the compact menu. Walk the real drawer to the campaigns screen.
                toggle = page.locator("#menu-toggle")
                toggle.press("Enter")
                expect(toggle).to_have_attribute("aria-expanded", "true")
                side = page.locator("#workspace-sidebar")
                link = side.locator('[data-route="campaigns"]')
                for _ in range(24):
                    if link.evaluate("el => document.activeElement === el"):
                        break
                    page.keyboard.press("Tab")
                expect(link).to_be_focused()
                page.keyboard.press("Enter")
                expect(toggle).to_have_attribute("aria-expanded", "false")
                expect(dashboard).to_be_hidden()
                desk = page.locator("#campaign-role-desk")
                expect(desk).to_be_visible()
                with page.expect_response(lambda r: r.url.endswith(root + "/business-desk/" + OWNER + "/inbox")) as inbox:
                    desk.get_by_label("Chiến dịch bàn giao").select_option(cid)
                assert inbox.value.ok
                expect(desk.get_by_label("Vai trò đang làm việc")).to_have_value(OWNER)
                report = desk.locator("#desk-revops")
                header = report.locator(":scope > summary")
                start = monotonic()
                with page.expect_response(lambda r: r.url.endswith(root + "/revops")) as read:
                    header.press("Enter")
                assert read.value.ok and read.value.request.method == "GET"
                data = read.value.json()
                assert data["campaign_id"] == cid and data["synthetic"]
                assert data["figures"]["net_vnd"] == 2_150_000 and data["win_rate"] == 0.5
                expect(report).to_have_attribute("data-month", data["month"])
                expect(report).to_have_attribute("data-state", "ready")
                expect(report.locator('[data-metric="net_vnd"] dd span')).to_have_text("2.150.000 VND")
                expect(report.locator('[data-metric="win_rate"] dd span')).to_have_text("50%")
                timings["finance_open_ms"] = round((monotonic() - start) * 1000)
                expect(header).to_be_focused()
                page.keyboard.press("Tab")
                year = report.get_by_label("Năm đối soát")
                expect(year).to_be_focused()
                page.keyboard.press("Tab")
                expect(report.get_by_label("Tháng đối soát")).to_be_focused()
                page.keyboard.press("Tab")
                button = report.get_by_role("button", name="Xem báo cáo", exact=True)
                expect(button).to_be_focused()
                assert button.evaluate("e => e.matches(':focus-visible') && parseFloat(getComputedStyle(e).outlineWidth) >= 2")
                assert button.bounding_box()["height"] >= 44
                capture(page, "finance", "#desk-revops")
                assert palette["light"]["canvas"] != palette["dark"]["canvas"]
                assert palette["light"]["ink"] != palette["dark"]["ink"]
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite", "palette": palette,
                    "timings": timings, "views": views, "keyboard": ["campaign", "drawer", "report", "period"],
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
