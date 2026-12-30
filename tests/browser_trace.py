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
from test_channel_editions import workforce as workforce_fixture
from test_claim_desk import reader
from test_revops import advance_month
from test_revops_forecast import preview, propose, review, save
from test_rfq_aftercare import settle, win
from test_rfq_quotes import OWNER, sqlite_quotes

workforce = workforce_fixture
TARGET = "#desk-revops .forecast-trace"


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_trace_opens_only_the_selected_month_and_checks_every_receipt(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "trace"
    out.mkdir(parents=True, exist_ok=True)
    errors, views, requests = [], [], []

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        root = base + "/campaigns/" + plan["campaign_id"]
        trace = root + "/revops/forecast/trace?month="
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
            current, at = advance(100_000)
            settle(api, owner, base, plan, second, "refund", 18, amount_vnd=10_000,
                   reason="Hoàn thêm.", occurred_at=at)

            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("request", lambda req: requests.append(req) if trace in req.url else None)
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
                with page.expect_response(lambda r: r.url.endswith(trace + selected)) as opened:
                    trigger(selected).press("Enter")
                expect(panel).to_have_attribute("data-state", "ready")
                loaded_ms = round((monotonic() - started) * 1000)
                assert opened.value.ok and "no-store" in opened.value.headers["cache-control"]
                payload = opened.value.json()
                expect(trigger(selected)).to_have_attribute("aria-expanded", "true")
                expect(panel.locator("h4")).to_be_focused()
                expect(panel.locator("dd")).to_have_text(["2.000.000 VND", "1.900.000 VND", "-100.000 VND"])
                expect(lines).to_have_count(2)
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

                line.press("Escape")
                expect(panel).to_have_count(0)
                expect(trigger(selected)).to_be_focused()
                expect(trigger(selected)).to_have_attribute("aria-expanded", "false")
                trigger(many).tap()
                expect(lines).to_have_count(10)
                more = panel.get_by_role("button", name="Xem thêm")
                with page.expect_response(lambda r: trace + many + "&offset=10&snapshot=" in r.url) as second_page:
                    more.tap()
                assert second_page.value.ok
                expect(lines).to_have_count(11)
                expect(lines.last).to_contain_text("Lệch lũy kế -110.000 VND")
                expect(lines.last.locator("summary")).to_be_focused()
                expect(more).to_have_count(0)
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
                for changed in ({"campaign_id": "wrong"}, {"month": first_month}, {"variance_vnd": 0},
                                {"entries": [a, dict(b, running_variance_vnd=0)]},
                                {"entries": [a, dict(b, receipt_id=a["receipt_id"])]}):
                    page.route("**" + trace + selected,
                               lambda route: route.fulfill(json=dict(payload, **changed)), times=1)
                    trigger(selected).press("Enter")
                    expect(panel).to_have_attribute("data-state", "error")
                    expect(lines).to_have_count(0)
                    expect(panel).not_to_contain_text(a["receipt_id"])
                    panel.get_by_role("button", name="Đóng").press("Enter")

                page.context.set_offline(True)
                trigger(first_month).press("Enter")
                expect(panel).to_have_attribute("data-state", "error")
                page.context.set_offline(False)
                panel.get_by_role("button", name="Thử lại").press("Enter")
                expect(lines).to_have_count(1)
                expect(lines.first).to_contain_text("Lệch lũy kế 0 VND")
                expect(lines.first.locator("summary")).to_be_focused()
                held = []
                page.route("**" + trace + selected, lambda route: held.append(route), times=1)
                with page.expect_request(lambda req: req.url.endswith(trace + selected)):
                    trigger(selected).press("Enter")
                expect(panel).to_have_attribute("data-state", "loading")
                late = held[0].fetch()
                toggle.press("Enter")
                expect(panel).to_have_count(0)
                held[0].fulfill(response=late)
                expect(section).to_have_attribute("data-state", "idle")
                expect(panel).to_have_count(0)
                assert len(requests) >= 10 and all(r.method == "GET" for r in requests)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "views": views, "timings": {"load_ms": loaded_ms},
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
