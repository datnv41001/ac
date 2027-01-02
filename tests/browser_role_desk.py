"""A scoped service staff viewer settles an actual synthetic assignment through Chromium."""
from datetime import datetime,timedelta,timezone
import json
import os
from pathlib import Path
from time import monotonic
from uuid import uuid4

import pytest
from playwright.sync_api import expect,sync_playwright

from browser_c3_content_gate import client,local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from c3_browser_themes import capture_themes
from knowledge_fixtures import accepted
from test_campaign_appointments import service_campaign
from test_claim_desk import reader
from test_channel_editions import workforce  # noqa: F401
from test_production_studios import rehearsal


@pytest.mark.parametrize("api",["sqlite"],indirect=True)
def test_service_employee_inbox_and_switch(api,agency):
    owner,root,plan,_,other=service_campaign(api,agency)
    operator,staff=reader(api,owner,"viewer"),reader(api,owner,"viewer")
    for member,role in [(operator,"marketing_operator"),(staff,"service_assignee")]:
        accepted(api.post(root+"/business-desk/grants",headers=owner["headers"],json={"subject":member["id"],"role":role,"enabled":True,
                                                                                  "expected_revision":0,"key":uuid4().hex}))
    when=datetime.now(timezone.utc)-timedelta(days=1)
    def time_at(h):return (when+timedelta(hours=h)).isoformat()
    common={"appointment_id":"bao-tri-03","plan_id":plan["id"]}
    accepted(api.post(root+"/sandbox/commands",headers=owner["headers"],json={"kind":"appointment","request_id":uuid4().hex,**common,
        "contract":"service-appointment/1","product_id":plan["product_id"],"unit":plan["selling_unit"],"quantity":"2","location":"Xưởng thử nghiệm",
        "service_scope":"Kiểm tra máy bơm tuần hoàn","contact_purpose":"appointment_request","occurred_at":time_at(0),"requested_for":time_at(3)}))
    for i,(step,extra) in enumerate([("confirm",{"confirmed_for":time_at(3)}),("assign",{"assignee_id":staff["id"]})],1):
        accepted(api.post(root+"/business-desk/marketing_operator/decisions",headers=operator["headers"],json={"kind":"appointment_decision",
            "request_id":uuid4().hex,"step":step,"expected_revision":i,"occurred_at":time_at(i),**common,**extra}))
    with local_api() as origin,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page=browser.new_page(viewport={"width":1280,"height":850})
            page.goto(origin+"/?workspace="+owner["tenant"]+"#/campaigns")
            login=page.locator("#login-form")
            login.get_by_label("Email").fill(staff["email"])
            login.get_by_label("Mật khẩu").fill(staff["password"])
            login.get_by_role("button").click()
            panel=page.locator("#campaign-role-desk")
            selector=panel.get_by_label("Chiến dịch bàn giao")
            started=monotonic()
            selector.select_option(root.rsplit("/",1)[1])
            expect(panel.get_by_role("heading",name="Lịch dịch vụ · bao-tri-03")).to_be_visible()
            timing={"local_inbox_ms":round((monotonic()-started)*1000),"viewports":[]}
            expect(panel.get_by_text("Xưởng thử nghiệm",exact=True)).to_be_visible()
            field=panel.get_by_label("Nhận xét và lý do")
            field.fill("Đã kiểm tra máy bơm tại xưởng thử nghiệm.")
            for label,w,h in (("desktop",1280,850),("tablet",820,1000),("mobile",390,844)):
                page.set_viewport_size({"width":w,"height":h})
                field.focus()
                expect(field).to_be_focused()
                panel.evaluate("el => el.scrollIntoView({block:'start'})")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                timing["viewports"].append({"width":w,"height":h,"content_width":page.evaluate("document.documentElement.scrollWidth")})
                if path:=os.getenv("AMC_DESK_SCREENSHOTS"):
                    folder=Path(path)
                    folder.mkdir(parents=True,exist_ok=True)
                    capture_themes(page,folder/("service-"+label+".png"))
            started=monotonic()
            panel.get_by_role("button",name="Ghi nhận").click()
            expect(panel.get_by_text("Hoàn thành · Lần cập nhật 4")).to_be_visible()
            timing["local_decision_visible_ms"]=round((monotonic()-started)*1000)
            selector.select_option(other.rsplit("/",1)[1])
            expect(panel.get_by_text("Tài khoản chưa được giao vai trò trong chiến dịch này.")).to_be_visible()
            expect(panel).not_to_contain_text("bao-tri-03")
            assert accepted(api.get(root+"/sandbox",headers=owner["headers"]))["appointment_summary"]["completed"]==1
            if path:=os.getenv("AMC_DESK_SCREENSHOTS"):
                (Path(path)/"browser-observations.json").write_text(json.dumps(timing,indent=2)+"\n",encoding="utf8")
        finally:
            browser.close()


@pytest.mark.parametrize("api",["sqlite"],indirect=True)
def test_assigned_sales_consultation(api,workforce,monkeypatch,tmp_path):  # noqa: F811
    cases=json.loads((Path(__file__).parent/"evaluation/department/briefs-v1.json").read_text(encoding="utf-8"))["cases"]
    case=next(c for c in cases if c["id"]=="index-tray")
    out=Path(os.getenv("AMC_DESK_SCREENSHOTS",tmp_path))/"consultation"
    out.mkdir(parents=True,exist_ok=True)
    def inspect(owner,doc,plan,exports):
        root=doc.split("/deliverables/")[0]+"/campaigns/"+plan["campaign_id"]
        desk=root+"/business-desk"
        assigned=reader(api,owner,"viewer")
        for actor,role in ((owner,"marketing_operator"),(assigned,"sales_recipient")):
            accepted(api.post(desk+"/grants",headers=owner["headers"],json={"subject":actor["id"],"role":role,
                     "enabled":True,"expected_revision":0,"key":uuid4().hex}))
        inquiry=next(x for x in accepted(api.get(root+"/sandbox",headers=owner["headers"]))["leads"] if x.get("intake"))
        assert inquiry["state"]=="received" and inquiry["missing"]==["commercial_moq"]
        with local_api() as origin,sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                def open_workspace(actor):
                    page=browser.new_page(viewport={"width":1280,"height":900})
                    page.goto(origin+"/?workspace="+owner["tenant"]+"#/campaigns")
                    login=page.locator("#login-form")
                    login.get_by_label("Email").fill(actor["email"])
                    login.get_by_label("Mật khẩu").fill(actor["password"])
                    login.get_by_role("button").click()
                    panel=page.locator("#campaign-role-desk")
                    panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
                    return page,panel
                manager,route=open_workspace(owner)
                card=route.locator("article").filter(has=manager.get_by_role("heading",name="Yêu cầu báo giá · "+inquiry["id"]))
                card.get_by_label("Thao tác").select_option("refer")
                card.get_by_label("Người nhận").select_option(assigned["id"])
                card.get_by_role("button",name="Ghi nhận").click()
                expect(card).to_contain_text("Đang tư vấn · Lần cập nhật 2")
                expect(card.locator(".desk-wait")).to_have_count(0)
                page,panel=open_workspace(assigned)
                lead=panel.locator("article")
                expect(lead).to_have_count(1)
                lead.get_by_label("Nội dung tư vấn").fill("Khách đã xác nhận bổ sung số lượng.")
                qty=lead.get_by_label("Số lượng khách bổ sung")
                qty.fill("5")
                start=monotonic()
                for width,height in ((1280,900),(820,1000),(390,844)):
                    page.set_viewport_size({"width":width,"height":height})
                    qty.focus()
                    expect(qty).to_be_focused()
                    lead.scroll_into_view_if_needed()
                    for mode in ("light","dark"):
                        page.emulate_media(color_scheme=mode)
                        expect(page.locator("html")).to_have_attribute("data-theme",mode)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                        lead.screenshot(path=out/f"sales-{width}-{mode}.png",animations="disabled")
                mark=monotonic()
                lead.get_by_role("button",name="Ghi nhận").press("Enter")
                expect(lead).to_contain_text("Đủ điều kiện, chờ giao Sales · Lần cập nhật 3")
                expect(lead).to_contain_text("Hồ sơ hiện tại · 5")
                expect(lead.locator(".desk-wait")).to_have_count(0)
                expect(lead.get_by_role("button",name="Ghi nhận")).to_have_count(0)
                elapsed=round((monotonic()-mark)*1000)
                engine=manager.locator("#campaign-engine")
                engine.locator("#engine-select").select_option(plan["campaign_id"])
                block=engine.locator("section").filter(has=manager.get_by_role("heading",name="Yêu cầu từ biểu mẫu đã duyệt")).last
                expect(block.locator(".engine-row").filter(has_text="RFQ đã đủ điều kiện")).to_contain_text("1")
                expect(block.locator(".engine-row").filter(has_text="Báo giá đã phát hành")).to_contain_text("0")
                chooser=route.locator("#desk-campaign")
                chooser.select_option("")
                chooser.select_option(plan["campaign_id"])
                select=card.locator("form select").first
                select.select_option("cancel")
                reason=card.locator("form input[required]")
                expect(reason).to_have_count(1)
                reason.fill("Buyer withdrew the synthetic request after their requirements changed.")
                readings=[]
                selector=f'#desk-cases article:has(h4:has-text("{inquiry["id"]}"))'
                def audit_withdrawal(stage):
                    for width,height in ((1280,900),(820,1000),(390,844)):
                        manager.set_viewport_size({"width":width,"height":height})
                        for mode in ("light","dark"):
                            manager.emulate_media(color_scheme=mode,reduced_motion="reduce")
                            expect(manager.locator("html")).to_have_attribute("data-theme",mode)
                            card.scroll_into_view_if_needed()
                            assert manager.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                            assert card.evaluate("el => el.scrollWidth <= el.clientWidth+1")
                            audit=contrast(manager,selector,f"{width}-{mode}-{stage}")
                            assert not audit["failed"] and not audit["unresolved"], audit
                            assert not no_motion(manager)
                            readings.append({"stage":stage,"viewport":[width,height],"theme":mode,
                                             "text_samples":audit["checked"],"minimum_ratio":audit["minimum_ratio"],
                                             "contrast_failures":0,"unresolved":0,"running_motion":0,"reflow":True})
                            if stage=="withdrawn":
                                card.screenshot(path=out/f"withdrawal-{width}-{mode}.png",animations="disabled")
                audit_withdrawal("before_submit")
                reason.focus()
                reason.press("Tab")
                expect(card.locator("form button")).to_be_focused()
                started=monotonic()
                manager.keyboard.press("Enter")
                expect(card).to_contain_text("Buyer withdrew the synthetic request")
                expect(card.locator("form")).to_have_count(0)
                withdrawn_ms=round((monotonic()-started)*1000)
                audit_withdrawal("withdrawn")
                (out/"withdrawal-observations.json").write_text(json.dumps({
                    "synthetic":True,"browser":browser.version,"scope":"Rendered RFQ card before and after coordinator withdrawal",
                    "keyboard":"Tab from required reason to submit; Enter to withdraw",
                    "submit_to_withdrawn_ms":withdrawn_ms,"readings":readings},indent=2)+"\n",encoding="utf-8",newline="\n")
                (out/"observations.json").write_text(json.dumps({"viewports":[390,820,1280],"themes":["light","dark"],
                    "keyboard_submit":True,"local_decision_to_qualified_ms":elapsed,"capture_seconds":round(monotonic()-start,3)}),encoding="utf-8")
            finally:
                browser.close()
    rehearsal(api,workforce,monkeypatch,case,inspect)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_marketing_reads_sales_decisions_after_reload(api, agency, tmp_path):
    from test_campaign_role_desk import rfq_handoff

    owner, desk, plan, operator, sales, _, sibling = rfq_handoff(api, agency)
    output = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "sales-feedback"
    output.mkdir(parents=True, exist_ok=True)
    taken = "Đủ thông tin để lập báo giá."
    refused = "Xưởng không kịp giao hàng trước ngày khách yêu cầu."
    note = "Kiểm tra lại số lượng <b>đợt 2</b>"
    accepted(api.post(desk + "/business_owner/decisions", headers=owner["headers"], json={
        "request_id": uuid4().hex, "kind": "review_feedback", "plan_id": plan["id"], "entity": "leads",
        "entity_id": "rfq-102", "expected_revision": 2, "note": note}))
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def enter(page, actor):
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                panel = page.locator("#campaign-role-desk")
                selector = panel.get_by_label("Chiến dịch bàn giao")
                expect(selector).to_be_visible()
                selector.select_option(plan["campaign_id"])
                return panel

            def workspace(actor, **options):
                page = browser.new_page(viewport={"width": 1440, "height": 900}, **options)
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                return page, enter(page, actor)

            seller, panel = workspace(sales)
            expect(panel.locator(".desk-wait")).to_have_count(2)
            card = panel.locator("article").filter(has_text="rfq-101")
            for step, reason, version in [("accept", taken, 3), ("reject", refused, 4)]:
                card.get_by_label("Thao tác").select_option(step)
                text = card.get_by_label("Nhận xét và lý do")
                text.fill(reason)
                text.press("Tab")
                if step == "reject":  # a request with an opportunity also asks for an optional group, between the reason and the button
                    expect(card.get_by_label("Nhóm phản hồi cho Marketing")).to_be_focused()
                    seller.keyboard.press("Tab")
                expect(card.get_by_role("button", name="Ghi nhận")).to_be_focused()
                seller.keyboard.press("Enter")
                expect(card).to_contain_text(f"Lần cập nhật {version}")
                expect(card.locator(".desk-wait")).to_have_count(0)
            seller.close()
            page, panel = workspace(operator, has_touch=True)
            expect(panel).to_contain_text("Đã từ chối · Lần cập nhật 4")
            page.reload()
            start = monotonic()
            panel = enter(page, operator)
            rejected = panel.locator("article").filter(has_text="rfq-101")
            pending = panel.locator("article").filter(has_text="rfq-102")
            expect(rejected).to_contain_text(refused)
            elapsed = round(1000 * (monotonic() - start))
            expect(rejected).to_contain_text(taken)
            expect(rejected).to_contain_text("Yêu cầu đã đóng")
            expect(pending).to_contain_text("Chưa xác minh người mua từ riêng phiếu này")
            expect(pending).not_to_contain_text("Yêu cầu đã đóng")
            expect(panel.get_by_text(note, exact=False)).to_be_visible()
            expect(panel.locator("#desk-cases b")).to_have_count(0)
            expect(pending).not_to_contain_text(refused)
            expect(pending).not_to_contain_text(taken)
            choice = panel.get_by_label("Lọc hồ sơ bàn giao")
            draft = pending.get_by_label("Người nhận")
            draft.select_option(operator["id"])
            choice.focus()
            choice.press("ArrowDown")
            expect(choice).to_have_value("assigned")
            expect(rejected).to_be_hidden()
            expect(pending).to_be_visible()
            choice.press("End")
            expect(choice).to_have_value("rejected")
            expect(rejected).to_be_visible()
            expect(pending).to_be_hidden()
            expect(panel.get_by_text(note, exact=False)).to_be_hidden()
            expect(panel.locator("#desk-notice")).to_contain_text("1 yêu cầu")
            readings = []
            for width, height in [(1440, 900), (820, 1000), (390, 844)]:
                page.set_viewport_size({"width": width, "height": height})
                if width == 1440:
                    choice.click()
                else:
                    choice.tap()
                page.keyboard.press("Escape")
                expect(choice).to_have_value("rejected")
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    assert rejected.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                    audit = contrast(page, "#desk-cases article:visible", f"{width}-{theme}")
                    assert not audit["failed"] and not audit["unresolved"]
                    readings.append(dict(width=width, theme=theme, contrast=audit["minimum_ratio"]))
                    panel.screenshot(path=output / f"{width}-{theme}.png", animations="disabled")
            choice.select_option("accepted")
            expect(panel.locator("#desk-cases article:visible")).to_have_count(0)
            expect(panel.locator("#desk-notice")).to_contain_text("Không có")
            choice.select_option("all")
            expect(draft).to_have_value(operator["id"])
            draft.select_option("")
            accepted(api.post(desk + "/grants", headers=owner["headers"], json={
                "key": uuid4().hex, "subject": operator["id"], "role": "reviewer", "enabled": True, "expected_revision": 0}))
            page.locator("#refresh").press("Enter")
            roles = panel.get_by_label("Vai trò đang làm việc")
            expect(roles.locator("option")).to_have_count(2)
            roles.select_option("reviewer")
            expect(rejected).to_contain_text("Đã từ chối")
            expect(rejected).not_to_contain_text(refused)
            expect(panel.locator(".desk-queue")).to_have_count(0)
            expect(choice).to_have_count(0)
            roles.select_option("marketing_operator")
            expect(rejected).to_contain_text(refused)
            accepted(api.post(desk + "/grants", headers=owner["headers"], json={
                "key": uuid4().hex, "subject": operator["id"], "role": "reviewer", "enabled": False, "expected_revision": 1}))
            selector = panel.get_by_label("Chiến dịch bàn giao")
            draft.select_option(operator["id"])
            choice.select_option("rejected")
            selector.select_option(sibling.rsplit("/", 1)[1])
            expect(page.locator(".unsaved-dialog")).to_be_visible()
            page.keyboard.press("Escape")
            expect(selector).to_have_value(plan["campaign_id"])
            expect(draft).to_have_value(operator["id"])
            expect(draft).to_be_visible()
            draft.select_option("")
            selector.select_option(sibling.rsplit("/", 1)[1])
            expect(panel).to_contain_text("Tài khoản chưa được giao vai trò")
            expect(panel).not_to_contain_text(refused)
            expect(choice).to_have_count(0)
            selector.select_option(plan["campaign_id"])
            expect(rejected).to_contain_text(refused)
            accepted(api.post(desk + "/grants", headers=owner["headers"], json={
                "key": uuid4().hex, "subject": operator["id"], "role": "marketing_operator", "enabled": False, "expected_revision": 1}))
            page.locator("#refresh").press("Enter")
            expect(panel).to_contain_text("Tài khoản chưa được giao vai trò")
            expect(panel).not_to_contain_text(refused)
            expect(choice).to_have_count(0)
            accepted(api.post(desk + "/grants", headers=owner["headers"], json={
                "key": uuid4().hex, "subject": operator["id"], "role": "marketing_operator", "enabled": True, "expected_revision": 2}))
            page.locator("#refresh").press("Enter")
            expect(rejected).to_contain_text(refused)
            accepted(api.post(desk + "/grants", headers=owner["headers"], json={
                "key": uuid4().hex, "subject": operator["id"], "role": "marketing_operator", "enabled": False, "expected_revision": 3}))
            pending.get_by_label("Thao tác").select_option("cancel")
            pending.get_by_label("Nhận xét và lý do").fill("Quyền đã thu hồi")
            pending.get_by_role("button", name="Ghi nhận").press("Enter")
            expect(panel).to_contain_text("Tài khoản chưa được giao vai trò")
            expect(panel).not_to_contain_text(refused)
            (output / "metrics.json").write_text(json.dumps(dict(browser=browser.version, login_to_feedback_ms=elapsed,
                synthetic=True, readings=readings), indent=2), encoding="utf8")
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_sales_queue_priority_access_filter_and_draft(api, agency, tmp_path):
    import re
    from test_campaign_role_desk import rfq_handoff

    owner, desk, plan, operator, sales, _, _ = rfq_handoff(api, agency)
    output = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "queue"
    output.mkdir(parents=True, exist_ok=True)
    new = reader(api, owner, "viewer")

    def grant(actor, enabled, revision):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "subject": actor["id"], "role": "sales_recipient", "enabled": enabled,
            "expected_revision": revision, "key": uuid4().hex}))

    grant(new, True, 0)
    accepted(api.post(desk + "/marketing_operator/decisions", headers=operator["headers"], json={
        "kind": "sales", "plan_id": plan["id"], "rfq_id": "rfq-101", "step": "reassign", "expected_revision": 2,
        "assignee_id": new["id"], "occurred_at": (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat(),
        "reason": "Đổi ca", "request_id": uuid4().hex}))
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900}, has_touch=True)
            page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(operator["email"])
            login.get_by_label("Mật khẩu").fill(operator["password"])
            login.get_by_label("Mật khẩu").press("Enter")
            panel = page.locator("#campaign-role-desk")
            panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
            cards = panel.locator("#desk-cases article")
            expect(cards.first).to_contain_text("rfq-102")
            expect(cards.first).to_contain_text("Chờ Sales nhận · 1 giờ")
            expect(cards.last).to_contain_text(re.compile(r"Chờ Sales nhận · 1[0-9] phút"))
            expect(panel).to_contain_text("2 phiếu chờ Sales nhận")
            expect(panel).not_to_contain_text("quá hạn")
            grant(sales, False, 1)
            refresh = panel.get_by_role("button", name="Đọc lại bàn giao")
            started = monotonic()
            refresh.press("Enter")
            expect(cards.first).to_contain_text("Người nhận chưa có quyền")
            elapsed = round((monotonic() - started) * 1000)
            expect(refresh).to_be_focused()
            expect(cards.last).not_to_contain_text("Người nhận chưa có quyền")
            expect(panel).to_contain_text("1 cần kiểm tra quyền")
            draft = cards.last.get_by_label("Người nhận")
            draft.select_option(operator["id"])
            choice = panel.get_by_label("Lọc hồ sơ bàn giao")
            choice.select_option("access")
            expect(cards.last).to_be_hidden()
            expect(cards.first).to_be_visible()
            expect(panel.locator("#desk-notice")).to_contain_text("1 yêu cầu")
            refresh.tap()
            expect(page.locator(".unsaved-dialog")).to_be_visible()
            page.keyboard.press("Escape")
            expect(draft).to_be_visible()
            expect(draft).to_be_focused()
            expect(draft).to_have_value(operator["id"])
            draft.select_option("")
            choice.select_option("access")
            readings = []
            for width, height in [(1440, 900), (820, 1000), (390, 844)]:
                page.set_viewport_size({"width": width, "height": height})
                if width==1440:
                    choice.click()
                else:
                    choice.tap()
                page.keyboard.press("Escape")
                expect(choice).to_have_value("access")
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    assert cards.first.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                    audit = contrast(page, "#desk-cases article:visible", f"{width}-{theme}")
                    assert not audit["failed"] and not audit["unresolved"]
                    summary = contrast(page, "#desk-controls .desk-queue", f"{width}-{theme}")
                    assert not summary["failed"] and not summary["unresolved"]
                    assert not no_motion(page)
                    readings.append(dict(width=width, theme=theme, contrast=audit["minimum_ratio"],
                                         summary_contrast=summary["minimum_ratio"]))
                    # Chromium can include off-viewport fixed elements in a tall element capture.
                    # Audit at the actual viewport first, then fit the whole panel for the evidence.
                    assert page.locator(".skip-link").evaluate("el => el.getBoundingClientRect().bottom <= 0")
                    capture_height = max(height, panel.evaluate("e => e.offsetHeight + 20"))
                    page.set_viewport_size({"width": width, "height": capture_height})
                    panel.evaluate("e => e.scrollIntoView({block:'start'})")
                    panel.screenshot(path=output / f"{width}-{theme}.png", animations="disabled")
                    page.set_viewport_size({"width": width, "height": height})
            cards.first.get_by_label("Thao tác").select_option("reassign")
            cards.first.get_by_label("Người nhận").select_option(new["id"])
            cards.first.get_by_label("Nhận xét và lý do").fill("Chuyển cho người có quyền")
            cards.first.get_by_role("button", name="Ghi nhận").tap()
            expect(cards.first).to_contain_text("rfq-101")
            expect(cards.last).to_contain_text(re.compile(r"Chờ Sales nhận · (Dưới 1|[1-9]) phút"))
            expect(panel).not_to_contain_text("Người nhận chưa có quyền")
            choice.select_option("access")
            expect(panel.locator("#desk-cases article:visible")).to_have_count(0)
            page.close()
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
            page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
            for attempt in range(2):
                if attempt:
                    page.reload()
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(new["email"])
                login.get_by_label("Mật khẩu").fill(new["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                panel = page.locator("#campaign-role-desk")
                selector = panel.get_by_label("Chiến dịch bàn giao")
                expect(selector).to_be_visible()
                started = monotonic()
                selector.select_option(plan["campaign_id"])
                expect(panel).to_contain_text("2 phiếu chờ Sales nhận")
                ready = round((monotonic() - started) * 1000)
                expect(panel.get_by_label("Lọc hồ sơ bàn giao")).to_have_count(0)
                cards = panel.locator("#desk-cases article")
                expect(cards.first).to_contain_text("rfq-101")
                expect(cards.last).to_contain_text("rfq-102")
                expect(cards.last).to_contain_text(re.compile(r"Chờ Sales nhận · (Dưới 1|[1-9]) phút"))
            cards.last.get_by_label("Thao tác").select_option("accept")
            cards.last.get_by_label("Nhận xét và lý do").fill("Nhận phiếu sau khi chuyển ca")
            cards.last.get_by_role("button", name="Ghi nhận").tap()
            expect(panel).to_contain_text("1 phiếu chờ Sales nhận")
            expect(cards.last).to_contain_text("Sales đã nhận")
            expect(cards.last.locator(".desk-wait")).to_have_count(0)
            metrics = dict(local_refresh_ms=elapsed, sales_inbox_ms=ready, views=readings)
            (output / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_call_is_written_down_in_one_form(api, agency, monkeypatch, tmp_path):
    from test_campaign_role_desk import Counter
    from test_rfq_quotes import withdraw_stock

    c = Counter(api, agency, monkeypatch)
    place = c.place("SR-01")
    output = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "new-request"
    output.mkdir(parents=True, exist_ok=True)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def workspace(actor):
                page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
                page.goto(origin + "/?workspace=" + c.owner["tenant"] + "#/campaigns")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                panel = page.locator("#campaign-role-desk")
                panel.get_by_label("Chiến dịch bàn giao").select_option(c.cid)
                return page, panel

            page, panel = workspace(c.seller)
            box, notice = panel.locator("#rfq-new"), panel.locator("#rfq-new-notice")
            box.locator("summary").press("Enter")
            channel, answer = box.get_by_label("Khách liên hệ qua"), box.get_by_label("Khách có đồng ý nhận báo giá không")
            expect(channel).to_be_focused()
            expect(box).to_contain_text("Mặt hàng · " + c.plan["product"])
            # When, how many and by what day: no field takes a name or a telephone number.
            assert box.locator("input").evaluate_all("all => all.map(e => e.type)") == ["datetime-local", "number", "date"]
            # A call about which only the channel is known: written by keyboard alone.
            channel.press("ArrowDown")
            expect(channel).to_have_value("phone")
            answer.focus()
            answer.press("End")
            expect(box).to_contain_text("Phiếu chỉ để đếm. Khách chưa đồng ý nên không ghi nơi nhận")
            expect(box.get_by_label("Nơi nhận hàng hoặc làm dịch vụ")).to_have_count(0)
            answer.press("Tab")
            expect(box.get_by_role("button", name="Lưu phiếu")).to_be_focused()
            page.keyboard.press("Enter")
            expect(notice).to_contain_text("Còn thiếu số lượng, ngày cần. Khách chưa đồng ý nhận báo giá nên phiếu chỉ để đếm.")
            expect(box.locator("summary")).to_be_focused()
            silent, = c.journal()
            assert silent["value"]["channel"] == "phone" and silent["value"]["state"] == "received"

            page.keyboard.press("Enter")
            channel.select_option("zalo")
            answer.select_option("yes")
            through, words = box.get_by_label("Khách đồng ý qua"), box.get_by_label("Khách nói gì")
            expect(through).to_have_value("message")
            box.get_by_label("Gặp khách ở đâu").select_option(place["id"])
            box.get_by_label("Số lượng (hộp)").fill("5")
            box.get_by_label("Ngày cần").fill("2027-02-01")
            words.fill("Khách nhắn cứ gửi giá cho năm hộp.")
            where = box.get_by_label("Nơi nhận hàng hoặc làm dịch vụ")
            where.fill("Kho số 2, gọi 0900 000 678")
            save = box.get_by_role("button", name="Lưu phiếu")
            save.click()
            expect(box.locator("#rfq-form-notice")).to_contain_text("không được có số điện thoại")
            expect(words).to_have_value("Khách nhắn cứ gửi giá cho năm hộp.")
            assert len(c.journal()) == 1
            where.fill("Kho số 2, khu thử nghiệm")
            readings = []
            for width, height in [(1440, 900), (820, 1000), (390, 844)]:
                page.set_viewport_size({"width": width, "height": height})
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    assert box.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                    assert box.locator("button,input,select,summary").evaluate_all("all => all.every(e => e.getBoundingClientRect().height >= 40)")
                    audit = contrast(page, "#rfq-new", f"{width}-{theme}")
                    assert not audit["failed"] and not audit["unresolved"], audit
                    assert not no_motion(page)
                    readings.append(dict(width=width, theme=theme, contrast=audit["minimum_ratio"]))
                    box.screenshot(path=output / f"{width}-{theme}.png", animations="disabled")
            save.dblclick()
            expect(notice).to_contain_text("Phiếu đang chờ điều phối giao người phụ trách.")
            made = c.journal()[1:]
            assert len(made) == 1 and made[0]["value"]["state"] == "qualified" and made[0]["value"]["place_id"] == place["id"]
            expect(panel.locator("#desk-cases article")).to_have_count(0)
            notice.screenshot(path=output / "saved.png", animations="disabled")

            # An answer that is lost on the way: the second attempt is the same request.
            page.set_viewport_size({"width": 1440, "height": 900})
            box.locator("summary").click()
            answer.select_option("no")
            lost = []

            def lose(route):
                lost.append(route.request.post_data_json["request_id"])
                if len(lost) == 1:
                    route.fetch()
                    route.abort()
                else:
                    route.continue_()
            page.route("**/sales_recipient/decisions", lose)
            save.click()
            expect(box.locator("#rfq-form-notice")).to_contain_text("máy không tạo phiếu thứ hai")
            save.click()
            expect(notice).to_contain_text("phiếu chỉ để đếm")
            assert len(lost) == 2 and len(set(lost)) == 1 and len(c.journal()) == 3

            # The coordinator reads what was said and gives it to somebody.
            desk, board = workspace(c.operator)
            card = board.locator("article").filter(has=desk.get_by_role("heading", name="Yêu cầu báo giá · " + made[0]["entity_id"]))
            expect(card).to_contain_text("Khách liên hệ qua · Zalo")
            expect(card).to_contain_text("Khách cần · 5 hộp · ngày 01/02/2027")
            expect(card).not_to_contain_text("Khách nhắn cứ gửi giá")
            card.screenshot(path=output / "coordinator.png", animations="disabled")
            card.get_by_label("Người nhận").select_option(c.seller["id"])
            card.get_by_role("button", name="Ghi nhận").click()
            expect(card).to_contain_text("Đã phân công")

            # A plan that lost its sources says why and shows no form.
            withdraw_stock(c.api, c.owner, c.base, c.client, c.plan["scope"]["brand_id"])
            page.reload()
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(c.seller["email"])
            login.get_by_label("Mật khẩu").fill(c.seller["password"])
            login.get_by_label("Mật khẩu").press("Enter")
            panel.get_by_label("Chiến dịch bàn giao").select_option(c.cid)
            box.locator("summary").click()
            expect(box).to_contain_text("Điều phối cần cập nhật kế hoạch trước khi ghi phiếu.")
            expect(box.locator("form")).to_have_count(0)
            (output / "metrics.json").write_text(json.dumps(dict(synthetic=True, readings=readings)), encoding="utf-8")
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("place_gone", [False, True])
def test_an_open_form_follows_the_plan_the_clock_and_the_channel(api, agency, monkeypatch, place_gone):
    from test_campaign_role_desk import Counter

    c = Counter(api, agency, monkeypatch)
    place = c.place("SR-01")
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            page.add_init_script("const now=Date.now.bind(Date);Date.now=()=>now()+(window.ahead||0)")
            reads = []

            def older(route):  # the form was opened while another plan was in force, for other goods in another unit
                answer = route.fetch()
                found = answer.json()
                reads.append(found["plan"]["id"])
                if len(reads) == 1:
                    found["plan"] = {"id": "plan-before", "product": "Hàng của kế hoạch cũ", "unit": "kg"}
                elif place_gone:
                    found["places"] = []
                route.fulfill(response=answer, json=found)
            page.route("**/rfq-intake", older)
            page.goto(origin + "/?workspace=" + c.owner["tenant"] + "#/campaigns")
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(c.seller["email"])
            login.get_by_label("Mật khẩu").fill(c.seller["password"])
            login.get_by_label("Mật khẩu").press("Enter")
            panel = page.locator("#campaign-role-desk")
            panel.get_by_label("Chiến dịch bàn giao").select_option(c.cid)
            box, notice = panel.locator("#rfq-new"), panel.locator("#rfq-form-notice")
            box.locator("summary").click()
            channel, save = box.get_by_label("Khách liên hệ qua"), box.get_by_role("button", name="Lưu phiếu")
            channel.select_option("zalo")
            box.get_by_label("Khách có đồng ý nhận báo giá không").select_option("yes")
            through = box.get_by_label("Khách đồng ý qua")
            expect(through).to_have_value("message")
            # The channel is corrected: the consent follows, until somebody chose it by hand.
            channel.select_option("phone")
            expect(through).to_have_value("phone")
            channel.select_option("other")
            expect(through).to_have_value("")
            through.select_option("showroom")
            channel.select_option("phone")
            expect(through).to_have_value("showroom")
            box.get_by_label("Gặp khách ở đâu").select_option(place["id"])
            box.get_by_label("Số lượng (kg)").fill("6")
            box.get_by_label("Nơi nhận hàng hoặc làm dịch vụ").fill("Kho thử nghiệm")
            box.get_by_label("Khách nói gì").fill("Khách bảo cứ gửi giá.")
            save.click()
            if place_gone:  # said aloud, since the form would otherwise be saved without the place somebody chose
                expect(notice).to_contain_text("Nơi gặp khách đã chọn không còn dùng, hãy chọn lại.")
                expect(box.get_by_label("Gặp khách ở đâu")).to_have_value("")
                assert c.journal() == []
                return
            # The new plan is read by itself, and what was typed stays.
            expect(notice).to_contain_text("Kế hoạch vừa đổi. Phiếu này nay ghi cho " + c.plan["product"] + ", tính theo hộp.")
            expect(box).to_contain_text("Mặt hàng · " + c.plan["product"])
            expect(box.get_by_label("Số lượng (hộp)")).to_have_value("6")
            expect(box.get_by_label("Gặp khách ở đâu")).to_have_value(place["id"])
            expect(box.get_by_label("Khách nói gì")).to_have_value("Khách bảo cứ gửi giá.")
            assert len(reads) == 2 and c.journal() == []
            # The clock of this computer runs five minutes fast.
            page.evaluate("window.ahead=300000")
            when = box.get_by_label("Lúc khách liên hệ (giờ Việt Nam)")
            right = when.input_value()
            when.fill(page.evaluate("new Date(Date.now()+7*3600000).toISOString().slice(0,16)"))
            save.click()
            expect(notice).to_contain_text("Giờ khách liên hệ muộn hơn giờ của hệ thống.")
            when.fill(right)
            save.click()
            expect(panel.locator("#rfq-new-notice")).to_contain_text("Phiếu đang chờ điều phối giao người phụ trách.")
            made, = c.journal()
            assert (made["plan_id"], made["value"]["quantity"], made["value"]["location"]) == (c.plan["id"], "6", "Kho thử nghiệm")
            assert made["value"]["manual_consent"]["channel"] == "showroom"
        finally:
            browser.close()
