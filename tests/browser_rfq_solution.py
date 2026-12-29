"""V2-R03. Scope the assisted draft and invalidate it on changed consent, assignment or evidence."""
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
def test_consultation_draft_is_not_a_buyer_confirmation_or_quote(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "rfq-solution"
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

                def read(button, stage):
                    started = monotonic()
                    with page.expect_response(lambda r: r.url.endswith(advice_path)) as result:
                        button.press("Enter")
                    expect(advice).to_have_attribute("data-state", "ready")
                    timings[stage + "_ms"] = round((monotonic() - started) * 1000)
                    assert result.value.ok
                    return result.value.json()

                def route(inquiry, step, revision, actor):
                    body = transition(plan["id"], inquiry["entity_id"], step, revision, assignee_id=actor["id"])
                    if step == "reassign":
                        body["reason"] = "Chuyển ca tư vấn."
                    return accepted(api.post(desk + "/marketing_operator/decisions", headers=operator["headers"], json=body))

                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                enter()
                reload = panel.get_by_role("button", name="Đọc lại bàn giao", exact=True)
                other_advice = left_card.locator(".rfq-advice")
                other_advice.locator("summary").click()
                expect(other_advice.locator(".rfq-solution")).to_be_visible()
                route(first, "reassign", 2, alternate)
                other_advice.get_by_role("button", name="Kiểm tra lại nguồn").click()
                expect(left_card).to_have_count(0)
                expect(panel.locator(".desk-coordination")).to_have_text("1 cần bổ sung")
                route(first, "reassign", 3, sales)
                reload.click()
                other_advice.locator("summary").click()
                expect(other_advice.locator(".rfq-solution")).to_be_visible()
                stop_consent(api, owner, base, first)
                other_advice.get_by_role("button", name="Kiểm tra lại nguồn").click()
                expect(other_advice).to_have_attribute("data-state", "blocked")
                expect(other_advice.locator(".rfq-solution, .rfq-questions")).to_have_count(0)

                summary = advice.locator("summary")
                data = read(summary, "opened")
                draft = data["draft"]
                solution = advice.locator(".rfq-solution")
                expect(solution).to_have_attribute("data-mode", "adjust_quantity")
                expect(solution).to_contain_text(draft["script"])
                expect(solution).to_contain_text(draft["price_claim_digest"][:12])
                expect(solution).to_contain_text("3 hộp")
                expect(solution).to_contain_text("5 hộp")
                description = solution.locator(".rfq-fact")
                if fact := draft.get("fact"):
                    for text in [fact["claim_digest"][:12], fact["wording"], *fact["qualifiers"]]:
                        expect(description).to_contain_text(text)
                else:
                    expect(description).to_have_count(0)
                for question in data["questions"]:
                    selector = ".rfq-required" if question["required"] else ".rfq-optional"
                    expect(advice.locator(selector)).to_contain_text(question["text"])
                expect(solution.locator(".rfq-estimate")).to_have_count(0)
                expect(quantity).to_have_value("")
                expect(note).to_have_value("")
                capture(page, "adjust", right + " .rfq-advice")

                written = []
                page.on("request", lambda r: written.append(r) if r.url.endswith(decision_path) and r.method == "POST" else None)
                detail = "Khách xác nhận nâng số lượng lên năm hộp."
                note.fill(detail)
                quantity.fill("5")
                # Hold the recheck open, then serve a mismatched landing pin. Neither can silently drop the digest.
                held = []
                page.route("**" + advice_path, lambda request: held.append(request), times=1)
                with page.expect_request(lambda r: r.url.endswith(advice_path)):
                    refresh.tap()
                expect(advice).to_have_attribute("data-state", "loading")
                send.press("Enter")
                assert not written
                changed = {**data, "offer": {**data["offer"], "source_digest": "0" * 64}}
                held[0].fulfill(status=200, json=changed)
                expect(advice).to_have_attribute("data-state", "error")
                expect(solution).to_have_count(0)
                send.press("Enter")
                expect(note).to_have_value(detail)
                assert not written
                fresh = read(refresh, "verified")
                assert fresh["digest"] == data["digest"]
                expect(advice).to_contain_text("không đổi")
                expect(note).to_have_value(detail)
                expect(quantity).to_have_value("5")
                with page.expect_response(lambda r: r.url.endswith(decision_path)) as decision:
                    send.tap()
                assert decision.value.ok and len(written) == 1
                assert written[0].post_data_json["advice_digest"] == fresh["digest"]
                expect(card).to_contain_text("Đủ điều kiện, chờ giao Sales")
                route(second, "assign", 3, sales)
                reload.click()
                expect(card).to_contain_text("Đã phân công · Lần cập nhật 4")
                assigned = read(summary, "assigned")
                assert assigned["draft"]["estimate"] is None
                expect(solution.locator(".rfq-estimate")).to_have_count(0)
                card.get_by_label("Thao tác").select_option("accept")
                card.get_by_label("Nhận xét và lý do").fill("Đã kiểm tra nhu cầu được cập nhật.")
                send.press("Enter")
                expect(card).to_contain_text("Sales đã nhận · Lần cập nhật 5")
                estimate = read(summary, "estimated")["draft"]["estimate"]
                assert estimate["amount_vnd"] == 2_150_000 and estimate["stock_verified"]
                price = solution.locator(".rfq-estimate")
                expect(price).to_contain_text(estimate["stock_basis"]["claim_digest"][:12])
                expect(price).to_contain_text("2.150.000 VND")
                expect(price).to_contain_text(estimate["stock_basis"]["observed_at"][:4])
                if estimate["stock_basis"]["valid_until"]:
                    expect(price).to_contain_text(estimate["stock_basis"]["valid_until"][:4])
                expect(price).to_contain_text("Tham khảo nội bộ, đã gồm thuế")
                for term in estimate["conditions"]:
                    expect(price).to_contain_text(term)
                expect(card.locator(".rfq-quote")).to_have_attribute("data-state", "open")
                capture(page, "estimate", right + " .rfq-advice")
                # A conflicting quotation must clear an open estimate before another source check.
                page.route("**" + decision_path, lambda req: req.fulfill(status=409, json={"detail": "Đã đổi phiên bản"}), times=1)
                card.locator(".rfq-quote > summary").click()
                card.get_by_role("button", name="Lưu bản báo giá", exact=True).click()
                expect(advice).to_have_attribute("data-state", "error")
                expect(solution).to_have_count(0)
                assert read(refresh, "recovered")["draft"]["estimate"] == estimate
                stop_source(api, owner, base, second)
                refresh.tap()
                expect(advice).to_have_attribute("data-state", "source_unavailable")
                expect(solution).to_have_count(0)
                expect(advice).not_to_contain_text("2.150.000")
                expect(advice).not_to_contain_text(draft["price_claim_digest"][:12])
                expect(advice.locator(".rfq-optional")).to_be_visible()
                capture(page, "withdrawn", right + " .rfq-advice")
                from test_rfq_coordination import revoke
                revoke(api, desk, owner, sales)
                refresh.click()
                expect(panel.locator("#desk-cases article")).to_have_count(0)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_consultation(api, workforce, monkeypatch, inspect)
