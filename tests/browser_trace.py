"""MS181. Ask for one closed period only. Reject inconsistent, stale or cross-campaign journal pages."""
from datetime import datetime
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from sales_order_fixtures import legacy_order
from test_channel_editions import workforce as workforce_fixture
from test_claim_desk import reader
from test_revops import advance_month
from test_revops_forecast import preview, propose, review, save
from test_rfq_aftercare import settle, win
from test_rfq_quotes import OWNER, sqlite_quotes
from test_spend_lock import sandbox_sender

workforce = workforce_fixture
TARGET = "#desk-revops .forecast-trace"
EXTRAS = "&reductions=true&adjustments=true&compare=true"


def inspect_single_order(page, panel, lines, line, orders, order_path, payload):
    assert not orders
    button = lines.last.locator(".order-trigger")
    order = panel.locator(".order-trace")
    months = order.locator(".order-month")
    started = monotonic()
    with page.expect_response(lambda r: order_path in r.url) as details:
        button.press("Enter")
    expect(order).to_have_attribute("data-state", "ready")
    order_ms = round((monotonic() - started) * 1000)
    assert details.value.ok and "no-store" in details.value.headers["cache-control"]
    data = details.value.json()
    assert data["snapshot"] == payload["snapshot"] and data["receipt_id"] == payload["entries"][1]["receipt_id"]
    expect(button).to_have_attribute("aria-expanded", "true")
    expect(order.locator("h5")).to_be_focused()
    expect(order.locator("h5")).to_contain_text("1.900.000 VND")
    expect(months).to_have_count(2)
    expect(months.locator("summary bdi")).to_have_text(["+2.150.000 VND", "-250.000 VND"])
    expect(months.last.locator("summary")).to_contain_text("1 ghi muộn")
    months.last.locator("summary").press("Space")
    expect(months.last.locator("dd")).to_have_text("-250.000 VND")
    expect(months.last.locator("dd")).to_be_visible()
    months.last.locator("summary").press("Escape")
    expect(button).to_be_focused()
    expect(order).to_have_count(0)
    expect(button).to_have_attribute("aria-expanded", "false")

    # A parent close while the response is in flight cannot repopulate the desk.
    waiting = []
    page.route("**" + order_path + "*", lambda route: waiting.append(route), times=1)
    with page.expect_request(lambda req: order_path in req.url):
        button.press("Enter")
    expect(order).to_have_attribute("data-state", "loading")
    result = waiting[0].fetch()
    line.press("Enter")
    expect(order).to_have_count(0)
    waiting[0].fulfill(response=result)
    line.press("Enter")
    expect(order).to_have_count(0)
    page.context.set_offline(True)
    button.press("Enter")
    expect(order).to_have_attribute("data-state", "error")
    page.context.set_offline(False)
    order.get_by_role("button", name="Thử lại").press("Enter")
    expect(months).to_have_count(2)
    button.press("Enter")
    expect(order).to_have_count(0)
    return data, order_ms


def inspect_partial_order(page, browser, order_path, order_out, order_ms, section, panel, lines):
    order = panel.locator(".order-trace")
    months = order.locator(".order-month")
    # 11 refunds in the selected month. One more in the current month is provisional.
    more = panel.get_by_role("button", name="Xem thêm")
    lines.first.locator("summary").tap()
    with page.expect_response(lambda r: order_path in r.url) as partial:
        lines.first.locator(".order-trigger").tap()
    expect(order).to_have_attribute("data-state", "ready")
    check = partial.value.json()
    expect(months).to_have_count(3)
    expect(months.last.locator("summary")).to_contain_text("Tạm tính")
    expect(months.nth(1).locator("summary")).to_contain_text("Đang xem")
    expect(months.nth(1).locator("summary")).to_contain_text("-110.000 VND")
    expect(months.last.locator("summary")).to_contain_text("Lũy kế 2.030.000 VND")
    months.nth(1).locator("summary").tap()
    order_views = []
    for width, height in ((1440, 900), (820, 1180), (390, 844), (320, 740)):
        for theme in ("light", "dark"):
            label = f"order-{width}-{theme}"
            page.emulate_media(color_scheme=theme, reduced_motion="reduce")
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            page.set_viewport_size({"width": width, "height": height})
            order.evaluate("e => e.scrollIntoView({block:'center'})")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            for region in (section, panel, order):
                assert region.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
            assert all(el.bounding_box()["height"] >= 44 for el in lines.first.locator("button, summary").all())
            audit = contrast(page, TARGET + " .order-trace", label)
            assert not audit["failed"] and not audit["unresolved"], audit
            assert not no_motion(page)
            order_views.append(dict(width=width, height=height, theme=theme, checked=audit["checked"],
                                    minimum_ratio=audit["minimum_ratio"]))
            order.screenshot(path=order_out / (label + ".png"), animations="disabled")
    (order_out / "metrics.json").write_text(json.dumps({
        "browser": browser.version, "synthetic": True, "database": "SQLite",
        "views": order_views, "timings": {"load_ms": order_ms},
    }, indent=2), encoding="utf8")
    return order, more, check


def refuse_invalid_order(page, panel, trigger, many, lines, order_path, data, check):
    # Even an internally balanced response must fit the remaining journal slots.
    bad_rows = [dict(row) for row in check["months"]]
    bad_rows[1]["entry_count"] += 1
    wrong_type = [dict(row) for row in check["months"]]
    wrong_type[1].update(refunds_vnd=100_000, corrections_vnd=-10_000)
    for changed in ({"months": wrong_type}, {"receipt_id": data["receipt_id"]}, {"rfq_id": "other"}, {"snapshot": "a" * 64},
                    {"entry_count": check["entry_count"] + 1, "months": bad_rows}, {"net_vnd": 0}, None):
        trigger(many).tap()
        expect(lines).to_have_count(10)
        lines.first.locator("summary").press("Enter")
        page.route("**" + order_path + "*", lambda route: route.fulfill(
            status=409 if changed is None else 200, json={} if changed is None else dict(check, **changed)), times=1)
        lines.first.locator(".order-trigger").press("Enter")
        expect(panel).to_have_attribute("data-state", "error")
        expect(lines).to_have_count(0)
        expect(panel.get_by_role("status")).to_be_focused()
        panel.get_by_role("button", name="Đóng").tap()


def inspect_ranking(page, browser, panel, section, toggle, trigger, lines, first_id, order_path, out, add_refund):
    out.mkdir(exist_ok=True)
    leaders = panel.locator(".trace-reductions")
    summary = leaders.locator(":scope > summary")
    buttons = leaders.locator(".reduction-trigger")
    unseen = leaders.locator(f'.reduction-trigger[data-rfq-id="{first_id}"]')

    def open_rank():
        toggle.press("Enter")
        expect(section).to_have_attribute("data-state", "ready")
        trigger.press("Enter")
        expect(panel).to_have_attribute("data-state", "ready")
        expect(lines).to_have_count(10)
        expect(buttons).to_have_count(2)
        expect(buttons.first).to_be_hidden()
        expect(summary.locator("bdi")).to_be_visible()
        summary.press("Space")
        expect(summary.locator("bdi")).to_be_hidden()
        expect(unseen).to_be_visible()

    open_rank()
    expect(summary).to_contain_text("2 đơn đồng mức")
    expect(buttons.locator("bdi")).to_have_text(["-110.000 VND", "-110.000 VND"])
    expect(leaders).to_contain_text("-220.000 VND")
    expect(panel.locator("ol")).not_to_contain_text(first_id)
    # Reopening an order from an outdated ranking must clear both it and the receipts.
    add_refund(9, 210_000)
    unseen.press("Enter")
    expect(panel).to_have_attribute("data-state", "error")
    expect(leaders).to_have_count(0)
    expect(lines).to_have_count(0)
    expect(panel.get_by_role("status")).to_be_focused()
    toggle.press("Enter")
    expect(section).to_have_attribute("data-state", "idle")
    started = monotonic()
    open_rank()
    elapsed = round((monotonic() - started) * 1000)
    expect(buttons.first).to_have_attribute("data-rfq-id", first_id)
    expect(summary.locator("bdi")).to_have_text("-320.000 VND")
    # Capture the resting state after checking the keyboard interaction.
    expect(summary).to_be_focused()
    summary.blur()
    expect(buttons.locator("bdi")).to_have_text(["-320.000 VND", "-110.000 VND"])
    expect(leaders).to_contain_text("Tổng 2 đơn · -430.000 VND")
    expect(panel.locator(".trace-adjustments summary bdi")).to_have_text("-430.000 VND")
    bars = buttons.locator("svg[aria-hidden=true] rect")
    expect(bars).to_have_count(2)
    assert [bar.get_attribute("width") for bar in bars.all()] == ["100%", "34.375%"]
    views = []
    for width, height in ((1440, 900), (820, 1180), (390, 844), (320, 740)):
        page.set_viewport_size({"width": width, "height": height})
        for theme in ("light", "dark"):
            label = f"reductions-{width}-{theme}"
            page.emulate_media(color_scheme=theme, reduced_motion="reduce")
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            leaders.evaluate("e => e.scrollIntoView({block:'center'})")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            for region in (section, panel, leaders):
                assert region.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
            assert all(el.bounding_box()["height"] >= 44 for el in [summary, *buttons.all()])
            audit = contrast(page, TARGET + " .trace-reductions", label)
            assert not audit["failed"] and not audit["unresolved"], audit
            assert not no_motion(page)
            views.append(dict(width=width, height=height, theme=theme, checked=audit["checked"],
                              minimum_ratio=audit["minimum_ratio"]))
            assert all(bar.bounding_box()["height"] == 4 for bar in bars.all())
            leaders.screenshot(path=out / (label + ".png"), animations="disabled")

    with page.expect_response(lambda r: order_path in r.url) as opened:
        unseen.tap()
    assert opened.value.ok and opened.value.json()["rfq_id"] == first_id
    order = leaders.locator(".order-trace")
    expect(order.locator("h5")).to_be_focused()
    expect(order).to_contain_text("1.580.000 VND")
    expect(order).to_contain_text("2 ghi muộn")
    panel.get_by_role("button", name="Xem thêm").tap()
    expect(lines).to_have_count(13)
    expect(order).to_have_attribute("data-state", "ready")
    expect(lines.last.locator("summary")).to_contain_text("-430.000 VND")
    order.locator("h5").press("Escape")
    expect(unseen).to_be_focused()
    expect(order).to_have_count(0)
    (out / "metrics.json").write_text(json.dumps({
        "browser": browser.version, "synthetic": True, "database": "SQLite",
        "views": views, "timings": {"load_ms": elapsed},
    }, indent=2), encoding="utf8")


def inspect_adjustments(page, browser, panel, toggle, trigger, out):
    # Late movements outside page one must appear as soon as the month opens.
    out.mkdir(exist_ok=True)
    started = monotonic()
    toggle.press("Enter")
    trigger.tap()
    expect(panel).to_have_attribute("data-state", "ready")
    adjust = panel.locator(".trace-adjustments")
    summary = adjust.locator("summary")
    change = panel.locator(".trace-net-change")
    net = change.locator("summary bdi")
    expect(net).to_have_text("-3.610.000 VND")
    change.locator("summary").tap()
    expect(change.locator(".comparison-row bdi")).to_have_text(["-1.800.000 VND", "-1.810.000 VND"])
    expect(change.locator(".order-metrics bdi")).to_have_text(["0", "-1.800.000 VND"])
    history = change.locator(".order-metrics small")
    expect(history).to_have_text(["1 → 1", "2.150.000 VND → 350.000 VND"])
    expect(summary.locator("bdi")).to_have_text("-2.060.000 VND")
    expect(panel.locator("ol li")).to_have_count(10)
    summary.tap()
    values = adjust.locator(".adjustment-row bdi")
    amounts = ["+350.000 VND", "-430.000 VND", "-1.580.000 VND", "-100.000 VND", "+50.000 VND"]
    expect(values).to_have_text(amounts)
    expect(adjust.locator(".adjustment-row span")).to_have_text(
        ["Bán hàng · 1", "Hoàn tiền · 13", "Hủy đơn · 1", "Sửa giá giảm · 1", "Sửa giá tăng · 1"])
    compare = panel.locator(".trace-comparison")
    delta = compare.locator("summary bdi")
    expect(delta).to_have_text("-1.810.000 VND")
    compare.locator("summary").tap()
    expect(compare.locator(".comparison-row bdi")).to_have_text(
        ["-1.580.000 VND", "-180.000 VND", "-100.000 VND", "+50.000 VND"])
    expect(compare.locator(".comparison-row strong")).to_have_text("Hủy đơn")
    marks = compare.locator("svg[aria-hidden=true] rect")
    expect(marks).to_have_count(4)
    assert marks.first.get_attribute("x") == "0" and marks.first.get_attribute("width") == "50"
    assert marks.last.get_attribute("x") == "50"
    assert float(marks.last.get_attribute("width")) == pytest.approx(50 * 50_000 / 1_580_000)
    elapsed = round((monotonic() - started) * 1000)
    compare.locator("summary").blur()
    views = []
    for width, height in ((1440, 900), (820, 1180), (390, 844), (320, 740)):
        page.set_viewport_size({"width": width, "height": height})
        for theme in ("light", "dark"):
            label = f"adjustments-{width}-{theme}"
            page.emulate_media(color_scheme=theme, reduced_motion="reduce")
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            region = panel.locator(".trace-summaries")
            region.evaluate("e => e.scrollIntoView({block:'center'})")
            assert region.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            assert summary.bounding_box()["height"] >= 44
            audit = contrast(page, TARGET + " .trace-summaries", label)
            assert not audit["failed"] and not audit["unresolved"], audit
            assert not no_motion(page)
            views.append(dict(width=width, height=height, theme=theme, checked=audit["checked"],
                              minimum_ratio=audit["minimum_ratio"]))
            region.screenshot(path=out / (label + ".png"), animations="disabled")
    panel.get_by_role("button", name="Xem thêm").tap()
    expect(panel.locator("ol li")).to_have_count(17)
    expect(history).to_have_text(["1 → 1", "2.150.000 VND → 350.000 VND"])
    expect(net).to_have_text("-3.610.000 VND")
    expect(delta).to_have_text("-1.810.000 VND")
    expect(values).to_have_text(amounts)
    (out / "metrics.json").write_text(json.dumps({
        "browser": browser.version, "synthetic": True, "database": "SQLite",
        "views": views, "timings": {"load_ms": elapsed},
    }, indent=2), encoding="utf8")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_trace_opens_only_the_selected_month_and_checks_every_receipt(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "trace"
    out.mkdir(parents=True, exist_ok=True)
    errors, views, requests, orders = [], [], [], []
    order_out = out.parent / "order"
    order_out.mkdir(exist_ok=True)

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        root = base + "/campaigns/" + plan["campaign_id"]
        trace = root + "/revops/forecast/trace?month="
        order_path = root + "/revops/forecast/trace/order?"
        admin = reader(api, owner, "admin")
        for inquiry in (first, second):
            win(api, owner, sales, base, plan, inquiry)

        with monkeypatch.context() as clock, local_api() as origin, sync_playwright() as pw:
            def advance(amount):
                save(api, root, owner, propose(preview(api, root, owner), amount), "pending")
                save(api, root, admin, review(preview(api, root, admin)), "approved")
                approved = preview(api, root, admin)
                at = advance_month(clock, datetime.fromisoformat(approved["approved_at"]))
                return approved["month"], at.isoformat()

            first_month, at = advance(2_150_000)
            settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000, occurred_at=at)
            selected, earlier = advance(2_000_000)
            settle(api, owner, base, plan, second, "confirm", 6, amount_vnd=2_150_000, occurred_at=earlier)
            many, at = advance(0)
            settle(api, owner, base, plan, first, "refund", 7, amount_vnd=250_000,
                   reason="Hoàn một phần.", occurred_at=earlier)
            for i in range(11):
                settle(api, owner, base, plan, second, "refund", 7 + i, amount_vnd=10_000,
                       reason="Điều chỉnh đơn.", occurred_at=at)
            month_at = at
            current, at = advance(100_000)
            settle(api, owner, base, plan, second, "refund", 18, amount_vnd=10_000,
                   reason="Hoàn thêm.", occurred_at=at)

            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("request", lambda req: requests.append(req) if trace in req.url else None)
                page.on("request", lambda req: orders.append(req) if order_path in req.url else None)
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                form = page.locator("#login-form")
                form.get_by_label("Email").fill(owner["email"])
                form.get_by_label("Mật khẩu").fill(owner["password"])
                form.get_by_label("Mật khẩu").press("Enter")
                with page.expect_response(lambda r: r.url.endswith(root + "/business-desk/" + OWNER + "/inbox")):
                    page.locator("#desk-campaign").select_option(plan["campaign_id"])
                box = page.locator("#desk-revops")
                section = box.locator(".forecast-history")
                toggle = section.locator(":scope > summary")
                panel = page.locator(TARGET)
                lines = panel.locator("ol li")

                def trigger(month):
                    return section.locator(f'tr[data-month="{month}"] .trace-trigger')

                box.locator(":scope > summary").press("Enter")
                expect(box).to_have_attribute("data-month", current)
                toggle.press("Enter")
                expect(section).to_have_attribute("data-state", "ready")
                expect(trigger(current)).to_have_count(0)
                expect(trigger(first_month)).to_have_text("0 VND")
                expect(trigger(selected)).to_have_text("-100.000 VND")
                expect(section.locator(".trace-trigger")).to_have_count(3)
                expect(panel).to_have_count(0)
                assert not requests

                started = monotonic()
                with page.expect_response(lambda r: r.url.endswith(trace + selected + EXTRAS)) as opened:
                    trigger(selected).press("Enter")
                expect(panel).to_have_attribute("data-state", "ready")
                loaded_ms = round((monotonic() - started) * 1000)
                assert opened.value.ok and "no-store" in opened.value.headers["cache-control"]
                payload = opened.value.json()
                expect(trigger(selected)).to_have_attribute("aria-expanded", "true")
                expect(panel.locator("h4")).to_be_focused()
                expect(panel.locator("dd")).to_have_text(["2.000.000 VND", "1.900.000 VND", "-100.000 VND"])
                expect(lines).to_have_count(2)
                adjust = panel.locator("details.trace-adjustments")
                head = adjust.locator(":scope > summary")
                parts = payload["adjustments"]
                compare = panel.locator("details.trace-comparison")
                comparison_label = compare.locator(":scope > summary")
                prev = payload["comparison"]
                assert prev["month"] == first_month and prev["net_vnd"] == 2_150_000 and prev["entry_count"] == 1
                change = panel.locator(".trace-net-change")
                total = change.locator("summary")
                expect(total).to_contain_text("Doanh thu ròng so với " + first_month[5:] + "/" + first_month[:4])
                expect(total.locator("bdi")).to_have_text("-250.000 VND")
                expect(change).not_to_have_attribute("open", "")
                total.press("Space")
                expect(change.locator(".comparison-row span")).to_have_text(["Bán hàng", "Điều chỉnh"])
                metrics = change.locator(".order-metrics")
                expect(metrics.locator("bdi")).to_have_text(["0", "0 VND"])
                expect(metrics.locator("small")).to_have_text(["1 → 1", "2.150.000 VND → 2.150.000 VND"])
                expect(change.locator(".comparison-row bdi")).to_have_text(["0 VND", "-250.000 VND"])
                total.press("Enter")
                expect(total).to_be_focused()
                assert prev["delta_vnd"] == -250_000
                assert prev["changes"] == dict(refund=-250_000, cancellation=0, correction_up=0, correction_down=0)
                expect(comparison_label).to_contain_text("Điều chỉnh so với " + first_month[5:] + "/" + first_month[:4])
                expect(comparison_label.locator("bdi")).to_have_text("-250.000 VND")
                expect(compare).not_to_have_attribute("open", "")
                comparison_label.press("Space")
                expect(compare.locator(".comparison-row strong")).to_have_text("Hoàn tiền")
                comparison_label.press("Enter")
                expect(comparison_label).to_be_focused()
                expect(head).to_contain_text("Điều chỉnh ròng")
                expect(head.locator("bdi")).to_have_text("-250.000 VND")
                expect(adjust.locator(".adjustment-row").first).to_be_hidden()
                head.press("Space")
                expect(adjust.locator(".adjustment-row span")).to_have_text(["Bán hàng · 1", "Hoàn tiền · 1"])
                expect(adjust.locator(".adjustment-row bdi")).to_have_text(["+2.150.000 VND", "-250.000 VND"])
                expect(adjust.locator(".adjustment-row").last).to_be_visible()
                expect(panel.locator(".trace-reductions > summary")).to_contain_text("-250.000 VND")
                expect(panel.locator(".reduction-trigger")).to_be_hidden()
                expect(lines.locator("bdi")).to_have_text(["+2.150.000 VND", "-250.000 VND"])
                expect(lines.first).to_contain_text("Lệch lũy kế +150.000 VND")
                expect(lines.last).to_contain_text("Lệch lũy kế -100.000 VND")
                expect(lines.last).to_contain_text("Hoàn tiền · Ghi muộn")
                expect(panel.get_by_role("status")).to_contain_text("2/2 bút toán · 1 ghi muộn")
                line = lines.last.locator("summary")
                line.press("Enter")
                expect(lines.last.get_by_text(payload["entries"][1]["receipt_id"], exact=False)).to_be_visible()
                expect(lines.last.get_by_text(first["entity_id"], exact=False)).to_be_visible()

                for width, height in ((1440, 900), (820, 1180), (390, 844), (320, 740)):
                    size = {"width": width, "height": height}
                    page.set_viewport_size(size)
                    for theme in ("light", "dark"):
                        label = f"trace-{width}-{theme}"
                        page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", theme)
                        panel.evaluate("e => e.scrollIntoView({block:'center'})")
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                        assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                        assert panel.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                        assert all(el.bounding_box()["height"] >= 44 for el in panel.locator("summary, button:visible").all())
                        audit = contrast(page, TARGET, label)
                        assert not audit["failed"] and not audit["unresolved"], audit
                        assert not no_motion(page)
                        views.append(dict(width=width, height=height, theme=theme, checked=audit["checked"],
                                          minimum_ratio=audit["minimum_ratio"]))
                        full = max(height, panel.evaluate("e => e.offsetHeight + 40"))
                        page.set_viewport_size(dict(size, height=full))
                        panel.screenshot(path=out / (label + ".png"), animations="disabled")
                        page.set_viewport_size(size)

                head.press("Enter")
                expect(head).to_be_focused()
                expect(adjust.locator(".adjustment-row").last).to_be_hidden()
                data, order_ms = inspect_single_order(page, panel, lines, line, orders, order_path, payload)
                line.press("Escape")
                expect(panel).to_have_count(0)
                expect(trigger(selected)).to_be_focused()
                expect(trigger(selected)).to_have_attribute("aria-expanded", "false")
                # A different RFQ cannot be assigned all the money when only one unseen slot remains.
                def impossible_rank(route):
                    response = route.fetch()
                    body = response.json()
                    leader, = body["reductions"]["orders"]
                    leader.update(entry_count=1, rfq_id="other", receipt_id="00000000-1111-4444-aaaa-000000000001")
                    route.fulfill(response=response, json=body)

                page.route("**" + trace + many + EXTRAS, impossible_rank, times=1)
                trigger(many).press("Enter")
                expect(panel).to_have_attribute("data-state", "error")
                expect(panel.locator(".trace-reductions")).to_have_count(0)
                panel.get_by_role("button", name="Đóng").press("Enter")
                trigger(many).tap()
                expect(lines).to_have_count(10)
                expect(head.locator("bdi")).to_have_text("-110.000 VND")
                head.tap()
                expect(adjust.locator(".adjustment-row span")).to_have_text(["Hoàn tiền · 11"])
                expect(comparison_label.locator("bdi")).to_have_text("+140.000 VND")
                expect(total.locator("bdi")).to_have_text("-2.010.000 VND")
                total.tap()
                expect(change.locator(".comparison-row bdi")).to_have_text(["-2.150.000 VND", "+140.000 VND"])
                expect(metrics.locator("bdi")).to_have_text(["-1", "—"])
                expect(metrics.locator("small")).to_have_text(["1 → 0", "2.150.000 VND → —"])
                total.tap()
                order, more, check = inspect_partial_order(page, browser, order_path, order_out, order_ms, section, panel, lines)
                with page.expect_response(lambda r: trace + many + "&offset=10&snapshot=" in r.url) as second_page:
                    more.tap()
                assert second_page.value.ok and "adjustments" not in second_page.value.json()
                assert "comparison" not in second_page.value.json()
                expect(total.locator("bdi")).to_have_text("-2.010.000 VND")
                expect(comparison_label.locator("bdi")).to_have_text("+140.000 VND")
                expect(head.locator("bdi")).to_have_text("-110.000 VND")
                expect(adjust.locator(".adjustment-row")).to_be_visible()
                expect(lines).to_have_count(11)
                expect(lines.last).to_contain_text("Lệch lũy kế -110.000 VND")
                expect(lines.last.locator("summary")).to_be_focused()
                expect(more).to_have_count(0)
                expect(order).to_have_attribute("data-state", "ready")
                assert all(r.method == "GET" for r in orders)
                panel.get_by_role("button", name="Đóng").tap()

                refuse_invalid_order(page, panel, trigger, many, lines, order_path, data, check)

                def wrong_kind(route):
                    response = route.fetch()
                    journal = response.json()
                    receipt, = journal["entries"]
                    receipt["kind"] = "correction"  # Same signed total, different category.
                    route.fulfill(response=response, json=journal)

                page.route("**" + trace + many + "&offset=10&snapshot=*", wrong_kind, times=1)
                trigger(many).tap()
                expect(lines).to_have_count(10)
                more.tap()
                expect(panel).to_have_attribute("data-state", "error")
                expect(lines).to_have_count(0)
                expect(adjust).to_have_count(0)
                expect(panel.locator(".trace-reductions")).to_have_count(0)
                panel.get_by_role("button", name="Đóng").tap()
                trigger(many).tap()
                expect(lines).to_have_count(10)
                page.route("**" + trace + many + "&offset=10&snapshot=*",
                           lambda route: route.fulfill(status=409, json={"detail": "Conflict"}), times=1)
                more.tap()
                expect(panel).to_have_attribute("data-state", "error")
                expect(lines).to_have_count(0)
                expect(panel.locator("dd")).to_have_count(0)
                expect(panel.get_by_role("status")).to_contain_text("Xem báo cáo")
                expect(panel.get_by_role("status")).to_be_focused()
                panel.get_by_role("button", name="Đóng").tap()
                page.set_viewport_size({"width": 1440, "height": 900})
                a, b = payload["entries"]
                ranking = payload["reductions"]
                leader, = ranking["orders"]
                for changed in ({"comparison": None}, {"comparison": dict(prev, month=many)},
                                {"comparison": dict(prev, sales_delta_vnd=1, net_delta_vnd=-249_999)},
                                {"comparison": dict(prev, net_delta_vnd=None)},
                                {"comparison": dict(prev, order_metrics=None)},
                                *({"comparison": dict(prev, order_metrics=dict(prev["order_metrics"], **{key: value}))}
                                  for key, value in (("count", True), ("average_vnd", 0), ("average_delta_vnd", None),
                                                     ("volume_effect_vnd", 1), ("average_effect_vnd", -1))),
                                {"comparison": dict(prev, delta_vnd=-249_999)},
                                {"comparison": dict(prev, changes=dict(prev["changes"], refund=0, cancellation=-250_000))},
                                {"comparison": dict(prev, entry_count=2)}, {"comparison": dict(prev, revision=prev["revision"] + 1)},
                                {"adjustments": None},
                                {"adjustments": dict(parts, refund=parts["cancellation"], cancellation=parts["refund"])},
                                {"adjustments": dict(parts, refund=dict(parts["refund"], entry_count=2))},
                                {"reductions": None}, {"reductions": dict(ranking, largest_count=0)},
                                {"reductions": dict(ranking, orders=[dict(leader, receipt_id=a["receipt_id"])])},
                                {"reductions": dict(ranking, net_vnd=-10, orders=[dict(leader, net_vnd=-10)])},
                                {"campaign_id": "wrong"}, {"month": first_month}, {"variance_vnd": 0},
                                {"entries": [a, dict(b, running_variance_vnd=0)]},
                                {"entries": [a, dict(b, receipt_id=a["receipt_id"])]}):
                    page.route("**" + trace + selected + EXTRAS,
                               lambda route: route.fulfill(json=dict(payload, **changed)), times=1)
                    trigger(selected).press("Enter")
                    expect(panel).to_have_attribute("data-state", "error")
                    expect(lines).to_have_count(0)
                    expect(adjust).to_have_count(0)
                    expect(compare).to_have_count(0)
                    expect(change).to_have_count(0)
                    expect(panel).not_to_contain_text(a["receipt_id"])
                    panel.get_by_role("button", name="Đóng").press("Enter")

                page.context.set_offline(True)
                trigger(first_month).press("Enter")
                expect(panel).to_have_attribute("data-state", "error")
                page.context.set_offline(False)
                panel.get_by_role("button", name="Thử lại").press("Enter")
                expect(lines).to_have_count(1)
                expect(lines.first).to_contain_text("Lệch lũy kế 0 VND")
                expect(panel.locator(".trace-reductions")).to_have_count(0)
                expect(lines.first.locator("summary")).to_be_focused()
                expect(change).to_have_count(0)  # No approved adjacent baseline.
                expect(adjust).to_have_count(0)  # Sale only.
                expect(compare).to_have_count(0)

                # Synthetic opposite corrections retain the exact sale and monthly variance.
                def offsetting(route):
                    response = route.fetch()
                    journal = response.json()
                    sale, = journal["entries"]
                    for index, (kind, delta, balance) in enumerate([("correction_up", 50_000, 50_000), ("correction_down", -50_000, 0)]):
                        journal["entries"].append(dict(sale, kind="correction", amount_vnd=delta, running_variance_vnd=balance,
                                                       receipt_id=f"00000000-1111-4444-aaaa-{index:012d}"))
                        journal["adjustments"][kind] = dict(entry_count=1, net_vnd=delta)
                    journal["entry_count"] = 3
                    route.fulfill(response=response, json=journal)

                trigger(first_month).press("Enter")
                page.route("**" + trace + first_month + EXTRAS, offsetting, times=1)
                trigger(first_month).press("Enter")
                expect(lines).to_have_count(3)
                expect(head.locator("bdi")).to_have_text("0 VND")
                head.press("Enter")
                for amount in ("+50.000 VND", "-50.000 VND"):
                    expect(adjust.get_by_text(amount, exact=True)).to_be_visible()
                held = []
                page.route("**" + trace + selected + EXTRAS, lambda route: held.append(route), times=1)
                with page.expect_request(lambda req: req.url.endswith(trace + selected + EXTRAS)):
                    trigger(selected).press("Enter")
                expect(panel).to_have_attribute("data-state", "loading")
                late = held[0].fetch()
                toggle.press("Enter")
                expect(panel).to_have_count(0)
                held[0].fulfill(response=late)
                expect(section).to_have_attribute("data-state", "idle")
                expect(panel).to_have_count(0)
                # A late refund ties the 11 refunds of another order, outside page one.
                def add_refund(revision, amount):
                    settle(api, owner, base, plan, first, "refund", revision, amount_vnd=amount,
                           reason="Đối chiếu kỳ trước.", occurred_at=month_at)

                add_refund(8, 110_000)
                inspect_ranking(page, browser, panel, section, toggle, trigger(many), lines,
                                first["entity_id"], order_path, out.parent / "reductions", add_refund)
                toggle.press("Enter")
                expect(section).to_have_attribute("data-state", "idle")
                # Signed quotes lock the price. Use a separate sandbox order for the two corrections.
                send = sandbox_sender(api, root, plan)
                send("sales", owner, rfq_id=first["entity_id"], step="correct", expected_revision=10, code=409,
                     amount_vnd=2_200_000, reason="Giá không khớp.", occurred_at=month_at)
                settle(api, owner, base, plan, first, "cancel", 10, reason="Hủy phần còn lại.", occurred_at=month_at)
                requested = send("rfq", owner, rfq_id="extra", product_id=plan["product_id"], unit=plan["selling_unit"],
                                 quantity="5", location="Xưởng", occurred_at=month_at, required_date="2027-06-01", contact_purpose="quote_request")
                assert not requested["value"]["missing"]

                def confirm_old_order(rid, at):
                    for rev, (step, fields) in enumerate([("assign", {"assignee_id": owner["id"]}), ("accept", {"reason": "Còn hàng"})], 1):
                        send("sales", owner, rfq_id=rid, expected_revision=rev, step=step, occurred_at=at, **fields)
                    legacy_order(owner, plan, rid, at, revision=3)
                    send("sales", owner, rfq_id=rid, expected_revision=5, step="confirm", occurred_at=at,
                         amount_vnd=350_000, reason="Đã đối chiếu đơn cũ.")

                confirm_old_order("extra", month_at)
                for revision, amount, reason in [(6, 400_000, "Sửa tăng."), (7, 300_000, "Sửa giảm.")]:
                    send("sales", owner, rfq_id="extra", expected_revision=revision, step="correct", occurred_at=month_at,
                         amount_vnd=amount, reason=reason)
                inspect_adjustments(page, browser, panel, toggle, trigger(many), out.parent / "adjustments")
                # A backdated sale and cancellation preserve both monthly nets. The old pair is still stale.
                send("rfq", owner, rfq_id="prior-late", product_id=plan["product_id"], unit=plan["selling_unit"],
                     quantity="5", location="Xưởng", occurred_at=earlier, required_date="2027-06-01", contact_purpose="quote_request")
                confirm_old_order("prior-late", earlier)
                send("sales", owner, rfq_id="prior-late", expected_revision=6, step="cancel", occurred_at=earlier, reason="Hủy đơn.")
                lines.first.locator("summary").tap()
                with page.expect_response(lambda r: order_path in r.url) as stale:
                    lines.first.locator(".order-trigger").tap()
                assert stale.value.status == 409
                expect(panel).to_have_attribute("data-state", "error")
                expect(compare).to_have_count(0)
                expect(lines).to_have_count(0)
                expect(panel.get_by_role("status")).to_be_focused()
                panel.get_by_role("button", name="Đóng").tap()
                trigger(many).tap()
                expect(panel).to_have_attribute("data-state", "ready")
                total.tap()
                expect(metrics.locator("bdi")).to_have_text(["-1", "-900.000 VND"])
                expect(metrics.locator("small")).to_have_text([
                    "2 → 1", "Tác động bán hàng -1.250.000 VND",
                    "1.250.000 VND → 350.000 VND", "Tác động bán hàng -900.000 VND"])
                assert change.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                change.screenshot(path=out / "order-effects.png", animations="disabled")
                page.set_viewport_size({"width": 1440, "height": 900})
                page.emulate_media(color_scheme="light", reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", "light")
                change.screenshot(path=out / "order-effects-wide.png", animations="disabled")
                assert all("compare=true" in r.url for r in requests + orders)
                assert len(requests) >= 10 and all(r.method == "GET" for r in requests)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "views": views, "timings": {"load_ms": loaded_ms},
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
