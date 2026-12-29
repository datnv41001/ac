"""V2-W01. An approved quarter, two administrators and a source withdrawal in Chromium."""
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from test_sales_targets import Targets

PANEL = "#quarter-board .sales-targets"


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_region_changes_keep_the_previous_approval_until_review(api, tmp_path):  # noqa: F811
    d = Targets(api)
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "sales-targets"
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

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            owner = workspace(d.owner)
            desk = read(owner)
            expect(desk).to_contain_text("90.000.000 VND")
            lines = desk.locator(".sales-line")
            expect(lines).to_have_count(1)
            desk.get_by_role("button", name="Thêm chỉ tiêu").press("Enter")
            expect(lines).to_have_count(2)
            for index, allocation in enumerate(d.allocations):
                line = lines.nth(index)
                line.get_by_label("Đội Sales").fill(allocation["team"])
                line.get_by_label("Khu vực").fill(allocation["region"])
                line.get_by_label("Doanh nghiệp").select_option(allocation["observation_id"])
                line.get_by_label("Chỉ tiêu (VND)").fill(str(allocation["amount_vnd"]))
            save = desk.get_by_role("button", name="Lưu phân bổ để duyệt", exact=True)
            assert save.bounding_box()["height"] >= 44
            amount = lines.last.get_by_label("Chỉ tiêu (VND)")
            amount.fill("70000000")
            expect(desk.locator(".sales-balance")).to_contain_text("Vượt mục tiêu")
            expect(save).to_be_disabled()
            amount.fill("45000000")
            expect(desk.locator(".sales-balance")).to_contain_text("15.000.000 VND")
            capture(owner, "allocation")
            body = post(owner, save, "propose", 1)
            assert body["allocations"] == d.allocations and body["strategy_digest"] == d.strategy_row["digest"]
            assert body["profile_digest"] == d.profile["digest"] and body["basis_digest"] == d.basis["basis_digest"]
            expect(desk.locator(".sales-proposed button")).to_have_count(0)
            reviewer = workspace(d.admin)
            review = read(reviewer)
            approve = review.locator(".sales-proposed button")
            post(reviewer, approve, "approve", 1, approve=True)

            read(owner, refresh=True)
            current = desk.locator(".sales-current")
            expect(current).to_contain_text("Theo đội")
            expect(current).to_contain_text("Theo khu vực")
            expect(current).to_contain_text("75.000.000 VND")
            expect(current).to_contain_text("15.000.000 VND")
            desk.locator(".sales-edit > summary").press("Enter")
            expect(lines).to_have_count(2)
            lines.first.get_by_label("Khu vực").fill("Đà Nẵng")
            body = post(owner, save, "move", 2)
            assert body["allocations"][0]["region"] == "Đà Nẵng"
            read(reviewer, refresh=True)
            active, pending = review.locator(".sales-current"), review.locator(".sales-proposed")
            expect(active).to_contain_text("Hà Nội")
            expect(active).not_to_contain_text("Đà Nẵng")
            expect(pending).to_contain_text("Đà Nẵng")
            expect(pending.locator(".sales-change")).to_contain_text("Trước đó · Đội Một · Hà Nội · 30.000.000 VND")
            expect(pending).to_contain_text("Công ty An")
            capture(reviewer, "review")
            post(reviewer, approve, "approve_move", 2, approve=True)
            expect(active).to_contain_text("Đà Nẵng")
            history = review.locator(".sales-history")
            history.locator("summary").first.press("Enter")
            expect(history).to_contain_text("Hà Nội")

            editor = workspace(d.author)
            expect(editor.locator(PANEL)).to_have_count(0)
            read(owner, refresh=True)
            desk.locator(".sales-edit > summary").press("Enter")
            lines.first.get_by_label("Khu vực").fill("Quảng Nam")
            d.withdraw()
            with owner.expect_response(lambda r: r.url.endswith(d.url) and r.request.method == "POST") as refused:
                save.click()
            assert refused.value.status == 409
            expect(desk).to_have_attribute("data-state", "blocked")
            expect(desk).not_to_contain_text("Công ty An")
            read(reviewer, refresh=True)
            expect(review).to_have_attribute("data-state", "blocked")
            expect(review).not_to_contain_text("Công ty An")
            expect(review.locator("form")).to_have_count(0)
            capture(reviewer, "withdrawn")
            reviewer.set_viewport_size({"width": 320, "height": 740})
            assert reviewer.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            reviewer.locator("#quarter-brand").select_option("")
            expect(review).to_have_count(0)
            assert not errors, errors
            (out / "metrics.json").write_text(json.dumps({
                "browser": browser.version, "synthetic": True, "database": "SQLite",
                "timings": timings, "views": views,
            }, indent=2), encoding="utf8")
        finally:
            browser.close()
