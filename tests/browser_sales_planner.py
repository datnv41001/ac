"""V2-R01. Real browser sessions for the manager and successive planners."""
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from test_sales_planner import Planning

# The manager controls are separate from every quarterly allocation sheet.
MANAGER = "#quarter-board .sales-planner"
PANEL = "#quarter-board .sales-targets"


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_manager_passes_the_brand_without_passing_approval_rights(api, tmp_path):  # noqa: F811
    d = Planning(api)
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "sales-planner"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors = [], {}, []
    brand = d.path.split("/brands/")[1].split("/")[0]

    def capture(page, stage, selector):
        panel = page.locator(selector)
        for width, height in ((1440, 900), (820, 1180), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                panel.evaluate("e => e.scrollIntoView({block:'center'})")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert panel.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                label = f"{stage}-{width}-{theme}"
                audit = contrast(page, selector, label)
                assert not audit["failed"] and not audit["unresolved"], audit
                assert not no_motion(page)
                views.append(dict(stage=stage, width=width, height=height, theme=theme,
                                  checked=audit["checked"], minimum_ratio=audit["minimum_ratio"]))
                panel.screenshot(path=out / f"{label}.png", animations="disabled")

    def workspace(actor):
        page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
        page.on("pageerror", lambda error: errors.append(str(error)))
        requested = []
        page.on("request", lambda req: requested.append(req.url) if "/sales-" in req.url else None)
        page.goto(origin + "/?workspace=" + d.owner["tenant"] + "#/campaigns")
        login = page.locator("#login-form")
        login.get_by_label("Email").fill(actor["email"])
        login.get_by_label("Mật khẩu").fill(actor["password"])
        login.get_by_label("Mật khẩu").press("Enter")
        page.locator("#quarter-brand").select_option(brand)
        expect(page.locator("#quarter-board article").first).to_contain_text("Đã duyệt")
        assert not requested
        return page

    def read(page, refresh=False):
        box = page.locator(PANEL)
        summary = box.locator(":scope > summary")
        expect(summary).to_have_text("Phân bổ mục tiêu Sales")
        with page.expect_response(lambda r: r.url.endswith(d.url) and r.request.method == "GET") as response:
            if refresh:
                box.get_by_role("button", name="Đọc lại phân bổ", exact=True).click()
            else:
                summary.press("Enter")
                expect(summary).to_be_focused()
        assert response.value.ok
        expect(box).to_have_attribute("data-revision", str(response.value.json()["revision"]))
        return box

    def submit(page, button, path, stage, allowed=True):
        start = monotonic()
        with page.expect_response(lambda r: r.url.endswith(path) and r.request.method == "POST") as result:
            if stage == "transfer":
                button.tap()
            else:
                button.press("Enter")
        response = result.value
        assert response.ok if allowed else response.status in (404, 409)
        timings[stage + "_ms"] = round((monotonic() - start) * 1000)
        return response.request.post_data_json

    def assign(subject, revision, stage):
        if subject:
            manager.get_by_label("Người nhận quyền").select_option(subject["id"])
            expect(manager.locator("option:checked")).to_contain_text(subject["id"])
            expect(manager.locator("form small")).to_contain_text(subject["id"])
            button = manager.locator("form button")
        else:
            manager.locator(".sales-revoke > summary").press("Enter")
            expect(manager.locator(".sales-revoke")).to_contain_text(d.author["id"])
            button = manager.get_by_role("button", name="Xác nhận thu hồi")
        assert button.bounding_box()["height"] >= 44
        body = submit(owner, button, d.planner, stage)
        assert body["expected_revision"] == revision - 1
        assert body["subject"] == (subject["id"] if subject else None)
        expect(manager).to_have_attribute("data-revision", str(revision))

    def planner(actor):
        page = workspace(actor)
        expect(page.locator(MANAGER)).to_have_count(0)
        expect(page.locator(".sales-person code")).to_have_text(actor["id"])
        page.get_by_role("button", name="Chọn mã để sao chép", exact=True).press("Enter")
        assert page.evaluate("window.getSelection().toString()") == actor["id"]
        sheet = read(page)
        expect(sheet).to_contain_text("Bạn được giao lập chỉ tiêu")
        expect(sheet.locator(".sales-history")).to_have_count(0)
        save = sheet.get_by_role("button", name="Lưu phân bổ để duyệt", exact=True)
        return page, sheet, save

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            owner = workspace(d.owner)
            manager = owner.locator(MANAGER)
            manager.locator(":scope > summary").press("Enter")
            expect(manager).to_have_attribute("data-revision", "0")
            expect(manager.locator("form button")).to_be_disabled()
            expect(manager).not_to_contain_text(d.viewer["email"])
            assign(d.viewer, 1, "assign")
            expect(manager.locator(".sales-holder")).to_contain_text(d.viewer["id"])
            capture(owner, "assigned", MANAGER)

            viewer, sheet, save = planner(d.viewer)
            line = sheet.locator(".sales-line").first
            line.get_by_label("Đội Sales").fill("Đội Một")
            line.get_by_label("Khu vực").fill("Hà Nội")
            line.get_by_label("Doanh nghiệp").select_option(d.first)
            line.get_by_label("Chỉ tiêu (VND)").fill("30000000")
            body = submit(viewer, save, d.url, "plan")
            assert body["grant_id"] == d.grant_id(d.viewer)
            expect(sheet.locator(".sales-proposed")).to_contain_text("Hà Nội")
            expect(sheet.locator(".sales-proposed button")).to_have_count(0)
            capture(viewer, "pending", PANEL)
            review = read(owner)
            submit(owner, review.locator(".sales-proposed button"), d.url + "/approval", "approve")
            expect(review.locator(".sales-current")).to_contain_text("Hà Nội")

            read(viewer, refresh=True)
            sheet.locator(".sales-edit > summary").press("Enter")
            line.get_by_label("Khu vực").fill("Cần Thơ")
            assign(d.author, 2, "transfer")
            expect(manager.locator(".sales-holder")).to_contain_text(d.author["id"])
            submit(viewer, save, d.url, "stale", allowed=False)
            expect(viewer.locator(PANEL)).to_have_count(0)
            expect(viewer.locator("#quarter-board")).not_to_contain_text("Công ty An")
            editor, current, save = planner(d.author)
            expect(current.locator(".sales-current")).to_contain_text("Hà Nội")
            current.locator(".sales-edit > summary").press("Enter")
            current.locator(".sales-line").first.get_by_label("Khu vực").fill("Huế")
            body = submit(editor, save, d.url, "replace")
            assert body["grant_id"] == d.grant_id(d.author)
            expect(current.locator(".sales-proposed")).to_contain_text("Huế")
            expect(current.locator(".sales-proposed button")).to_have_count(0)
            # Another manager has the proposed change open alongside an unsaved target draft.
            admin = workspace(d.admin)
            access = admin.locator(MANAGER)
            access.locator(":scope > summary").press("Enter")
            expect(access).to_have_attribute("data-revision", "2")
            old = read(admin)
            expect(old.locator(".sales-proposed button")).to_be_visible()
            old.locator(".sales-edit > summary").press("Enter")
            region = old.locator(".sales-line").first.get_by_label("Khu vực")
            region.fill("Hội An")
            assign(None, 3, "revoke")
            refresh = access.get_by_role("button", name="Đọc lại quyền")
            refresh.click()
            admin.locator(".unsaved-dialog").get_by_role("button", name="Ở lại").click()
            expect(region).to_have_value("Hội An")
            refresh.click()
            admin.locator(".unsaved-dialog").get_by_role("button", name="Bỏ thay đổi").click()
            expect(access).to_have_attribute("data-revision", "3")
            expect(old.locator(".sales-proposed")).to_have_count(0)
            expect(read(admin).locator(".sales-current")).to_contain_text("Hà Nội")
            expect(manager.locator(".sales-holder")).to_contain_text("Chưa giao")
            manager.locator(".sales-grants > summary").press("Enter")
            expect(manager.locator(".sales-grants")).to_contain_text(d.viewer["id"])
            expect(manager.locator(".sales-grants")).to_contain_text(d.author["id"])
            capture(owner, "revoked", MANAGER)
            review = read(owner)
            expect(review.locator(".sales-current")).to_contain_text("Hà Nội")
            expect(review.locator(".sales-proposed button")).to_have_count(0)
            expect(review.locator(".sales-history")).to_contain_text("Tạm dừng")

            # The same editor receives a new assignment. A sheet opened on the old grant must still close.
            assign(d.author, 4, "regrant")
            current.get_by_role("button", name="Đọc lại phân bổ", exact=True).click()
            expect(editor.locator(PANEL)).to_have_count(0)
            editor.locator("#quarter-reload").click()
            current = read(editor)
            expect(current.locator(".sales-current")).to_contain_text("Hà Nội")
            current.locator(".sales-edit > summary").press("Enter")
            assign(None, 5, "revoke_again")
            editor.get_by_role("button", name="Làm mới workspace", exact=True).click()
            expect(editor.locator(PANEL)).to_have_count(0)
            assert not errors, errors
            (out / "metrics.json").write_text(json.dumps({
                "browser": browser.version, "synthetic": True, "database": "SQLite",
                "timings": timings, "views": views,
            }, indent=2), encoding="utf8")
        finally:
            browser.close()
