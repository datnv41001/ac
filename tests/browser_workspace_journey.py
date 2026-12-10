"""Follow a scoped brief to its QA decision and delivery listing, using synthetic accounts."""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account, create
from browser_c3_content_gate import client, local_api  # noqa: F401
from identity_fixtures import invite_member


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 390])
def test_staff_journey(api, width):
    owner, author, recipient = [account(api, name) for name in ("MocStudio", "BienTap", "NguoiGiao")]
    base = "/api/tenants/" + owner["tenant"]
    client_row = create(api, base+"/clients", owner, {"name":"Nội thất Mộc"})
    brand = create(api, base+"/brands", owner, {"name":"Mộc", "client_id":client_row["id"]})
    for actor, terms in [(author, {"role":"editor"}), (recipient, {"role":"client_viewer","client_id":client_row["id"]})]:
        invite_member(api,base,owner["headers"],actor["headers"],email=actor["email"],**terms)
    samples = []
    for name in ["Phòng thu Hà Nội", "Phòng họp Đà Nẵng"]:
        campaign = create(api,base+"/campaigns",owner,{"brand_id":brand["id"],"name":name,
            "objective":"Tiếp nhận yêu cầu tư vấn","brief":"Tư vấn vật liệu cho công trình."})
        create(api,base+"/workforce/briefs",owner,{"title":"Tư vấn tấm tiêu âm","campaign_id":campaign["id"],"recipient_id":recipient["id"]})
        doc = create(api,base+"/deliverables",author,{"title":"Hướng dẫn chọn tấm","campaign_id":campaign["id"],
            "content":{"client_preview":"Trao đổi với nhóm tư vấn."}})
        assert api.post(base+"/deliverables/"+doc["id"]+"/submit",headers=author["headers"]).is_success
        samples.append((campaign,doc))
    campaign,doc=samples[0]
    issues=[]
    visited=[]
    capture=os.getenv("AMC_JOURNEY_EVIDENCE")
    with local_api() as origin, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        page=browser.new_page(viewport={"width":width,"height":900 if width>400 else 844},
                              is_mobile=width==390,has_touch=width==390,color_scheme="dark",reduced_motion="reduce")
        def activate(locator):
            if width==390:
                locator.tap()
            else:
                locator.click()
        def visit(route):
            if width==390:
                activate(page.locator("#menu-toggle"))
            nav=page.locator(f'.sidebar [data-route="{route}"]')
            activate(nav)
            expect(nav).to_have_attribute("aria-current","page")
            expect(page.locator("body")).to_have_attribute("data-screen",route)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),route
            if width==390:
                expect(page.locator("#menu-toggle")).to_have_attribute("aria-expanded","false")
            visited.append(route)
        def snapshot(route):
            if capture:
                folder=Path(capture)/str(width)
                folder.mkdir(parents=True,exist_ok=True)
                page.screenshot(path=str(folder/(route+".png")))
        page.goto(origin+"/?workspace="+owner["tenant"]+"#/overview")
        def sign_in():
            form=page.locator("#login-form")
            form.get_by_label("Email").fill(owner["email"])
            form.get_by_label("Mật khẩu").fill(owner["password"])
            activate(form.get_by_role("button"))
        sign_in()
        expect(page.locator("#workspace")).to_be_visible()
        visit("overview")
        expect(page.locator("#command-campaign")).to_be_visible()
        snapshot("overview")
        visit("knowledge")
        expect(page.locator("#knowledge-brand")).to_have_value(brand["id"])
        activate(page.get_by_role("button",name="Theo thương hiệu",exact=True))
        snapshot("knowledge")
        visit("campaigns")
        activate(page.get_by_role("link",name=campaign["name"],exact=True))
        expect(page.locator("#command-campaign")).to_have_value(campaign["id"])
        activate(page.locator("#command-plan-link"))
        engine=page.locator("#engine-select")
        if engine.input_value()!=campaign["id"]:
            issues.append("plan_link_loses_campaign")
            engine.select_option(campaign["id"])
        expect(page.locator("#engine-caption")).to_contain_text(campaign["name"])
        snapshot("campaigns")
        if "plan_link_loses_campaign" not in issues:
            page.reload()
            sign_in()
            expect(engine).to_have_value(campaign["id"])
            expect(page.locator("#engine-caption")).to_contain_text(campaign["name"])
        visit("workforce")
        team=page.locator(".team-overview")
        expect(team.locator(".workspace-row-link")).to_have_count(2)
        target=team.locator(".workspace-row-link").filter(has_text=campaign["name"])
        snapshot("workforce")
        if target.count()==1:
            activate(target)
            expect(page.locator("#workforce-panel details[open] > summary").last).to_contain_text("Tư vấn tấm tiêu âm")
        else:
            issues.append("brief_campaign_ambiguous")
        visit("reviews")
        queue=page.locator("#review-panel .workspace-row-link")
        expect(queue).to_have_count(2)
        target=queue.filter(has_text=campaign["name"])
        snapshot("reviews")
        if target.count()==1:
            activate(target)
        else:
            issues.append("qa_campaign_ambiguous")
            activate(page.get_by_text("Soạn và bàn giao cho khách",exact=True))
            page.get_by_label("Bản làm việc",exact=True).select_option(doc["id"])
        expect(page.get_by_label("Bản làm việc",exact=True)).to_have_value(doc["id"])
        with page.expect_response(lambda r:r.url.endswith("/"+doc["id"]+"/review")) as decision:
            activate(page.get_by_role("button",name="QA duyệt",exact=True))
        assert decision.value.ok,decision.value.text()
        expect(queue).to_have_count(1)
        deadline = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        page.get_by_label("Hạn phản hồi (giờ địa phương)").fill(deadline)
        with page.expect_response(lambda r:r.url.endswith("/"+doc["id"]+"/share")) as delivery:
            activate(page.get_by_role("button",name="Chia sẻ phiên bản đã duyệt",exact=True))
        assert delivery.value.ok,delivery.value.text()
        visit("deliverables")
        rows=page.locator("#deliverables-list .item")
        expect(rows.filter(has_text=campaign["name"])).to_contain_text("Đã bàn giao")
        expect(rows.filter(has_text=samples[1][0]["name"])).to_contain_text("Chờ QA")
        snapshot("deliverables")
        for route,control in [("settings",".settings-picker [aria-controls=brand-form]"),
                              ("operations","#operations-refresh"),("account","#recipient-panel > details > summary")]:
            visit(route)
            activate(page.locator(control))
            snapshot(route)
        if capture:
            (Path(capture)/str(width)/"receipt.json").write_text(json.dumps({
                "width":width,"input":"touch" if width==390 else "mouse","routes":visited,
                "qa_http":decision.value.status,"share_http":delivery.value.status,
                "selected_delivery":"Đã bàn giao","other_delivery":"Chờ QA",
                "issues":issues},ensure_ascii=False,indent=2),encoding="utf-8")
        browser.close()
    assert not issues,issues
