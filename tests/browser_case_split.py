"""E8a · A real catalog, calculator and queue. No inventory or sales command is sent."""
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast
from knowledge_fixtures import scope
from test_case_split import _case, _route, _sku
from test_claim_desk import reader


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_convert_cases_ask_catalog_and_keep_entered_quantities_after_revision_change(api, tmp_path):
    owner = account(api, "CaseDesk")
    path = scope(api, owner, "Synthetic tableware")
    brand = path.split("/")[-2]
    viewer = reader(api, owner, "viewer")
    errors, submitted = [], []
    out = Path(os.getenv("AMC_CASE_SPLIT_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def enter(actor):
                page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="vi-VN", reduced_motion="reduce")
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("request", lambda r: submitted.append(r.post_data_json)
                        if r.method == "POST" and r.url.endswith(_route(path)) else None)
                page.goto(f"{origin}/?workspace={owner['tenant']}#/knowledge?brand={brand}")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                expect(page.locator("#workspace")).to_be_visible()
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                expect(page.locator("#knowledge-brand")).to_have_value(brand)
                page.locator("#catalog-drawer > summary").press("Enter")
                page.get_by_role("button", name="Quy đổi thùng và cái").press("Enter")
                return page

            page = enter(owner)
            desk = page.locator("#case-split")
            expect(desk).to_contain_text("Chưa có thùng nào được duyệt quy cách.")
            a, b = _sku(api, owner, path, "Bát", "MA-A"), _sku(api, owner, path, "Đĩa", "MA-B")
            full = _case(api, owner, path, "FULL", 10, [(a, 6), (b, 4)])
            partial = _case(api, owner, path, "HALF", 10, [(a, 6), (b, None)])
            reload_cases = desk.get_by_role("button", name="Tải lại quy cách")
            reload_cases.press("Enter")
            more = desk.get_by_role("button", name="Thêm dòng")
            submit = desk.get_by_role("button", name="Quy đổi", exact=True)
            rows = desk.locator("fieldset")

            def fill(i, case, unit, n):
                if i:
                    more.press("Enter")
                    expect(rows.nth(i).locator("select").first).to_be_focused()
                row = rows.nth(i)
                row.get_by_role("combobox", name="Thùng", exact=True).select_option(case["subject"])
                row.get_by_role("combobox", name="Đơn vị", exact=True).select_option(unit)
                row.get_by_label("Số lượng").fill(str(n))

            fill(0, full, "box", 3)
            fill(1, full, "piece", 25)
            fill(2, partial, "box", 1)
            qty = rows.first.get_by_label("Số lượng")
            for bad in ("0", "1,5", "1.5", "1000001"):
                qty.fill(bad)
                submit.press("Enter")
                expect(qty).to_be_focused()
                assert not qty.evaluate("e => e.checkValidity()")
            assert not submitted
            qty.fill("3")
            submit.press("Enter")
            results = desk.locator("#case-panel-0 .item")
            expect(results).to_have_count(3)
            assert len(submitted) == 1
            expect(results.first).to_contain_text("3 thùng · Tổng 30 cái")
            expect(results.first).to_contain_text("MA-A · Bát · 18 cái")
            expect(results.first).to_contain_text("MA-B · Đĩa · 12 cái")
            expect(results.nth(1)).to_contain_text("2 thùng · Tổng 25 cái")
            expect(results.nth(1)).to_contain_text("Lẻ 5 cái, chưa biết là mã nào.")
            expect(results.nth(1)).to_contain_text("MA-B · Đĩa · 8 cái")
            expect(results.last).to_contain_text("MA-B · Đĩa · Chưa rõ số lượng")
            expect(results.last).to_contain_text("Chưa biết số cái của từng mã hàng.")
            for width, height in ((1440, 900), (820, 1000), (390, 844)):
                page.set_viewport_size({"width": width, "height": height})
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    report = contrast(page, "#case-split", f"case-{width}-{theme}")
                    assert not report["failed"] and not report["unresolved"], report
                    desk.screenshot(path=out / f"case-{width}-{theme}.png", animations="disabled")

            desk.get_by_role("tab", name="Tính số lượng").press("ArrowRight")
            queue = desk.locator("#case-panel-1")
            expect(queue).to_contain_text("HALF")
            queue.get_by_role("link", name="Xem trong danh mục").press("Enter")
            expect(page.locator(".catalog-detail h4")).to_have_text("Case HALF")
            read_only = enter(viewer).locator("#case-split")
            expect(read_only).to_contain_text("HALF")
            expect(read_only.locator("form")).to_have_count(0)

            _case(api, owner, path, "HALF", 10, [(a, 5), (b, 5)], prior=1)
            desk.get_by_role("tab", name="Câu hỏi cho danh mục").press("ArrowLeft")
            submit.press("Enter")
            expect(desk).to_contain_text("Danh mục đã thay đổi.")
            expect(submit).to_be_disabled()
            expect(results).to_have_count(0)
            reload_cases.press("Enter")
            expect(submit).to_be_enabled()
            expect(qty).to_have_value("3")
            expect(rows.nth(1).get_by_label("Số lượng")).to_have_value("25")
            expect(rows.nth(1).get_by_role("combobox", name="Đơn vị", exact=True)).to_have_value("piece")
            submit.press("Enter")
            expect(results.last).to_contain_text("MA-B · Đĩa · 5 cái")
            desk.get_by_role("tab", name="Câu hỏi cho danh mục").press("Enter")
            expect(queue).to_contain_text("Không có câu hỏi cho danh mục.")
            desk.get_by_role("tab", name="Tính số lượng").press("Enter")
            for _ in range(21):
                more.press("Enter")
            expect(rows).to_have_count(24)
            expect(more).to_be_disabled()
            rows.last.get_by_role("button", name="Bỏ dòng").press("Enter")
            expect(more).to_be_enabled()
            expect(results).to_have_count(0)
            assert not errors, errors
        finally:
            browser.close()
