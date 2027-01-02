"""V2-M06. Distinguish offsetting monthly errors, an exact forecast and missing comparisons."""
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from sales_order_fixtures import legacy_order
from test_campaign_role_desk import change_fixture_membership
from test_channel_editions import workforce as workforce_fixture
from test_claim_desk import reader
from test_revops import advance_month
from test_revops_forecast import preview, propose, review, save
from test_rfq_aftercare import settle, win
from test_rfq_quotes import OWNER, sqlite_quotes
from test_spend_lock import sandbox_sender

workforce = workforce_fixture
TARGET = "#desk-revops .forecast-history"


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_closed_forecast_variance_rejects_inconsistent_totals(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "variance"
    out.mkdir(parents=True, exist_ok=True)
    errors, views = [], []

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        root = base + "/campaigns/" + plan["campaign_id"]
        report = root + "/revops"
        history = report + "/forecast/history?analysis=true&trend=true&compare_periods=true&month="
        admin = reader(api, owner, "admin")
        for inquiry in (first, second):
            win(api, owner, sales, base, plan, inquiry)

        with monkeypatch.context() as clock, local_api() as origin, sync_playwright() as pw:
            def approve_and_advance(amount):
                save(api, root, owner, propose(preview(api, root, owner), amount), "pending")
                save(api, root, admin, review(preview(api, root, admin)), "approved")
                approved = preview(api, root, admin)
                at = advance_month(clock, datetime.fromisoformat(approved["approved_at"]))
                return approved["month"], at.isoformat()

            exact, at = approve_and_advance(2_150_000)
            settle(api, owner, base, plan, first, "confirm", 6, amount_vnd=2_150_000, occurred_at=at)
            short, at = approve_and_advance(0)
            settle(api, owner, base, plan, first, "refund", 7, amount_vnd=250_000,
                   reason="Hoàn một phần.", occurred_at=at)
            high, at = approve_and_advance(1_900_000)
            settle(api, owner, base, plan, second, "confirm", 6, amount_vnd=2_150_000, occurred_at=at)
            current, at = approve_and_advance(100_000)
            settle(api, owner, base, plan, second, "refund", 7, amount_vnd=300_000,
                   reason="Hoàn hàng kỳ này.", occurred_at=at)

            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                form = page.locator("#login-form")
                form.get_by_label("Email").fill(owner["email"])
                form.get_by_label("Mật khẩu").fill(owner["password"])
                form.get_by_label("Mật khẩu").press("Enter")
                with page.expect_response(lambda r: r.url.endswith(root + "/business-desk/" + OWNER + "/inbox")):
                    page.locator("#desk-campaign").select_option(plan["campaign_id"])
                box = page.locator("#desk-revops")
                section = page.locator(TARGET)
                toggle = section.locator(":scope > summary")
                summary = section.locator(".variance-summary")
                rows = section.locator("tbody tr")

                def select(month):
                    year, number = month.split("-")
                    box.get_by_label("Năm đối soát").select_option(year)
                    box.get_by_label("Tháng đối soát").select_option(number)
                    expect(summary).to_have_count(0)
                    box.get_by_role("button", name="Xem báo cáo", exact=True).press("Enter")
                    expect(box).to_have_attribute("data-month", month)
                    toggle.press("Enter")
                    expect(section).to_have_attribute("data-state", "ready")

                box.locator(":scope > summary").press("Enter")
                expect(box).to_have_attribute("data-month", current)
                expect(summary).to_have_count(0)
                started = monotonic()
                with page.expect_response(lambda r: r.url.endswith(history + current)) as loaded:
                    toggle.press("Enter")
                assert loaded.value.ok and loaded.value.request.method == "GET"
                expect(section).to_have_attribute("data-state", "ready")
                loaded_ms = round((monotonic() - started) * 1000)
                expect(summary).to_be_visible()
                expect(summary).to_contain_text("3/5 tháng đã kết thúc")
                expect(summary).to_contain_text("1 vượt · 1 hụt · 1 khớp")
                expect(summary.locator("bdi")).to_have_text(["0 VND", "500.000 VND", "+250.000 VND"])
                expect(summary).to_contain_text("Lệch nhiều nhất · " + "/".join(high.split("-")[::-1]))
                # The open month has a larger absolute deviation but must not set the scale.
                expect(rows.first).to_contain_text("Tạm tính")
                expect(rows.first).to_contain_text("-400.000 VND")
                expect(rows.first.locator("svg")).to_have_count(0)
                expect(rows.locator("svg[aria-hidden=true]")).to_have_count(3)
                for month, left, width in [(high, 50, 50), (short, 0, 50), (exact, 50, 0)]:
                    mark = section.locator(f'tr[data-month="{month}"] svg rect')
                    expect(mark).to_have_attribute("x", str(left))
                    expect(mark).to_have_attribute("width", str(width))

                trend = section.locator(".order-trend")
                title = trend.locator(":scope > summary")
                expect(title).to_contain_text("2 đơn · 2.150.000 VND/đơn · 3/5 tháng đã kết thúc")
                expect(trend).not_to_have_attribute("open", "")
                title.press("Space")
                pair = trend.get_by_role("group", name="So sánh hai kỳ 6 tháng")
                expect(pair).to_contain_text("0/6")
                expect(pair).to_contain_text("3/6")
                expect(pair).to_contain_text("Cần đủ chứng từ")
                expect(pair.locator("bdi")).to_have_count(0)
                expect(pair.locator(".period-totals")).to_have_count(0)
                details = pair.locator(".period-adjustments")
                expect(details).to_have_count(0)
                points = trend.locator("[data-month]")
                expect(points).to_have_count(6)
                expect(points.first).to_contain_text("Tạm tính")
                expect(points.nth(1)).to_have_attribute("data-month", high)
                expect(points.locator("bdi")).to_have_text([
                    "0", "—", "1", "2.150.000", "0", "—", "1", "2.150.000", "—", "—", "—", "—"])
                expect(trend.get_by_role("table")).to_have_accessible_name("Số đơn bán và bình quân mỗi đơn")
                expect(trend.get_by_role("rowheader")).to_have_count(6)
                expect(trend.get_by_role("columnheader")).to_have_text(["Tháng", "Đơn", "Bình quân (đ)"])
                expect(points.locator("svg[aria-hidden=true] rect")).to_have_count(4)
                expect(points.nth(1).locator("rect").first).to_have_attribute("width", "100%")
                title.blur()
                for width, height in ((1440, 900), (820, 1180), (390, 844), (320, 740)):
                    size = {"width": width, "height": height}
                    page.set_viewport_size(size)
                    for theme in ("light", "dark"):
                        label = f"variance-{width}-{theme}"
                        page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", theme)
                        section.evaluate("e => e.scrollIntoView({block:'center'})")
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                        assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                        assert summary.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                        audit = contrast(page, TARGET, label)
                        assert not audit["failed"] and not audit["unresolved"], audit
                        assert not no_motion(page)
                        views.append(dict(width=width, height=height, theme=theme, checked=audit["checked"],
                                          minimum_ratio=audit["minimum_ratio"]))
                        full = max(height, section.evaluate("e => e.offsetHeight + 40"))
                        page.set_viewport_size(dict(size, height=full))
                        section.screenshot(path=out / (label + ".png"), animations="disabled")
                        assert trend.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                        trend.screenshot(path=out / (label.replace("variance", "trend") + ".png"), animations="disabled")
                        page.set_viewport_size(size)

                # Replay corrupt aggregates on the same campaign. No rows or amounts may remain.
                toggle.tap()
                expect(section).to_have_attribute("data-state", "idle")
                expect(summary).to_have_count(0)
                for changed in ({"absolute_error_vnd": 0}, {"largest_month": short}, {"closed_count": 6}):
                    def corrupt(route):
                        response = route.fetch()
                        body = response.json()
                        body["analysis"].update(changed)
                        route.fulfill(response=response, json=body)
                    page.route("**" + history + current, corrupt, times=1)
                    toggle.press("Enter")
                    expect(section).to_have_attribute("data-state", "error")
                    expect(section.get_by_role("status")).to_contain_text("Không thể xác minh sai lệch")
                    expect(rows).to_have_count(0)
                    expect(summary).to_have_count(0)
                    toggle.press("Enter")
                    expect(section).to_have_attribute("data-state", "idle")
                # Same gross, three orders instead of one. Exercise independent scales and the weighted mean.
                def split_sale(route):
                    response = route.fetch()
                    body = response.json()
                    window = body["order_trend"]
                    window["months"][3].update(count=3, average_vnd=716_667)
                    window.update(count=4, average_vnd=1_075_000)
                    recent = window["comparison"]["recent"]
                    recent["months"][2].update(count=3, average_vnd=716_667)
                    recent.update(count=4, average_vnd=1_075_000)
                    route.fulfill(response=response, json=body)

                page.route("**" + history + current, split_sale, times=1)
                toggle.press("Enter")
                expect(title).to_contain_text("4 đơn · 1.075.000 VND/đơn")
                title.press("Enter")
                expect(points.nth(3).locator("bdi")).to_have_text(["3", "716.667"])
                for index, column in ((1, 0), (3, 1)):
                    width = points.nth(index).locator("rect").nth(column).get_attribute("width")
                    assert float(width.rstrip("%")) == pytest.approx(100 / 3, abs=0.001)
                toggle.press("Enter")
                expect(section).to_have_attribute("data-state", "idle")
                for change in ("average", "count", "sequence", "missing", "gross", "range", "partial", "mismatch"):
                    def tamper(route):
                        response = route.fetch()
                        body = response.json()
                        series = body["order_trend"]["months"]
                        periods = body["order_trend"]["comparison"]
                        if change == "range":
                            periods["previous"]["months"][0]["month"] = current
                        elif change == "partial":
                            periods["count_delta"] = 2
                        elif change == "mismatch":
                            periods["recent"]["months"][0].update(count=2, average_vnd=1_075_000)
                            periods["recent"].update(count=3, average_vnd=1_433_333)
                        elif change == "average":
                            body["order_trend"]["average_vnd"] = 1
                        elif change == "count":
                            series[1]["count"] = True
                        elif change == "sequence":
                            series.reverse()
                        elif change == "gross":
                            series[0].update(count=1, sales_vnd=10, average_vnd=10)
                        else:
                            series[-1].update(count=0, sales_vnd=0)
                        route.fulfill(response=response, json=body)
                    page.route("**" + history + current, tamper, times=1)
                    toggle.press("Enter")
                    expect(section.get_by_role("status")).to_contain_text("Không thể xác minh số đơn")
                    expect(rows).to_have_count(0)
                    expect(trend).to_have_count(0)
                    toggle.press("Enter")
                    expect(section).to_have_attribute("data-state", "idle")
                select(short)
                expect(title).to_contain_text("1 đơn · 2.150.000 VND/đơn · 2/6 tháng đã kết thúc")
                expect(summary.locator("bdi")).to_have_text(["-250.000 VND", "250.000 VND", "-250.000 VND"])
                expect(summary).to_contain_text("2/6 tháng đã kết thúc")
                select(exact)
                expect(summary.locator("bdi")).to_have_text(["0 VND", "0 VND"])
                expect(summary).not_to_contain_text("Lệch nhiều nhất")
                expect(rows.locator("svg")).to_have_count(0)
                # Complete the twelve closed months with real ledger entries, including refund-only months.
                last = datetime.fromisoformat(at)
                for revision in range(8, 16):
                    if revision in (9, 15):
                        month, approved_at = approve_and_advance(0)
                        last = datetime.fromisoformat(approved_at)
                        if revision == 9:
                            before = month
                    else:
                        last = advance_month(clock, last)
                    settle(api, owner, base, plan, first, "refund", revision, amount_vnd=10_000,
                           reason="Hoàn một phần.", occurred_at=last.isoformat())
                send = sandbox_sender(api, root, plan)
                send("rfq", owner, rfq_id="extra", product_id=plan["product_id"], unit=plan["selling_unit"],
                     quantity="5", location="Xưởng", occurred_at=last.isoformat(), contact_purpose="quote_request",
                     required_date=(last + timedelta(days=14)).date().isoformat())
                for rev, (step, fields) in enumerate([("assign", {"assignee_id": owner["id"]}), ("accept", {"reason": "Còn hàng"})], 1):
                    send("sales", owner, rfq_id="extra", step=step, expected_revision=rev, occurred_at=last.isoformat(), **fields)
                legacy_order(owner, plan, "extra", last.isoformat(), revision=3)
                steps = [("confirm", {"amount_vnd": 350_000, "reason": "Đã đối chiếu đơn cũ."}),
                         ("correct", {"amount_vnd": 400_000, "reason": "Sửa tăng."}),
                         ("correct", {"amount_vnd": 300_000, "reason": "Sửa giảm."}),
                         ("cancel", {"reason": "Hủy đơn."})]
                for revision, (step, fields) in enumerate(steps, 5):
                    send("sales", owner, rfq_id="extra", step=step, expected_revision=revision, occurred_at=last.isoformat(), **fields)
                running = advance_month(clock, last)
                select("2000-01")
                expect(trend).to_have_count(0)
                expect(summary).to_have_count(0)
                expect(section.locator(".variance-empty")).to_contain_text("Chưa có tháng")
                expect(rows).to_have_count(1)
                expect(rows.locator("svg")).to_have_count(0)
                select(running.strftime("%Y-%m"))
                title.press("Enter")
                expect(pair.locator(".order-metrics bdi")).to_have_text(["-1", "-1.800.000"])
                effects = pair.locator(".sales-effect")
                totals = pair.locator(".period-totals bdi")
                expect(effects).to_have_text(["Tác động -2.150.000 đ", "Tác động -1.800.000 đ"])
                expect(totals).to_have_text(["-3.950.000 đ", "+160.000 đ", "-3.790.000 đ"])
                expect(details).not_to_have_attribute("open", "")
                details.locator(":scope > summary").press("Space")
                expect(details.locator(".adjustment-row span")).to_have_text(
                    ["Hoàn tiền", "Hủy đơn", "Sửa giá giảm", "Sửa giá tăng"])
                expect(details.locator("bdi")).to_have_text(["+510.000 đ", "-300.000 đ", "-100.000 đ", "+50.000 đ"])
                expect(details.locator("small")).to_have_text([
                    "-570.000 đ → -60.000 đ", "0 đ → -300.000 đ", "0 đ → -100.000 đ", "0 đ → +50.000 đ"])
                peak = details.locator(".peak-adjustment")
                expect(peak).to_be_visible()
                expect(peak.locator("strong span")).to_have_text("-350.000 đ")
                expect(peak.locator("div span")).to_have_text([
                    "-10.000 đ", "-360.000 đ", "Hủy đơn", "-300.000 đ", "Sửa giá giảm", "-100.000 đ",
                    "Sửa giá tăng", "+50.000 đ"])
                buttons = peak.get_by_role("button")
                expect(buttons).to_have_text(["/".join(before.split("-")[::-1]), last.strftime("%m/%Y")])
                panel = section.locator(".forecast-trace")
                buttons.first.press("Enter")
                expect(panel).to_have_attribute("data-state", "ready")
                expect(panel.locator("ol li")).to_have_count(1)
                panel.locator("h4").press("Escape")
                expect(buttons.first).to_be_focused()
                buttons.last.press("Space")
                expect(panel).to_have_attribute("data-state", "ready")
                expect(panel.locator("ol li")).to_have_count(5)
                panel.locator("h4").press("Escape")
                expect(buttons.last).to_be_focused()

                ranking = peak.locator(".peak-orders")
                heading = ranking.locator(":scope > summary")
                orders = ranking.locator("details")
                heading.press("Enter")
                expect(orders).to_have_count(1)

                def unapproved(route):
                    response = route.fetch()
                    body = response.json()
                    body["months"][0].update(status="expired", variance_vnd=None, approved_at=None)
                    route.fulfill(response=response, json=body)

                page.route("**" + report + "/forecast/history?month=" + before, unapproved, times=1)
                buttons.first.press("Enter")
                expect(panel).to_have_attribute("data-state", "unavailable")
                expect(orders).to_have_count(0)
                expect(ranking).not_to_have_attribute("open", "")
                expect(panel.locator("ol li")).to_have_count(0)
                panel.locator("h4").press("Escape")

                def stale_month(route):
                    response = route.fetch()
                    body = response.json()
                    # A later entry can change the composition without changing the net total.
                    body["adjustments"]["correction_up"]["net_vnd"] += 1
                    body["adjustments"]["correction_down"]["net_vnd"] -= 1
                    # Keep the trace internally consistent, including every running balance.
                    shift = 0
                    for entry in body["entries"]:
                        if entry["kind"] == "correction":
                            change = 1 if entry["amount_vnd"] > 0 else -1
                            entry["amount_vnd"] += change
                            shift += change
                        entry["running_variance_vnd"] += shift
                    assert shift == 0 and body["comparison"] is None
                    route.fulfill(response=response, json=body)

                page.route("**" + report + "/forecast/trace?month=*", stale_month, times=1)
                buttons.last.press("Enter")
                expect(panel).to_have_attribute("data-state", "error")
                expect(panel.locator("ol li")).to_have_count(0)
                details.locator(":scope > summary").press("Space")
                expect(panel).to_have_count(0)
                page.route("**" + report + "/forecast/trace?month=*", stale_month, times=1)
                rows.nth(1).locator(".trace-trigger").press("Enter")
                expect(panel).to_have_attribute("data-state", "error")
                expect(panel.locator("ol li")).to_have_count(0)
                panel.locator("h4").press("Escape")
                details.locator(":scope > summary").press("Space")
                details.locator(":scope > summary").blur()
                expect(pair).to_contain_text("2 → 1")
                expect(pair).to_contain_text("2.150.000 → 350.000")
                expect(pair).to_contain_text("/".join(exact.split("-")[::-1]))
                expect(pair).to_contain_text(last.strftime("%m/%Y"))
                expect(pair).not_to_contain_text(running.strftime("%m/%Y"))
                labels = pair.text_content()
                buttons.last.press("Enter")
                expect(panel).to_have_attribute("data-state", "ready")
                page.route("**" + report + "/forecast/peak-orders?*",
                           lambda route: route.fulfill(status=409, json={"detail": "Đã đổi sổ."}), times=1)
                heading.press("Enter")
                expect(ranking.get_by_role("status")).to_contain_text("Kiểm tra phê duyệt")
                expect(panel).to_have_count(0)
                heading.press("Enter")
                expect(orders).to_have_count(0)
                with page.expect_response(lambda r: report + "/forecast/peak-orders?" in r.url) as loaded_orders:
                    heading.press("Enter")
                assert loaded_orders.value.ok and "snapshot=" in loaded_orders.value.url
                expect(orders).to_have_count(1)
                expect(orders.locator("summary span span")).to_have_text("1. extra")
                expect(orders.locator("summary bdi")).to_have_text("-350.000 đ")
                orders.locator("summary").press("Space")
                expect(orders.locator(".adjustment-row bdi")).to_have_text([
                    "0 đ", "-350.000 đ", "-300.000 đ", "-100.000 đ", "+50.000 đ"])
                orders.locator("summary").blur()
                title.blur()
                for width, theme in ((320, "dark"), (390, "light"), (820, "dark"), (1440, "light")):
                    page.set_viewport_size({"width": width, "height": 900})
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    assert pair.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                    audit = contrast(page, TARGET + " .trend-comparison", str(width))
                    assert not audit["failed"] and not audit["unresolved"], audit
                    trend.screenshot(path=out / f"periods-{width}-{theme}.png", animations="disabled")
                heading.press("Enter")
                expect(orders).to_have_count(0)

                # Redistribute the same signed journals across four synthetic orders.
                def four_orders(body):
                    recent = last.strftime("%Y-%m")
                    body["orders"] = []
                    for name, cancel, down, up in [("a", -300_000, 0, 50_000), ("b", 0, -50_000, 0), ("c", 0, -30_000, 0)]:
                        groups = dict(refund=0, cancellation=cancel, correction_up=up, correction_down=down)
                        delta = sum(groups.values())
                        body["orders"].append(dict(rfq_id=name, previous_vnd=0, recent_vnd=delta, delta_vnd=delta,
                                                   changes=groups, by_month_vnd={before: dict.fromkeys(groups, 0), recent: groups}))
                    body["other_by_month_vnd"][recent]["correction_down"] = -20_000
                    body.update(order_count=4, other_delta_vnd=-20_000)
                    return body

                def with_remainder(route):
                    response = route.fetch()
                    route.fulfill(response=response, json=four_orders(response.json()))

                page.route("**" + report + "/forecast/peak-orders?*", with_remainder, times=1)
                heading.press("Enter")
                expect(orders).to_have_count(4)
                expect(orders.last.locator("summary bdi")).to_have_text("-20.000 đ")
                orders.last.locator("summary").press("Space")
                expect(orders.last.locator(".adjustment-row span")).to_have_text("Sửa giá giảm")
                expect(orders.last.locator(".adjustment-row bdi")).to_have_text("-20.000 đ")
                for width, theme in ((390, "dark"), (820, "light"), (1440, "dark")):
                    page.set_viewport_size({"width": width, "height": 900})
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    assert pair.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                    pair.screenshot(path=out / f"remainder-{width}-{theme}.png", animations="disabled")
                heading.press("Enter")
                expect(orders).to_have_count(0)
                for problem in ("snapshot", "changes", "other", "duplicate", "split", "capacity", "category", "shift", "remainder"):
                    def invalid_order(route):
                        response = route.fetch()
                        body = response.json()
                        if problem == "snapshot":
                            body["snapshot"] = "0" * 64
                        elif problem == "changes":
                            body["orders"][0]["changes"]["cancellation"] += 1
                        elif problem == "shift":
                            for key in ("previous_vnd", "recent_vnd"):
                                body["orders"][0][key] += 1
                        elif problem == "remainder":
                            groups = body["other_by_month_vnd"][before]
                            groups["refund"] -= 1
                            groups["correction_up"] += 1
                        elif problem == "category":
                            changes = body["orders"][0]["changes"]
                            changes["cancellation"] -= 1
                            changes["correction_up"] += 1
                        elif problem in ("split", "capacity"):
                            four_orders(body)
                            if problem == "split":
                                body.update(increase_vnd=1, decrease_vnd=-350_001)
                            else:
                                body.update(order_count=6, increase_vnd=10_001, decrease_vnd=-360_001)
                        elif problem == "duplicate":
                            body["order_count"] = 2
                            body["orders"].append(body["orders"][0])
                        else:
                            body["other_delta_vnd"] = 1
                        route.fulfill(response=response, json=body)
                    page.route("**" + report + "/forecast/peak-orders?*", invalid_order, times=1)
                    heading.press("Enter")
                    expect(ranking.get_by_role("status")).to_contain_text("Không thể đối chiếu đơn")
                    expect(orders).to_have_count(0)
                    heading.press("Enter")
                    expect(ranking.locator("p")).to_be_empty()
                select(last.strftime("%Y-%m"))
                title.press("Space")
                expect(pair).to_have_text(labels)

                # Even compensating changes must not pass by merely preserving the displayed totals.
                for fault in ("average", "effects", "adjustments", "net", "missing", "swap", "shift", "omit", "sign", "pair", "ties", "peak"):
                    def wrong_delta(route):
                        response = route.fetch()
                        body = response.json()
                        data = body["order_trend"]["comparison"]
                        impact = data["impact"]
                        if fault == "average":
                            data["average_delta_vnd"] += 1
                        elif fault == "pair":
                            impact["peak_adjustment"]["previous_month"] = data["previous"]["months"][1]["month"]
                        elif fault == "ties":
                            impact["peak_adjustment"]["tie_count"] += 1
                        elif fault == "peak":
                            impact["peak_adjustment"]["delta_vnd"] *= -1
                        elif fault == "effects":
                            impact["volume_effect_vnd"] += 1
                            impact["average_effect_vnd"] -= 1
                        elif fault == "adjustments":
                            impact["adjustments_delta_vnd"] += 1
                            impact["net_delta_vnd"] += 1
                        elif fault == "swap":
                            impact["adjustments"]["refund"]["delta_vnd"] -= 1
                            impact["adjustments"]["cancellation"]["delta_vnd"] += 1
                        elif fault == "shift":
                            # Keep the category and period totals intact but shift one đồng between months.
                            for i, sign in enumerate((1, -1)):
                                key = data["recent"]["months"][i]["month"]
                                impact["adjustments"]["refund"]["by_month_vnd"][key] += sign
                        elif fault == "omit":
                            del impact["adjustments"]["correction_down"]
                        elif fault == "sign":
                            # Reverse the directions without changing net, month or period totals.
                            groups = impact["adjustments"]
                            groups["correction_up"], groups["correction_down"] = groups["correction_down"], groups["correction_up"]
                        elif fault == "net":
                            for i, sign in enumerate((1, -1)):
                                impact["net_by_month_vnd"][data["recent"]["months"][i]["month"]] += sign
                        else:
                            del data["impact"]
                        route.fulfill(response=response, json=body)

                    toggle.press("Enter")
                    expect(section).to_have_attribute("data-state", "idle")
                    page.route("**" + history + last.strftime("%Y-%m"), wrong_delta, times=1)
                    toggle.press("Enter")
                    expect(section.get_by_role("status")).to_contain_text("Không thể xác minh số đơn")
                    expect(pair).to_have_count(0)
                    expect(trend).to_have_count(0)
                # A late refund changes an existing order on one side of the pair.
                settle(api, owner, base, plan, first, "refund", 16, amount_vnd=20_000,
                       reason="Hoàn thêm.", occurred_at=last.isoformat())
                select(running.strftime("%Y-%m"))
                title.press("Enter")
                details.locator(":scope > summary").press("Enter")
                heading.press("Space")
                expect(orders).to_have_count(2)
                expect(orders.locator("summary bdi")).to_have_text(["-350.000 đ", "-20.000 đ"])
                orders.last.locator("summary").press("Enter")
                expect(orders.last.locator(".adjustment-row bdi")).to_have_text(["-10.000 đ", "-30.000 đ", "-20.000 đ"])
                details.locator(":scope > summary").press("Space")
                expect(orders).to_have_count(0)
                details.locator(":scope > summary").press("Enter")
                heading.press("Enter")
                expect(orders).to_have_count(2)
                change_fixture_membership(api, owner["tenant"], owner["id"], "viewer")
                with page.expect_response(lambda r: report + "/forecast/trace?" in r.url) as lost:
                    buttons.last.press("Enter")
                assert lost.value.status == 404
                expect(page.locator("#desk-notice")).to_contain_text("Không còn quyền xem báo cáo")
                expect(box).to_have_count(0)
                expect(page.locator("#desk-forecast")).to_have_count(0)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "views": views, "timings": {"load_ms": loaded_ms},
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
