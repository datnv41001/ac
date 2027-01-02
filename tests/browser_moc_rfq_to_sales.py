"""Click the real Landing form, route the resulting inquiry, and read the Sales card."""
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from knowledge_fixtures import accepted
from test_channel_editions import workforce  # noqa: F401
from test_claim_desk import reader
from test_moc_rfq_studio import prepare_moc_landing


def login(browser, origin, tenant, actor, view, width):
    page = browser.new_page(viewport={"width": width, "height": 900})
    page.goto(f"{origin}/?workspace={tenant}#/{view}")
    form = page.locator("#login-form")
    form.get_by_label("Email").fill(actor["email"])
    form.get_by_label("Mật khẩu").fill(actor["password"])
    form.get_by_role("button").click()
    expect(page.locator("#workspace")).to_be_visible()
    page.evaluate("view => location.hash='/'+view", view)
    return page


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("layout,qty,area,days,width", [
    ("project", 1, "south", "7", 1280), ("specification", 8, "north", "2", 820),
    ("quick", 100, "north", "7", 390)])
def test_click_to_sales(api, workforce, monkeypatch, layout, qty, area, days, width):  # noqa: F811
    doc, plan, qa, req = prepare_moc_landing(api, workforce, monkeypatch)
    owner, _, _, base, *_ = workforce
    prod = doc + "/studio/production"
    pack = accepted(api.post(prod, headers=owner["headers"], json=req | {"expected_version":0, "landing_layout":layout}))
    accepted(api.post(prod + "/" + pack["id"] + "/approve", headers=qa["headers"], json={
        "expected_digest":pack["digest"], "note":"Kiểm phiên bản thử theo brief Mộc và form RFQ."}))
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    seller = reader(api, owner, "viewer")
    for actor, role in ((owner,"marketing_operator"), (seller,"sales_recipient")):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={"key":uuid4().hex,
            "subject":actor["id"],"role":role,"enabled":True,"expected_revision":0}))

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = login(browser, origin, owner["tenant"], owner, "reviews", width)
            panel = page.locator("#review-panel")
            panel.get_by_text("Soạn và bàn giao cho khách", exact=True).click()
            panel.get_by_label("Bản làm việc").select_option(doc.rsplit("/",1)[1])
            studio = panel.locator(".marketing-studio")
            studio.locator("summary").first.click()
            studio.locator(".studio-nav").get_by_role("button",name="Nội dung trang",exact=True).click()
            host = studio.locator(".production-studio")
            host.locator("summary").first.click()
            iframe = host.locator('iframe[title="Trang đích sandbox"]')
            frame = iframe.content_frame
            expect(frame.locator("body")).to_have_class(layout)
            page_digest = sha256(iframe.get_attribute("srcdoc").encode()).hexdigest()
            assert page_digest == pack["files"]["landing.html"]["sha256"]
            terms = frame.locator(".terms")
            expect(terms).to_contain_text("Phạm vi áp dụng: HN")
            expect(terms).to_contain_text("430.000 VND / 1 hộp")
            expect(frame.locator('label').filter(has=frame.locator('[name=box_count]'))).to_contain_text("Giới hạn biểu mẫu thử: 1–100 hộp")
            host.get_by_role("button", name="Bắt đầu phiên thử").click()
            expect(host).to_contain_text("Đã ghi một lượt mở trang tổng hợp")
            quantity = frame.get_by_role("spinbutton")
            for invalid in ("0", "101"):
                quantity.fill(invalid)
                assert not quantity.evaluate("e=>e.checkValidity()")
            quantity.fill(str(qty))
            frame.locator("[name=destination]").select_option(area)
            frame.locator("[name=need_date]").select_option(days)
            consent = frame.get_by_role("checkbox")
            assert not consent.evaluate("e=>e.form.checkValidity()")
            consent.check()
            button = frame.get_by_role("button", name="Yêu cầu báo giá", exact=True)
            with page.expect_response(lambda res: res.url.endswith("/submissions") and res.request.method=="POST") as send:
                button.click()
            assert send.value.ok
            submitted = send.value.json()
            expect(frame.get_by_role("status")).to_contain_text(submitted["id"])
            ident = submitted["entity_id"]
            record = submitted["value"]
            assert record["landing_digest"] == pack["digest"] and record["state"] == "qualified"
            assert record["intake"]["answers"] == {"box_count":qty,"destination":area,"need_date":days}
            assert record["intake"]["consent"] == {"purpose":"quote_request","granted":True}
            required = date.fromisoformat(record["required_date"])
            assert required == datetime.fromisoformat(record["occurred_at"]).date() + timedelta(days=int(days))

            manager = login(browser, origin, owner["tenant"], owner, "campaigns", 1280)
            route = manager.locator("#campaign-role-desk")
            route.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
            assignment = route.locator("article").filter(has=manager.get_by_role("heading", name="Yêu cầu báo giá · "+ident))
            assignment.get_by_label("Thao tác").select_option("assign")
            assignment.get_by_label("Người nhận").select_option(seller["id"])
            with manager.expect_response(lambda res: res.url.endswith("/marketing_operator/decisions") and res.request.method=="POST") as routed:
                assignment.get_by_role("button",name="Ghi nhận").click()
            assert routed.value.ok
            assigned = routed.value.json()
            sales = login(browser, origin, owner["tenant"], seller, "campaigns", width)
            screen = sales.locator("#campaign-role-desk")
            with sales.expect_response(lambda res: res.url.endswith("/sales_recipient/inbox") and res.ok) as inbox:
                screen.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
            row, = [x["value"] for x in inbox.value.json()["items"] if x["value"]["id"] == ident]
            assert row["assignee_id"] == seller["id"] and row["intake"] == record["intake"]
            card = screen.locator("article").filter(has=sales.get_by_role("heading",name="Yêu cầu báo giá · "+ident))
            for value in [str(qty)+" hộp", "Cơ sở thử "+("A" if area=="north" else "B"),
                          "Sau hai ngày" if days=="2" else "Sau một tuần",
                          "Ngày cần · "+required.strftime("%d/%m/%Y"),
                          "Đồng ý khi gửi phiếu · Yêu cầu báo giá · Đã đồng ý"]:
                expect(card).to_contain_text(value)
            if dest := os.getenv("AMC_MOC_CLICK_EVIDENCE"):
                out = Path(dest)
                out.mkdir(exist_ok=True, parents=True)
                card.screenshot(path=out / (layout+"-sales.png"))
                receipt = {"scope":"Chrome localhost + SQLite; seeded completed worker; synthetic actors",
                    "layout":layout, "width":width, "sku":plan["sku"], "html_sha256":page_digest,
                    "package_id":pack["id"], "package_digest":pack["digest"], "inquiry":ident,
                    "submission_receipt":submitted["id"], "assignment_receipt":assigned["id"],
                    "answers":record["intake"]["answers"], "consent":record["intake"]["consent"],
                    "occurred_at":record["occurred_at"], "required_date":row["required_date"],
                    "sales_state":row["state"], "visible_card":card.inner_text()}
                (out / (layout+".json")).write_bytes(json.dumps(receipt,ensure_ascii=False,indent=2).encode())
            if layout == "specification":
                page.evaluate("location.hash='/campaigns'")
                page.locator("#engine-select").select_option(plan["campaign_id"])
                bars = page.locator("#engine-dashboard .funnel-bar")
                expect(bars).to_have_count(5)
                expect(bars.first).to_have_attribute("max","1")
                expect(bars.first).to_have_attribute("value","1")
                expect(bars.last).to_have_attribute("value","0")
        finally:
            browser.close()
