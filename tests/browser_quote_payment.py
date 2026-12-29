"""V2-M04. Review sourced payment on the latest version, then recheck both authority and evidence."""
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from c3_fixtures import withdraw
from knowledge_fixtures import accepted
from test_channel_editions import workforce as workforce_fixture
from test_quote_payment import Quotes, conflict_policy, payment_policy
from test_rfq_quotes import OWNER, ROUTE, SALES, sqlite_quotes

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_quote_review_separates_payment_evidence_and_live_grants(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "quote-payment"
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
        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        a, b = first["entity_id"], second["entity_id"]

        def selector(rid):
            return f'#desk-cases details.rfq-quote[data-rfq="{rid}"]'

        def enter(page, actor):
            form = page.locator("#login-form")
            form.get_by_label("Email").fill(actor["email"])
            form.get_by_label("Mật khẩu").fill(actor["password"])
            form.get_by_label("Mật khẩu").press("Enter")
            panel = page.locator("#campaign-role-desk")
            panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
            if actor is operator:
                expect(panel.get_by_label("Vai trò đang làm việc")).to_have_value(ROUTE)
                expect(panel.locator("#desk-cases article")).to_have_count(2)
                return
            expect(page.locator(selector(a))).to_be_visible()
            expect(page.locator(selector(b))).to_be_visible()
            return panel.get_by_label("Vai trò đang làm việc")

        def read(page, rid, state, refresh=False):
            if refresh:
                with page.expect_response(lambda r: desk in r.url and r.url.endswith("/inbox")):
                    page.get_by_role("button", name="Đọc lại bàn giao", exact=True).click()
            section = page.locator(selector(rid))
            expect(section).to_have_attribute("data-state", state)
            summary = section.locator("summary")
            expect(summary).to_contain_text("Cơ hội và báo giá")
            summary.press("Enter")
            expect(summary).to_be_focused()
            expect(section).to_have_js_property("open", True)
            return section

        def decide(page, rid, step, label, state, stage, digest=None):
            section = page.locator(selector(rid))
            path = desk + "/" + (OWNER if step == "approve" else SALES) + "/decisions"
            button = section.get_by_role("button", name=label, exact=True)
            started = monotonic()
            with page.expect_response(lambda r: r.url.endswith(path) and r.request.method == "POST") as result:
                if step in ("win", "approve"):
                    button.tap()
                else:
                    button.press("Enter")
            response = result.value
            body = response.request.post_data_json
            assert (body["kind"], body["step"], body["rfq_id"]) == ("quotation", step, rid)
            assert body.get("quote_digest") == digest
            assert not {"payment", "quote_review", "policy_digest", "approval"}.intersection(body)
            if state == "conflict":
                assert response.status == 409
                expect(section.get_by_role("status")).to_contain_text("Đọc lại bàn giao")
                expect(button).to_be_disabled()
            else:
                assert response.ok, response.status
                value = response.json()["value"]
                assert value["revision"] == body["expected_revision"] + 1
                assert value["opportunity"]["status"] == state
                expect(section).to_have_attribute("data-state", state)
                expect(section.locator("summary")).to_be_focused()
                expect(section).to_have_js_property("open", True)
            timings[stage + "_ms"] = round((monotonic() - started) * 1000)
            if state != "conflict":
                return value["opportunity"]

        with local_api() as origin, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                def workspace(actor):
                    page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                    enter(page, actor)
                    return page

                def check_payment(box, version):
                    clause = box.locator(".rfq-payment")
                    payment = version["terms"]["payment"]
                    expect(clause).to_contain_text("Điều kiện thanh toán khi lập bản " + str(version["number"]))
                    expect(clause).to_contain_text(payment["wording"])
                    expect(clause).to_contain_text(pinned["digest"][:12])
                    expect(clause).not_to_contain_text(pinned["id"])
                    expect(clause.locator("input,select,textarea,button,a")).to_have_count(0)
                    expect(box.locator(".rfq-review")).to_contain_text(version["digest"][:12])
                    expect(box.locator(".rfq-review")).to_contain_text("không thu tiền")

                q = Quotes(api, base, plan)
                pinned = payment_policy(api, owner, base, first)["policy"]
                save = "Lưu bản báo giá"
                seller = workspace(sales)
                a_box = read(seller, a, "open")
                first_offer = decide(seller, a, "draft", save, "draft", "first")["versions"][0]
                check_payment(a_box, first_offer)
                expect(a_box.locator(".rfq-review")).to_have_attribute("data-reason", "independent_review")
                expect(a_box.locator('form[data-step="approve"]')).to_have_count(0)
                b_box = read(seller, b, "open")
                second_offer = decide(seller, b, "draft", save, "draft", "second")["versions"][0]
                marketing = workspace(operator)
                expect(marketing.locator(".rfq-payment,.rfq-quote,.rfq-review")).to_have_count(0)
                expect(marketing.locator("#campaign-role-desk")).not_to_contain_text("Payment on confirmation")
                marketing.close()

                manager = workspace(owner)
                review = read(manager, a, "draft")
                check_payment(review, first_offer)
                expect(review.locator(".rfq-review")).to_have_attribute("data-reason", "ready")
                approve = review.get_by_role("button", name="Duyệt bản 1", exact=True)
                expect(approve).to_be_enabled()
                assert approve.bounding_box()["height"] >= 44
                capture(manager, "policy", selector(a))

                # One deliberately incomplete projection exercises legacy snapshots and mixed-version deployment.
                inbox = desk + "/" + OWNER + "/inbox"
                legacy = accepted(api.get(inbox, headers=owner["headers"]))
                rows = {i["value"]["id"]: i for i in legacy["items"] if i["entity"] == "leads"}
                rows[a].pop("quote_review")
                rows[b]["value"]["opportunity"]["versions"][0]["terms"].pop("payment")
                manager.route("**" + inbox, lambda r: r.fulfill(status=200, json=legacy), times=1)
                read(manager, a, "draft", refresh=True)
                expect(approve).to_have_count(0)
                expect(review.locator(".rfq-review")).to_contain_text("Đọc lại bàn giao")
                previous = read(manager, b, "draft")
                expect(previous.locator(".rfq-stop")).to_contain_text("điều kiện thanh toán")
                expect(previous.locator("button")).to_have_count(0)
                read(manager, a, "draft", refresh=True)
                decide(manager, a, "approve", "Duyệt bản 1", "approved", "approve", first_offer["digest"])
                read(seller, a, "approved", refresh=True)
                expect(a_box.locator('form[data-step="win"]')).to_be_visible()

                # Reappointing the same manager does not revive the earlier approval.
                q.toggle(owner, owner, OWNER, 1, False)
                q.toggle(owner, owner, OWNER, 2, True)
                read(seller, a, "approved", refresh=True)
                expect(a_box.locator(".rfq-review")).to_have_attribute("data-reason", "authority_changed")
                expect(a_box.locator('form[data-step="win"]')).to_have_count(0)
                expect(a_box.get_by_role("button", name=save)).to_be_enabled()
                capture(seller, "authority", selector(a))

                # A restricted conflict can invalidate the pending approval without disclosing the other policy.
                current = read(manager, b, "draft", refresh=True)
                expect(current.get_by_role("button", name="Duyệt bản 1")).to_be_enabled()
                conflict = conflict_policy(api, owner, base, second)
                decide(manager, b, "approve", "Duyệt bản 1", "conflict", "conflict", second_offer["digest"])
                expect(current.locator(".rfq-review")).to_have_attribute("data-reason", "stale")
                read(manager, b, "draft", refresh=True)
                expect(current.locator(".rfq-review")).to_have_attribute("data-reason", "redraft")
                expect(current.locator("button")).to_have_count(0)
                read(seller, b, "draft", refresh=True)
                blocked = decide(seller, b, "draft", save, "draft", "blocked")["versions"][-1]
                assert blocked["number"] == 2 and blocked["terms"]["payment"] is None
                assert blocked["terms"]["missing"] == ["payment"]
                read(manager, b, "draft", refresh=True)
                for box in (b_box, current):
                    expect(box.locator(".rfq-payment")).to_have_count(0)
                    expect(box.locator(".rfq-stop")).to_contain_text("điều kiện thanh toán")
                    expect(box.locator(".rfq-review")).to_have_attribute("data-reason", "missing_terms")
                    expect(box).not_to_contain_text("Trả trước")
                    expect(box).not_to_contain_text(conflict["policy"]["id"])
                expect(current.locator("button")).to_have_count(0)
                capture(manager, "missing", selector(b))
                manager.set_viewport_size({"width": 320, "height": 740})
                assert manager.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                accepted(withdraw(api, owner, conflict, conflict["policy"]))
                fresh = decide(seller, b, "draft", save, "draft", "recovered")["versions"][-1]
                assert fresh["number"] == 3
                read(manager, b, "draft", refresh=True)
                check_payment(current, fresh)
                expect(current.locator(".rfq-versions li")).to_have_count(3)
                decide(manager, b, "approve", "Duyệt bản 3", "approved", "reapproved", fresh["digest"])
                read(seller, b, "approved", refresh=True)
                b_box.get_by_label("Lý do chốt đơn").fill("Khách đã xác nhận phương án.")
                decide(seller, b, "win", "Ghi nhận chốt đơn", "won", "win", fresh["digest"])
                expect(b_box.locator(".rfq-review,button")).to_have_count(0)
                expect(b_box.locator(".rfq-payment")).to_contain_text("Payment on confirmation")
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
