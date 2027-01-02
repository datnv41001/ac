"""C14 in the browser: a person names themselves on the account screen and a colleague chooses them by that name. Two people with one
name are told apart, a person who lost the right is refused with a reason, and the contact of a customer is shown none of it."""
import json
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import create
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from test_campaign_role_desk import change_fixture_membership
from test_claim_desk import reader

NAME = "Nguyễn Thị Lan Anh"


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_person_is_named_once_and_chosen_by_name(api, agency, tmp_path):
    owner, base, ((customer, _), _) = agency
    lan, twin, binh = reader(api, owner, "editor"), reader(api, owner, "editor"), reader(api, owner, "admin")
    incident = create(api, base + "/support/incidents", owner, {"request_key": "staff-names-1", "title": "Trang giá bị chậm", "detail": "Dữ liệu thử",
                                                                "kind": "outage", "severity": "p3"})
    out = Path(os.getenv("AMC_STAFF_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    readings, errors = [], []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def enter(actor, screen):
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(f"{origin}/?workspace={owner['tenant']}#/{screen}")
                sign_in(page, actor)
                return page

            def sign_in(page, actor):
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                expect(page.locator("#workspace")).to_be_visible()

            def audit(page, selector, stage):
                block = page.locator(selector)
                for width, height in ((1440, 900), (820, 1000), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    block.scroll_into_view_if_needed()
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')")
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                        report = contrast(page, selector, f"{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        small = block.locator("button:visible,select:visible,input:visible").evaluate_all(
                            "els => els.filter(e => e.getBoundingClientRect().height < 44).map(e => e.outerHTML.slice(0, 90))")
                        assert width != 390 or not small, small
                        readings.append({"stage": stage, "width": width, "theme": mode, "minimum_ratio": report["minimum_ratio"]})
                        block.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")
                page.set_viewport_size({"width": 1440, "height": 900})

            # 1. A person without a name reads what colleagues see, types a name with the keyboard and saves it.
            mine = enter(lan, "account")
            panel = mine.locator("#staff-name")
            expect(panel.locator("#staff-name-seen")).to_have_text("Đồng nghiệp đang thấy bạn là: Biên tập viên · mã " + lan["id"][-4:])
            field = panel.get_by_label("Tên hiển thị")
            field.fill("lan@example.com")
            field.press("Enter")
            expect(panel.locator("#staff-name-notice")).to_contain_text("không phải địa chỉ email")
            field.fill(NAME)
            field.press("Tab")
            expect(panel.get_by_role("button", name="Lưu tên")).to_be_focused()
            mine.keyboard.press("Enter")
            expect(panel.locator("#staff-name-notice")).to_have_text("Đã lưu tên.")
            expect(panel.locator("#staff-name-seen")).to_have_text(f"Đồng nghiệp đang thấy bạn là: {NAME} · Biên tập viên")
            audit(mine, "#staff-name", "account")
            # a name being typed survives a refresh of the workspace
            field.fill(NAME + " B")
            mine.get_by_role("button", name="Làm mới workspace", exact=True).click()
            expect(field).to_have_value(NAME + " B")
            mine.close()

            # 2. The owner chooses that person by name; a second person of the same name carries the end of their identifier.
            owner_page = enter(owner, "support")
            card = owner_page.locator("#support-list article").filter(has_text=incident["title"])
            pick = card.get_by_label("Giao cho đồng nghiệp")
            options = pick.locator("option")
            expect(options.first).to_have_text("Chọn đồng nghiệp")
            words = options.all_text_contents()
            assert words[1] == "Tôi" and f"{NAME} · Biên tập viên" in words and "Quản trị viên · mã " + binh["id"][-4:] in words
            assert not any("@" in word or customer["id"][-4:] in word for word in words), words
            assert api.put(base + "/staff/me", headers=twin["headers"], json={"name": "nguyen thi lan anh"}).status_code == 200
            owner_page.reload()
            sign_in(owner_page, owner)
            expect(options.filter(has_text="mã " + lan["id"][-4:])).to_have_text(f"{NAME} · Biên tập viên · mã {lan['id'][-4:]}")
            pick.select_option(lan["id"])
            card.get_by_role("button", name="Giao owner").press("Enter")
            expect(card).to_contain_text(f"Owner: {NAME} · Biên tập viên · mã {lan['id'][-4:]}")
            audit(owner_page, f'#support-list article[data-id="{incident["id"]}"]', "assigned")

            # 3. The right ends while the page is open: the choice is refused with a reason and the list is read again.
            change_fixture_membership(api, owner["tenant"], twin["id"], "viewer")
            pick.select_option(twin["id"])
            card.get_by_role("button", name="Giao owner").press("Enter")
            expect(owner_page.locator("#support-notice")).to_contain_text("không còn nhận việc được")
            expect(options.filter(has_text="mã " + twin["id"][-4:])).to_have_count(0)
            expect(card).to_contain_text(f"Owner: {NAME}")
            owner_page.close()

            # 4. The contact of a customer has neither the field nor the list.
            guest = enter(customer, "account")
            expect(guest.locator("#staff-name")).to_be_hidden()
            assert not guest.evaluate("performance.getEntriesByType('resource').some(e => new URL(e.name).pathname.endsWith('/staff'))")
            assert not errors, errors
            (out / "metrics.json").write_text(json.dumps({"synthetic": True, "browser": browser.version, "readings": readings}, indent=2), encoding="utf-8")
        finally:
            browser.close()
