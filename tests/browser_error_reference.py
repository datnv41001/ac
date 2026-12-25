"""The person whose request fails sees one plain sentence with the reference, and support finds that reference in the log.
Run by pytest, headless Chromium against the app on a port of its own: python -m pytest tests/browser_error_reference.py"""
import os
import re

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account, create
from app import business_workspace, main
from test_redaction import logged, served  # noqa: F401  (served is a fixture)

NAME = "Nguyễn Thị Ngọc Lan 0912 345 678"


@pytest.mark.parametrize("width, height, scheme", [(1440, 900, "light"), (820, 1100, "dark"), (390, 844, "light")])
def test_the_screen_gives_a_reference_that_the_log_holds(served, monkeypatch, width, height, scheme):  # noqa: F811
    owner = account(served.api, "XuongGom")

    def audit(*args, **kwargs):
        raise RuntimeError("cannot record " + NAME)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        page = browser.new_page(viewport={"width": width, "height": height}, locale="vi-VN", color_scheme=scheme)
        page.goto(str(served.api.base_url) + "?workspace=" + owner["tenant"] + "#/settings")
        form = page.locator("#login-form")
        form.get_by_label("Email").fill(owner["email"])
        form.get_by_label("Mật khẩu").fill(owner["password"])
        form.get_by_role("button").click()
        client = page.locator("#client-form")
        expect(client).to_be_visible()
        client.get_by_label("Tên khách hàng").fill(NAME)
        monkeypatch.setattr(main, "audit", audit)
        client.get_by_label("Tên khách hàng").press("Enter")
        notice = page.locator("#notice")
        expect(notice).to_contain_text("Hệ thống gặp lỗi ngoài dự kiến. Hãy gửi mã ")
        expect(notice).to_be_in_viewport()
        text = notice.inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        # What the person typed is still in the form, so nothing has to be written again.
        expect(client.get_by_label("Tên khách hàng")).to_have_value(NAME)
        browser.close()
    reference = re.search(r"[A-Z2-9]{4}-[A-Z2-9]{4}", text)[0]
    log = logged(served, "Exception in ASGI application")
    assert f"reference={reference} endpoint=app.main.create_client" in log
    assert NAME not in log and "0912" not in log and NAME not in text


@pytest.mark.parametrize("screen, place, name", [("knowledge", business_workspace, "completion"), ("overview", main, "visible")])
def test_a_screen_with_words_of_its_own_for_a_failure_shows_the_reference_too(served, monkeypatch, screen, place, name):  # noqa: F811
    """These screens answer a failed load with a general sentence; without the reference support has nothing to look for."""
    owner = account(served.api, "XuongGom")
    base = f"/api/tenants/{owner['tenant']}"
    client = create(served.api, base + "/clients", owner, {"name": "Xưởng gốm"})["id"]
    create(served.api, base + "/brands", owner, {"client_id": client, "name": "Gốm sen"})

    def broken(*args, **kwargs):
        raise RuntimeError("cannot read " + NAME)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        page = browser.new_page(viewport={"width": 390, "height": 844}, locale="vi-VN")
        page.goto(str(served.api.base_url) + "?workspace=" + owner["tenant"] + "#/" + screen)
        form = page.locator("#login-form")
        form.get_by_label("Email").fill(owner["email"])
        form.get_by_label("Mật khẩu").fill(owner["password"])
        if screen == "overview":
            form.get_by_role("button").click()
            expect(page.locator("#command-refresh")).to_be_enabled()
            page.wait_for_load_state("networkidle")
        monkeypatch.setattr(place, name, broken)
        (page.locator("#command-refresh") if screen == "overview" else form.get_by_role("button")).click()
        notice = page.locator("#notice")
        expect(notice).to_contain_text("Hãy gửi mã ")
        page.wait_for_load_state("networkidle")
        text = notice.inner_text()
        browser.close()
    reference = re.search(r"[A-Z2-9]{4}-[A-Z2-9]{4}", text)[0]
    assert f"reference={reference} " in logged(served, f"reference={reference} ")
