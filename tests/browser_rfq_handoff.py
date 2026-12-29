"""V2-W02. Two distinct quote requests, independent contact review and a change of Sales assignee."""
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
from time import monotonic
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from knowledge_fixtures import accepted
from test_channel_editions import workforce as workforce_fixture
from test_claim_desk import reader
from test_moc_rfq_studio import prepare_moc_landing
from test_rfq_lead_links import make_inquiries

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_contact_review_is_scoped_to_one_rfq_and_hidden_from_sales(api, workforce, monkeypatch, tmp_path):
    owner, _, _, base, *_ = workforce
    doc, plan, reviewer, request = prepare_moc_landing(api, workforce, monkeypatch)
    first, second = make_inquiries(api, owner, reviewer, plan, doc, request)
    source = first["value"]["landing_source"]
    root = base + "/campaigns/" + plan["campaign_id"]
    desk, links = root + "/business-desk", root + "/rfq-links/"
    leads = base + "/clients/" + source["client_id"] + "/leads"
    rfq, other = first["entity_id"], second["entity_id"]
    path = links + rfq
    phone, other_phone = "0900000678", "0900000543"
    previous, seller = reader(api, owner, "viewer"), reader(api, owner, "viewer")

    def get(url):
        return accepted(api.get(url, headers=owner["headers"]))

    def record(event, number, name):
        terms = get(links + event["entity_id"])
        assert terms["source_id"] == event["id"]
        return accepted(api.post(leads + "/forms", headers=owner["headers"], json={
            "key": terms["form_key"], "synthetic": True, "brand_id": source["brand_id"],
            "form": "Phiếu tư vấn", "page": "/bao-gia", "received_at": event["recorded_at"],
            "name": name, "phone": number, "email": None, "need": "Hỏi báo giá sản phẩm mẫu",
            "consents": [{"purpose": "quote_request", "wording": "Đồng ý nhận báo giá"}],
        }))

    a = record(first, phone, "Trần Mai")
    for actor, role in ((owner, "marketing_operator"), (reviewer, "marketing_operator"),
                        (previous, "sales_recipient"), (seller, "sales_recipient")):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "key": uuid4().hex, "subject": actor["id"], "role": role, "enabled": True, "expected_revision": 0,
        }))

    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "rfq-links"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors, forbidden = [], {}, [], []
    card_selector = f'#desk-cases article:has(h4:text-is("Yêu cầu báo giá · {rfq}"))'
    selector = card_selector + " details.rfq-link"

    def capture(page, stage, target=selector):
        section = page.locator(target)
        for width, height in ((1440, 900), (820, 1180), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                section.evaluate("e => e.scrollIntoView({block:'center'})")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                label = f"{stage}-{width}-{theme}"
                audit = contrast(page, target, label)
                assert not audit["failed"] and not audit["unresolved"], audit
                assert not no_motion(page)
                views.append(dict(stage=stage, width=width, height=height, theme=theme,
                                  checked=audit["checked"], minimum_ratio=audit["minimum_ratio"]))
                section.screenshot(path=out / f"{label}.png", animations="disabled")

    def enter(page, actor):
        login = page.locator("#login-form")
        login.get_by_label("Email").fill(actor["email"])
        login.get_by_label("Mật khẩu").fill(actor["password"])
        login.get_by_label("Mật khẩu").press("Enter")
        panel = page.locator("#campaign-role-desk")
        panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
        card = page.locator(card_selector)
        expect(card).to_be_visible()
        if actor in (previous, seller):
            expect(panel.locator("article")).to_have_count(1)
            expect(panel.locator(".rfq-link")).to_have_count(0)
            for secret in (other, first["id"], a["lead_id"], a["form_id"], phone, other_phone, "Trần Mai", "Nguyễn Lan"):
                expect(panel).not_to_contain_text(secret)
        else:
            expect(panel.locator("article")).to_have_count(2)
            expect(panel).to_contain_text(other)
        return card

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def workspace(actor):
                page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                page.on("pageerror", lambda error: errors.append(str(error)))
                if actor in (previous, seller):
                    page.on("request", lambda req: forbidden.append(req.method) if "/rfq-links" in req.url else None)
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                return page, enter(page, actor)

            manager, route = workspace(owner)
            other_panel = manager.locator("#desk-cases article").filter(has_text=other).locator("details.rfq-link")
            other_panel.locator("summary").click()
            other_panel.get_by_label("Họ tên mẫu").fill("Nguyễn Lan")
            other_panel.get_by_label("Số điện thoại").fill(other_phone)
            other_panel.get_by_label("Đã đối chiếu đồng ý nhận báo giá").check()
            with manager.expect_response(lambda r: r.url.endswith(leads + "/forms") and r.request.method == "POST") as posted:
                other_panel.get_by_role("button", name="Ghi biểu mẫu thử").click()
            assert [c["purpose"] for c in posted.value.request.post_data_json["consents"]] == ["quote_request"]
            expect(other_panel.get_by_role("button", name="Đề xuất liên kết")).to_be_visible()
            assert get(links + other)["candidate"]["lead_id"] != a["lead_id"]
            other_panel.locator("summary").click()
            review = manager.locator(selector)
            opened = monotonic()
            review.locator("summary").click()
            expect(review).to_have_attribute("data-state", "separate")
            contact = review.get_by_label("Số điện thoại")
            expect(contact).to_have_value("")
            timings["open_ms"] = round((monotonic() - opened) * 1000)
            contact.fill(phone)
            review.get_by_role("button", name="Đề xuất liên kết", exact=True).press("Enter")
            expect(review).to_have_attribute("data-state", "pending")
            expect(review.get_by_role("button", name="Duyệt liên kết", exact=True, disabled=False)).to_have_count(0)
            pending = get(path)["proposal"]
            assert pending["form_id"] == a["form_id"] and pending["lead_id"] == a["lead_id"]
            assert pending["actor"] == owner["id"] and pending["source_id"] == first["id"]

            checker, _ = workspace(reviewer)
            check = checker.locator(selector)
            check.locator("summary").press("Enter")
            expect(check).to_have_attribute("data-state", "pending")
            evidence = check.get_by_label("Số điện thoại")
            expect(evidence).to_have_value("")
            capture(checker, "pending")
            evidence.fill(phone)
            started = monotonic()
            with checker.expect_response(lambda r: r.url.endswith(path + "/decisions") and r.request.method == "POST") as response:
                check.get_by_role("button", name="Duyệt liên kết", exact=True).tap()
            approval = response.value
            assert approval.ok and approval.json()["actor"] == reviewer["id"]
            expect(check).to_have_attribute("data-state", "approved")
            timings["approve_ms"] = round((monotonic() - started) * 1000)
            assert get(path)["lead_id"] == a["lead_id"] and get(links + other)["state"] == "separate"
            capture(checker, "approved")

            # Refresh the operator's stale card before assigning. Accepting is a business
            # decision on a single RFQ and gives the recipient no access to the lead record.
            review.get_by_role("button", name="Kiểm tra lại", exact=True).click()
            expect(review).to_have_attribute("data-state", "approved")
            route.get_by_label("Thao tác").select_option("assign")
            target = route.get_by_label("Mã người nhận")
            assert target.evaluate("(el,id)=>[...el.list.options].some(o=>o.value===id)", previous["id"])
            target.fill(previous["id"])
            due = (datetime.now() + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M")
            route.get_by_label("Hạn phản hồi Sales").fill(due)
            route.get_by_role("button", name="Ghi nhận", exact=True).press("Enter")
            expect(route).to_contain_text("Đã phân công · Lần cập nhật 2")
            old_page, stale = workspace(previous)
            stale.get_by_label("Thao tác").select_option("accept")
            stale.get_by_label("Nhận xét và lý do").fill("Đã đọc yêu cầu trước khi chuyển ca.")
            route.get_by_label("Thao tác").select_option("reassign")
            route.get_by_label("Mã người nhận").fill(seller["id"])
            route.get_by_label("Nhận xét và lý do").fill("Chuyển sang ca trực kế tiếp.")
            route.get_by_role("button", name="Ghi nhận", exact=True).press("Enter")
            expect(route).to_contain_text("Đã phân công · Lần cập nhật 3")
            sales_path = desk + "/sales_recipient/decisions"
            with old_page.expect_response(lambda r: r.url.endswith(sales_path) and r.request.method == "POST") as refused:
                stale.get_by_role("button", name="Ghi nhận", exact=True).press("Enter")
            assert refused.value.status == 404
            expect(stale).to_have_count(0)

            sales, assigned = workspace(seller)
            assigned.get_by_label("Thao tác").select_option("accept")
            note = "Đã nhận đúng phiếu để kiểm tra báo giá."
            assigned.get_by_label("Nhận xét và lý do").fill(note)
            started = monotonic()
            assigned.get_by_role("button", name="Ghi nhận", exact=True).press("Enter")
            expect(assigned).to_contain_text("Sales đã nhận · Lần cập nhật 4")
            timings["accept_ms"] = round((monotonic() - started) * 1000)
            sales.reload()
            assigned = enter(sales, seller)
            expect(assigned).to_contain_text(note)
            expect(assigned).to_contain_text("Hạn phản hồi Sales")
            capture(sales, "sales-reloaded", card_selector)
            assigned.locator("details.rfq-advice summary").click()
            expect(assigned.locator("details.rfq-advice")).to_have_attribute("data-state", "ready")
            manager.get_by_role("button", name="Đọc lại bàn giao", exact=True).click()
            expect(route).to_contain_text(note)

            # Consent is scoped to this form. Replaying the old acknowledgement must
            # not restore the link or silently apply it to the second visitor.
            lead = leads + "/" + a["lead_id"]
            accepted(api.post(lead + "/withdrawals", headers=owner["headers"], json={
                "key": uuid4().hex, "expected_revision": get(lead)["revision"],
                "form_id": a["form_id"], "purpose": "quote_request",
            }))
            replay = accepted(api.post(path + "/decisions", headers=reviewer["headers"], json=approval.request.post_data_json))
            assert replay == approval.json()
            check.get_by_role("button", name="Kiểm tra lại", exact=True).tap()
            expect(check).to_have_attribute("data-state", "suspended")
            assert get(path)["reason"] == "no_quote_permission"
            assert get(links + other)["state"] == "separate"
            assert not get(links.rstrip("/") + "?lead_id=" + a["lead_id"])["rfqs"]
            expect(checker.locator(card_selector).get_by_label("Thao tác")).to_be_disabled()
            capture(checker, "suspended")
            assigned.locator("details.rfq-quote summary").click()
            with sales.expect_response(lambda r: r.url.endswith("/sales_recipient/decisions")) as blocked:
                assigned.get_by_role("button", name="Lưu bản báo giá", exact=True).click()
            assert blocked.value.status == 409
            expect(assigned).to_contain_text("Đã dừng xử lý báo giá")
            expect(assigned.get_by_label("Thao tác")).to_have_value("reject")
            expect(assigned.locator('option[value="quote"]')).to_have_count(0)
            checker.on("dialog", lambda dialog: dialog.accept())
            check.get_by_role("button", name="Thu hồi liên kết", exact=True).press("Enter")
            expect(check).to_have_attribute("data-state", "revoked")
            assert get(path)["state"] == "revoked"
            assert not forbidden and not errors, (forbidden, errors)
            (out / "metrics.json").write_text(json.dumps({
                "browser": browser.version, "synthetic": True, "database": "SQLite", "timings": timings,
                "former_assignee_status": refused.value.status, "sales_link_requests": len(forbidden), "views": views,
            }, indent=2), encoding="utf8")
        finally:
            browser.close()
