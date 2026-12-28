"""WF-02. An editor keeps unsaved copy when an image grant is withdrawn mid-edit."""
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from knowledge_fixtures import accepted
from test_brand_kit import change_kit, setup_brand_kit
from test_channel_editions import workforce as workforce_fixture

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_remove_withdrawn_image_without_losing_copy(api, workforce, monkeypatch, tmp_path):
    doc, owner, editor, reviewer = setup_brand_kit(api, workforce, monkeypatch)
    path = doc + "/studio"
    approved = accepted(api.get(path + "/brand-kit", headers=owner["headers"]))
    initial = accepted(api.get(path, headers=editor["headers"]))
    assert initial["brand_image"] == approved["digest"]
    before = initial["groups"]["copy"]["value_proposition"]
    changed = before + " Xem kỹ bề mặt mẫu khi chọn vật liệu."
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "brand-kit"
    out.mkdir(parents=True, exist_ok=True)
    views, errors, timings = [], [], {}
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
            page.on("pageerror", lambda error: errors.append(str(error)))
            panel = page.locator("#review-panel")
            studio = panel.locator(".marketing-studio")
            selector = "#review-panel .marketing-studio .brand-kit"
            kit = page.locator(selector)
            image = kit.locator("img")
            field = studio.get_by_label("Giá trị cho người mua", exact=True)
            save = studio.get_by_role("button", name="Lưu bản biên tập", exact=True)
            remove = kit.get_by_role("button", name="Gỡ ảnh khỏi bản nháp", exact=True)

            def open_copy():
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(editor["email"])
                login.get_by_label("Mật khẩu").fill(editor["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                expect(page.locator("#workspace")).to_be_visible()
                panel.get_by_text("Soạn và bàn giao cho khách", exact=True).click()
                panel.get_by_label("Bản làm việc").select_option(doc.rsplit("/", 1)[1])
                started = monotonic()
                studio.locator("summary").first.press("Enter")
                studio.locator(".studio-nav").get_by_role("button", name="Nội dung trang", exact=True).press("Enter")
                expect(field).to_be_visible()
                expect(kit.get_by_role("button", name="Kiểm tra quyền ảnh", exact=True)).to_be_visible()
                return started

            def capture(state):
                for width, height in ((1440, 900), (820, 1180), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    for theme in ("light", "dark"):
                        page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", theme)
                        kit.evaluate("e => e.scrollIntoView({block:'center'})")
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                        assert kit.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                        label = f"{state}-{width}-{theme}"
                        audit = contrast(page, selector, label)
                        assert not audit["failed"] and not audit["unresolved"], audit
                        assert not no_motion(page)
                        views.append(dict(state=state, width=width, height=height, theme=theme,
                                          checked=audit["checked"], minimum_ratio=audit["minimum_ratio"]))
                        kit.screenshot(path=out / f"{label}.png", animations="disabled")

            def patch():
                with page.expect_response(lambda r: r.url.endswith(path) and r.request.method == "PATCH") as response:
                    save.press("Enter")
                return response.value

            page.goto(origin + "/?workspace=" + owner["tenant"] + "#/reviews")
            started = open_copy()
            expect(field).to_have_value(before)
            expect(image).to_be_visible()
            image.evaluate("img => img.decode()")
            assert image.evaluate("img => img.naturalWidth > 0 && img.naturalHeight > 0")
            timings["open_to_image_ms"] = round((monotonic() - started) * 1000)
            field.fill(changed)
            capture("approved")

            # Leave the editor's tab open while a second account withdraws the grant.
            accepted(change_kit(api, doc, reviewer, "withdraw", approved))
            started = monotonic()
            blocked = patch()
            assert blocked.status == 409
            # Omitting the field also retains the previously attached grant.
            assert blocked.request.post_data_json.get("brand_image", initial["brand_image"]) == approved["digest"]
            expect(kit).to_contain_text("Quyền dùng ảnh đã bị rút")
            expect(image).to_be_hidden()
            expect(remove).to_be_enabled()
            expect(field).to_have_value(changed)
            timings["save_to_warning_ms"] = round((monotonic() - started) * 1000)
            current = accepted(api.get(path, headers=editor["headers"]))
            assert current["revision"] == initial["revision"] and current["groups"] == initial["groups"]
            capture("withdrawn")

            remove.tap()
            expect(field).to_have_value(changed)
            expect(image).to_be_hidden()
            started = monotonic()
            saved = patch()
            assert saved.ok and saved.request.post_data_json["brand_image"] is None
            result = saved.json()
            assert result["revision"] == initial["revision"] + 1 and result["brand_image"] is None
            expected = initial["groups"] | {"copy": initial["groups"]["copy"] | {"value_proposition": changed}}
            assert result["groups"] == expected
            expect(studio).to_contain_text("Bản làm việc · lần lưu " + str(result["revision"]))
            timings["save_without_image_ms"] = round((monotonic() - started) * 1000)
            page.reload()
            open_copy()
            expect(field).to_have_value(changed)
            expect(image).to_be_hidden()
            expect(remove).to_be_hidden()
            assert accepted(api.get(path, headers=editor["headers"]))["brand_image"] is None
            assert not errors, errors
            (out / "metrics.json").write_text(json.dumps({
                "browser": browser.version, "synthetic": True, "database": "SQLite",
                "blocked_status": blocked.status, "timings": timings, "views": views,
            }, indent=2), encoding="utf8")
        finally:
            browser.close()
