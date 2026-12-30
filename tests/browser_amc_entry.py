"""Guest shell brand, reflow and keyboard entry. Never capture real login data."""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion


def test_account_entry_access_and_brand(client, tmp_path):  # noqa: F811
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "entry"
    out.mkdir(parents=True, exist_ok=True)
    views, errors = [], []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(reduced_motion="reduce", viewport={"width": 1240, "height": 800})
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin)
            expect(page.locator("#jump-login")).to_be_enabled()
            expect(page).to_have_title("AMC | AI Marketing & Sales Company")
            expect(page.locator("#auth h1")).to_have_text("Từ chiến dịch đến doanh thu")
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme)
                for width in (1440, 820, 390, 320):
                    page.set_viewport_size({"width": width, "height": 900})
                    page.evaluate("window.scrollTo(0, 0)")
                    expect(page.locator("#workspace-sidebar")).to_be_hidden()
                    page.screenshot(path=out / f"entry-{width}-{theme}.png", full_page=True, animations="disabled")
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    expect(page.locator("#register-form")).to_be_hidden()
                    intro = page.locator(".entry-intro").bounding_box()
                    grid = page.locator(".auth-grid").bounding_box()
                    if width > 768:
                        assert intro["x"] + intro["width"] <= grid["x"] + 1
                    else:
                        assert abs(intro["width"] - grid["width"]) < 1
                    heights = page.locator("#auth input:visible,#auth button:visible").evaluate_all(
                        "els=>els.map(el=>el.getBoundingClientRect().height)")
                    assert len(heights) == 4 and min(heights) >= 44
                    check = contrast(page, "#auth", f"{width}-{theme}")
                    assert not check["failed"] and not check["unresolved"], check
                    views.append(dict(width=width, theme=theme, smallest_height=min(heights), **check))
                    assert not no_motion(page)
                    page.locator("#jump-register").focus()
                    page.keyboard.press("Enter")
                    expect(page.locator("#register-form input[type=email]")).to_be_focused()
                    expect(page.locator("#login-form")).to_be_hidden()
                    check = contrast(page, "#auth", f"register-{width}-{theme}")
                    assert not check["failed"] and not check["unresolved"], check
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    assert page.locator("#auth input:visible,#auth button:visible").evaluate_all(
                        "els=>els.length===4 && els.every(el=>el.getBoundingClientRect().height>=44)")
                    page.locator("#jump-login").click()
            page.locator("#jump-register").click()
            page.locator("#jump-login").focus()
            page.keyboard.press("Enter")
            email = page.locator("#login-form input[type=email]")
            expect(email).to_be_focused()
            expect(email).to_be_in_viewport()
            assert email.evaluate("el=>getComputedStyle(el).outlineStyle!=='none'")
            page.keyboard.press("Tab")
            expect(page.locator("#login-form input[type=password]")).to_be_focused()
            page.evaluate("document.documentElement.style.fontSize='200%'")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert not errors, errors
            (out / "metrics.json").write_text(json.dumps(dict(views=views, browser=browser.version), indent=2))
        finally:
            browser.close()
