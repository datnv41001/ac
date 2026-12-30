"""Real Chromium navigation for the Agency owner. Capture the first viewport of each available staff screen."""
import json
import os
from pathlib import Path
from time import monotonic
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account, create
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from knowledge_fixtures import accepted


STAFF = set("""
    overview owner knowledge campaigns workforce reviews support support-ops commercial quotes
    contracts billing influence webhooks deliverables operations settings account
""".split())
SIZES = (("desktop", 1440, 900, "light"), ("mobile", 390, 844, "dark"))


def studio(api):
    owner = account(api, "MocStudio")
    base = "/api/tenants/" + owner["tenant"]
    customer = create(api, base + "/clients", owner, {"name": "Xưởng gốm An Nhiên"})
    brand = create(api, base + "/brands", owner, {"client_id": customer["id"], "name": "Gốm An Nhiên"})
    campaign = create(api, base + "/campaigns", owner, {
        "name": "Bộ sưu tập Thu", "brand_id": brand["id"], "objective": "Nhận yêu cầu báo giá từ cửa hàng.",
        "brief": "Giới thiệu bộ ấm trà cho cửa hàng nội thất tại Hà Nội.",
    })
    accepted(api.post(base + "/campaigns/" + campaign["id"] + "/plan", headers=owner["headers"]))
    create(api, base + "/deliverables", owner, {
        "title": "Giới thiệu bộ ấm trà", "campaign_id": campaign["id"], "content": {"draft": "Bản thử nội bộ."},
    })
    return owner


def inspect_navigation(page, label):
    side = page.locator("#workspace-sidebar")
    expect(side).to_be_visible()
    links = side.locator("nav a[data-route]:visible")
    entries = links.evaluate_all("""links => links.map(a => ({
        route: a.dataset.route, name: a.getAttribute('aria-label'), text: a.innerText.trim(),
        height: a.getBoundingClientRect().height, icon: !!a.querySelector('svg.icon')
    }))""")
    routes = [item["route"] for item in entries]
    assert STAFF <= set(routes) and len(set(routes)) == len(routes), (label, routes)
    for entry in entries:
        assert entry["name"] and entry["text"] and entry["icon"] and entry["height"] >= 44, (label, entry)
    audit = contrast(page, "#workspace-sidebar", label)
    assert not audit["failed"] and not audit["unresolved"], audit
    return entries, audit


def visit_all(browser, origin, owner, out, metrics, device, width, height, theme):
    mobile = device == "mobile"
    label = f"{device}-{theme}"
    page = browser.new_page(viewport={"width": width, "height": height}, is_mobile=mobile, has_touch=mobile,
                            color_scheme=theme, locale="vi-VN", timezone_id="Asia/Ho_Chi_Minh", reduced_motion="reduce")
    errors, unexpected = [], []
    page.on("pageerror", lambda error: errors.append(error.name))

    def observe(response):
        path = urlsplit(response.url).path
        if path.startswith("/api/") and response.status >= 400:
            errors.append(f"API {response.status}")

    try:
        page.goto(origin + "/?workspace=" + owner["tenant"] + "#/overview")
        page.on("response", observe)
        form = page.locator("#login-form")
        form.get_by_label("Email").fill(owner["email"])
        form.get_by_label("Mật khẩu").fill(owner["password"])
        form.get_by_label("Mật khẩu").press("Enter")
        expect(page.locator("body")).to_have_attribute("data-access", "staff")
        expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true", timeout=20000)
        expect(page.locator("#command-campaign-count")).to_have_text("1")
        expect(page.locator("#auth")).to_be_hidden()
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        page.on("request", lambda req: unexpected.append(req.method) if req.method not in ("GET", "HEAD") else None)
        toggle = page.locator("#menu-toggle")
        side = page.locator("#workspace-sidebar")
        if mobile:
            toggle.tap()
            expect(toggle).to_have_attribute("aria-expanded", "true")
        entries, nav = inspect_navigation(page, label)
        metrics["navigation"][label] = dict(routes=[item["route"] for item in entries],
                                             minimum_height=min(item["height"] for item in entries),
                                             minimum_ratio=nav["minimum_ratio"], checked=nav["checked"])
        for entry in entries:
            route, name = entry["route"], entry["name"]
            started = monotonic()
            if mobile and toggle.get_attribute("aria-expanded") != "true":
                toggle.tap()
            link = side.locator(f'a[data-route="{route}"]')
            expect(link).to_be_visible()
            if mobile:
                link.tap()
                expect(toggle).to_have_attribute("aria-expanded", "false")
                expect(side).to_be_hidden()
            else:
                link.click()
            expect(side.locator('a[aria-current="page"]')).to_have_count(1)
            expect(link).to_have_attribute("aria-current", "page")
            expect(page.locator("body")).to_have_attribute("data-screen", route)
            expect(page).to_have_title(name + " · AMC")
            assert urlsplit(page.url).fragment.split("?")[0] == "/" + route
            selector = f'[data-screen="{route}"]:not(body):visible :is(h1,h2,h3):visible'
            if route == "account":
                selector = "#entry-title"
            heading = page.locator(selector).first
            expect(heading).to_be_visible()
            if route == "owner":
                expect(page.locator("#owner-overview")).not_to_have_attribute("aria-busy", "true")
                expect(page.locator("#owner-overview")).not_to_contain_text("Chưa tải được")
            if route == "overview":
                expect(page.locator("#command-center")).not_to_have_attribute("aria-busy", "true")
            layout = page.evaluate("""async () => {
              await document.fonts.ready;
              await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
              const html = document.documentElement, style = getComputedStyle(html);
              const tokens = ['canvas','paper','ink','muted','accent','focus','border','amc-control'];
              const palette = Object.fromEntries(tokens.map(t => [t, style.getPropertyValue('--'+t).trim()]));
              const surfaces = [...document.querySelectorAll('[data-screen]:not(body)')];
              const active = [...new Set(surfaces.filter(s => s.getClientRects().length).map(s => s.dataset.screen))];
              return {palette, active, width: innerWidth, overflow: html.scrollWidth - html.clientWidth};
            }""")
            assert layout["active"] == [route], (label, route, layout)
            palette = layout["palette"]
            assert all(palette.values()) and palette == metrics["palette"].setdefault(theme, palette)
            assert layout["width"] == width and layout["overflow"] <= 1, (label, route, layout)
            assert heading.inner_text().strip() and not no_motion(page), (label, route)
            assert not errors and not unexpected, (label, route, errors, unexpected)
            jump = page.locator("#section-trigger")
            if route in ("campaigns", "commercial", "knowledge"):
                expect(jump).to_be_visible()
                jump.tap() if mobile else jump.press("Enter")
                choices = page.locator("#section-menu button")
                expect(choices.first).to_be_visible()
                assert choices.count() >= 1
                if route == "campaigns":
                    search = page.locator("#section-menu").get_by_role("searchbox", name="Tìm mục trong trang")
                    expect(search).to_be_visible()
                    if not mobile:
                        expect(search).to_be_focused()
                    expect(search).to_have_value("")
                    search.fill("không có tên mục này")
                    expect(page.locator("#section-menu button:visible")).to_have_count(0)
                    expect(page.locator("#section-menu [role=status]")).to_have_text("Không tìm thấy mục.")
                    search.press("Escape")
                    expect(page.locator("#section-menu")).to_be_hidden()
                    expect(jump).to_be_focused()
                    jump.tap() if mobile else jump.press("Enter")
                    expect(search).to_have_value("")
                    search.fill(" DOI  THU ")
                    result = page.locator("#section-menu button:visible")
                    expect(result).to_have_count(1)
                    expect(result).to_have_text("Giá đối thủ")
                    assert not page.evaluate("location.href.includes('DOI')")
                    result.tap() if mobile else search.press("Enter")
                    expect(page.locator("#rival-title")).to_be_focused()
                    expect(page.locator("#section-menu")).to_be_hidden()
                    jump.tap() if mobile else jump.press("Enter")
                    expect(search).to_have_value("")
                if mobile:
                    choices.first.tap()
                else:
                    choices.first.press("Enter")
                expect(page.locator("#section-menu")).to_be_hidden()
                assert page.evaluate("document.activeElement.matches('h2,h3,summary')")
                page.evaluate("window.scrollTo(0, 0)")
            else:
                expect(jump).to_be_hidden()
            filename = f"{label}-{route}.png"
            metrics["views"].append(dict(device=device, theme=theme, width=width, height=height, route=route,
                                         heading=heading.inner_text().strip(), overflow=layout["overflow"],
                                         elapsed_ms=round((monotonic() - started) * 1000), screenshot=filename))
            page.screenshot(path=out / filename, animations="disabled")
        assert not errors and not unexpected, (label, errors, unexpected)
    finally:
        page.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_agency_owner_can_navigate_all_staff_screens(api, tmp_path):
    owner = studio(api)
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "screens"
    out.mkdir(parents=True, exist_ok=True)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        metrics = dict(browser=browser.version, database="SQLite", synthetic=True, role="owner",
                       navigation={}, palette={}, views=[])
        try:
            for dimensions in SIZES:
                visit_all(browser, origin, owner, out, metrics, *dimensions)
            desktop, mobile = metrics["navigation"].values()
            assert desktop["routes"] == mobile["routes"]
            assert metrics["palette"]["light"]["canvas"] != metrics["palette"]["dark"]["canvas"]
            assert len(metrics["views"]) == 2 * len(desktop["routes"])
            (out / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        finally:
            browser.close()
