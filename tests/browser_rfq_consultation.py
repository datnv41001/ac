"""V2-W03. Recheck the terms separately from permission to handle a quote request."""
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from knowledge_fixtures import accepted
from test_channel_editions import workforce as workforce_fixture
from test_rfq_consultation import sqlite_consultation, stop_consent, stop_source
from test_sales_journey_reliability import transition

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_sales_rechecks_permission_and_evidence_after_consultation(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "rfq-advice"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors = [], {}, []

    def capture(page, stage, target):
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

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        def selector(receipt):
            return f'#desk-cases article:has(h4:text-is("Yêu cầu báo giá · {receipt["entity_id"]}"))'

        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        rid = second["entity_id"]
        left, right = selector(first), selector(second)
        advice_path = desk + "/sales_recipient/rfqs/" + rid + "/advice"
        decision_path = desk + "/sales_recipient/decisions"
        with local_api() as origin, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                page.on("pageerror", lambda error: errors.append(str(error)))
                panel = page.locator("#campaign-role-desk")
                left_card, card = page.locator(left), page.locator(right)
                advice = card.locator("details.rfq-advice")
                note = card.get_by_label("Nội dung tư vấn")
                quantity = card.get_by_label("Số lượng khách bổ sung")
                send = card.get_by_role("button", name="Ghi nhận", exact=True)
                refresh = advice.get_by_role("button", name="Kiểm tra lại nguồn", exact=True)

                def enter():
                    form = page.locator("#login-form")
                    form.get_by_label("Email").fill(sales["email"])
                    form.get_by_label("Mật khẩu").fill(sales["password"])
                    form.get_by_label("Mật khẩu").press("Enter")
                    panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
                    expect(card).to_be_visible()
                    expect(left_card).to_be_visible()
                    expect(panel.locator(".rfq-link")).to_have_count(0)

                def read_advice(revision, stage):
                    summary = advice.locator("summary")
                    expect(summary).to_contain_text("Gợi ý tư vấn")
                    summary.focus()
                    expect(summary).to_be_focused()
                    started = monotonic()
                    with page.expect_response(lambda r: r.url.endswith(advice_path)) as response:
                        summary.press("Enter")
                    expect(advice).to_have_attribute("data-state", "ready")
                    timings[stage + "_ms"] = round((monotonic() - started) * 1000)
                    data = response.value.json()
                    assert data["rfq_id"] == rid and data["revision"] == revision and data["state"] == "ready"
                    if revision <= 3:
                        assert data["questions"]
                        for question in data["questions"]:
                            expect(advice.locator(".rfq-questions")).to_contain_text(question["text"])
                    offer = data["offer"]
                    assert offer["source_digest"] and offer["plan_digest"] == plan["digest"]
                    expect(advice.locator(".rfq-offer")).to_contain_text(offer["text"])
                    return offer["text"]

                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                enter()
                # This tab was already open when the first buyer withdrew quote permission.
                left_card.locator("details.rfq-advice summary").click()
                expect(left_card.locator(".rfq-offer")).to_be_visible()
                left_card.get_by_label("Nội dung tư vấn").fill("Kiểm tra nhu cầu trước khi gửi.")
                stop_consent(api, owner, base, first)
                started = monotonic()
                with page.expect_response(lambda r: r.url.endswith(decision_path)) as rejected:
                    left_card.get_by_role("button", name="Ghi nhận", exact=True).click()
                assert rejected.value.status == 409
                expect(left_card).to_contain_text("Đã dừng xử lý báo giá")
                expect(left_card.locator(".rfq-offer")).to_be_hidden()
                expect(left_card.get_by_label("Thao tác")).to_have_value("reject")
                expect(left_card.locator('option[value="consultation"]')).to_have_count(0)
                timings["stop_after_consent_ms"] = round((monotonic() - started) * 1000)
                capture(page, "permission-withdrawn", left)

                read_advice(2, "open")
                capture(page, "consulting", right + " details.rfq-advice")
                draft = "Khách xác nhận cần bốn hộp. Vẫn thiếu số lượng tối thiểu."
                note.fill(draft)
                quantity.fill("4")
                with page.expect_response(lambda r: r.url.endswith(advice_path)) as fresh:
                    refresh.tap()
                assert fresh.value.ok
                expect(advice).to_have_attribute("data-state", "ready")
                expect(note).to_have_value(draft)
                expect(quantity).to_have_value("4")
                started = monotonic()
                with page.expect_response(lambda r: r.url.endswith(decision_path)) as written:
                    send.tap()
                assert written.value.ok
                assert written.value.request.post_data_json["advice_digest"] == fresh.value.json()["digest"]
                expect(card).to_contain_text("Đang tư vấn · Lần cập nhật 3")
                timings["record_ms"] = round((monotonic() - started) * 1000)
                page.reload()
                enter()
                expect(card).to_contain_text(draft)
                expect(card).to_contain_text("Hồ sơ hiện tại · 4")
                expect(left_card).not_to_contain_text(draft)
                expect(left_card).to_contain_text("Đã dừng xử lý báo giá")
                read_advice(3, "reopened")
                note.fill("Khách đã xác nhận bổ sung đủ năm hộp.")
                quantity.fill("5")
                send.press("Enter")
                expect(card).to_contain_text("Đủ điều kiện, chờ giao Sales · Lần cập nhật 4")
                expect(card.locator('option[value="quote"]')).to_have_count(0)

                # The coordinator still needs to assign the qualified case before Sales accepts.
                payload = transition(plan["id"], rid, "assign", 4, assignee_id=sales["id"])
                accepted(api.post(desk + "/marketing_operator/decisions", headers=operator["headers"], json=payload))
                panel.get_by_role("button", name="Đọc lại bàn giao", exact=True).click()
                expect(card).to_contain_text("Đã phân công · Lần cập nhật 5")
                action = card.get_by_label("Thao tác")
                action.select_option("accept")
                card.get_by_label("Nhận xét và lý do").fill("Đã nhận đúng hồ sơ sau khi bổ sung.")
                send.press("Enter")
                expect(card).to_contain_text("Sales đã nhận · Lần cập nhật 6")
                offer = read_advice(6, "accepted")
                expect(card.locator('option[value="quote"]')).to_have_count(0)
                expect(card.locator("details.rfq-quote")).to_have_attribute("data-state", "open")
                stop_source(api, owner, base, second)
                started = monotonic()
                refresh.tap()
                expect(advice).to_have_attribute("data-state", "source_unavailable")
                expect(advice.locator(".rfq-offer")).to_be_hidden()
                expect(advice).not_to_contain_text(offer)
                expect(card.locator('option[value="quote"]:enabled')).to_have_count(0)
                expect(action).to_be_enabled()
                action.select_option("reject")
                expect(action).to_have_value("reject")
                timings["stop_after_source_ms"] = round((monotonic() - started) * 1000)
                capture(page, "source-withdrawn", right)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "consent_status": rejected.value.status, "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_consultation(api, workforce, monkeypatch, inspect)
