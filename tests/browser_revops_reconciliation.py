"""V2-R05. Coded Sales decisions, source reconciliation and restricted aggregate feedback in Chromium."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from time import monotonic
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_channel_editions import workforce as workforce_fixture
from test_owner_overview import Walk
from test_revops import advance_month
from test_rfq_aftercare import decision, settle
from test_rfq_quotes import OWNER, ROUTE, SALES, sqlite_quotes
from test_sales_journey_reliability import transition


workforce = workforce_fixture
PANEL = "#desk-revops"
TEAM = "#desk-outcomes"
FACTOR = "Nhóm phản hồi cho Marketing"


def workspace(browser, origin, actor, tenant, campaign):
    page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
    page.goto(origin + "/?workspace=" + tenant + "#/campaigns")
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(actor["email"])
    login.get_by_label("Mật khẩu").fill(actor["password"])
    login.get_by_label("Mật khẩu").press("Enter")
    panel = page.locator("#campaign-role-desk")
    panel.get_by_label("Chiến dịch bàn giao").select_option(campaign)
    return page


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_close_and_review_opportunities_without_sharing_private_reasons(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "revops-feedback"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors = [], {}, []

    def capture(page, stage, selector):
        panel = page.locator(selector)
        for width, height in ((1440, 900), (820, 1180), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                panel.evaluate("e => e.scrollIntoView({block:'center'})")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert panel.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                label = f"{stage}-{width}-{theme}"
                audit = contrast(page, selector, label)
                assert not audit["failed"] and not audit["unresolved"], audit
                assert not no_motion(page)
                views.append(dict(stage=stage, width=width, height=height, theme=theme,
                                  checked=audit["checked"], minimum_ratio=audit["minimum_ratio"]))
                panel.screenshot(path=out / f"{label}.png", animations="disabled")

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        root = base + "/campaigns/" + plan["campaign_id"]
        desk = root + "/business-desk"
        a, b = first["entity_id"], second["entity_id"]
        draft = transition(plan["id"], a, "draft", 3, kind="quotation")
        version, = accepted(decision(api, desk, sales, SALES, draft))["value"]["opportunity"]["versions"]
        review = transition(plan["id"], a, "approve", 4, kind="quotation", quote_digest=version["digest"])
        accepted(decision(api, desk, owner, OWNER, review))
        won_reason = "Khách chọn mức giá đã duyệt."
        lost_reason = "Khách hoãn đến quý sau."

        def close(rid, step, factor, reason, state):
            quote = seller.locator(f'#desk-cases details.rfq-quote[data-rfq="{rid}"]')
            quote.locator(":scope > summary").press("Enter")
            form = quote.locator(f'form[data-step="{step}"]')
            group = form.get_by_label(FACTOR)
            expect(group).to_have_value("")
            assert group.evaluate("e => Array.from(e.options,o=>o.value)") == ["", "price", "timing", "fit", "supply", "other"]
            group.select_option(factor)
            # Classifying a result cannot replace the internal reason.
            assert not form.evaluate("e=>e.checkValidity()")
            form.get_by_role("textbox").fill(reason)
            start = monotonic()
            with seller.expect_response(lambda r: r.url.endswith(desk + "/" + SALES + "/decisions")) as result:
                form.get_by_role("button").press("Enter")
            response = result.value
            assert response.ok, response.status
            payload = response.request.post_data_json
            assert (payload["rfq_id"], payload["step"], payload["outcome_factor"]) == (rid, step, factor)
            assert payload["reason"] == reason
            expect(quote).to_have_attribute("data-state", state)
            timings[step + "_ms"] = round((monotonic() - start) * 1000)
            return response.json()["value"]["opportunity"]

        def review_closed(page, panel, path):
            year, number = sale_month.split("-")
            panel.get_by_label("Năm đối soát").select_option(year)
            panel.get_by_label("Tháng đối soát").select_option(number)
            expect(panel.locator(".report-reconciliation, .report-feedback")).to_have_count(0)
            with page.expect_response(lambda r: r.url.endswith(path + "?month=" + sale_month)) as received:
                panel.get_by_role("button", name="Xem báo cáo", exact=True).tap()
            assert received.value.ok
            data = received.value.json()
            expect(panel).to_have_attribute("data-month", sale_month)
            expect(panel.locator("[data-factor]")).to_have_count(2)
            expect(panel.locator('[data-factor="price"]')).to_contain_text("1 thắng · 0 thua")
            expect(panel.locator('[data-factor="timing"]')).to_contain_text("0 thắng · 1 thua")
            for entry in data["feedback"]:
                expect(panel.locator(f'[data-factor="{entry["code"]}"] p')).to_have_text(entry["next_check"])
            for secret in (a, b, won["order_id"], won_reason, lost_reason):
                expect(panel).not_to_contain_text(secret)
                assert secret not in str(data)
            return data

        def inspect_gap(panel, net):
            detail = panel.locator(".report-reconciliation")
            detail.locator(":scope > summary").press("Enter")
            expect(detail).to_have_js_property("open", True)
            gap = detail.locator('[data-gap="missing_action"]')
            expect(gap).to_contain_text("Thiếu hoạt động nguồn")
            expect(gap).to_contain_text("Kiểm tra mã hoạt động")
            expect(gap).to_contain_text("1 giao dịch")
            expect(gap.locator('[data-amount="net_vnd"] dd')).to_have_text(net)
            return gap

        with monkeypatch.context() as clock, local_api() as origin, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                forbidden = []

                def open_as(actor):
                    page = workspace(browser, origin, actor, owner["tenant"], plan["campaign_id"])
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    if actor is not owner:
                        page.on("request", lambda req: forbidden.append(req.url) if root + "/revops" in req.url else None)
                    return page

                seller = open_as(sales)
                card = seller.locator("#desk-cases article").filter(has=seller.locator(f'.rfq-quote[data-rfq="{a}"]'))
                reject = card.locator(":scope > form")
                expect(reject.get_by_label("Thao tác")).to_have_value("reject")
                expect(reject.get_by_label(FACTOR)).to_have_value("")
                expect(seller.locator(PANEL + "," + TEAM)).to_have_count(0)
                won = close(a, "win", "price", won_reason, "won")
                close(b, "lose", "timing", lost_reason, "lost")
                settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000)
                this_month = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=7)))
                sale_month = this_month.strftime("%Y-%m")
                later = advance_month(clock, this_month)
                refund_month = later.strftime("%Y-%m")
                settle(api, owner, base, plan, first, "refund", 7, amount_vnd=150_000, reason="Hoàn một phần.",
                       occurred_at=later.isoformat())

                manager = open_as(owner)
                panel = manager.locator(PANEL)
                panel.locator(":scope > summary").press("Enter")
                expect(panel).to_have_attribute("data-month", refund_month)
                expect(panel.locator(".report-feedback")).to_have_count(0)
                gap = inspect_gap(panel, "-150.000 VND")
                expect(gap.locator('[data-amount="refunds_vnd"] dd')).to_have_text("150.000 VND")
                capture(manager, "scope", PANEL)
                sale = review_closed(manager, panel, root + "/revops")
                gap = inspect_gap(panel, "2.150.000 VND")
                expect(gap.locator('[data-amount="sales_vnd"] dd')).to_have_text("2.150.000 VND")
                capture(manager, "drilldown", PANEL)

                viewer = open_as(operator)
                team = viewer.locator(TEAM)
                team.locator(":scope > summary").press("Enter")
                expect(team).to_have_attribute("data-month", refund_month)
                summary = review_closed(viewer, team, desk + "/" + ROUTE + "/revops")
                assert summary["feedback"] == sale["feedback"]
                assert not {"reconciliation", "sources", "figures", "unattributed_entries"}.intersection(summary)
                expect(viewer.locator(PANEL)).to_have_count(0)
                expect(team.locator(".report-reconciliation,[data-gap],[data-amount]")).to_have_count(0)
                expect(team).not_to_contain_text("VND")
                expect(team).not_to_contain_text("Thiếu hoạt động nguồn")
                capture(viewer, "feedback", TEAM)
                accepted(api.post(desk + "/grants", headers=owner["headers"], json={
                    "key": uuid4().hex, "subject": operator["id"], "role": ROUTE, "enabled": False, "expected_revision": 1,
                }))
                team.get_by_role("button", name="Xem báo cáo", exact=True).press("Enter")
                expect(team).to_have_count(0)
                expect(viewer.locator("#desk-notice")).to_contain_text("chưa được giao vai trò")
                assert not forbidden and not errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite", "clock_advanced": True,
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_paid_source_and_unlinked_receipts_remain_separate(api, agency, monkeypatch):
    # Only the document QA fixture is stubbed by Walk. Spend and receipts use the sandbox.
    walk = Walk(api, agency, CASES[0], monkeypatch)
    plan = walk.plan()
    walk.schedule("search", 7_000)
    terms = walk.lock(10_000)
    walk.send("approve_spend_lock", walk.approver, expected_digest=terms["digest"])
    walk.run("search")
    action, = accepted(api.get(walk.root + "/sandbox", headers=walk.owner["headers"]))["actions"]
    at = action["executed_at"]
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = workspace(browser, origin, walk.owner, walk.tenant, walk.cid)
            panel = page.locator(PANEL)
            panel.locator(":scope > summary").press("Enter")
            expect(panel).to_have_attribute("data-state", "ready")
            expect(panel.locator('[data-metric="cost_vnd"]')).to_contain_text("7.000 VND")
            detail = panel.locator(".report-reconciliation")
            expect(detail).to_have_count(0)
            walk.send("session", walk.owner, session_id="visit", actor_key="visitor", action_id="search", occurred_at=at)
            walk.send("rfq", walk.owner, rfq_id="linked", product_id=plan["product_id"], unit=plan["selling_unit"],
                      quantity="2", location="Xưởng", required_date="2027-03-01", contact_purpose="quote_request",
                      session_id="visit", occurred_at=at)
            walk.serve("linked", at, 500_000)
            walk.request("unlinked", at)
            walk.serve("unlinked", at, 300_000)
            panel.get_by_role("button", name="Xem báo cáo", exact=True).press("Enter")
            detail.locator(":scope > summary").press("Enter")
            expect(detail.locator("[data-gap]")).to_have_count(2)
            paid = detail.locator('[data-gap="attributed"]')
            expect(paid).to_contain_text("Hoạt động search")
            expect(paid.locator('[data-amount="net_vnd"] dd')).to_have_text("500.000 VND")
            missing = detail.locator('[data-gap="missing_session"]')
            expect(missing).to_contain_text("Thiếu phiên truy cập")
            expect(missing.locator('[data-amount="net_vnd"] dd')).to_have_text("300.000 VND")
            expect(panel.locator('[data-metric="net_vnd"] dd span')).to_have_text("800.000 VND")
            expect(panel.locator(".report-feedback")).to_have_count(0)
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_direct_rejection_keeps_selected_factor_across_an_interrupted_response(api, workforce, monkeypatch):
    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        path = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        rid = first["entity_id"]
        with local_api() as origin, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                page = workspace(browser, origin, sales, owner["tenant"], plan["campaign_id"])
                card = page.locator("#desk-cases article").filter(has=page.locator(f'.rfq-quote[data-rfq="{rid}"]'))
                form = card.locator(":scope > form")
                factor = form.get_by_label(FACTOR)
                factor.select_option("fit")
                form.get_by_label("Nhận xét và lý do").fill("Không đúng yêu cầu sử dụng.")
                button = form.get_by_role("button", name="Ghi nhận", exact=True)
                payloads = []

                def interrupt(route):
                    payloads.append(route.request.post_data_json)
                    assert form.evaluate("el => el.inert")
                    assert route.fetch().ok
                    route.fulfill(status=503, json={"detail": "Mất phản hồi thử nghiệm."})

                url = path + "/" + SALES + "/decisions"
                page.route("**" + url, interrupt, times=1)
                button.press("Enter")
                expect(button).to_be_enabled()
                expect(factor).to_have_value("fit")
                with page.expect_response(lambda r: r.url.endswith(url)) as replay:
                    button.press("Enter")
                assert replay.value.ok
                assert payloads == [replay.value.request.post_data_json]
                assert replay.value.json()["value"]["opportunity"]["outcome_factor"] == "fit"
                summary = accepted(api.get(f"{path}/{ROUTE}/revops", headers=operator["headers"]))
                row, = summary["feedback"]
                assert summary["closed"] == row["lost"] == 1 and row["code"] == "fit"
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
