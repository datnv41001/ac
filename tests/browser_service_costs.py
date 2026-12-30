"""V2-M06. Service cost is visible only to workspace managers and distinct from campaign spend."""
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from test_channel_editions import workforce as workforce_fixture
from test_rfq_quotes import OWNER, ROUTE, sqlite_quotes
from test_revops_service_costs import Costs, proposal

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_service_cost_uses_approved_source_and_preserves_revenue(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "service-costs"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors = [], {}, []

    def capture(page, stage, selector):
        section = page.locator(selector)
        for width, height in ((1440, 900), (820, 1180), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                section.evaluate("e => e.scrollIntoView({block:'center'})")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                label = f"{stage}-{width}-{theme}"
                audit = contrast(page, selector, label)
                assert not audit["failed"] and not audit["unresolved"], audit
                assert not no_motion(page)
                views.append(dict(stage=stage, width=width, height=height, theme=theme,
                                  checked=audit["checked"], minimum_ratio=audit["minimum_ratio"]))
                # Fit tall panels only after measuring the real viewport, so fixed navigation cannot obscure a card.
                height_needed = max(height, section.evaluate("e => e.offsetHeight + 40"))
                page.set_viewport_size({"width": width, "height": height_needed})
                section.screenshot(path=out / f"{label}.png", animations="disabled")
                page.set_viewport_size({"width": width, "height": height})

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        c = Costs(api, owner, sales, base, plan, first, second)
        c.close(first, c.one)
        c.close(second, c.two, complaint=True)
        desk, report, path = c.desk, c.root + "/revops", c.url
        a, b = c.one["order_id"], c.two["order_id"]
        region = "#desk-revops .report-service-costs"

        def enter(page, actor, role):
            form = page.locator("#login-form")
            form.get_by_label("Email").fill(actor["email"])
            form.get_by_label("Mật khẩu").fill(actor["password"])
            form.get_by_label("Mật khẩu").press("Enter")
            panel = page.locator("#campaign-role-desk")
            if role is None:
                panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
                expect(panel.locator("#desk-notice")).to_contain_text("chưa được giao vai trò")
                return
            with page.expect_response(lambda r: r.url.endswith(desk + "/" + role + "/inbox")):
                panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
            expect(panel.get_by_label("Vai trò đang làm việc")).to_have_value(role)

        with local_api() as origin, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                def workspace(actor, role):
                    page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                    enter(page, actor, role)
                    return page

                def metric(panel, key, text):
                    expect(panel.locator(f'[data-metric="{key}"] dd span')).to_have_text(text)

                def row(panel, order):
                    return panel.locator(f'.service-order[data-order="{order}"]')

                def read(page, stage, reload=False):
                    panel = page.locator("#desk-revops")
                    with page.expect_response(lambda r: r.url.endswith(report) or report + "?month=" in r.url) as response:
                        if reload:
                            panel.get_by_role("button", name="Xem báo cáo", exact=True).press("Enter")
                        else:
                            panel.locator(":scope > summary").press("Enter")
                    assert response.value.ok
                    expect(panel).to_have_attribute("data-state", "ready")
                    expect(panel.locator(".service-order")).to_have_count(0)
                    expect(panel).not_to_contain_text(a)
                    expect(panel).not_to_contain_text(c.one["id"])
                    metric(panel, "net_vnd", "4.300.000 VND")
                    metric(panel, "cost_vnd", "—")
                    month = panel.get_attribute("data-month")
                    started = monotonic()
                    with page.expect_response(lambda r: r.url.endswith(path + "?month=" + month)) as loaded:
                        panel.get_by_text("Đối chiếu chi phí từng đơn", exact=True).press("Enter")
                    assert loaded.value.ok and loaded.value.request.method == "GET"
                    expect(panel.locator(".service-order")).to_have_count(2)
                    timings[stage + "_ms"] = round((monotonic() - started) * 1000)
                    return panel

                def send(page, panel, ticket, label, step, expected, stage, *, stale=False):
                    order = ticket["order_id"]
                    item = row(panel, order)
                    button = item.get_by_role("button", name=label, exact=True)
                    expect(button).to_be_enabled()
                    assert button.bounding_box()["height"] >= 44
                    started = monotonic()
                    with page.expect_response(lambda r: r.url.endswith(path) and r.request.method == "POST") as posted:
                        if step == "propose":
                            button.press("Enter")
                        else:
                            button.tap()
                    response = posted.value
                    assert response.status == 409 if stale else response.ok
                    sent = response.request.post_data_json
                    assert (sent["order_id"], sent["ticket_id"], sent["step"]) == (order, ticket["id"], step)
                    extra = {"amount_vnd", "source_ref"} if step == "propose" else {"proposal_id"}
                    assert set(sent) == {"key", "order_id", "ticket_id", "step"} | extra
                    expect(item).to_have_attribute("data-status", expected)
                    metric(panel, "net_vnd", "4.300.000 VND")
                    timings[stage + "_ms"] = round((monotonic() - started) * 1000)
                    return sent, None if stale else response.json()["proposal_id"]

                viewer = workspace(operator, ROUTE)
                expect(viewer.locator("#desk-revops,.report-service-costs")).to_have_count(0)
                team = viewer.locator("#desk-outcomes")
                with viewer.expect_response(lambda r: r.url.endswith(desk + "/" + ROUTE + "/revops")) as team_read:
                    team.locator(":scope > summary").press("Enter")
                assert "service_cost" not in team_read.value.json()
                expect(team).to_have_attribute("data-state", "ready")
                expect(team).not_to_contain_text("VND")
                expect(team).not_to_contain_text(a)
                viewer.close()

                author = workspace(owner, OWNER)
                panel = read(author, "owner_open")
                metric(panel, "approved_vnd", "—")
                metric(panel, "missing_orders", "2")
                one, two = row(panel, a), row(panel, b)
                ref = one.get_by_label("Mã chứng từ")
                amount = one.get_by_label("Chi phí phục vụ (VND)")
                expect(one).to_have_attribute("data-status", "missing")
                for code in ("X1", "alpha", "9ABC", "A123456789", "X@LAB"):
                    ref.fill(code)
                    assert not ref.evaluate("e => e.checkValidity()")
                ref.fill("SUP-ALPHA")
                for value in ("", "-1", "0.1", "1000000001"):
                    amount.fill(value)
                    assert not amount.evaluate("e => e.checkValidity()")
                amount.fill("0")
                assert amount.evaluate("e => e.checkValidity()")
                panel.get_by_text("Đối chiếu chi phí từng đơn", exact=True).press("Enter")
                author.locator(".unsaved-dialog").get_by_role("button", name="Ở lại").click()
                expect(ref).to_have_value("SUP-ALPHA")
                expect(amount).to_have_value("0")
                capture(author, "proposal", region)
                propose, approve = "Gửi đề xuất", "Duyệt chi phí"
                # Simulate a lost reply after a real commit. Retry must use the same key and receipt.
                dropped = []

                def lose_reply(route):
                    committed = route.fetch()
                    dropped.append((route.request.post_data_json, committed.json()))
                    route.abort()

                author.route("**" + path, lose_reply, times=1)
                one.get_by_role("button", name=propose, exact=True).press("Enter")
                expect(panel).to_contain_text("Chưa rõ kết quả")
                expect(ref).to_have_value("SUP-ALPHA")
                body, original = send(author, panel, c.one, propose, "propose", "pending", "propose")
                assert dropped[0][0] == body and dropped[0][1]["proposal_id"] == original
                assert body["amount_vnd"] == 0 and body["source_ref"] == "SUP-ALPHA"
                expect(one.locator("button")).to_have_count(0)
                expect(one).to_contain_text("khác duyệt")
                metric(panel, "pending_orders", "1")
                metric(panel, "approved_vnd", "—")

                reviewer = workspace(c.admin, None)
                review = read(reviewer, "admin_open")
                expect(row(review, a)).to_contain_text("SUP-ALPHA")
                # An incomplete projection must not expose an approval for an unspecified amount.
                def omit_amount(route):
                    response = route.fetch()
                    data = response.json()
                    pending = next(i for i in data["items"] if i["order_id"] == a)
                    pending["amount_vnd"] = None
                    route.fulfill(response=response, json=data)

                title = review.get_by_text("Đối chiếu chi phí từng đơn", exact=True)
                title.press("Enter")
                expect(review.locator(".service-order")).to_have_count(0)
                reviewer.route("**" + path + "?month=*", omit_amount, times=1)
                title.press("Enter")
                expect(review).to_contain_text("Chưa đọc được chi phí từng đơn")
                expect(review.locator(".service-order")).to_have_count(0)
                title.press("Enter")
                expect(review.locator(".report-service-costs details")).to_have_js_property("open", False)
                title.press("Enter")
                denied, _ = send(reviewer, review, c.one, "Từ chối đề xuất", "reject", "rejected", "reject")
                assert denied["proposal_id"] == original
                metric(review, "missing_orders", "2")
                read(author, "after_rejection", reload=True)
                expect(one).to_have_attribute("data-status", "rejected")
                ref.fill("SUP-ALPHA_2")
                amount.fill("120000")
                sent, fresh = send(author, panel, c.one, propose, "propose", "pending", "resubmit")
                assert sent["amount_vnd"] == 120_000 and fresh != original

                # A proposal from the other manager arrives before the owner submits the second order.
                zero = c.save(c.admin, proposal(c.two, "SUP-BETA", 0), "pending")
                two.get_by_label("Mã chứng từ").fill("SUP-STALE")
                two.get_by_label("Chi phí phục vụ (VND)").fill("1")
                send(author, panel, c.two, propose, "propose", "pending", "conflict", stale=True)
                expect(two).to_contain_text("SUP-BETA")
                expect(two).not_to_contain_text("SUP-STALE")
                expect(panel).to_contain_text("Kiểm tra lại trước khi tiếp tục")
                body, _ = send(author, panel, c.two, approve, "approve", "approved", "zero")
                assert body["proposal_id"] == zero["proposal_id"]
                metric(panel, "approved_vnd", "0 VND")
                metric(panel, "approved_orders", "1 / 2")
                expect(panel).to_contain_text("Phần đã duyệt")

                read(reviewer, "before_approval", reload=True)
                expect(row(review, a)).to_contain_text("SUP-ALPHA_2")
                expect(row(review, a)).to_contain_text("120.000 VND")
                capture(reviewer, "review", region)
                final, _ = send(reviewer, review, c.one, approve, "approve", "approved", "approve")
                assert final["proposal_id"] == fresh
                metric(review, "approved_vnd", "120.000 VND")
                metric(review, "approved_orders", "2 / 2")
                expect(review).to_contain_text("Tổng đã duyệt")
                expect(review.locator(".service-order button")).to_have_count(0)
                expect(review.locator(".service-order").first).to_contain_text("Duyệt lúc")
                capture(reviewer, "approved", region)
                review.get_by_text("Đối chiếu chi phí từng đơn", exact=True).press("Enter")
                expect(review.locator(".service-order")).to_have_count(0)
                expect(review).not_to_contain_text("SUP-ALPHA")
                expect(review).not_to_contain_text(b)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
