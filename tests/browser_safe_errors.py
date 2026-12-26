"""AD-15 on the screen: a refused form still says which field to look at, the answer does not carry what was typed, and the API page
of the operator asks nobody else for anything. Run by pytest, headless Chromium against the app on a port of its own."""
import os
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account
from app import api_reference
from app.main import app
from test_redaction import served  # noqa: F401  (a fixture)

TYPED = "Gốm sứ, hỏi chị Lan 0912 345 678 hoặc lan@khach.example. " * 4
SIZES = pytest.mark.parametrize("width, height, scheme", [(1440, 900, "light"), (820, 1100, "dark"), (390, 844, "light")])


@SIZES
def test_a_refused_form_names_the_field_and_keeps_what_was_typed(served, width, height, scheme):  # noqa: F811
    owner = account(served.api, "XuongGom")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        page = browser.new_page(viewport={"width": width, "height": height}, locale="vi-VN", color_scheme=scheme)
        page.goto(str(served.api.base_url) + "?workspace=" + owner["tenant"] + "#/settings")
        form = page.locator("#login-form")
        form.get_by_label("Email").fill(owner["email"])
        form.get_by_label("Mật khẩu").fill(owner["password"])
        form.get_by_role("button").click()
        client = page.locator("#client-form")
        client.get_by_label("Tên khách hàng").fill("Xưởng gốm")
        client.get_by_label("Lĩnh vực").fill(TYPED)
        with page.expect_response(lambda answer: answer.url.endswith("/clients") and answer.request.method == "POST") as answered:
            client.get_by_label("Lĩnh vực").press("Enter")
        assert answered.value.status == 422
        told = answered.value.text()
        assert "sector" in told and "160" in told and not any(part in told for part in ("Lan", "0912", "khach.example"))
        expect(page.locator("#notice")).to_have_text("Kiểm tra trường Lĩnh vực rồi thử lại.")
        expect(page.locator("#notice")).to_be_in_viewport()
        expect(client.get_by_label("Lĩnh vực")).to_have_value(TYPED)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        browser.close()


@SIZES
def test_the_api_page_of_the_operator_works_alone(served, monkeypatch, width, height, scheme):  # noqa: F811
    monkeypatch.setenv("AMC_API_REFERENCE", "on")
    before = list(app.router.routes)
    api_reference.install(app)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            page = browser.new_page(viewport={"width": width, "height": height}, locale="vi-VN", color_scheme=scheme)
            asked, refused = [], []
            page.on("request", lambda request: asked.append(request.url))
            page.on("console", lambda message: refused.append(message.text) if message.type == "error" and "favicon" not in message.location["url"] else None)
            page.goto(str(served.api.base_url) + "/docs")
            expect(page.get_by_role("heading", name="Tài liệu API")).to_be_visible()
            route = page.locator("details").filter(has=page.locator("summary code", has_text="/api/tenants/{tenant_id}/clients")).filter(has_text="ClientIn").first
            route.locator("summary").focus()
            page.keyboard.press("Enter")
            expect(route.get_by_role("link", name="ClientIn")).to_be_visible()
            route.get_by_role("link", name="ClientIn").press("Enter")
            expect(page.locator("#ClientIn")).to_be_in_viewport()
            expect(page.locator("#ClientIn")).to_contain_text("name: string, bắt buộc")
            assert route.locator("summary").bounding_box()["height"] >= 44
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert {urlsplit(url).hostname for url in asked} == {"127.0.0.1"} and refused == []
            browser.close()
    finally:
        app.router.routes[:] = before
