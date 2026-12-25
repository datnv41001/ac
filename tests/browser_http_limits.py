"""A person who pastes far too much reads a clear Vietnamese sentence, and a reload fetches only the screen file a release changed.

The rest of the screen is untouched: the sentence appears in the notice every form already uses."""
import os
import shutil

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account
from app import http_limits
from app.main import screen_files
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_webhooks import enter

NOTICE = "Nội dung gửi lên quá lớn nên hệ thống không nhận. Hãy rút ngắn hoặc chia nhỏ rồi gửi lại."


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_too_large_a_text_is_explained_and_a_release_reaches_an_open_browser(api, tmp_path, monkeypatch):
    owner = account(api, "LargeText")
    release = tmp_path / "static"
    shutil.copytree(screen_files.directory, release)
    monkeypatch.setattr(screen_files, "all_directories", [release])
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(origin + "/?workspace=" + owner["tenant"])
            enter(page, owner)
            expect(page.locator("#login-form")).to_be_hidden(timeout=20000)
            for width, height, scheme in ((1440, 900, "light"), (820, 1000, "dark"), (390, 844, "light")):
                page.set_viewport_size({"width": width, "height": height})
                page.emulate_media(color_scheme=scheme)
                # Forms call the same api(); the sector field has no maxlength of its own.
                page.evaluate("""size => { const form = document.getElementById('client-form'); form.elements.name.value = 'Xưởng gốm';
                    form.elements.sector.value = 'g'.repeat(size); document.getElementById('notice').textContent = ''; form.requestSubmit(); }""", http_limits.MAX_BODY)
                expect(page.locator("#notice")).to_have_text(NOTICE, timeout=20000)
                expect(page.locator("#notice")).to_have_class("error")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, scheme)
            assert api.get(f"/api/tenants/{owner['tenant']}/clients", headers=owner["headers"]).json() == []

            # A release changes one script. The browser keeps the others: a small 304 each, no second transfer.
            script = release / "theme.js"
            script.write_bytes(script.read_bytes() + b"\nwindow.releasedToday = true;\n")
            page.reload()
            page.wait_for_function("() => window.releasedToday === true")
            files = dict(page.evaluate("""() => performance.getEntriesByType('resource').filter(e => new URL(e.name).pathname.startsWith('/static/'))
                .map(e => [new URL(e.name).pathname, e.transferSize])"""))
            # transferSize: 0 when a file is used without asking the server, 300 for an answer without a body, more when the file was sent.
            assert len(files) > 20 and files.pop("/static/theme.js") > 300 and set(files.values()) == {300}, files
        finally:
            browser.close()
