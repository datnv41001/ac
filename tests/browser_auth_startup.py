"""Sensitive controls stay disabled until the JavaScript submit handlers are installed."""
import os
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_delivery import register_and_login


def test_authentication_waits_for_handlers_and_can_register_afterwards(client, tmp_path):  # noqa: F811
    output = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "auth"
    output.mkdir(parents=True, exist_ok=True)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(reduced_motion="reduce")
            page.route("**/static/app.js", lambda route: route.abort())
            page.goto(origin)
            controls = page.locator('form:has(input[type=password])')
            assert controls.count() == 4
            for form in controls.all():
                expect(form).to_have_attribute("method", "post", timeout=1000)
                for control in form.locator("input, button").all():
                    expect(control).to_be_disabled()
            page.unroute("**/static/app.js")
            page.reload()
            for width in (1440, 820, 390):
                page.set_viewport_size({"width": width, "height": 900})
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    expect(page.locator("#login-form button")).to_be_enabled()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    page.locator("#auth").screenshot(path=output / f"{width}-{theme}.png", animations="disabled")
            register_and_login(page, f"startup-{uuid4().hex}@example.com")
            expect(page.locator("#verify-form")).to_be_visible()
            assert "?" not in page.url
        finally:
            browser.close()
