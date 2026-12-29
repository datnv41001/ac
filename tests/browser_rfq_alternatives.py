"""V2-M03. Compare a verified variant at the requested quantity without modifying the original RFQ."""
import json
import os
import re
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from c3_fixtures import withdraw
from knowledge_fixtures import accepted
from test_channel_editions import workforce as workforce_fixture
from test_rfq_alternatives import add_variant
from test_rfq_consultation import sqlite_consultation, stop_consent

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_sourced_variant_is_read_only_and_rechecked_before_recording_a_note(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "rfq-alternatives"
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

                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                enter()
                initial = read(advice.locator(":scope > summary"), "initial")
                expect(advice.locator(".rfq-no-alternative")).to_be_visible()
                variant = add_variant(api, owner, base, second)
                current = read(refresh, "compare")
                assert current["revision"] == initial["revision"] == 2
                assert current["draft"] == initial["draft"] and current["digest"] != initial["digest"]
                row, = current["alternatives"]
                expect(advice.locator(".rfq-no-alternative")).to_have_count(0)
                expect(advice.locator(".rfq-solution")).to_contain_text("Cần xác nhận 5 hộp")
                comparisons = advice.locator(".rfq-alternatives")
                expect(comparisons).to_contain_text("Nếu khách muốn giữ 3 hộp")
                expect(comparisons).to_contain_text("yêu cầu báo giá riêng")
                expect(comparisons.locator("button,a,input,select,textarea")).to_have_count(0)
                option = comparisons.locator(".rfq-variant")
                expect(option).to_have_count(1)
                for label in (variant["name"], variant["sku"], "Mức tối thiểu áp dụng 2 hộp", "Nhu cầu 3 hộp",
                              row["valid_until"][:4], row["price_claim_digest"][:12], row["fact"]["claim_digest"][:12],
                              row["fact"]["wording"], *row["fact"]["qualifiers"], *row["conditions"]):
                    expect(option).to_contain_text(label)
                for marker in ("PRIVATE_SYNTHETIC", "SYNTHETIC_ALT", variant["source"]["id"], variant["product"]["id"],
                               "alt locator", "312.345", "0900 000 681"):
                    expect(advice).not_to_contain_text(marker)
                # Twelve hex digits from a digest can contain a price by coincidence.
                visible = re.sub(r"\b[a-f0-9]{12}\b", "", advice.inner_text())
                assert "312345" not in visible
                expect(note).to_have_value("")
                expect(quantity).to_have_value("")
                capture(page, "compare", right + " .rfq-advice")
                page.set_viewport_size({"width": 320, "height": 740})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                page.set_viewport_size({"width": 1440, "height": 900})
                other = left_card.locator(".rfq-advice")
                other.locator(":scope > summary").press("Enter")
                expect(other.locator(".rfq-variant")).to_contain_text(variant["sku"])
                stop_consent(api, owner, base, first)
                other.get_by_role("button", name="Kiểm tra lại nguồn", exact=True).click()
                expect(other).to_have_attribute("data-state", "blocked")
                expect(other.locator(".rfq-alternatives,.rfq-solution")).to_have_count(0)
                expect(other).not_to_contain_text(variant["name"])
                expect(option).to_be_visible()
                capture(page, "blocked", left + " .rfq-advice")

                # One intentionally broken response. Do not fall back to an unbound consultation.
                written = []
                page.on("request", lambda r: written.append(r) if r.url.endswith(decision_path) and r.method == "POST" else None)
                text = "Khách muốn giữ số lượng ba hộp và chưa xác nhận đổi sản phẩm."
                note.fill(text)
                invalid = {**current, "alternatives": [{**row, "fact": {**row["fact"], "claim_digest": "incomplete"}}]}
                page.route("**" + advice_path, lambda req: req.fulfill(status=200, json=invalid), times=1)
                refresh.press("Enter")
                expect(advice).to_have_attribute("data-state", "error")
                expect(advice.locator(".rfq-alternatives,.rfq-solution")).to_have_count(0)
                send.press("Enter")
                expect(note).to_have_value(text)
                assert not written
                fresh = read(refresh, "retry")
                assert fresh["digest"] == current["digest"]
                expect(option).to_contain_text(variant["sku"])

                # The primary product remains valid. Only the alternative was withdrawn in another session.
                accepted(withdraw(api, owner, variant, variant["source"]))
                with page.expect_response(lambda r: r.url.endswith(advice_path)) as reread:
                    with page.expect_response(lambda r: r.url.endswith(decision_path)) as failed:
                        send.tap()
                assert failed.value.status == 409 and written[0].post_data_json["advice_digest"] == fresh["digest"]
                after = reread.value.json()
                assert after["digest"] != fresh["digest"] and not after.get("alternatives")
                expect(advice).to_have_attribute("data-state", "ready")
                expect(comparisons).to_have_count(0)
                expect(advice).not_to_contain_text(variant["sku"])
                expect(advice.locator(".rfq-no-alternative")).to_be_visible()
                expect(advice.locator(".rfq-solution")).to_contain_text("Cần xác nhận 5 hộp")
                expect(note).to_have_value(text)
                expect(quantity).to_have_value("")
                expect(send).to_be_enabled()
                capture(page, "withdrawn", right + " .rfq-advice")
                with page.expect_response(lambda r: r.url.endswith(decision_path)) as decision:
                    send.press("Enter")
                assert decision.value.ok and len(written) == 2
                body = decision.value.request.post_data_json
                assert body["advice_digest"] == after["digest"] and body["note"] == text
                assert not {"product_id", "sku", "quantity", "alternatives", "variant"}.intersection(body)
                value = decision.value.json()["value"]
                assert value["revision"] == 3 and value["quantity"] == "3"
                assert value["intake"] == second["value"]["intake"] and value["product_id"] == second["value"]["product_id"]
                assert "alternatives" not in value
                expect(card).to_contain_text(text)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_consultation(api, workforce, monkeypatch, inspect)
