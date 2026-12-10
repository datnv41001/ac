"""Exercise the staff workspace against the DEV SQLite API in Chromium."""
from contextlib import closing
import json
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account, create
from identity_fixtures import invite_member
from app.database import get_db
from app.main import app
from app.models import WorkTask
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_moc_rfq_to_sales import login
from browser_visual_checks import contrast


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_campaign_focus_and_navigation(api):
    owner = account(api, "MocStudio")
    base = "/api/tenants/" + owner["tenant"]
    client_row = create(api, base + "/clients", owner, {"name": "Vật liệu Hải Đăng", "sector": "Nội thất"})
    brand = create(api, base + "/brands", owner, {"name": "Mộc", "client_id": client_row["id"]})
    brief = {"brief": "Tư vấn tấm gỗ tiêu âm Mộc cho nhà thầu phòng thu.",
             "objective": "Nhận yêu cầu báo giá từ nhà thầu phòng thu tại Hà Nội.", "brand_id": brand["id"]}
    campaign = create(api, base + "/campaigns", owner, {**brief, "name": "Ra mắt bộ sưu tập Mộc"})
    empty = create(api, base + "/campaigns", owner, {**brief, "name": "Chiến dịch kế tiếp"})
    recipient = account(api, "NguoiGiaoBrief")
    invite_member(api, base, owner["headers"], recipient["headers"], email=recipient["email"],
                  role="client_viewer", client_id=client_row["id"])
    for title in ["Bộ nội dung tư vấn phòng thu", "Bài giới thiệu bộ sưu tập Mộc"]:
        created = create(api, base + "/workforce/briefs", owner, {"campaign_id": campaign["id"],
                         "recipient_id": recipient["id"], "title": title})
    submitted = api.put(base + "/workforce/briefs/" + created["id"] + "/submission", headers=recipient["headers"],
                        json={"objective": brief["objective"], "audience": "Nhà thầu phòng thu",
                              "offer": "Tấm tiêu âm Mộc", "sources": [{"label": "Quy cách DEV", "excerpt": "Tấm tiêu âm dùng cho phòng thu."}]})
    assert submitted.is_success, submitted.text
    create(api, base + "/deliverables", owner, {"campaign_id": campaign["id"],
           "title": "Bộ câu hỏi tư vấn phòng thu", "content": {"draft": "Tài liệu nội bộ"}})
    plan = api.post(base + "/campaigns/" + campaign["id"] + "/plan", headers=owner["headers"])
    assert plan.status_code == 200
    tasks = plan.json()["tasks"]
    assert len(tasks) == 7
    with closing(app.dependency_overrides[get_db]()) as connection:
        session = next(connection)
        for task, status in zip(tasks, ["done","done","in_progress","blocked"]):
            session.get(WorkTask, task["id"]).status = status
        session.commit()
    asset = create(api, base + "/deliverables", owner, {"campaign_id": campaign["id"],
                   "title": "Nội dung giới thiệu tấm gỗ Mộc", "content": {"draft": "Bản thử nội bộ"}})
    response = api.post(base + "/deliverables/" + asset["id"] + "/submit", headers=owner["headers"])
    assert response.is_success, response.text
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        page = login(browser, origin, owner["tenant"], owner, "overview", 1440)
        page.emulate_media(reduced_motion="reduce")
        selector = page.locator("#command-campaign")
        selector.select_option(campaign["id"])
        expect(page.locator("#command-progress-label")).to_have_text("29%")
        expect(page.locator(".chart-row strong")).to_have_text(["2","1","1","3"])
        page.get_by_role("button",name="1 nhiệm vụ cần xử lý").click()
        expect(page.locator(".needs-attention summary")).to_be_focused()
        page.get_by_role("button",name="1 bản giao chờ QA hoặc cần sửa").click()
        expect(page.locator("#command-outcomes li").filter(has_text=asset["title"])).to_be_focused()
        page.locator(".background-work > summary").focus()
        page.keyboard.press("Enter")
        expect(page.locator("#command-runs")).to_be_visible()
        page.keyboard.press("Enter")
        evidence = os.getenv("AMC_WORKSPACE_SCREENSHOTS")
        for width, height, theme in [(1440,960,"light"),(1440,960,"dark"),(820,1000,"dark"),(390,844,"light"),(320,700,"dark")]:
            page.set_viewport_size({"width":width,"height":height})
            page.emulate_media(color_scheme=theme)
            page.evaluate("window.scrollTo(0,0)")
            expect(page.locator("html")).to_have_attribute("data-theme",theme)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            for surface in [".task-distribution",".decision-card"]:
                audit = contrast(page,surface,f"{width}-{theme}")
                assert not audit["failed"], audit["failed"]
            if evidence:
                Path(evidence).mkdir(parents=True,exist_ok=True)
                page.screenshot(path=str(Path(evidence) / f"overview-{width}-{theme}.png"))
        selector.select_option(empty["id"])
        expect(page.locator("#command-progress-label")).to_have_text("—")
        expect(page.locator(".chart-row")).to_have_count(0)
        expect(page.locator("#command-decisions button")).to_have_count(0)
        # Native drawer, focus and popover behaviour on a narrow screen.
        page.locator("#menu-toggle").click()
        expect(page.locator("#menu-toggle")).to_have_attribute("aria-expanded","true")
        page.keyboard.press("Escape")
        expect(page.locator("#menu-toggle")).to_be_focused()
        page.locator("#account-trigger").click()
        page.locator("#theme-mode").select_option("light")
        expect(page.locator("html")).to_have_attribute("data-theme","light")
        page.keyboard.press("Escape")
        page.set_viewport_size({"width":1440,"height":960})
        for route in ["campaigns","knowledge","workforce","reviews","deliverables","settings","operations","account"]:
            page.locator(f".sidebar [data-route={route}]").click()
            expect(page.locator("body")).to_have_attribute("data-screen",route)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            surfaces = {"campaigns":"#campaigns-list", "workforce":".team-overview",
                        "reviews":"#review-panel", "deliverables":"#deliverables-list"}
            if route in surfaces:
                surface = page.locator(surfaces[route])
                expect(surface.locator(".workspace-distribution")).to_be_visible()
                expect(surface.locator("figcaption strong")).to_have_text("1" if route == "reviews" else "2")
                for theme in ["dark","light"]:
                    page.locator("#account-trigger").click()
                    page.locator("#theme-mode").select_option(theme)
                    page.keyboard.press("Escape")
                    expect(page.locator("html")).to_have_attribute("data-theme",theme)
                    audit = contrast(page, surfaces[route] + " .workspace-distribution", route)
                    assert not audit["failed"], audit
                    if evidence:
                        page.mouse.move(0,0)
                        page.screenshot(path=str(Path(evidence) / f"{route}-{theme}.png"))
                page.set_viewport_size({"width":390,"height":844})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), route
                page.set_viewport_size({"width":1440,"height":960})
                if route == "reviews":
                    surface.get_by_role("button",name="Nội dung giới thiệu tấm gỗ Mộc",exact=False).click()
                    expect(surface.get_by_label("Bản làm việc",exact=True)).to_have_value(asset["id"])
                if route == "workforce":
                    surface.get_by_role("button",name="Bài giới thiệu bộ sưu tập Mộc",exact=False).click()
                    expect(page.locator("#workforce-panel details[open] > summary").last).to_contain_text("Đã nhận brief")
                if route == "campaigns":
                    page.locator("#engine-select").select_option(campaign["id"])
                    jump = page.locator(".engine-nav").get_by_role("button",name="Kế hoạch",exact=True)
                    jump.click()
                    expect(jump).to_have_attribute("aria-current","location")
            if evidence:
                page.screenshot(path=str(Path(evidence) / f"screen-{route}.png"))
        page.locator(".sidebar [data-route=campaigns]").click()
        page.get_by_role("link",name=campaign["name"]).click()
        expect(page.locator("body")).to_have_attribute("data-screen","overview")
        expect(selector).to_have_value(campaign["id"])
        expect(page.locator("#command-progress-label")).to_have_text("29%")
        page.route(f"**/campaigns/{empty['id']}/tasks", lambda route: route.abort(), times=1)
        selector.select_option(empty["id"])
        expect(page.locator("#command-decisions")).to_contain_text("Chưa tải được")
        expect(page.locator("#command-decisions button")).to_have_count(0)
        expect(page.locator("#command-progress-label")).to_have_text("—")
        if evidence:
            perf = page.evaluate("""() => {
                const nav = performance.getEntriesByType('navigation')[0];
                const styles = performance.getEntriesByType('resource').filter(r => r.name.endsWith('workspace-focus.css'));
                return {dom_content_loaded_ms: nav.domContentLoadedEventEnd, load_ms: nav.loadEventEnd,
                        focus_stylesheet_bytes: styles[0]?.decodedBodySize, viewport_width: innerWidth};
            }""")
            (Path(evidence)/"navigation.json").write_text(json.dumps(perf,indent=2),encoding="utf-8")
        browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_management_screens(api):
    owner = account(api, "MocStudio")
    base = "/api/tenants/" + owner["tenant"]
    client_row = create(api, base + "/clients", owner, {"name": "Vật liệu Hải Đăng"})
    create(api, base + "/brands", owner, {"client_id": client_row["id"], "name": "Mộc"})
    evidence = os.getenv("AMC_WORKSPACE_SCREENSHOTS")
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        page = login(browser, origin, owner["tenant"], owner, "knowledge", 1440)
        page.emulate_media(reduced_motion="reduce")
        for route, scope in [("knowledge","#knowledge-progress"), ("operations","#operations-panel"),
                             ("settings",".settings-picker"), ("account",".account-overview")]:
            page.locator(f".sidebar [data-route={route}]").click()
            if route == "knowledge":
                expect(page.locator(scope)).to_contain_text("0/4")
                page.locator("#knowledge-name").fill("Vật liệu Hải Đăng")
                page.locator("#knowledge-sells").fill("Tấm gỗ tiêu âm")
                page.get_by_role("button",name="Lưu thay đổi",exact=True).click()
                expect(page.locator(scope)).to_contain_text("2/4")
                expect(page.locator(scope)).to_contain_text("Chưa có thông tin: Khách hàng mục tiêu, Mục tiêu")
            elif route == "operations":
                expect(page.locator("#operations-month")).to_contain_text("chưa cung cấp số liệu")
                expect(page.locator("#operations-detail")).to_be_hidden()
                # Render the PostgreSQL API response shape as a UI fixture; SQLite provides no agency pool.
                page.route("**/tenants/*/operations",lambda r:r.fulfill(json={
                    "available":True,"month":"2026-12","enabled":True,"ceiling":1000000,
                    "spent":750000,"held":250000,"attempts":12,"active":2,"outcomes":{"completed":10},
                    "input_tokens":800,"output_tokens":200}))
                page.locator("#operations-refresh").click()
                expect(page.locator("#operations-month")).to_contain_text("Đã chạm hạn mức")
                expect(page.locator("#operations-values")).to_contain_text("750.000")
                summary = page.locator("#operations-detail > summary")
                summary.click()
                expect(page.locator("#operations-diagnostics")).to_contain_text("800 / 200")
                summary.click()
            elif route == "settings":
                picker=page.locator(".settings-picker")
                picker.get_by_role("button",name="Thương hiệu").click()
                page.locator("#brand-form [name=name]").fill("Bản đang nhập")
                picker.get_by_role("button",name="Chiến dịch").click()
                expect(page.locator("#brand-form")).to_be_hidden()
                expect(page.locator("#campaign-form")).to_be_visible()
                picker.get_by_role("button",name="Thương hiệu").click()
                expect(page.locator("#brand-form [name=name]")).to_have_value("Bản đang nhập")
                page.locator("#brand-form [name=name]").fill("")
            else:
                expect(page.locator(scope)).to_contain_text("MocStudio")
                expect(page.locator(scope)).to_contain_text("Chủ sở hữu")
                manage=page.get_by_text("Quản lý người nhận và lời mời",exact=True)
                manage.click()
                expect(page.get_by_label("Email người nhận")).to_be_visible()
                manage.click()
            for width, theme in [(1440,"light"),(1440,"dark"),(390,"light")]:
                page.set_viewport_size({"width":width,"height":960 if width==1440 else 844})
                page.emulate_media(color_scheme=theme,reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme",theme)
                page.evaluate("()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), route
                audit=contrast(page,scope,route)
                assert not audit["failed"],audit
                if evidence:
                    Path(evidence).mkdir(parents=True,exist_ok=True)
                    page.evaluate("window.scrollTo(0,0)")
                    page.mouse.move(0,0)
                    page.screenshot(path=str(Path(evidence)/f"{route}-{width}-{theme}.png"))
            page.set_viewport_size({"width":1440,"height":960})
            if route=="operations":
                page.unroute("**/tenants/*/operations")
                page.locator("#operations-refresh").click()
                expect(page.locator("#operations-values")).to_be_empty()
                expect(page.locator("#operations-diagnostics")).to_be_empty()
        browser.close()
