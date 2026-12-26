"""The section «Chiến lược quý» and the campaign plan that serves it, in Chromium against the local SQLite API."""
import json
import os
import re
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import agency, api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_visual_checks import contrast
from c3_fixtures import capture
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted, revision
from test_claim_desk import reader
from test_quarter_strategy import LAB, Desk

ODD = 'Giảm giá <img src=x onerror="window.ran=1">'


def sign_in(browser, origin, person, tenant, width, errors):
    page = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce").new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(origin + "/?workspace=" + tenant + "#/campaigns")
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(person["email"])
    login.get_by_label("Mật khẩu").fill(person["password"])
    login.get_by_role("button").click()
    expect(page.locator("#workspace")).to_be_visible()
    return page


def looks_right(page, selector):
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme)
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        seen = contrast(page, selector, theme)
        assert not seen["failed"], json.dumps([theme, seen["failed"]])
    for control in page.locator(selector).locator("button,summary,select,input").all():
        if control.is_visible() and control.get_attribute("type") != "checkbox":
            assert control.bounding_box()["height"] >= 44, control.evaluate("node => node.outerHTML.slice(0, 200)")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_a_strategy_is_written_approved_by_another_person_and_served_by_a_plan(api, agency, width):  # noqa: F811
    desk = Desk(api, agency)
    snaps, setup = desk.inputs(CASES[1] | {"kpi_target": None})
    second, errors, kpi = reader(api, desk.owner, "admin"), [], LAB["primary_kpi"]
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = sign_in(browser, origin, desk.owner, desk.owner["tenant"], width, errors)
            section = page.locator("#quarter-strategy")
            section.get_by_label("Thương hiệu của chiến lược").select_option(desk.brand)
            expect(section).to_contain_text("chưa có chiến lược quý nào")
            section.get_by_text("Viết chiến lược cho một quý").press("Enter")  # by keyboard
            form = section.locator("form")
            form.locator("select").first.select_option(LAB["quarter"])
            form.get_by_label("Mục tiêu của quý").fill(LAB["goal"])
            form.get_by_label("Phương án được chọn").fill(LAB["chosen"]["name"])
            form.get_by_label("Vì sao chọn").fill(LAB["chosen"]["reason"])
            form.get_by_label("Phương án", exact=True).fill(LAB["rejected"][0]["name"])
            form.get_by_label("Vì sao không chọn").fill(LAB["rejected"][0]["why_not"])
            form.get_by_role("button", name="Thêm phương án không chọn").press("Enter")
            expect(form.get_by_label("Phương án", exact=True).nth(1)).to_be_focused()
            page.keyboard.type(ODD)
            form.get_by_label("Vì sao không chọn").nth(1).fill("Không bền")
            for level, label in (("low", "thấp"), ("base", "vừa"), ("high", "cao")):
                form.get_by_label("Mức " + label, exact=True).fill(str(LAB["budget"][level]["amount_vnd"]))
                form.get_by_label("Làm được gì ở mức " + label).fill(LAB["budget"][level]["buys"])
            # What the server would refuse without naming a field is said in words a layperson can act on.
            save, twin, high = form.get_by_role("button", name="Lưu để duyệt"), form.get_by_label("Phương án", exact=True).nth(1), form.get_by_label("Mức cao", exact=True)
            for box, wrong, said in ((high, "1", "phải tăng dần"), (twin, LAB["chosen"]["name"].upper(), "cần một tên riêng"), (twin, " ", "cần có tên và lý do")):
                right = box.input_value()
                box.fill(wrong)
                save.click()
                expect(form.get_by_role("alert")).to_contain_text(said)
                box.fill(right)
            for label, part in (("Tên KPI", "name"), ("Đơn vị", "unit"), ("Cách tính", "formula"), ("Mốc ban đầu", "baseline"),
                                ("Mốc ban đầu lấy từ đâu", "baseline_source"), ("Ngày đạt mục tiêu", "due")):
                form.get_by_label(label, exact=True).fill(kpi[part])
            looks_right(page, "#quarter-strategy")
            # A refused request keeps every typed word, and so does a refresh of the other panels.
            page.route("**/quarter-strategies", lambda route: route.fulfill(status=429, headers={"Retry-After": "3"}, content_type="application/json",
                       body='{"detail":"later"}') if route.request.method == "POST" else route.continue_())
            form.get_by_role("button", name="Lưu để duyệt").press("Enter")
            expect(form.get_by_role("alert")).to_be_visible()
            expect(form.get_by_label("Mục tiêu của quý")).to_have_value(LAB["goal"])
            page.unroute("**/quarter-strategies")
            form.get_by_role("button", name="Lưu để duyệt").press("Enter")
            expect(page.locator("#quarter-notice")).to_have_text("Đã ghi nhận.")
            card = section.locator("article").first
            expect(card).to_contain_text("Còn thiếu: mục tiêu.")
            expect(card).to_contain_text(ODD)

            card.locator("summary").click()
            card.get_by_label("Mục tiêu", exact=True).fill(kpi["target"])
            card.get_by_role("button", name="Lưu bản 2 để duyệt").click()
            expect(card).to_contain_text("Cần một người duyệt khác duyệt chiến lược bạn viết.")
            expect(card.get_by_role("button", name=re.compile("^Duyệt quý"))).to_have_count(0)

            other = sign_in(browser, origin, second, desk.owner["tenant"], width, errors)
            other.locator("#quarter-brand").select_option(desk.brand)
            theirs = other.locator("#quarter-strategy article").first
            expect(theirs).to_contain_text("Mục tiêu")
            expect(theirs).to_contain_text("37,5 %")
            other.locator("#engine-select").select_option(desk.campaign)
            offered = other.locator("#quarter-plan-strategy option")
            expect(offered).to_have_count(1)
            theirs.get_by_role("button", name=re.compile("^Duyệt quý")).press("Enter")
            expect(theirs.locator(".state-chip")).to_have_text("Đã duyệt")
            expect(offered).to_have_count(2)  # the plan form that was already open offers it at once
            looks_right(other, "#quarter-strategy")

            # The plan names the strategy; its own KPI has no target, so the screen says so and the server refuses.
            def propose(expected):
                editor = page.locator("#engine-dashboard form", has=page.locator("#engine-approved-outcomes"))
                editor.locator("xpath=ancestor::details[1]").locator("summary").first.click()
                pick = editor.get_by_label("Chiến lược quý mà kế hoạch này phục vụ")
                expect(pick.locator("option")).to_have_count(2)
                if expected == 1:
                    pick.select_option(index=1)
                expect(pick.locator("option:checked")).to_contain_text("bản 2")  # the next proposal keeps the strategy of the one before
                chosen = [c["id"] for c in desk.planner()["choices"]][:len(snaps)] if expected == 1 else fresh
                for box in editor.locator("input[type=checkbox]").all():
                    box.set_checked(box.input_value() in chosen)
                editor.get_by_role("button", name="Lưu đề xuất").click()
                waiting = page.locator("#engine-dashboard details", has=page.get_by_text(f"Xem bản chờ duyệt v{expected}")).last
                waiting.locator("summary").first.click()
                return waiting

            page.locator("#engine-select").select_option(desk.campaign)
            waiting = propose(1)
            expect(waiting.locator("#quarter-plan-kpi")).to_contain_text("Còn thiếu: mục tiêu. Kế hoạch chưa duyệt được.")
            waiting.get_by_role("button", name="Duyệt phiên bản 1").click()
            expect(waiting.locator(".engine-error").last).to_have_text(f"KPI chính «{CASES[1]['kpi']}» của kế hoạch chưa đủ. Còn thiếu: mục tiêu.")
            assert desk.planner()["active"] is None

            known = accepted(api.get(setup["path"] + "/revisions/" + setup["params"]["kpi"], headers=desk.owner["headers"]))["data"]
            whole = revision(api, desk.owner, setup["path"], "measured", "kpi", known | {"target": "30"})
            fresh = [capture(api, desk.owner, setup | {"params": setup["params"] | {"key": uuid4().hex, "kpi": whole["id"], "workflow": c["workflow"],
                     "target": {"campaign_id": desk.campaign, "brief_id": c["brief_id"]}}})["id"] for c in desk.planner()["choices"]]
            page.get_by_role("button", name="Tải lại trạng thái").click()
            expect(page.locator("#engine-dashboard input[type=checkbox]")).to_have_count(4)
            waiting = propose(2)
            expect(waiting.locator("#quarter-plan-kpi")).to_contain_text("mục tiêu: 30")
            looks_right(page, "#quarter-plan-kpi")
            waiting.get_by_role("button", name="Duyệt phiên bản 2").click()
            facts = page.locator("#engine-dashboard .engine-facts").first
            expect(page.locator("#engine-dashboard .engine-kpis")).to_contain_text("v2")
            expect(facts).to_contain_text("Chiến lược quý")
            active = desk.planner()["active"]
            assert active["quarter_strategy"]["id"] == desk.rows()[0]["id"] and active["primary_kpi"]["id"] == whole["id"]
            assert not errors and page.evaluate("window.ran") is None and other.evaluate("window.ran") is None
        finally:
            browser.close()
