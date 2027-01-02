"""Real Studio UI over a campaign edition and the local file-backed fixture."""
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_channel_editions import sqlite_channel, workforce  # noqa: F401
from test_claim_desk import reader
from test_seo_qualifiers import omit_condition, submit


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_editor_restores_seo_condition_before_signing(api, workforce, monkeypatch, tmp_path):  # noqa: F811
    owner = workforce[0]
    doc, snap, plan, editor, _, _ = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    bad, fact, offer = omit_condition(api, doc, owner, snap, plan)
    submit(api, doc, editor)
    reviewer = reader(api, owner, "admin")
    folder = Path(os.getenv("AMC_STUDIO_EVIDENCE", tmp_path)) / "seo"
    folder.mkdir(parents=True, exist_ok=True)
    views = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)

            def enter():
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(reviewer["email"])
                login.get_by_label("Mật khẩu").fill(reviewer["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                expect(page.locator("#workspace")).to_be_visible()
                panel = page.locator("#review-panel")
                panel.get_by_text("Soạn và bàn giao cho khách", exact=True).click()
                panel.get_by_label("Bản làm việc").select_option(doc.rsplit("/", 1)[1])
                studio = panel.locator(".marketing-studio")
                studio.locator("summary").first.press("Enter")
                return studio

            page.goto(origin + "/?workspace=" + owner["tenant"] + "#/reviews")
            studio = enter()
            nav = studio.locator(".studio-nav")
            nav.get_by_role("button", name="Nội dung trang", exact=True).press("Enter")
            expect(studio.get_by_role("button", name="Duyệt riêng phần Nội dung trang")).to_be_enabled()
            started = monotonic()
            nav.get_by_role("button", name="SEO", exact=True).press("Enter")
            warning = studio.locator(".studio-blockers")
            expect(warning).to_contain_text("Thiếu điều kiện áp dụng")
            elapsed = round((monotonic() - started) * 1000)
            expect(warning).to_contain_text("Mô tả tìm kiếm")
            expect(studio.get_by_role("button", name="Duyệt riêng phần SEO")).to_be_disabled()
            target = studio.get_by_label("Mô tả tìm kiếm", exact=True)
            expect(target).to_have_value(fact["wording"])
            expect(target).to_have_accessible_description("Thiếu điều kiện áp dụng")
            jump = warning.get_by_role("button", name="Mô tả tìm kiếm", exact=False)
            jump.press("Enter")
            expect(target).to_be_focused()
            box = studio.locator("details").filter(has=page.get_by_role("button", name="Thay câu này", exact=True, include_hidden=True))
            box.locator("summary").first.press("Enter")
            expect(box).to_contain_text(offer["evidence"])
            expect(box.get_by_label("Câu thay thế có thể biên tập")).to_have_value(offer["proposed"])
            for width, height in ((1440, 900), (820, 1000), (390, 844)):
                page.set_viewport_size({"width": width, "height": height})
                if width == 1440:
                    jump.click()
                else:
                    jump.tap()
                expect(target).to_be_focused()
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    assert warning.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                    audit = contrast(page, ".marketing-studio .studio-blockers", f"{width}-{theme}")
                    assert not audit["failed"] and not audit["unresolved"], audit
                    assert not no_motion(page)
                    views.append(dict(width=width, height=height, theme=theme, minimum_ratio=audit["minimum_ratio"]))
                    warning.evaluate("el=>el.scrollIntoView({block:'start'})")
                    page.screenshot(path=folder / f"{width}-{theme}.png", animations="disabled")
            changed = fact["wording"] + " Giữ phần đang viết."
            target.fill(changed)
            apply = box.get_by_role("button", name="Thay câu này", exact=True)
            apply.tap()
            expect(studio.get_by_role("status").first).to_contain_text("Mô tả đã thay đổi")
            expect(target).to_have_value(changed)
            target.fill(fact["wording"])
            apply.tap()
            expect(target).to_be_focused()
            expect(target).to_have_value(offer["proposed"])
            expect(studio.get_by_role("button", name="Duyệt riêng phần SEO")).to_be_disabled()
            previous = accepted(api.get(doc + "/studio", headers=owner["headers"]))
            assert previous["revision"] == bad["revision"] and previous["groups"] == bad["groups"]
            started = monotonic()
            with page.expect_response(lambda r: r.url.endswith(doc + "/studio") and r.request.method == "PATCH") as response:
                studio.get_by_role("button", name="Lưu bản biên tập", exact=True).press("Enter")
            assert response.value.ok
            corrected = response.value.json()
            assert corrected["revision"] == bad["revision"] + 1 and not corrected["quality_issues"]
            assert corrected["groups"]["copy"] == bad["groups"]["copy"]
            expect(warning).to_have_count(0)
            save_ms = round((monotonic() - started) * 1000)
            # The independent reviewer just became the latest editor.
            submit(api, doc, editor)
            page.reload()
            studio = enter()
            studio.locator(".studio-nav").get_by_role("button", name="SEO", exact=True).press("Enter")
            expect(target).to_have_value(offer["proposed"])
            expect(warning).to_have_count(0)
            expect(studio).to_contain_text("Cần người duyệt độc lập khác")
            expect(studio.get_by_role("button", name="Duyệt riêng phần SEO")).to_have_count(0)
            (folder / "metrics.json").write_text(json.dumps({
                "browser": browser.version, "synthetic": True, "open_section_ms": elapsed,
                "saved_to_clear_ms": save_ms, "views": views}, indent=2), encoding="utf8")
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_corrected_seo_landing_reaches_sales_inbox(api, workforce, monkeypatch, tmp_path):  # noqa: F811
    from hashlib import sha256
    from uuid import uuid4
    from agency_fixtures import account
    from browser_moc_rfq_to_sales import login
    from test_seo_qualifiers import check_seo

    owner, buyer, _, base, *_ = workforce
    doc, snap, plan, editor, other, _ = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    check_seo(api, base, owner, buyer, other, account(api, "DifferentAgency"), doc, snap, plan, editor, "sqlite")
    view = accepted(api.get(doc + "/studio", headers=owner["headers"]))
    path = doc + "/studio/production"
    digests = {group: view["asset_digests"][group] for group in ("copy", "seo")}
    package = accepted(api.post(path, headers=owner["headers"], json={
        "kind": "landing", "expected_revision": view["revision"], "expected_version": 0, "landing_layout": "quick",
        "expected_plan_digest": plan["digest"], "expected_groups": digests}))
    qa = reader(api, owner, "admin")
    accepted(api.post(path + "/" + package["id"] + "/approve", headers=qa["headers"], json={
        "expected_digest": package["digest"], "note": "Kiểm tra mô tả tìm kiếm và điều kiện trên trang thử."}))
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    seller = reader(api, owner, "viewer")
    for actor, role in ((owner, "marketing_operator"), (seller, "sales_recipient")):
        accepted(api.post(desk + "/grants", headers=owner["headers"], json={
            "key": uuid4().hex, "subject": actor["id"], "role": role, "enabled": True, "expected_revision": 0}))
    out = Path(os.getenv("AMC_STUDIO_EVIDENCE", tmp_path)) / "handoff"
    out.mkdir(parents=True, exist_ok=True)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = login(browser, origin, owner["tenant"], owner, "reviews", 820)
            panel = page.locator("#review-panel")
            panel.get_by_text("Soạn và bàn giao cho khách", exact=True).click()
            panel.get_by_label("Bản làm việc").select_option(doc.rsplit("/", 1)[1])
            studio = panel.locator(".marketing-studio")
            studio.locator("summary").first.press("Enter")
            studio.locator(".studio-nav").get_by_role("button", name="Nội dung trang", exact=True).click()
            host = studio.locator(".production-studio")
            host.locator("summary").first.click()
            iframe = host.locator('iframe[title="Trang đích sandbox"]')
            frame = iframe.content_frame
            description = view["groups"]["seo"]["meta_description"]
            expect(frame.locator('meta[name="description"]')).to_have_attribute("content", description)
            expect(frame.locator("body")).to_contain_text(CASES[0]["qualifier"])
            html_digest = sha256(iframe.get_attribute("srcdoc").encode()).hexdigest()
            assert html_digest == package["files"]["landing.html"]["sha256"]
            host.get_by_role("button", name="Bắt đầu phiên thử").click()
            expect(host).to_contain_text("Đã ghi một lượt mở trang tổng hợp")
            frame.get_by_role("spinbutton").fill("8")
            frame.locator("[name=destination]").select_option("north")
            frame.locator("[name=need_date]").select_option("7")
            consent = frame.get_by_role("checkbox")
            assert not consent.evaluate("el=>el.form.checkValidity()")
            consent.check()
            with page.expect_response(lambda r: r.url.endswith("/submissions") and r.request.method == "POST") as sent:
                frame.get_by_role("button", name="Yêu cầu báo giá", exact=True).click()
            assert sent.value.ok
            submission = sent.value.json()
            ident, value = submission["entity_id"], submission["value"]
            assert value["landing_digest"] == package["digest"] and value["state"] == "qualified"
            assert value["intake"]["consent"] == {"purpose": "quote_request", "granted": True}
            assert value["intake"]["answers"] == {"box_count": 8, "destination": "north", "need_date": "7"}
            page.close()

            def card_for(actor, width):
                tab = login(browser, origin, owner["tenant"], actor, "campaigns", width)
                panel = tab.locator("#campaign-role-desk")
                panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
                card = panel.locator("article").filter(has=tab.get_by_role("heading", name="Yêu cầu báo giá · " + ident))
                expect(card).to_be_visible()
                return tab, panel, card

            manager, route, assigned = card_for(owner, 1440)
            assigned.get_by_label("Thao tác").select_option("assign")
            assigned.get_by_label("Người nhận").select_option(seller["id"])
            assigned.get_by_role("button", name="Ghi nhận").click()
            expect(route).to_contain_text("1 phiếu chờ Sales nhận")
            sales, screen, card = card_for(seller, 390)
            expect(card).to_contain_text("8 hộp")
            expect(card).to_contain_text("Đồng ý khi gửi phiếu · Yêu cầu báo giá · Đã đồng ý")
            expect(card).to_contain_text("Chưa xác minh người mua")
            expect(card).to_contain_text("Chờ Sales nhận")
            card.screenshot(path=out / "sales-inbox.png", animations="disabled")
            card.get_by_label("Thao tác").select_option("accept")
            reason = "Đã kiểm tra yêu cầu tám hộp và phạm vi giao hàng."
            card.get_by_label("Nhận xét và lý do").fill(reason)
            started = monotonic()
            card.get_by_role("button", name="Ghi nhận").press("Enter")
            expect(screen).to_contain_text("0 phiếu chờ Sales nhận")
            route.get_by_role("button", name="Đọc lại bàn giao").click()
            expect(assigned).to_contain_text(reason)
            elapsed = round((monotonic() - started) * 1000)
            expect(route).to_contain_text("0 phiếu chờ Sales nhận")
            inbox = accepted(api.get(desk + "/sales_recipient/inbox", headers=seller["headers"]))
            accepted_row, = [r["value"] for r in inbox["items"] if r["value"]["id"] == ident]
            assert accepted_row["state"] == "accepted" and accepted_row["landing_digest"] == package["digest"]
            assert accepted_row["intake"] == value["intake"] and accepted_row["plan_id"] == plan["id"]
            assert not inbox["sales_queue"]["entries"]
            (out / "receipt.json").write_text(json.dumps({
                "synthetic": True, "platform": "Chromium / SQLite", "plan": plan["digest"], "source_assets": digests,
                "html_sha256": html_digest, "package_digest": package["digest"], "description": description,
                "submission": submission["id"], "answers": value["intake"]["answers"], "consent": value["intake"]["consent"],
                "sales_state": accepted_row["state"], "accept_to_marketing_refresh_ms": elapsed,
            }, ensure_ascii=False, indent=2), encoding="utf8")
        finally:
            browser.close()
