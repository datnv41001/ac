"""V2-M01. Territory estimates stay separate under delegation, independent review and source withdrawal."""
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from knowledge_fixtures import accepted
from test_sales_planner import Planning

PANEL = "#quarter-board .sales-targets"


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_territory_capacity_preserves_zero_missing_and_independent_approval(api, tmp_path):  # noqa: F811
    d = Planning(api)
    accepted(d.approve(accepted(d.submit(d.proposal()))))  # Legacy proposal without capacity.
    grant = accepted(d.assign(d.viewer))
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "sales-capacity"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors = [], {}, []
    brand = d.path.split("/brands/")[1].split("/")[0]

    def capture(page, stage):
        panel = page.locator(PANEL)
        for width, height in ((1440, 900), (820, 1180), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                panel.evaluate("e => e.scrollIntoView({block:'center'})")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert panel.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                label = f"{stage}-{width}-{theme}"
                audit = contrast(page, PANEL, label)
                assert not audit["failed"] and not audit["unresolved"], audit
                assert not no_motion(page)
                views.append(dict(stage=stage, width=width, height=height, theme=theme,
                                  checked=audit["checked"], minimum_ratio=audit["minimum_ratio"]))
                panel.screenshot(path=out / f"{label}.png", animations="disabled")

    def workspace(actor):
        page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
        page.on("pageerror", lambda error: errors.append(str(error)))
        requested = []
        page.on("request", lambda req: requested.append(req.url) if "/sales-targets" in req.url else None)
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

    def post(page, button, stage, revision, approve=False):
        start = monotonic()
        box = page.locator(PANEL)
        url = d.url + ("/approval" if approve else "")
        with page.expect_response(lambda r: r.url.endswith(url) and r.request.method == "POST") as result:
            if stage == "propose":
                button.tap()
            elif approve:
                button.press("Enter")
            else:
                button.click()
        response = result.value
        body = response.request.post_data_json
        assert response.ok and body["expected_revision"] == (revision if approve else revision - 1)
        expect(box).to_have_attribute("data-revision", str(revision))
        target = ".sales-current" if approve else ".sales-proposed"
        expect(box.locator(target)).to_have_attribute("data-revision", str(revision))
        timings[stage + "_ms"] = round((monotonic() - start) * 1000)
        return body

    def edit(box):
        box.locator(".sales-edit > summary").press("Enter")
        summary = box.locator(".sales-assumptions > summary")
        summary.press("Enter")
        expect(summary).to_be_focused()
        return box.locator(".capacity-inputs")

    def fill(area, staff, monthly, win, average):
        area.get_by_label("Số người bán").fill(str(staff))
        area.get_by_label("Cơ hội đủ điều kiện/người/tháng").fill(str(monthly))
        area.get_by_label("Tỷ lệ thắng dự kiến (%)").fill(str(win))
        area.get_by_label("Giá trị đơn trung bình (VND)").fill(str(average))

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            viewer = workspace(d.viewer)
            sheet = read(viewer)
            current = sheet.locator(".sales-current .capacity-review")
            expect(current.locator(".capacity-total")).to_contain_text("Còn 2 địa bàn")
            expect(current.locator(".capacity-result")).to_have_text(["Chưa ước tính năng lực"] * 2)
            expect(sheet.locator(".sales-history")).to_have_count(0)
            zones = edit(sheet)
            expect(zones).to_have_count(2)
            first = zones.filter(has_text="Hà Nội")
            second = zones.filter(has_text="Huế")
            save = sheet.get_by_role("button", name="Lưu phân bổ để duyệt", exact=True)
            first.get_by_label("Số người bán").fill("2")
            expect(save).to_be_disabled()
            expect(sheet.locator(".sales-balance")).to_contain_text("Nhập đủ 4 số nguyên")
            fill(first, 2, 10, 101, 1_000_000)
            expect(save).to_be_disabled()
            fill(first, 1, 1, 33, 8_999_999_999_999_949)
            expect(first.locator(".capacity-result")).to_contain_text("8.909.999.999.999.949 VND")
            fill(first, 2, 10, 25, 1_000_001)
            expect(save).to_be_enabled()
            expect(first.locator(".capacity-result")).to_contain_text("15.000.015 VND")

            # One staffing assumption supports every account of the same normalized team and region.
            line = sheet.locator(".sales-line").last
            line.get_by_label("Đội Sales").fill("ĐỘI MỘT")
            line.get_by_label("Khu vực").fill("Hà   Nội")
            expect(zones).to_have_count(1)
            expect(first.locator("legend")).to_contain_text("75.000.000 VND")
            expect(first.locator(".capacity-result")).to_contain_text("Thiếu 59.999.985 VND")
            line.get_by_label("Đội Sales").fill("Đội Hai")
            line.get_by_label("Khu vực").fill("Huế")
            expect(second.get_by_label("Số người bán")).to_have_value("")
            fill(first, 2, 10, 25, 1_000_000)
            fill(second, 1, 1, 100, 3_000_000_000_000_000)
            expect(save).to_be_disabled()
            expect(sheet.locator(".sales-balance")).to_contain_text("Tổng ước tính vượt")
            fill(second, 1, 5, 80, 5_000_000)
            expect(second.locator(".capacity-result")).to_contain_text("Dư 15.000.000 VND")
            expect(save).to_be_enabled()
            capture(viewer, "assumptions")
            body = post(viewer, save, "propose", 2)
            assert body["grant_id"] == grant["id"]
            assert body["capacity"] == [
                dict(team="Đội Một", region="Hà Nội", staff=2, monthly_opportunities=10, win_percent=25, average_vnd=1_000_000),
                dict(team="Đội Hai", region="Huế", staff=1, monthly_opportunities=5, win_percent=80, average_vnd=5_000_000),
            ]
            expect(sheet.locator(".sales-proposed button")).to_have_count(0)
            expect(current.locator(".capacity-total")).to_contain_text("Còn 2 địa bàn")

            admin = workspace(d.admin)
            review = read(admin)
            pending = review.locator(".sales-proposed .capacity-review")
            expect(pending.locator(".capacity-total")).to_contain_text("Tổng thiếu 15.000.000 VND")
            expect(pending.locator(".capacity-area").filter(has_text="Huế")).to_contain_text("Dư 15.000.000 VND")
            expect(pending.locator(".capacity-area").filter(has_text="Hà Nội")).to_contain_text("Thiếu 15.000.000 VND")
            capture(admin, "review")
            approve = review.locator(".sales-proposed button")
            body = post(admin, approve, "approve", 2, approve=True)
            assert set(body) == {"expected_revision", "expected_digest", "key"}
            active = review.locator(".sales-current .capacity-review")
            expect(active.locator(".capacity-total")).to_contain_text("Tổng thiếu 15.000.000 VND")

            read(viewer, refresh=True)
            edit(sheet)
            expect(first.get_by_label("Số người bán")).to_have_value("2")
            # Typing and undoing a region change detaches its controls. The unsaved zero must survive.
            first.get_by_label("Số người bán").fill("0")
            region = sheet.locator(".sales-line").first.get_by_label("Khu vực")
            region.fill("Sơn La")
            expect(zones.filter(has_text="Sơn La").get_by_label("Số người bán")).to_have_value("")
            region.fill("Hà Nội")
            viewer.get_by_role("button", name="Đọc lại phân bổ", exact=True).click()
            viewer.locator(".unsaved-dialog").get_by_role("button", name="Ở lại").click()
            expect(first.get_by_label("Số người bán")).to_have_value("0")
            expect(first.locator(".capacity-result")).to_contain_text("Ước tính 0 VND · Thiếu 30.000.000 VND")
            line.get_by_label("Khu vực").fill("Hội An")
            moved = zones.filter(has_text="Hội An")
            expect(moved.get_by_label("Số người bán")).to_have_value("")
            expect(moved.locator(".capacity-result")).to_have_text("Chưa ước tính năng lực")
            body = post(viewer, save, "partial", 3)
            assert len(body["capacity"]) == 1 and body["capacity"][0]["staff"] == 0
            read(admin, refresh=True)
            expect(pending.locator(".capacity-total")).to_contain_text("Còn 1 địa bàn")
            expect(approve).to_be_enabled()
            post(admin, approve, "approve_partial", 3, approve=True)
            expect(active.locator(".capacity-total")).to_contain_text("Chưa tính được tổng thiếu")
            expect(active.locator(".capacity-area").filter(has_text="Hội An")).to_contain_text("Chưa ước tính năng lực")
            expect(active.locator(".capacity-area").filter(has_text="Hà Nội")).to_contain_text("Ước tính 0 VND")
            capture(admin, "partial")
            read(viewer, refresh=True)
            edit(sheet)
            expect(first.get_by_label("Số người bán")).to_have_value("0")
            expect(moved.get_by_label("Số người bán")).to_have_value("")
            expect(save).to_be_enabled()
            admin.set_viewport_size({"width": 320, "height": 740})
            assert admin.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            history = review.locator(".sales-history")
            history.locator(":scope > summary").press("Enter")
            expect(history).to_contain_text("Tổng thiếu 15.000.000 VND")
            d.withdraw()
            read(admin, refresh=True)
            expect(review).to_have_attribute("data-state", "blocked")
            expect(review.locator(".capacity-review,.sales-assumptions")).to_have_count(0)
            expect(review).not_to_contain_text("Công ty An")
            assert not errors, errors
            (out / "metrics.json").write_text(json.dumps({
                "browser": browser.version, "synthetic": True, "database": "SQLite",
                "timings": timings, "views": views,
            }, indent=2), encoding="utf8")
        finally:
            browser.close()
