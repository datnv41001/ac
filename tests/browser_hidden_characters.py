"""The reviewer sees where a character nobody can see stands, next to the claim it was hiding."""
import os

from playwright.sync_api import expect, sync_playwright
import pytest

from knowledge_fixtures import accepted
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from test_text_hygiene import WAYS, made


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 390])
def test_the_reviewer_reads_the_warning_and_the_place(api, agency, width):
    owner = agency[0]
    path, _ = made(api, agency, WAYS["zero width space"], title="Bộ ly <b>sứ</b>")
    accepted(api.post(path + "/submit", headers=owner["headers"]))
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page, faults = browser.new_page(viewport={"width": width, "height": 844}), []
            page.on("pageerror", lambda error: faults.append(str(error)))
            page.goto(f"{origin}/?workspace={owner['tenant']}#/reviews")
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(owner["email"])
            login.get_by_label("Mật khẩu").fill(owner["password"])
            login.get_by_role("button").click()
            page.get_by_role("button", name="Bộ ly <b>sứ</b>").click()
            note = page.get_by_text("Có 1 ký tự ẩn trong Nội dung")
            expect(note).to_have_text("Có 1 ký tự ẩn trong Nội dung, vị trí 13 sau «Đây là ly tố» (ZERO WIDTH SPACE). Hãy xóa hoặc gõ lại chỗ này.")
            expect(page.get_by_text("Cần bổ sung bằng chứng · Nội dung")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth") and faults == []
        finally:
            browser.close()
