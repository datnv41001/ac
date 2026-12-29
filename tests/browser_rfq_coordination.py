"""V2-R02. Coordinate two scoped RFQs using the server clock and explicit desk decisions."""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from app.knowledge_store import Store
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from knowledge_fixtures import accepted
from test_channel_editions import workforce as workforce_fixture
from test_rfq_consultation import sqlite_consultation, stop_consent
from test_sales_journey_reliability import transition

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_routing_and_sales_keep_deadlines_separate_from_missing_details(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "rfq-coordination"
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
        decision_path = desk + "/sales_recipient/decisions"
        with local_api() as origin, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)

            def enter(actor):
                page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_label("Mật khẩu").press("Enter")
                panel = page.locator("#campaign-role-desk")
                panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
                expect(page.locator(right)).to_be_visible()
                return page, panel

            def dispatch(actor, step, rev, **values):
                role = "sales_recipient" if actor is sales else "marketing_operator"
                cmd = transition(plan["id"], rid, step, rev, **values)
                return accepted(api.post(desk + "/" + role + "/decisions", headers=actor["headers"], json=cmd))

            try:
                dispatch(sales, "consultation", 2, quantity="5", note="Đã xác nhận số lượng năm hộp.")
                route, office = enter(operator)
                routing = route.locator(right + " .rfq-coordination")
                choice = office.get_by_label("Lọc hồ sơ bàn giao")
                refresh = office.get_by_role("button", name="Đọc lại bàn giao", exact=True)
                expect(routing).to_have_attribute("data-step", "assign")
                choice.select_option("routing")
                expect(route.locator(left)).to_be_hidden()
                expect(routing).to_contain_text("Chưa phân công")
                adviser, _ = enter(sales)
                awaiting = adviser.locator(right + " .rfq-coordination")
                expect(awaiting).to_contain_text("Chờ điều phối viên")
                expect(awaiting).to_contain_text("Chưa phân công")
                adviser.close()
                dispatch(operator, "assign", 3, assignee_id=alternate["id"])
                refresh.click()
                expect(routing).to_have_attribute("data-deadline", "unset")
                choice.select_option("unset")
                expect(route.locator(left)).to_be_hidden()
                expect(routing).to_contain_text("Chưa đặt hạn")

                due = datetime.now(timezone.utc) + timedelta(minutes=10)
                dispatch(operator, "reassign", 4, assignee_id=sales["id"], reason="Chuyển ca.", response_due_at=due.isoformat())
                page, panel = enter(sales)
                card = page.locator(right)
                guide = card.locator(".rfq-coordination")
                missing = page.locator(left + " .rfq-coordination")
                match = panel.get_by_label("Lọc cơ hội Sales")
                expect(guide).to_have_attribute("data-deadline", "upcoming")
                expect(guide).to_contain_text("giờ Việt Nam")
                expect(guide).to_contain_text("Bạn")
                expect(missing).to_have_attribute("data-step", "complete_details")
                expect(missing).to_contain_text("số lượng đặt tối thiểu")
                expect(panel.locator(".rfq-link")).to_have_count(0)
                match.select_option("missing")
                expect(card).to_be_hidden()
                capture(page, "missing", left)
                match.select_option("all")

                # No business transition or client timer. The next read observes the passed deadline.
                clock = Store.now
                monkeypatch.setattr(Store, "now", lambda store: clock(store) + timedelta(minutes=15))
                reload = panel.get_by_role("button", name="Đọc lại bàn giao", exact=True)
                started = monotonic()
                reload.press("Enter")
                expect(guide).to_have_attribute("data-deadline", "overdue")
                timings["refresh_ms"] = round((monotonic() - started) * 1000)
                expect(guide).to_have_attribute("data-step", "respond")
                expect(guide).to_contain_text("Quá hạn")
                expect(panel.locator(".desk-coordination")).to_contain_text("1 quá hạn")
                match.select_option("overdue")
                expect(page.locator(left)).to_be_hidden()
                capture(page, "overdue", right)
                card.get_by_label("Thao tác").select_option("accept")
                reason = card.get_by_label("Nhận xét và lý do")
                reason.fill("Đã rà lại yêu cầu và nhận xử lý.")
                match.select_option("missing")
                reload.click()
                page.locator(".unsaved-dialog").get_by_role("button", name="Ở lại").click()
                expect(reason).to_have_value("Đã rà lại yêu cầu và nhận xử lý.")
                expect(match).to_have_value("all")
                started = monotonic()
                with page.expect_response(lambda r: r.url.endswith(decision_path) and r.request.method == "POST") as receipt:
                    card.get_by_role("button", name="Ghi nhận", exact=True).tap()
                assert receipt.value.ok
                expect(guide).to_have_attribute("data-step", "draft_quote")
                expect(card.locator(".rfq-due")).to_have_count(0)
                timings["accept_ms"] = round((monotonic() - started) * 1000)
                expect(panel.locator(".desk-coordination")).to_have_text("1 cần bổ sung")
                expect(panel.locator('[data-deadline="overdue"]')).to_have_count(0)
                capture(page, "accepted", right)
                refresh.click()
                expect(routing).to_have_attribute("data-step", "follow_up")
                expect(route.locator(right + " .rfq-quote")).to_have_count(0)
                expect(route.locator(right + " .rfq-due")).to_have_count(0)

                stop_consent(api, owner, base, first)
                match.select_option("missing")
                page.locator(left + " .rfq-advice > summary").press("Enter")
                expect(missing).to_have_count(0)
                expect(match).to_have_value("all")
                expect(panel.locator(".desk-coordination")).to_have_text("")
                expect(panel.locator(".desk-coordination")).to_be_hidden()
                expect(page.locator(left)).not_to_contain_text("0900 000 681")
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_consultation(api, workforce, monkeypatch, inspect)
