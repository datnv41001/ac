"""Follow a scoped brief to its QA decision and delivery listing, using synthetic accounts."""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account, create
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast
from app import c3_assets
from campaign_planner_fixtures import CASES, prepare_inputs
from identity_fixtures import invite_member
from knowledge_fixtures import accepted


def setup_approved_plan(api, base, owner, recipient, client_id, brand_id, campaign):
    case = CASES[0]
    snapshots, _ = prepare_inputs(api, owner, recipient, client_id, brand_id, campaign["id"],
                                 case, workflows=(c3_assets.RESEARCH,))
    root = f"{base}/campaigns/{campaign['id']}/engine"
    def propose(previous, days, outcome):
        return create(api, root+"/plans", owner, {
            "expected_revision":previous, "key":uuid4().hex, "duration_days":days,
            "budget_vnd":50000, "target_outcome":outcome, "manifest_ids":[snapshots[0]["id"]],
        })
    plan = propose(0, 14, case["kpi"])
    approval = accepted(api.post(f"{root}/plans/{plan['id']}/approve", headers=owner["headers"],
                                 json={"key":uuid4().hex,"expected_digest":plan["digest"]}))
    # Make the most recent proposal different from the approved revision.
    pending = propose(1, 21, "Đề xuất kéo dài thời gian nhận yêu cầu")
    planner = accepted(api.get(root+"/planner", headers=owner["headers"]))
    active = planner["active"]
    for key in ("id","campaign_id","revision","digest","status"):
        assert approval[key] == active[key]
    assert (active["campaign_id"], active["status"], active["id"], active["digest"]) == (
        campaign["id"], "approved", plan["id"], plan["digest"])
    assert (active["revision"],active["duration_days"],active["objective"],active["target_outcome"]) == (
        1,14,case["objective"],case["kpi"])
    assert planner["proposed"]["id"] == pending["id"] and pending["revision"] == 2
    return active, approval, pending


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 390])
def test_staff_journey(api, width):
    staff_journey(api, width, approved=False)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 390])
def test_approved_plan_journey(api, width):
    staff_journey(api, width, approved=True)


def staff_journey(api, width, *, approved):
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
        if approved and not samples:
            active, approval, pending = setup_approved_plan(
                api,base,owner,recipient,client_row["id"],brand["id"],campaign)
            brief = {"id":active["manifests"]["strategy"]["brief_id"]}
        else:
            title = CASES[0]["objective"] if approved else "Tư vấn tấm tiêu âm"
            brief=create(api,base+"/workforce/briefs",owner,{"title":title,"campaign_id":campaign["id"],"recipient_id":recipient["id"]})
        doc = create(api,base+"/deliverables",author,{"title":"Hướng dẫn chọn tấm","campaign_id":campaign["id"],
            "content":{"client_preview":"Trao đổi với nhóm tư vấn."}})
        assert api.post(base+"/deliverables/"+doc["id"]+"/submit",headers=author["headers"]).is_success
        samples.append((campaign,doc,brief))
    campaign,doc,brief=samples[0]
    issues=[]
    visited=[]
    brand_contrast={}
    reads={}
    capture=os.getenv("AMC_JOURNEY_EVIDENCE")
    if approved and capture:
        capture=Path(capture)/"approved-plan"
        folder=capture/str(width)
        folder.mkdir(parents=True,exist_ok=True)
        (folder/"approved-before-click.json").write_text(json.dumps({
            "approval":{k:approval[k] for k in ("id","campaign_id","revision","digest","status")},
            "objective":active["objective"],"target_outcome":active["target_outcome"],"duration_days":active["duration_days"],
            "pending_id":pending["id"],"pending_revision":pending["revision"],"pending_days":pending["duration_days"],
            "target_doc":doc["id"],"other_doc":samples[1][1]["id"],
        },ensure_ascii=False,indent=2),encoding="utf-8")
    with local_api() as origin, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        page=browser.new_page(viewport={"width":width,"height":900 if width>400 else 844},
                              is_mobile=width==390,has_touch=width==390,color_scheme="dark",reduced_motion="reduce")
        planner_url=f"{origin}{base}/campaigns/{campaign['id']}/engine/planner"
        planner_responses=[]
        if approved:
            def observe_planner(response):
                if response.url==planner_url and response.request.method=="GET":
                    planner_responses.append(response)
            page.on("response",observe_planner)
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
        def expect_plan(phase):
            expect(engine).to_have_value(campaign["id"])
            expect(page.locator("#engine-caption")).to_contain_text(campaign["name"])
            expect(page.locator("#engine-area-plan")).to_be_focused()
            expect(page.locator(".engine-nav [aria-current=location]")).to_have_attribute("aria-controls","engine-area-plan")
            expect(page.locator("#engine-area-plan")).to_be_in_viewport()
            if approved:
                assert planner_responses and planner_responses[-1].ok
                returned=planner_responses[-1].json()["active"]
                for field in ("campaign_id","id","digest","revision","status"):
                    assert returned[field]==approval[field]
                goals=page.locator("#engine-area-plan")
                revision=page.locator("#engine-area-overview .metric").filter(
                    has_text="Kế hoạch được duyệt").locator("strong")
                row=goals.locator(":scope > .engine-row")
                days=goals.locator(".engine-facts dt").filter(has_text="Thời hạn").locator("xpath=following-sibling::dd[1]")
                expect(revision).to_have_text(f"v{approval['revision']}")
                expect(row.locator("strong")).to_have_text(active["objective"])
                expect(row.locator("small")).to_have_text(active["target_outcome"])
                expect(days).to_have_text(f"{active['duration_days']} ngày")
                reads[phase]={"revision":revision.inner_text(),"objective":row.locator("strong").inner_text(),
                              "target_outcome":row.locator("small").inner_text(),"duration":days.inner_text(),
                              "campaign_id":engine.input_value(),"plan_id":returned["id"],"plan_digest":returned["digest"]}
        expect_plan("opened")
        snapshot("campaigns")
        planner_responses.clear()
        page.reload()
        sign_in()
        expect_plan("reloaded")
        if approved:
            snapshot("reloaded-plan")
        visit("workforce")
        team=page.locator(".team-overview")
        expect(team.locator(".workspace-row-link")).to_have_count(2)
        target=team.locator(".workspace-row-link").filter(has_text=campaign["name"])
        snapshot("workforce")
        expect(target).to_have_attribute("aria-controls","workforce-brief-"+brief["id"])
        activate(target)
        opened=page.locator("#workforce-panel details[id][open]")
        expect(opened).to_have_count(1)
        expect(opened).to_have_id("workforce-brief-"+brief["id"])
        expect(opened.locator(":scope > summary")).to_be_focused()
        expect(page.locator("#workforce-brief-"+samples[1][2]["id"])).to_have_js_property("open",False)
        snapshot("workforce-open")
        visit("reviews")
        queue=page.locator("#review-panel .workspace-row-link")
        expect(queue).to_have_count(2)
        target=queue.filter(has_text=campaign["name"])
        snapshot("reviews")
        expect(target).to_have_count(1)
        activate(target)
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
        if approved:
            reviewed=decision.value.json()
            shared=delivery.value.json()
            other_campaign,other_doc,_=samples[1]
            waiting=accepted(api.get(f"{base}/deliverables/{other_doc['id']}",headers=owner["headers"]))
            assert (reviewed["id"],reviewed["campaign_id"],reviewed["status"])==(doc["id"],campaign["id"],"approved")
            assert (shared["deliverable_id"],shared["campaign_id"])==(doc["id"],campaign["id"])
            assert (waiting["id"],waiting["campaign_id"],waiting["status"])==(other_doc["id"],other_campaign["id"],"submitted")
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
            if route=="settings":
                for theme in ("dark","light"):
                    page.emulate_media(color_scheme=theme,reduced_motion="reduce")
                    expect(page.locator("html")).to_have_attribute("data-theme",theme)
                    activate(page.locator(".settings-picker [aria-controls=client-form]"))
                    activate(page.locator(control))
                    snapshot("brand-"+theme+"-pressed")
                    expect(page.locator(control)).to_have_attribute("aria-pressed","true")
                    expect(page.locator("#brand-form")).to_be_visible()
                    assert page.locator(control).evaluate("b=>getComputedStyle(b).webkitTapHighlightColor")=="rgba(0, 0, 0, 0)"
                    for phase in ("pressed","settled"):
                        if phase=="settled":
                            page.mouse.move(0,0)
                            page.evaluate("()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
                        audit=contrast(page,control,theme)
                        assert audit["checked"]>=2 and not audit["failed"] and not audit["unresolved"],audit
                        brand_contrast[theme+"_"+phase]=audit["minimum_ratio"]
                page.emulate_media(color_scheme="dark",reduced_motion="reduce")
        if capture:
            (Path(capture)/str(width)/"receipt.json").write_text(json.dumps({
                "width":width,"input":"touch" if width==390 else "mouse","routes":visited,
                "qa_http":decision.value.status,"share_http":delivery.value.status,
                "selected_delivery":"Đã bàn giao","other_delivery":"Chờ QA",
                "opened_brief":brief["id"],"closed_brief":samples[1][2]["id"],
                "plan_focus":"engine-area-plan","plan_focus_after_login":"engine-area-plan",
                "brand_min_contrast":brand_contrast,
                **({"approved_plan_reads":reads,"qa_doc_id":reviewed["id"],"shared_doc_id":shared["deliverable_id"],
                    "share_review_id":shared["id"],"waiting_doc_id":waiting["id"],
                    "waiting_doc_status":waiting["status"]} if approved else {}),
                "issues":issues},ensure_ascii=False,indent=2),encoding="utf-8")
        browser.close()
    assert not issues,issues
