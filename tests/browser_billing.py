"""Module SAA-05 (AD-08): the subscription page, walked in Chromium by the tenant owner, a staff member with the role editor, a staff
member with the role viewer and a client contact.

The owner subscribes the tenant from the page; the editor grants work twice; the owner changes the plan, which waits for the next
period, and cancels, which keeps the entitlement until the period ends; a second page of the owner, opened before both decisions,
cannot carry either of them on what it still sees (the server answers that the subscription moved on and the page is read again);
the editor still grants work after the cancellation; once the clock has passed the end of the period a grant is refused and the page
shows that the subscription has ended. Every step is reached from the keyboard. Each member is offered only what the API accepts from
their role: the editor is offered no decision on the plan or the cancellation, the viewer no action, and a client contact has nothing
on this page. The page is checked at 1440 px, 820 px and 390 px, light and dark.

The second journey (AD-59, part one) walks the «Hóa đơn» section: the catalogue carries the assumed price of every plan; a period
opens with one draft invoice at that price; the owner enters a tax rate from the keyboard and issues the invoice, which then holds the
tax in force and the totals; a second page of the owner, opened before the issuing, cannot issue it on what it still sees and is read
again; the editor is offered no invoice section although the API lets an editor read; the viewer reads and is offered no action; a
rate that enters into force later is written on the next invoice and leaves the first one as it was issued; an invoice is voided with a
reason. Every moment is read and typed in UTC, the zone of the clock of the journey.

The third journey (AD-59, part two) walks what the balance adds: the owner subscribes with seven trial days, and the card tells until
when the trial runs and that its period has no invoice; the owner previews a change to Scale in the trial (nothing is written, the
remaining time of the trial carries none of the difference) and after it, when the remaining time of the priced period carries its
share of the difference and the cheaper plan gives money back; and the owner keeps the credit ledger of the tenant from the keyboard:
a grant with a note, uses that pay the open invoices in their number order (a use that skips an earlier open invoice is refused, and
one above the total of the invoice is refused), an expire that writes off part of a grant while a second page of the owner, opened
after the grant, still holds the whole grant and is refused and read again, and an invoice paid with credit that offers no void and
says why. The editor has neither new section, the viewer reads the ledger and is offered no action, and a client contact has no way
in; every expected amount is written the way the page writes money, from the formula the server computes with, in UTC, the zone of
the clock of the journey.
The fourth journey (AD-59, part three) walks what the payments add: the owner issues the invoice of the first period and
records one assumed payment with the outcome «Thất bại», which moves the card to «Đang nợ» with the tries left and the
moment of the next one, and «Nhắc nợ» lists the three tries; running the due tries with «Thành công» pays the invoice and
brings the card back to «Đang dùng»; the owner then asks for the refund of that payment, approves it with a note and
records the reference, which opens the invoice again; a payment above what the invoice still owes is refused (409) and the
page is read again before the server's message stands; the viewer reads the three new sections and is offered no action
there, the editor is offered none of them, and a client contact has no way in; every amount and moment is read from what
the API returned and from the clock of the journey, in UTC, the zone the browser runs in.
The fifth journey (AD-59, the note of a decision) walks what the lists of the refunds say about a decision: the owner
approves one request with a note, rejects another with a note that carries markup and a run of characters no line can
break by itself, and approves a third without any note; the row of the request and its line under the payment carry the
note of a decided request exactly as it was written — as text, never as markup — and say nothing about a note when the
decider wrote none; after each decision from the keyboard the focus stands on the heading of the refunds, where the note
is read next; the viewer reads the three rows and is offered no action, the editor is offered none of the sections, and a
client contact has no way in; the page is checked at 1440 px, 820 px and 390 px, light and dark.
"""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
from time import monotonic

import pytest
from playwright.sync_api import Error, expect, sync_playwright

from agency_fixtures import account, invite_member
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion

PATH = "/billing"
WORKS = ["Write the launch announcement", "Design two banners", "Prepare the mailing after the cancellation", "Too late: after the period"]
FIRST = re.compile(r"Kỳ 1 · Team \(sandbox\) · .+ đến .+ · 3 / 100 lượt · đã đóng")
# The second journey (AD-59): its own names, so that nothing of the journey of AD-08 is reused or replaced.
BILL_RATES = [("VAT của sandbox", 100, "2026-01-01T00:00", "01/01/2026 00:00"), ("VAT của sandbox (mới)", 80, "2026-02-01T00:00", "01/02/2026 00:00")]
BILL_REASON = "Lập lại ở kỳ sau: sai mốc đóng kỳ"
BILL_PLANS = ["Starter (sandbox) (mã sandbox-starter): 30 ngày một kỳ, 20 lượt việc mỗi kỳ · giá giả định của sandbox: 1.990,00",
              "Team (sandbox) (mã sandbox-team): 30 ngày một kỳ, 100 lượt việc mỗi kỳ · giá giả định của sandbox: 7.990,00",
              "Scale (sandbox) (mã sandbox-scale): 30 ngày một kỳ, 500 lượt việc mỗi kỳ · giá giả định của sandbox: 29.900,00"]


class Clock:
    """The clock the module reads: a period lasts days. The local API runs in a thread of this process, so the setting holds for
    the pages too."""

    now = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)

    def __call__(self, db):
        return self.now

    def forward(self, days):
        self.now += timedelta(days=days)


@pytest.fixture
def clock(monkeypatch):
    from app import billing, billing_invoicing

    held = Clock()
    monkeypatch.setattr(billing, "clock", held)
    # The invoicing routes import the clock under their own name: a setting on one module does not reach the other.
    monkeypatch.setattr(billing_invoicing, "clock", held)
    return held


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_subscribe_grant_change_and_cancel_the_subscription_through_the_page(api, agency, clock, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    viewer = account(api, "Viewer")
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    out = Path(os.getenv("AMC_BILLING_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def open_desk(actor, route="billing"):
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/" + route)
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_role("button").click()
                return page

            def card(page):
                return page.locator("#billing-subscription article")

            def settled(page, stage):
                # Reduced motion shortens every transition to a hundredth of a millisecond; a style read before it ends still shows
                # the theme that was just left, and finished transitions may stay listed while the page draws no frame.
                try:
                    page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
                except Error:
                    left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map(a => ({name: a.animationName || a.transitionProperty,
                        state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
                        time: String(a.currentTime)}))""")
                    raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None

            def sideways(page):
                """What lies beyond the right edge of the viewport, widest first (named in the failure of the reflow check)."""
                return page.evaluate("""() => [...document.querySelectorAll('#billing-desk *')]
                    .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
                    .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
                    .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""")

            def audit(page, stage, history=None):
                """The whole page as one member acts from it: the history open when there is one, three widths, light and dark."""
                section = page.locator("#billing-desk")
                details = section.locator("#billing-subscription details")
                if history is not None:
                    details.locator("summary").focus()
                    details.locator("summary").press("Enter")
                    expect(details.locator("ol")).to_be_visible()
                    assert details.locator("ol li").count() == history
                anchor = details.locator("summary") if history is not None else section.locator("#billing-subscription select")
                for width, height in ((1440, 900), (820, 1000), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    anchor.focus()
                    expect(anchor).to_be_focused()
                    page.evaluate("window.scrollTo(0, 0)")
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        settled(page, stage)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page))
                        assert section.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
                        report = contrast(page, "#billing-desk", f"{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                                         "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                                         "reflow": True})
                        section.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")

            # 1. The owner finds the plan catalogue and no subscription; the only action offered is to subscribe.
            manager = open_desk(owner)
            desk = manager.locator("#billing-desk")
            expect(manager.locator("#billing-title")).to_be_visible()
            expect(manager.locator('[data-route="billing"]')).to_have_attribute("aria-current", "page")
            expect(desk.locator("#billing-plans li")).to_have_count(3)
            expect(desk.locator("#billing-plans")).to_contain_text("Starter (sandbox)")
            expect(desk.locator("#billing-plans")).to_contain_text("Team (sandbox) (mã sandbox-team): 30 ngày một kỳ, 100 lượt việc mỗi kỳ")
            expect(desk.locator("#billing-subscription")).to_contain_text("Chưa có thuê bao")
            expect(desk.get_by_role("button")).to_have_text(["Đăng ký"])
            audit(manager, "empty")

            # 2. The owner chooses a plan with the arrow key and subscribes: period 1 opens.
            form = desk.locator(".billing-new")
            form.get_by_label("Gói").focus()
            form.get_by_label("Gói").press("ArrowDown")
            assert form.get_by_label("Gói").input_value() == "sandbox-team"
            started = monotonic()
            form.get_by_role("button", name="Đăng ký").press("Enter")
            expect(card(manager)).to_have_count(1)
            timing["steps"]["subscribe_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(card(manager)).to_contain_text("Thuê bao: Team (sandbox)")
            expect(card(manager)).to_contain_text("Trạng thái: Đang dùng")
            expect(card(manager)).to_contain_text(re.compile(r"Kỳ hiện tại: 1 · Team \(sandbox\) · .+ đến .+"))
            expect(card(manager)).to_contain_text("Mức dùng kỳ này: 0 / 100 lượt việc")
            expect(card(manager).get_by_role("button")).to_have_text(["Cấp việc", "Đổi gói", "Hủy thuê bao"])
            expect(card(manager).get_by_role("heading", name="Thuê bao: Team (sandbox)")).to_be_focused()
            expect(manager.locator("#billing-notice")).to_have_text("Đã đăng ký gói Team (sandbox)")
            audit(manager, "subscribed", history=1)

            # 3. The editor is offered the grant alone, and grants work twice from the keyboard.
            worker = open_desk(editor)
            expect(worker.locator("#billing-plans li")).to_have_count(3)
            expect(card(worker).get_by_role("button")).to_have_text(["Cấp việc"])
            expect(worker.locator("#billing-subscription")).not_to_contain_text("Hủy thuê bao")
            card(worker).get_by_label("Việc được cấp").fill(WORKS[0])
            started = monotonic()
            card(worker).get_by_role("button", name="Cấp việc").press("Enter")
            expect(card(worker)).to_contain_text("Mức dùng kỳ này: 1 / 100 lượt việc")
            timing["steps"]["grant_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(worker.locator("#billing-notice")).to_have_text("Đã cấp việc: " + WORKS[0] + " (kỳ 1)")
            expect(card(worker).get_by_label("Việc được cấp")).to_have_value("")
            expect(card(worker).get_by_role("button", name="Cấp việc")).to_be_focused()
            card(worker).get_by_label("Việc được cấp").fill(WORKS[1])
            card(worker).get_by_role("button", name="Cấp việc").press("Enter")
            expect(card(worker)).to_contain_text("Mức dùng kỳ này: 2 / 100 lượt việc")
            audit(worker, "granted", history=1)

            # 4. The owner changes the plan: it waits for the next period. A second page of the owner, opened before the change,
            #    is refused on the version it read and reads the page again.
            stale = open_desk(owner)
            expect(card(stale)).to_contain_text("Mức dùng kỳ này: 2 / 100 lượt việc")
            assert card(manager).get_by_label("Gói mới (từ kỳ kế)").locator("option").all_inner_texts() == ["Starter (sandbox)", "Scale (sandbox)"]
            card(manager).get_by_label("Gói mới (từ kỳ kế)").select_option("sandbox-scale")
            started = monotonic()
            card(manager).get_by_role("button", name="Đổi gói").press("Enter")
            expect(card(manager)).to_contain_text("Gói chờ, có hiệu lực từ kỳ kế: Scale (sandbox)")
            timing["steps"]["change_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(manager.locator("#billing-notice")).to_have_text("Đã ghi gói chờ: Scale (sandbox), có hiệu lực từ kỳ kế")
            # The period in force still runs on the plan in force.
            expect(card(manager)).to_contain_text("Kỳ hiện tại: 1 · Team (sandbox)")
            assert card(manager).get_by_label("Gói mới (từ kỳ kế)").locator("option").all_inner_texts() == ["Starter (sandbox)"]
            expect(card(manager).get_by_role("button", name="Đổi gói")).to_be_focused()
            audit(manager, "changed", history=1)
            card(stale).get_by_label("Gói mới (từ kỳ kế)").select_option("sandbox-starter")
            started = monotonic()
            card(stale).get_by_role("button", name="Đổi gói").press("Enter")
            expect(stale.locator("#billing-notice")).to_contain_text("changed since it was read")
            expect(card(stale)).to_contain_text("Gói chờ, có hiệu lực từ kỳ kế: Scale (sandbox)")
            timing["steps"]["stale_change_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(card(stale).get_by_role("button", name="Đổi gói")).to_be_focused()

            # 5. The owner cancels: the entitlement lasts until the period ends, and no decision on the plan is offered any more.
            box = card(manager).get_by_role("checkbox")
            box.focus()
            box.press("Space")
            expect(box).to_be_checked()
            started = monotonic()
            card(manager).get_by_role("button", name="Hủy thuê bao").press("Enter")
            expect(card(manager)).to_contain_text("Trạng thái: Đã hủy; còn dùng đến")
            timing["steps"]["cancel_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(card(manager)).not_to_contain_text("Gói chờ")
            expect(card(manager).get_by_role("button")).to_have_text(["Cấp việc"])
            expect(card(manager).get_by_role("heading", name="Thuê bao: Team (sandbox)")).to_be_focused()
            audit(manager, "canceled", history=1)
            # The page that still saw an active subscription is refused again, and now offers no decision.
            card(stale).get_by_role("button", name="Đổi gói").press("Enter")
            expect(stale.locator("#billing-notice")).to_contain_text("A cancelled subscription does not change its plan")
            expect(card(stale)).to_contain_text("Trạng thái: Đã hủy; còn dùng đến")
            expect(card(stale).get_by_role("button")).to_have_text(["Cấp việc"])
            expect(card(stale).get_by_role("heading", name="Thuê bao: Team (sandbox)")).to_be_focused()
            stale.close()

            # 6. The editor still grants work after the cancellation.
            card(worker).get_by_label("Việc được cấp").fill(WORKS[2])
            card(worker).get_by_role("button", name="Cấp việc").press("Enter")
            expect(card(worker)).to_contain_text("Mức dùng kỳ này: 3 / 100 lượt việc")
            expect(card(worker)).to_contain_text("Trạng thái: Đã hủy; còn dùng đến")

            # 7. The clock passes the end of the period: a grant is refused, and the page shows that the subscription has ended.
            clock.forward(31)
            card(worker).get_by_label("Việc được cấp").fill(WORKS[3])
            started = monotonic()
            card(worker).get_by_role("button", name="Cấp việc").press("Enter")
            expect(worker.locator("#billing-notice")).to_contain_text("The subscription has ended; no work can be granted")
            expect(card(worker)).to_contain_text("Trạng thái: Đã kết thúc lúc")
            timing["steps"]["ended_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(card(worker)).to_contain_text("Không có kỳ nào đang dùng.")
            expect(card(worker).get_by_role("button")).to_have_count(0)
            expect(card(worker).get_by_role("heading", name="Thuê bao: Team (sandbox)")).to_be_focused()
            expect(card(worker).locator("ol li")).to_have_text([FIRST])
            audit(worker, "ended", history=1)
            worker.close()

            # 8. A viewer reads the subscription and is offered no action.
            reader = open_desk(viewer)
            expect(reader.locator("#billing-title")).to_be_visible()
            expect(card(reader)).to_contain_text("Trạng thái: Đã kết thúc lúc")
            expect(card(reader)).to_contain_text("Tổng số lượt đã cấp: 3")
            expect(reader.locator("#billing-desk").get_by_role("button")).to_have_count(0)
            reader.close()

            # 9. A client contact has nothing on this page: no link to it, and the deep link falls back to the reviews.
            stranger = open_desk(alice)
            expect(stranger).to_have_url(re.compile(r"#/reviews$"))
            expect(stranger.locator('[data-route="billing"]')).to_be_hidden()
            expect(stranger.locator("#billing-desk")).not_to_be_visible()
            assert api.get(base + PATH + "/plans", headers=alice["headers"]).status_code == 404
            assert api.get(base + PATH + "/subscription", headers=bob["headers"]).status_code == 404
            timing["browser"] = browser.version
            stranger.close()
            manager.close()
        finally:
            browser.close()
    held = api.get(base + PATH + "/subscription", headers=owner["headers"])
    assert held.status_code == 200
    body = held.json()
    assert (body["status"], body["plan"], body["pending_plan"], body["version"], body["granted"]) == ("ended", "sandbox-team", None, 4, 3)
    assert [(p["period"], p["plan"], p["grants"], p["state"]) for p in body["periods"]] == [(1, "sandbox-team", 3, "closed")]
    assert body["entitlement"]["state"] == "none" and body["ended_at"] == body["periods"][0]["ends_at"]
    assert [plan["code"] for plan in api.get(base + PATH + "/plans", headers=owner["headers"]).json()] == ["sandbox-starter", "sandbox-team", "sandbox-scale"]
    assert api.post(base + PATH + "/subscription", headers=owner["headers"], json={"plan_code": "sandbox-starter"}).status_code == 409
    (out / "browser-observations.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8", newline="\n")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_owner_enters_a_tax_rate_issues_and_voids_invoices_through_the_page(api, agency, clock, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    viewer = account(api, "Viewer")
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    out = Path(os.getenv("AMC_BILLING_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    listed = [f"{name} · {per_mille} phần nghìn · hiệu lực từ {shown}" for name, per_mille, _, shown in BILL_RATES]
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def open_desk(actor):
                # The browser runs in UTC, the zone of the clock of the journey: a moment typed on the page and a moment read from
                # it mean the same instant whatever the zone of the machine is.
                page = browser.new_page(viewport={"width": 1440, "height": 900}, timezone_id="UTC")
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/billing")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_role("button").click()
                return page

            def card(page):
                return page.locator("#billing-subscription article")

            def bill(page, number):
                return page.locator(f'#billing-invoices article[data-number="{number}"]')

            def settled(page, stage):
                # Reduced motion shortens every transition to a hundredth of a millisecond; a style read before it ends still shows
                # the theme that was just left, and finished transitions may stay listed while the page draws no frame.
                try:
                    page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
                except Error:
                    left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map(a => ({name: a.animationName || a.transitionProperty,
                        state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
                        time: String(a.currentTime)}))""")
                    raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None

            def sideways(page):
                """What lies beyond the right edge of the viewport, widest first (named in the failure of the reflow check)."""
                return page.evaluate("""() => [...document.querySelectorAll('#billing-desk *')]
                    .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
                    .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
                    .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""")

            def audit(page, stage):
                """The whole page as one member has it, the invoice section included: three widths, light and dark."""
                section = page.locator("#billing-desk")
                for width, height in ((1440, 900), (820, 1000), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    page.evaluate("window.scrollTo(0, 0)")
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        settled(page, stage)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page))
                        assert section.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
                        report = contrast(page, "#billing-desk", f"invoices-{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                                         "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                                         "reflow": True})
                        section.screenshot(path=out / f"invoices-{stage}-{width}-{mode}.png", animations="disabled")

            # 1. The catalogue carries the assumed price of every plan. Without a subscription there is nothing to invoice, and
            #    the only action offered is to subscribe.
            manager = open_desk(owner)
            desk = manager.locator("#billing-desk")
            expect(manager.locator("#billing-title")).to_be_visible()
            expect(desk.locator("#billing-plans li")).to_have_text(BILL_PLANS)
            expect(desk.locator("#billing-invoices")).to_contain_text("Chưa có hóa đơn và tỷ lệ thuế: tenant chưa có thuê bao.")
            expect(desk.get_by_role("button")).to_have_text(["Đăng ký"])

            # 2. The owner subscribes to Team from the keyboard: period 1 opens with one draft invoice at the assumed price, and
            #    no rate is known yet.
            form = desk.locator(".billing-new")
            form.get_by_label("Gói").focus()
            form.get_by_label("Gói").press("ArrowDown")
            assert form.get_by_label("Gói").input_value() == "sandbox-team"
            form.get_by_role("button", name="Đăng ký").press("Enter")
            expect(bill(manager, 1).get_by_role("heading")).to_have_text("Hóa đơn số 1 · nháp")
            expect(bill(manager, 1)).to_contain_text("Dòng: Team (sandbox) — kỳ 1 · 1 × 7.990,00 = 7.990,00 (giá giả định của sandbox)")
            expect(bill(manager, 1)).to_contain_text("Tạm tính: 7.990,00")
            expect(bill(manager, 1)).to_contain_text("Thuế: chưa ghi")
            expect(bill(manager, 1).get_by_role("button")).to_have_text(["Phát hành"])
            expect(desk.locator(".billing-rates")).to_contain_text("Tỷ lệ thuế của tenant (0)")
            expect(desk.locator(".billing-rates")).to_contain_text("Chưa có tỷ lệ thuế nào")
            held = api.get(base + PATH + "/invoices", headers=owner["headers"])
            assert held.status_code == 200
            first = held.json()
            assert [(x["number"], x["status"], x["version"], x["subtotal_minor"], x["tax_minor"], x["total_minor"]) for x in first] == [(1, "draft", 1, 799000, None, None)]
            assert [(line["label"], line["unit_amount_minor"], line["quantity"]) for x in first for line in x["lines"]] == [("Team (sandbox) — kỳ 1", 799000, 1)]

            # 3. The owner enters a tax rate from the keyboard: it is listed, and the form stands empty again.
            rate = desk.locator(".billing-rate")
            rate.get_by_label("Tên tỷ lệ thuế").fill(BILL_RATES[0][0])
            rate.get_by_label("Tỷ lệ phần nghìn").fill(str(BILL_RATES[0][1]))
            rate.get_by_label("Hiệu lực từ").fill(BILL_RATES[0][2])
            started = monotonic()
            rate.get_by_role("button", name="Thêm tỷ lệ thuế").press("Enter")
            expect(desk.locator(".billing-rates li")).to_have_text(listed[:1])
            timing["steps"]["rate_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(manager.locator("#billing-notice")).to_have_text("Đã thêm tỷ lệ thuế: " + BILL_RATES[0][0] + " (" + str(BILL_RATES[0][1]) + " phần nghìn), hiệu lực từ " + BILL_RATES[0][3])
            expect(rate.get_by_label("Tên tỷ lệ thuế")).to_have_value("")
            expect(rate.get_by_role("button", name="Thêm tỷ lệ thuế")).to_be_focused()
            audit(manager, "rated")

            # 4. A second page of the owner, opened before the issuing, still sees the draft.
            stale = open_desk(owner)
            expect(bill(stale, 1).get_by_role("heading")).to_have_text("Hóa đơn số 1 · nháp")

            # 5. The owner issues the invoice from the keyboard: the tax in force and the totals are written on it, and the form
            #    to void it stands where the button was.
            started = monotonic()
            bill(manager, 1).get_by_role("button", name="Phát hành").press("Enter")
            expect(bill(manager, 1).get_by_role("heading")).to_have_text("Hóa đơn số 1 · đã phát hành")
            timing["steps"]["issue_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(bill(manager, 1)).to_contain_text("Thuế: VAT của sandbox · 100 phần nghìn · 799,00")
            expect(bill(manager, 1)).to_contain_text("Tổng cộng: 8.789,00")
            expect(bill(manager, 1)).to_contain_text(re.compile(r"Phát hành lúc 05/01/2026 09:00 bởi " + re.escape(owner["id"][:8])))
            expect(bill(manager, 1).get_by_role("button")).to_have_text(["Vô hiệu"])
            expect(manager.locator("#billing-notice")).to_have_text("Đã phát hành hóa đơn số 1: tổng cộng 8.789,00 (thuế VAT của sandbox, 100 phần nghìn)")
            expect(bill(manager, 1).get_by_role("heading")).to_be_focused()
            audit(manager, "issued")

            # 6. The page opened before cannot issue it on what it still sees: the server refuses, and the page is read again.
            started = monotonic()
            bill(stale, 1).get_by_role("button", name="Phát hành").press("Enter")
            expect(stale.locator("#billing-notice")).to_have_text("Không thực hiện được: Hóa đơn không còn ở dạng nháp")
            expect(bill(stale, 1).get_by_role("heading")).to_have_text("Hóa đơn số 1 · đã phát hành")
            timing["steps"]["stale_issue_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(bill(stale, 1)).to_contain_text("Tổng cộng: 8.789,00")
            expect(bill(stale, 1).get_by_role("button")).to_have_text(["Vô hiệu"])
            expect(bill(stale, 1).get_by_role("heading")).to_be_focused()
            stale.close()

            # 7. The editor grants work and has no invoice section, although the API lets an editor read the invoices as it lets
            #    one read the subscription, and refuses an editor's issuing like an id that exists nowhere.
            worker = open_desk(editor)
            expect(card(worker)).to_contain_text("Mức dùng kỳ này: 0 / 100 lượt việc")
            expect(worker.locator("#billing-invoices")).to_be_hidden()
            expect(worker.locator("#billing-plans li")).to_have_text(BILL_PLANS)
            expect(card(worker).get_by_role("button")).to_have_text(["Cấp việc"])
            assert api.get(base + PATH + "/invoices", headers=editor["headers"]).status_code == 200
            assert api.post(base + PATH + "/invoices/" + first[0]["id"] + "/issue", headers=editor["headers"], json={"expected_version": 1}).status_code == 404
            # The clock passes the end of the period: the grant brings the ledger to the clock, and period 2 opens.
            clock.forward(31)
            card(worker).get_by_label("Việc được cấp").fill("Prepare the launch of the next period")
            card(worker).get_by_role("button", name="Cấp việc").press("Enter")
            expect(card(worker)).to_contain_text("Kỳ hiện tại: 2 · Team (sandbox)")
            worker.close()

            # 8. The viewer reads the rates and both invoices and is offered no action; the server refuses a viewer's writing alike.
            reader = open_desk(viewer)
            expect(bill(reader, 2).get_by_role("heading")).to_have_text("Hóa đơn số 2 · nháp")
            expect(bill(reader, 1)).to_contain_text("Tổng cộng: 8.789,00")
            expect(reader.locator(".billing-rates li")).to_have_text(listed[:1])
            expect(reader.locator("#billing-invoices").get_by_role("button")).to_have_count(0)
            expect(reader.locator("#billing-invoices form")).to_have_count(0)
            audit(reader, "read")
            reader.close()
            assert api.post(base + PATH + "/tax-rates", headers=viewer["headers"], json={"name": "Refused", "rate_per_mille": 10, "effective_from": "2026-01-01T00:00:00Z", "request_key": "refused-viewer-rate"}).status_code == 404
            assert api.post(base + PATH + "/invoices/" + first[0]["id"] + "/void", headers=viewer["headers"], json={"expected_version": 2, "reason": "Refused"}).status_code == 404

            # 9. The owner's page learns period 2 when it next acts: a second rate, in force from February. The invoice issued in
            #    January keeps the rate it was issued with, and the draft of period 2 has appeared.
            rate.get_by_label("Tên tỷ lệ thuế").fill(BILL_RATES[1][0])
            rate.get_by_label("Tỷ lệ phần nghìn").fill(str(BILL_RATES[1][1]))
            rate.get_by_label("Hiệu lực từ").fill(BILL_RATES[1][2])
            rate.get_by_role("button", name="Thêm tỷ lệ thuế").press("Enter")
            expect(desk.locator(".billing-rates li")).to_have_text(listed[::-1])  # the server lists the latest rate first
            expect(bill(manager, 2).get_by_role("heading")).to_have_text("Hóa đơn số 2 · nháp")
            expect(bill(manager, 2)).to_contain_text("Dòng: Team (sandbox) — kỳ 2 · 1 × 7.990,00 = 7.990,00 (giá giả định của sandbox)")
            expect(bill(manager, 1)).to_contain_text("Thuế: VAT của sandbox · 100 phần nghìn · 799,00")
            expect(manager.locator("#billing-notice")).to_have_text("Đã thêm tỷ lệ thuế: " + BILL_RATES[1][0] + " (" + str(BILL_RATES[1][1]) + " phần nghìn), hiệu lực từ " + BILL_RATES[1][3])
            expect(rate.get_by_role("button", name="Thêm tỷ lệ thuế")).to_be_focused()

            # 10. Issued in February: the rate that entered into force in February is written on it.
            bill(manager, 2).get_by_role("button", name="Phát hành").press("Enter")
            expect(bill(manager, 2).get_by_role("heading")).to_have_text("Hóa đơn số 2 · đã phát hành")
            expect(bill(manager, 2)).to_contain_text("Thuế: VAT của sandbox (mới) · 80 phần nghìn · 639,20")
            expect(bill(manager, 2)).to_contain_text("Tổng cộng: 8.629,20")
            expect(bill(manager, 1)).to_contain_text("Thuế: VAT của sandbox · 100 phần nghìn · 799,00")
            expect(bill(manager, 2).get_by_role("heading")).to_be_focused()

            # 11. Voided with a reason, from the keyboard: the reason stands on the invoice, which offers nothing more.
            bill(manager, 2).get_by_label("Lý do vô hiệu").fill(BILL_REASON)
            started = monotonic()
            bill(manager, 2).get_by_role("button", name="Vô hiệu").press("Enter")
            expect(bill(manager, 2).get_by_role("heading")).to_have_text("Hóa đơn số 2 · đã vô hiệu")
            timing["steps"]["void_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(bill(manager, 2)).to_contain_text("Vô hiệu lúc 05/02/2026 09:00 · lý do: " + BILL_REASON)
            expect(bill(manager, 2).get_by_role("button")).to_have_count(0)
            expect(manager.locator("#billing-notice")).to_have_text("Đã vô hiệu hóa đơn số 2")
            expect(bill(manager, 2).get_by_role("heading")).to_be_focused()
            audit(manager, "voided")
            timing["browser"] = browser.version
            manager.close()
        finally:
            browser.close()
    # What the server holds after the journey: two invoices, two rates, the prices through the catalogue, and no way in for a
    # client contact.
    body = api.get(base + PATH + "/invoices", headers=owner["headers"]).json()
    assert [(x["number"], x["status"], x["version"], x["subtotal_minor"]) for x in body] == [(2, "void", 3, 799000), (1, "open", 2, 799000)]
    one, two = body[1], body[0]
    assert (one["tax_name"], one["tax_rate_per_mille"], one["tax_minor"], one["total_minor"], one["void_reason"]) == (BILL_RATES[0][0], 100, 79900, 878900, None)
    assert (two["tax_name"], two["tax_rate_per_mille"], two["tax_minor"], two["total_minor"], two["void_reason"]) == (BILL_RATES[1][0], 80, 63920, 862920, BILL_REASON)
    assert [(line["label"], line["unit_amount_minor"], line["quantity"]) for x in body for line in x["lines"]] == [("Team (sandbox) — kỳ 2", 799000, 1), ("Team (sandbox) — kỳ 1", 799000, 1)]
    assert [(x["name"], x["rate_per_mille"]) for x in api.get(base + PATH + "/tax-rates", headers=owner["headers"]).json()] == [(name, per_mille) for name, per_mille, _, _ in BILL_RATES][::-1]  # latest first
    assert [(x["code"], x["price_minor"], x["price_kind"]) for x in api.get(base + PATH + "/plans", headers=owner["headers"]).json()] == [
        ("sandbox-starter", 199000, "assumed"), ("sandbox-team", 799000, "assumed"), ("sandbox-scale", 2990000, "assumed")]
    assert api.get(base + PATH + "/invoices", headers=viewer["headers"]).status_code == 200
    for contact in (alice, bob):
        assert api.get(base + PATH + "/invoices", headers=contact["headers"]).status_code == 404
        assert api.get(base + PATH + "/tax-rates", headers=contact["headers"]).status_code == 404
    (out / "browser-observations-invoices.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                            encoding="utf-8", newline="\n")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_owner_previews_a_change_and_writes_the_credit_ledger_through_the_page(api, agency, clock, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    viewer = account(api, "Viewer")
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    out = Path(os.getenv("AMC_BILLING_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    note = "Chỉ là phép tính xem trước: không đổi thuê bao, không ghi gì; theo quy tắc hiện hành gói mới có hiệu lực từ kỳ kế tiếp."
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def open_desk(actor):
                # The browser runs in UTC, the zone of the clock of the journey: a moment typed on the page and a moment read
                # from it mean the same instant whatever the zone of the machine is.
                page = browser.new_page(viewport={"width": 1440, "height": 900}, timezone_id="UTC")
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/billing")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_role("button").click()
                return page

            def card(page):
                return page.locator("#billing-subscription article")

            def bill(page, number):
                return page.locator(f'#billing-invoices article[data-number="{number}"]')

            def money(minor):
                """The way the page writes an amount of minor units: «7.990,00», «-5.800,00»."""
                digits = str(minor).zfill(3)
                head = digits.lstrip("-")[:-2]
                return ("-" if minor < 0 else "") + re.sub(r"\B(?=(\d{3})+(?!\d))", ".", head) + "," + digits[-2:]

            def prorated(price_from, price_to, remaining, length):
                """The formula the page's amounts come from, on the same integers the server computes: the share of the price
                difference that the remaining time of the period carries, half up, away from zero when money comes back."""
                microsecond = timedelta(microseconds=1)
                span = length // microsecond
                held = max(0, min(remaining // microsecond, span))
                diff = price_to - price_from
                whole = (abs(diff) * held * 2 + span) // (2 * span)
                return whole if diff >= 0 else -whole

            def settled(page, stage):
                # Reduced motion shortens every transition to a hundredth of a millisecond; a style read before it ends still shows
                # the theme that was just left, and finished transitions may stay listed while the page draws no frame.
                try:
                    page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
                except Error:
                    left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map(a => ({name: a.animationName || a.transitionProperty,
                        state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
                        time: String(a.currentTime)}))""")
                    raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None

            def sideways(page):
                """What lies beyond the right edge of the viewport, widest first (named in the failure of the reflow check)."""
                return page.evaluate("""() => [...document.querySelectorAll('#billing-desk *')]
                    .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
                    .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
                    .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""")

            def audit(page, stage):
                """The whole page as one member has it, the two new sections included: three widths, light and dark."""
                section = page.locator("#billing-desk")
                for width, height in ((1440, 900), (820, 1000), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    page.evaluate("window.scrollTo(0, 0)")
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        settled(page, stage)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page))
                        assert section.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
                        report = contrast(page, "#billing-desk", f"{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                                         "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                                         "reflow": True})
                        section.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")

            def ledger_lines(page):
                """The lines of the ledger, sorted: the writes of the journey share one clock moment, so the page is read on its
                content and not on the order the server lists the newest in."""
                return sorted(page.locator("#billing-credits .billing-ledger li").all_inner_texts())

            # 1. The owner opens the desk: no subscription, the only action offered is to subscribe, and the two new sections
            #    of the balance are closed.
            manager = open_desk(owner)
            desk = manager.locator("#billing-desk")
            expect(manager.locator("#billing-title")).to_be_visible()
            expect(desk.get_by_role("button")).to_have_text(["Đăng ký"])
            expect(desk.locator("#billing-preview")).to_be_hidden()
            expect(desk.locator("#billing-credits")).to_be_hidden()
            # The subscribe form with its trial field is audited too: three widths, light and dark.
            audit(manager, "balance-empty")

            # 2. The owner subscribes to Team with seven trial days from the keyboard: period 1 is the trial, its end is on the
            #    card, no invoice exists for it, and the ledger of the tenant starts empty.
            form = desk.locator(".billing-new")
            form.get_by_label("Gói").focus()
            form.get_by_label("Gói").press("ArrowDown")
            assert form.get_by_label("Gói").input_value() == "sandbox-team"
            assert form.get_by_label("Số ngày dùng thử").input_value() == "0"
            form.get_by_label("Số ngày dùng thử").fill("7")
            started = monotonic()
            form.get_by_role("button", name="Đăng ký").press("Enter")
            expect(card(manager)).to_have_count(1)
            timing["steps"]["subscribe_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(card(manager)).to_contain_text("Thuê bao: Team (sandbox)")
            expect(card(manager)).to_contain_text("Dùng thử: đến 12/01/2026 09:00")
            expect(card(manager)).to_contain_text("kỳ dùng thử: không có hóa đơn")
            expect(card(manager).get_by_role("heading", name="Thuê bao: Team (sandbox)")).to_be_focused()
            expect(manager.locator("#billing-notice")).to_have_text("Đã đăng ký gói Team (sandbox)")
            expect(desk.locator("#billing-invoices")).to_contain_text("Chưa có hóa đơn nào.")
            expect(desk.locator("#billing-credits")).to_contain_text("Số dư tín dụng: " + money(0) + " · Đã hết hạn: " + money(0))
            expect(desk.locator("#billing-credits")).to_contain_text("Sổ tín dụng (0)")
            assert api.get(base + PATH + "/invoices", headers=owner["headers"]).json() == []
            audit(manager, "balance-trial")

            # 3. The preview of Scale during the trial: the remaining time of the trial carries none of the difference, and the
            #    page is not read again (nothing was written).
            preview = desk.locator("#billing-preview")
            assert preview.get_by_label("Gói cần tính").locator("option").all_inner_texts() == ["Starter (sandbox)", "Scale (sandbox)"]
            preview.get_by_label("Gói cần tính").select_option("sandbox-scale")
            started = monotonic()
            preview.get_by_role("button", name="Tính xem trước").press("Enter")
            expect(preview.locator(".billing-preview-answer p")).to_have_text([
                "Phần thời gian còn lại của kỳ hiện tại: " + money(0) + " · kỳ dùng thử không tính tiền",
                "Mỗi kỳ kế: " + money(2191000) + " (trả thêm)",
                "Tổng của kỳ tới: " + money(2191000) + " (trả thêm)",
                "Có hiệu lực từ: 12/01/2026 09:00",
                note,
            ])
            timing["steps"]["preview_to_lines_ms"] = round((monotonic() - started) * 1000)
            assert (money(2191000), prorated(799000, 2990000, timedelta(days=0), timedelta(days=30))) == ("21.910,00", 0)
            expect(manager.locator("#billing-notice")).to_have_text("Đã tính xem trước: không ghi gì")
            expect(preview.get_by_role("button", name="Tính xem trước")).to_be_focused()
            body = api.get(base + PATH + "/subscription", headers=owner["headers"]).json()
            assert body["pending_plan"] is None
            audit(manager, "balance-preview-trial")

            # 4. The clock passes the end of the trial; a grant brings the periods to the clock and period 2 opens on Team. The
            #    trial line stays, but the sentence about the invoice goes.
            clock.forward(8)
            card(manager).get_by_label("Việc được cấp").fill("Khởi động kỳ hai của sandbox")
            card(manager).get_by_role("button", name="Cấp việc").press("Enter")
            expect(card(manager)).to_contain_text("Kỳ hiện tại: 2 · Team (sandbox)")
            expect(card(manager)).to_contain_text("Dùng thử: đến 12/01/2026 09:00")
            expect(card(manager)).not_to_contain_text("kỳ dùng thử: không có hóa đơn")
            expect(card(manager).get_by_role("button", name="Cấp việc")).to_be_focused()

            # 5. The preview with a priced period: the remaining 29 of 30 days carry their share up to Scale and give money back
            #    down to Starter (the amounts come from the formula, the hand numbers of the sheet only cross-check them).
            period_end = datetime(2026, 1, 12, 9, 0, tzinfo=timezone.utc) + timedelta(days=30)
            remaining, length = period_end - clock.now, timedelta(days=30)
            up, down = prorated(799000, 2990000, remaining, length), prorated(799000, 199000, remaining, length)
            assert (up, money(up), up + 2191000, money(up + 2191000)) == (2117967, "21.179,67", 4308967, "43.089,67")
            assert (down, money(down), down - 600000, money(down - 600000)) == (-580000, "-5.800,00", -1180000, "-11.800,00")
            preview.get_by_label("Gói cần tính").select_option("sandbox-scale")
            preview.get_by_role("button", name="Tính xem trước").press("Enter")
            expect(preview.locator(".billing-preview-answer p")).to_have_text([
                "Phần thời gian còn lại của kỳ hiện tại: " + money(up) + " (trả thêm)",
                "Mỗi kỳ kế: " + money(2191000) + " (trả thêm)",
                "Tổng của kỳ tới: " + money(up + 2191000) + " (trả thêm)",
                "Có hiệu lực từ: 11/02/2026 09:00",
                note,
            ])
            preview.get_by_label("Gói cần tính").select_option("sandbox-starter")
            preview.get_by_role("button", name="Tính xem trước").press("Enter")
            expect(preview.locator(".billing-preview-answer p")).to_have_text([
                "Phần thời gian còn lại của kỳ hiện tại: " + money(down) + " (tiền trả lại)",
                "Mỗi kỳ kế: " + money(-600000) + " (tiền trả lại)",
                "Tổng của kỳ tới: " + money(down - 600000) + " (tiền trả lại)",
                "Có hiệu lực từ: 11/02/2026 09:00",
                note,
            ])
            expect(preview.get_by_role("button", name="Tính xem trước")).to_be_focused()

            # 6. A page of the owner opened now reads the draft invoice of period 2; the first page still holds what it read
            #    before the grant and is not read on its own.
            second = open_desk(owner)
            expect(bill(second, 1).get_by_role("heading")).to_have_text("Hóa đơn số 1 · nháp")
            expect(bill(second, 1)).to_contain_text("Dòng: Team (sandbox) — kỳ 2 · 1 × 7.990,00 = 7.990,00 (giá giả định của sandbox)")

            # 7. The second page issues invoice 1 from the keyboard: no rate of the tenant is known, so the tax is 0 and the
            #    total is the assumed price alone; the ledger lists the invoice as open and untouched.
            started = monotonic()
            bill(second, 1).get_by_role("button", name="Phát hành").press("Enter")
            expect(bill(second, 1).get_by_role("heading")).to_have_text("Hóa đơn số 1 · đã phát hành")
            expect(bill(second, 1)).to_contain_text("Thuế: Chưa có tỷ lệ thuế · 0 phần nghìn · " + money(0))
            expect(bill(second, 1)).to_contain_text("Tổng cộng: " + money(799000))
            expect(bill(second, 1).get_by_role("heading")).to_be_focused()
            expect(second.locator("#billing-credits")).to_contain_text("Hóa đơn mở (1)")
            expect(second.locator("#billing-credits")).to_contain_text("Hóa đơn số 1 · tổng cộng " + money(799000)
                                                                      + " · đã dùng tín dụng " + money(0) + " · còn phải trả " + money(799000))

            # 8. The clock passes the end of period 2; a grant opens period 3 on the first page.
            clock.forward(31)
            card(manager).get_by_label("Việc được cấp").fill("Khởi động kỳ ba của sandbox")
            card(manager).get_by_role("button", name="Cấp việc").press("Enter")
            expect(card(manager)).to_contain_text("Kỳ hiện tại: 3 · Team (sandbox)")
            expect(card(manager).get_by_role("button", name="Cấp việc")).to_be_focused()

            # 9. The second page still holds the ledger as it was: a use of one unit is refused for lack of balance, and the
            #    refusal reads the page again, which brings the draft of period 3 with it.
            drafts = api.get(base + PATH + "/invoices", headers=owner["headers"]).json()
            first = next(x for x in drafts if x["number"] == 1)
            book = second.locator("#billing-credits")
            sform = second.locator(".billing-credit")
            sform.get_by_label("Loại").select_option("use")
            sform.get_by_label("Hóa đơn").select_option(first["id"])
            sform.get_by_label("Số tiền").fill("1")
            sform.get_by_label("Ghi chú").fill("Số dư còn 0")
            sform.get_by_role("button", name="Ghi tín dụng").press("Enter")
            expect(second.locator("#billing-notice")).to_have_text("Không thực hiện được: Số dư tín dụng không đủ")
            expect(sform.get_by_label("Số tiền")).to_have_value("")
            expect(sform.get_by_role("button", name="Ghi tín dụng")).to_be_focused()
            expect(bill(second, 2).get_by_role("heading")).to_have_text("Hóa đơn số 2 · nháp")
            assert sform.get_by_label("Hết hạn sau").evaluate("el => el.required") is False

            # 10. The second page issues invoice 2: two open invoices, each at the assumed price with no tax.
            bill(second, 2).get_by_role("button", name="Phát hành").press("Enter")
            expect(bill(second, 2).get_by_role("heading")).to_have_text("Hóa đơn số 2 · đã phát hành")
            expect(bill(second, 2)).to_contain_text("Tổng cộng: " + money(799000))
            expect(bill(second, 2).get_by_role("heading")).to_be_focused()

            # 11. The owner grants one million of credit with a note from the keyboard: the balance, the ledger and the notice
            #     say so, and the focus returns to the button of the form.
            started = monotonic()
            cform = desk.locator(".billing-credit")
            cform.get_by_label("Số tiền").fill("1000000")
            cform.get_by_label("Ghi chú").fill("Quà tặng của sandbox")
            cform.get_by_role("button", name="Ghi tín dụng").press("Enter")
            expect(desk.locator("#billing-credits")).to_contain_text("Số dư tín dụng: " + money(1000000) + " · Đã hết hạn: " + money(0))
            timing["steps"]["credit_to_ledger_ms"] = round((monotonic() - started) * 1000)
            expect(manager.locator("#billing-notice")).to_have_text("Đã ghi tín dụng: Cấp " + money(1000000))
            expect(cform.get_by_role("button", name="Ghi tín dụng")).to_be_focused()
            expect(desk.locator("#billing-credits")).to_contain_text("Hóa đơn mở (2)")
            assert len(ledger_lines(manager)) == 1
            assert ledger_lines(manager)[0].startswith("Cấp · " + money(1000000) + " · Quà tặng của sandbox · lúc 13/02/2026 09:00 bởi ")
            audit(manager, "balance-credited")

            # 12. A third page of the owner, opened after the grant, reads both open invoices and the whole ledger.
            third = open_desk(owner)
            tdesk = third.locator("#billing-desk")
            tbook = tdesk.locator("#billing-credits")
            tform = tdesk.locator(".billing-credit")
            bills = api.get(base + PATH + "/invoices", headers=owner["headers"]).json()
            one, two = next(x for x in bills if x["number"] == 1), next(x for x in bills if x["number"] == 2)
            expect(tbook).to_contain_text("Số dư tín dụng: " + money(1000000) + " · Đã hết hạn: " + money(0))
            expect(tbook).to_contain_text("Hóa đơn mở (2)")
            expect(tbook).to_contain_text("Hóa đơn số 1 · tổng cộng " + money(one["total_minor"]) + " · đã dùng tín dụng " + money(0)
                                          + " · còn phải trả " + money(one["total_minor"]))
            expect(tbook).to_contain_text("Hóa đơn số 2 · tổng cộng " + money(two["total_minor"]) + " · đã dùng tín dụng " + money(0)
                                          + " · còn phải trả " + money(two["total_minor"]))

            # 13. A use pays the open invoices in their number order: skipping invoice 1 for invoice 2 is refused (409, the page
            #     is read again), a use above what the invoice still owes is refused too, and invoice 1 ends up fully credited.
            tform.get_by_label("Loại").select_option("use")
            assert tform.get_by_label("Hóa đơn").locator("option").all_inner_texts() == [
                "Hóa đơn số 1 (còn phải trả " + money(one["total_minor"]) + ")", "Hóa đơn số 2 (còn phải trả " + money(two["total_minor"]) + ")"]
            tform.get_by_label("Hóa đơn").select_option(two["id"])
            tform.get_by_label("Số tiền").fill("600000")
            tform.get_by_label("Ghi chú").fill("Trả hóa đơn 2 trước")
            tform.get_by_role("button", name="Ghi tín dụng").press("Enter")
            expect(third.locator("#billing-notice")).to_have_text("Không thực hiện được: Cấp tín dụng cho các hóa đơn mở trước đó trước")
            expect(tform.get_by_label("Số tiền")).to_have_value("")
            expect(tform.get_by_role("button", name="Ghi tín dụng")).to_be_focused()
            tform.get_by_label("Loại").select_option("use")
            tform.get_by_label("Hóa đơn").select_option(one["id"])
            tform.get_by_label("Số tiền").fill("600000")
            tform.get_by_label("Ghi chú").fill("Trả phần đầu của hóa đơn 1")
            tform.get_by_role("button", name="Ghi tín dụng").press("Enter")
            expect(third.locator("#billing-notice")).to_have_text("Đã ghi tín dụng: Dùng " + money(600000))
            expect(tbook).to_contain_text("Hóa đơn số 1 · tổng cộng " + money(one["total_minor"]) + " · đã dùng tín dụng " + money(600000)
                                          + " · còn phải trả " + money(one["total_minor"] - 600000))
            expect(tbook).to_contain_text("Số dư tín dụng: " + money(400000) + " · Đã hết hạn: " + money(0))
            expect(tform.get_by_role("button", name="Ghi tín dụng")).to_be_focused()
            tform.get_by_label("Loại").select_option("use")
            tform.get_by_label("Hóa đơn").select_option(one["id"])
            tform.get_by_label("Số tiền").fill("500000")
            tform.get_by_label("Ghi chú").fill("Quá phần còn lại của hóa đơn 1")
            tform.get_by_role("button", name="Ghi tín dụng").press("Enter")
            expect(third.locator("#billing-notice")).to_have_text("Không thực hiện được: Tín dụng không vượt số tiền của hóa đơn")
            expect(tform.get_by_label("Số tiền")).to_have_value("")
            tform.get_by_label("Loại").select_option("use")
            tform.get_by_label("Hóa đơn").select_option(one["id"])
            tform.get_by_label("Số tiền").fill("199000")
            tform.get_by_label("Ghi chú").fill("Trả nốt hóa đơn 1")
            tform.get_by_role("button", name="Ghi tín dụng").press("Enter")
            expect(third.locator("#billing-notice")).to_have_text("Đã ghi tín dụng: Dùng " + money(199000))
            expect(tbook).to_contain_text("Hóa đơn số 1 · tổng cộng " + money(one["total_minor"]) + " · đã dùng tín dụng " + money(799000)
                                          + " · còn phải trả " + money(0))
            expect(tbook).to_contain_text("Số dư tín dụng: " + money(201000) + " · Đã hết hạn: " + money(0))
            expect(tform.get_by_role("button", name="Ghi tín dụng")).to_be_focused()

            # 14. The third page, opened after the grant, chooses to write the whole grant off; the «Lần cấp» select carries what
            #     the grant still carries, and the expiry field of the other kinds is out of the way.
            tform.get_by_label("Loại").select_option("expire")
            expect(tform.get_by_label("Hết hạn sau")).to_be_hidden()
            granting = next(x for x in api.get(base + PATH + "/credits", headers=owner["headers"]).json()["entries"] if x["kind"] == "grant")
            assert tform.get_by_label("Lần cấp").locator("option").all_inner_texts() == [
                "Lần cấp " + granting["id"][:8] + " (còn " + money(granting["amount_minor"]) + ")"]
            tform.get_by_label("Lần cấp").select_option(granting["id"])
            tform.get_by_label("Số tiền").fill("1000000")
            tform.get_by_label("Ghi chú").fill("Xóa cả lần cấp")

            # 15. The first page expires part of the grant while the third page still holds all of it: the balance and the
            #     written-off total say so, and the focus returns to the button of the form.
            started = monotonic()
            cform.get_by_label("Loại").select_option("expire")
            cform.get_by_label("Lần cấp").select_option(granting["id"])
            cform.get_by_label("Số tiền").fill("50000")
            cform.get_by_label("Ghi chú").fill("Một phần của lần cấp hết hạn")
            cform.get_by_role("button", name="Ghi tín dụng").press("Enter")
            expect(desk.locator("#billing-credits")).to_contain_text("Số dư tín dụng: " + money(151000) + " · Đã hết hạn: " + money(50000))
            timing["steps"]["expire_to_balance_ms"] = round((monotonic() - started) * 1000)
            expect(manager.locator("#billing-notice")).to_have_text("Đã ghi tín dụng: Hết hạn " + money(50000))
            expect(cform.get_by_role("button", name="Ghi tín dụng")).to_be_focused()

            # 16. The third page submits on what it still saw: the grant no longer carries that much, the server refuses with
            #     409 and the page is read again, which brings the expiry and the smaller balance with it.
            tform.get_by_role("button", name="Ghi tín dụng").press("Enter")
            expect(third.locator("#billing-notice")).to_have_text("Không thực hiện được: Số hết hạn không vượt phần còn lại của lần cấp")
            expect(tbook).to_contain_text("Số dư tín dụng: " + money(151000) + " · Đã hết hạn: " + money(50000))
            expect(tform.get_by_label("Số tiền")).to_have_value("")
            expect(tform.get_by_role("button", name="Ghi tín dụng")).to_be_focused()

            # 17. The ledger of the first page holds the four rows; the writes share one clock moment, so the lines are read on
            #     their content, not on the order the server lists them in.
            actor8 = owner["id"][:8]
            assert ledger_lines(manager) == sorted([
                "Cấp · " + money(1000000) + " · Quà tặng của sandbox · lúc 13/02/2026 09:00 bởi " + actor8,
                "Dùng · " + money(600000) + " · cho hóa đơn số 1 · Trả phần đầu của hóa đơn 1 · lúc 13/02/2026 09:00 bởi " + actor8,
                "Dùng · " + money(199000) + " · cho hóa đơn số 1 · Trả nốt hóa đơn 1 · lúc 13/02/2026 09:00 bởi " + actor8,
                "Hết hạn · " + money(50000) + " · của lần cấp " + granting["id"][:8] + " · Một phần của lần cấp hết hạn · lúc 13/02/2026 09:00 bởi " + actor8,
            ])

            # 18. Invoice 1, paid with credit, offers no void and says why; the server refuses the void as well.
            expect(bill(manager, 1).get_by_role("button")).to_have_count(0)
            expect(bill(manager, 1)).to_contain_text("Hóa đơn này đã dùng tín dụng nên không vô hiệu được.")
            expect(bill(manager, 2).get_by_role("button")).to_have_text(["Vô hiệu"])
            refused = api.post(base + PATH + "/invoices/" + one["id"] + "/void", headers=owner["headers"],
                               json={"expected_version": one["version"], "reason": "Hóa đơn đã được tín dụng trả"})
            assert refused.status_code == 409 and refused.json()["detail"] == "Hóa đơn đã dùng tín dụng nên không vô hiệu được"
            second.close()
            third.close()

            # 19. The editor is offered neither new section, although the API lets an editor read the ledger and refuses an
            #     editor's writing and previewing like an id that exists nowhere.
            assert api.get(base + PATH + "/credits", headers=editor["headers"]).status_code == 200
            assert api.post(base + PATH + "/credits", headers=editor["headers"],
                            json={"kind": "grant", "amount_minor": 1, "request_key": "refused-editor-credit"}).status_code == 404
            assert api.post(base + PATH + "/subscription/change/preview", headers=editor["headers"],
                            json={"plan_code": "sandbox-starter", "version": 1}).status_code == 404
            worker = open_desk(editor)
            expect(worker.locator("#billing-preview")).to_be_hidden()
            expect(worker.locator("#billing-credits")).to_be_hidden()
            worker.close()

            # 20. The viewer reads the balance, both open invoices and the ledger, and is offered no button and no form there.
            reader = open_desk(viewer)
            rdesk = reader.locator("#billing-desk")
            expect(rdesk.locator("#billing-preview")).to_be_hidden()
            expect(rdesk.locator("#billing-credits")).to_contain_text("Số dư tín dụng: " + money(151000) + " · Đã hết hạn: " + money(50000))
            expect(rdesk.locator("#billing-credits")).to_contain_text("Hóa đơn mở (2)")
            assert len(ledger_lines(reader)) == 4
            expect(rdesk.locator("#billing-credits").get_by_role("button")).to_have_count(0)
            expect(rdesk.locator("#billing-credits form")).to_have_count(0)
            audit(reader, "balance-read")
            reader.close()

            # 21. A client contact has no way in: reading the ledger, writing a row and the preview are refused alike.
            for contact in (alice, bob):
                assert api.get(base + PATH + "/credits", headers=contact["headers"]).status_code == 404
                assert api.post(base + PATH + "/credits", headers=contact["headers"],
                                json={"kind": "grant", "amount_minor": 1, "request_key": "refused-contact-credit"}).status_code == 404
                assert api.post(base + PATH + "/subscription/change/preview", headers=contact["headers"],
                                json={"plan_code": "sandbox-starter", "version": 1}).status_code == 404
            timing["browser"] = browser.version
            manager.close()
        finally:
            browser.close()
    # What the server holds after the journey: the trial end on the subscription, three periods, four rows of the ledger and
    # the balance with what has been written off.
    held = api.get(base + PATH + "/subscription", headers=owner["headers"])
    assert held.status_code == 200
    body = held.json()
    assert datetime.fromisoformat(body["trial_end"]) == datetime(2026, 1, 12, 9, 0, tzinfo=timezone.utc)
    assert [(p["period"], p["plan"], p["state"]) for p in body["periods"]] == [
        (1, "sandbox-team", "closed"), (2, "sandbox-team", "closed"), (3, "sandbox-team", "open")]
    book = api.get(base + PATH + "/credits", headers=owner["headers"]).json()
    assert sorted((x["kind"], x["amount_minor"]) for x in book["entries"]) == [
        ("expire", 50000), ("grant", 1000000), ("use", 199000), ("use", 600000)]
    assert (book["balance_minor"], book["expired_minor"]) == (151000, 50000)
    (out / "browser-observations-balance.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                           encoding="utf-8", newline="\n")

@pytest.fixture
def pay_clock(monkeypatch):
    """The journey clock of this file, set on the module of part three too: its routes read the clock under their own name,
    the way the tests of the routes do."""
    from app import billing, billing_invoicing, billing_payments

    held = Clock()
    monkeypatch.setattr(billing, "clock", held)
    monkeypatch.setattr(billing_invoicing, "clock", held)
    monkeypatch.setattr(billing_payments, "clock", held)
    return held


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_owner_pays_fails_runs_dunning_and_refunds_through_the_page(api, agency, pay_clock, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    viewer = account(api, "Viewer")
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    out = Path(os.getenv("AMC_BILLING_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []

    def utc_moment(held):
        """The way the page writes a moment of part three: the day first, in UTC, with the zone named."""
        return f"{held:%d/%m/%Y %H:%M} UTC"

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def open_desk(actor):
                # The browser runs in UTC, the zone of the clock of the journey: a moment read from the page means the same
                # instant whatever the zone of the machine is.
                page = browser.new_page(viewport={"width": 1440, "height": 900}, timezone_id="UTC")
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/billing")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_role("button").click()
                return page

            def card(page):
                return page.locator("#billing-subscription article")

            def bill(page, number):
                return page.locator(f'#billing-invoices article[data-number="{number}"]')

            def money(minor):
                """The way the page writes an amount of minor units: «1.990,00»."""
                digits = str(minor).zfill(3)
                head = digits.lstrip("-")[:-2]
                return ("-" if minor < 0 else "") + re.sub(r"\B(?=(\d{3})+(?!\d))", ".", head) + "," + digits[-2:]

            def settled(page, stage):
                # Reduced motion shortens every transition to a hundredth of a millisecond; a style read before it ends still shows
                # the theme that was just left, and finished transitions may stay listed while the page draws no frame.
                try:
                    page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
                except Error:
                    left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map(a => ({name: a.animationName || a.transitionProperty,
                        state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
                        time: String(a.currentTime)}))""")
                    raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None

            def sideways(page):
                """What lies beyond the right edge of the viewport, widest first (named in the failure of the reflow check)."""
                return page.evaluate("""() => [...document.querySelectorAll('#billing-desk *')]
                    .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
                    .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
                    .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""")

            def audit(page, stage):
                """The whole page as one member has it, the three sections of part three included: three widths, light and dark."""
                section = page.locator("#billing-desk")
                for width, height in ((1440, 900), (820, 1000), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    page.evaluate("window.scrollTo(0, 0)")
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        settled(page, stage)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page))
                        assert section.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
                        report = contrast(page, "#billing-desk", f"payments-{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                                         "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                                         "reflow": True})
                        section.screenshot(path=out / f"payments-{stage}-{width}-{mode}.png", animations="disabled")

            # 1. The owner opens the desk: no subscription, the three sections of part three are closed with the other new
            #    sections, and the only action offered is to subscribe.
            manager = open_desk(owner)
            desk = manager.locator("#billing-desk")
            expect(manager.locator("#billing-title")).to_be_visible()
            expect(desk.get_by_role("button")).to_have_text(["Đăng ký"])
            expect(desk.locator("#billing-payments")).to_be_hidden()
            expect(desk.locator("#billing-refunds")).to_be_hidden()
            expect(desk.locator("#billing-dunning")).to_be_hidden()
            audit(manager, "payments-empty")

            # 2. The owner subscribes to Starter: period 1 opens with one draft invoice, which the owner issues from the
            #    keyboard; with no rate of the tenant the total is the assumed price alone.
            form = desk.locator(".billing-new")
            assert form.get_by_label("Gói").input_value() == "sandbox-starter"
            form.get_by_role("button", name="Đăng ký").press("Enter")
            expect(card(manager)).to_contain_text("Thuê bao: Starter (sandbox)")
            expect(bill(manager, 1).get_by_role("heading")).to_have_text("Hóa đơn số 1 · nháp")
            bill(manager, 1).get_by_role("button", name="Phát hành").press("Enter")
            expect(bill(manager, 1).get_by_role("heading")).to_have_text("Hóa đơn số 1 · đã phát hành")
            bills = api.get(base + PATH + "/invoices", headers=owner["headers"]).json()
            (one,) = [x for x in bills if x["number"] == 1]
            total = one["total_minor"]  # every expected amount comes from what the API returned
            expect(bill(manager, 1)).to_contain_text("Tổng cộng: " + money(total))

            # 3. The owner records one assumed payment of the open invoice with the outcome «Thất bại»: the page reads
            #    everything again, the card says «Đang nợ» with the tries left and the moment of the next one, and «Nhắc nợ»
            #    lists the three tries with their due moments.
            pay = desk.locator(".billing-payment")
            expect(pay.get_by_label("Hóa đơn").locator("option")).to_have_text(["Hóa đơn số 1 (còn phải trả " + money(total) + ")"])
            pay.get_by_label("Hóa đơn").select_option(one["id"])
            pay.get_by_label("Số tiền").fill(str(total))
            pay.get_by_label("Kết quả giả định").select_option("failed")
            pay.get_by_label("Ghi chú").fill("Đợt thanh toán bị từ chối của sandbox")
            started = monotonic()
            pay.get_by_role("button", name="Ghi một lần thanh toán giả định").press("Enter")
            expect(card(manager)).to_contain_text("Trạng thái: Đang nợ")
            timing["steps"]["failed_pay_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(manager.locator("#billing-notice")).to_have_text("Đã ghi lần thanh toán giả định cho hóa đơn số 1: Thất bại")
            expect(desk.locator(".billing-payments-list")).to_contain_text("Hóa đơn số 1 · " + money(total) + " · Thất bại")
            schedule_read = api.get(base + PATH + "/dunning", headers=owner["headers"]).json()
            days = schedule_read["policy"]["retry_days"]  # the spaces of the tries, as the server holds them
            due_times = [pay_clock.now + timedelta(days=held) for held in days]
            expect(card(manager)).to_contain_text(
                "Trạng thái: Đang nợ · còn " + str(len(days)) + " lần thử, lần kế đến hạn lúc " + utc_moment(due_times[0]))
            expect(desk.locator(".billing-attempts-list li")).to_have_text(
                ["Lần thứ " + str(no + 1) + " · đến hạn lúc " + utc_moment(due_times[no]) + " · chờ đến hạn" for no in range(len(days))])
            expect(desk.locator(".billing-dunning-panel")).to_contain_text(
                "Khoảng ngày giữa các lần thử: " + " · ".join(str(held) for held in days))
            audit(manager, "payments-due")

            # 4. The clock brings the first try due; the owner runs the due tries with «Thành công»: one payment of what the
            #    invoice still owes is recorded, the invoice is paid, the card is back to «Đang dùng», and the tries that
            #    waited are stopped.
            pay_clock.forward(days[0])
            run = desk.locator(".billing-dunning-run")
            run.get_by_label("Kết quả giả định").select_option("succeeded")
            started = monotonic()
            run.get_by_role("button", name="Chạy các lần đến hạn").press("Enter")
            expect(card(manager)).to_contain_text("Trạng thái: Đang dùng")
            timing["steps"]["run_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(manager.locator("#billing-notice")).to_have_text("Đã chạy 1 lần đến hạn")
            expect(bill(manager, 1)).to_contain_text("Hóa đơn số 1 · đã trả")
            expect(desk.locator(".billing-attempts-list li")).to_have_text([
                "Lần thứ 1 · đến hạn lúc " + utc_moment(due_times[0]) + " · thành công",
                "Lần thứ 2 · đến hạn lúc " + utc_moment(due_times[1]) + " · đã dừng",
                "Lần thứ 3 · đến hạn lúc " + utc_moment(due_times[2]) + " · đã dừng"])
            expect(desk.locator(".billing-open-dues")).to_contain_text("Chưa có hóa đơn mở nào còn phải trả.")

            # 5. The payment of the run stands in the list of payments; the owner asks for its refund from the keyboard.
            payments_read = api.get(base + PATH + "/payments", headers=owner["headers"]).json()["payments"]
            (run_payment,) = [x for x in payments_read if x["note"] == "dunning"]
            expect(desk.locator(".billing-payments-list")).to_contain_text(
                "Hóa đơn số 1 · " + money(run_payment["amount_minor"]) + " · Thành công · mã tham chiếu " + run_payment["reference"]
                + " · dunning · lúc " + utc_moment(datetime.fromisoformat(run_payment["created_at"])))
            ask = desk.locator(".billing-refund-ask")
            expect(ask).to_contain_text("Lần thanh toán của hóa đơn số 1 · đã thành công " + money(run_payment["amount_minor"])
                                        + " · còn được hoàn " + money(run_payment["amount_minor"]))
            ask.get_by_label("Số tiền").fill(str(run_payment["amount_minor"]))
            ask.get_by_label("Lý do").fill("Khách hủy phần việc của kỳ này")
            started = monotonic()
            ask.get_by_role("button", name="Xin hoàn tiền").press("Enter")
            expect(desk.locator(".billing-refunds-list")).to_contain_text("đã yêu cầu")
            timing["steps"]["ask_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(manager.locator("#billing-notice")).to_have_text(
                "Đã yêu cầu hoàn tiền " + money(run_payment["amount_minor"]) + " cho lần thanh toán của hóa đơn số 1")

            # 6. The owner approves the request with a note, then records the reference: the invoice is open again.
            (asked,) = api.get(base + PATH + "/payments", headers=owner["headers"]).json()["payments"][0]["refunds"]
            decided = desk.locator(".billing-refund-decide")
            decided.get_by_label("Ghi chú duyệt").fill("Đúng quy trình hoàn của sandbox")
            started = monotonic()
            decided.get_by_role("button", name="Duyệt").press("Enter")
            expect(desk.locator(".billing-refunds-list")).to_contain_text("đã duyệt")
            timing["steps"]["decide_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(manager.locator("#billing-notice")).to_have_text("Đã duyệt hoàn tiền " + money(asked["amount_minor"]))
            recording = desk.locator(".billing-refund-record")
            recording.get_by_label("Mã tham chiếu").fill("refund-" + run_payment["id"][:8])
            started = monotonic()
            recording.get_by_role("button", name="Ghi đã hoàn tiền").press("Enter")
            expect(bill(manager, 1)).to_contain_text("Hóa đơn số 1 · đã phát hành")
            timing["steps"]["record_to_invoice_ms"] = round((monotonic() - started) * 1000)
            expect(manager.locator("#billing-notice")).to_have_text("Đã ghi hoàn tiền " + money(asked["amount_minor"])
                                                                    + " · mã tham chiếu refund-" + run_payment["id"][:8] + " · hóa đơn mở lại")
            expect(card(manager)).to_contain_text("Trạng thái: Đang dùng")
            expect(desk.locator(".billing-refunds-list")).to_contain_text("đã ghi · mã tham chiếu refund-" + run_payment["id"][:8])
            expect(desk.locator("#billing-refunds")).to_contain_text("Không có lần thanh toán nào còn được hoàn.")

            # 7. A payment above what the invoice still owes is refused (409): the page reads everything again and then shows
            #    the server's message. One request key with two contents is not a case the page can produce (a changed form
            #    carries a new key), so this conflict of the API stands in for it.
            pay.get_by_label("Số tiền").fill(str(total * 2))
            pay.get_by_label("Kết quả giả định").select_option("succeeded")
            pay.get_by_role("button", name="Ghi một lần thanh toán giả định").press("Enter")
            expect(manager.locator("#billing-notice")).to_have_text("Không thực hiện được: Số tiền không vượt số còn phải trả của hóa đơn")
            expect(pay.get_by_label("Số tiền")).to_have_value("")  # the read again drew the form anew
            expect(bill(manager, 1)).to_contain_text("Hóa đơn số 1 · đã phát hành")

            # 8. The viewer reads the three sections and is offered no action there; a client contact has no way in.
            reader = open_desk(viewer)
            rdesk = reader.locator("#billing-desk")
            for held in ("#billing-payments", "#billing-refunds", "#billing-dunning"):
                expect(rdesk.locator(held)).to_be_visible()
                expect(rdesk.locator(held).get_by_role("button")).to_have_count(0)
                expect(rdesk.locator(held).locator("form")).to_have_count(0)
            expect(rdesk.locator(".billing-payments-list")).to_contain_text(
                "Hóa đơn số 1 · " + money(run_payment["amount_minor"]) + " · Thành công · mã tham chiếu " + run_payment["reference"])
            expect(rdesk.locator(".billing-refunds-list")).to_contain_text("đã ghi · mã tham chiếu refund-" + run_payment["id"][:8])
            expect(rdesk.locator(".billing-attempts-list li")).to_have_text([
                "Lần thứ 1 · đến hạn lúc " + utc_moment(due_times[0]) + " · thành công",
                "Lần thứ 2 · đến hạn lúc " + utc_moment(due_times[1]) + " · đã dừng",
                "Lần thứ 3 · đến hạn lúc " + utc_moment(due_times[2]) + " · đã dừng"])
            audit(reader, "payments-read")
            reader.close()
            for contact in (alice, bob):
                assert api.get(base + PATH + "/payments", headers=contact["headers"]).status_code == 404
                assert api.get(base + PATH + "/dunning", headers=contact["headers"]).status_code == 404

            # 9. The editor reads on the API as a reader may, but is offered none of the three sections on the page, and the
            #    API refuses an editor's writing like an id that exists nowhere.
            assert api.get(base + PATH + "/payments", headers=editor["headers"]).status_code == 200
            assert api.get(base + PATH + "/dunning", headers=editor["headers"]).status_code == 200
            worker = open_desk(editor)
            for held in ("#billing-payments", "#billing-refunds", "#billing-dunning"):
                expect(worker.locator(held)).to_be_hidden()
            worker.close()
            assert api.post(base + PATH + "/invoices/" + one["id"] + "/payments", headers=editor["headers"],
                            json={"amount_minor": 1, "simulated_outcome": "failed", "request_key": "refused-editor-payment"}).status_code == 404
            timing["browser"] = browser.version
            manager.close()
        finally:
            browser.close()
    # What the server holds after the journey: the subscription is active again, the invoice is open again after the
    # recorded refund, one succeeded and one failed payment stand, the refund is recorded, and the schedule of three tries
    # has run once and stopped twice.
    held = api.get(base + PATH + "/subscription", headers=owner["headers"])
    assert held.status_code == 200 and held.json()["status"] == "active"
    (final,) = [x for x in api.get(base + PATH + "/invoices", headers=owner["headers"]).json() if x["number"] == 1]
    assert final["status"] == "open" and final["total_minor"] == total
    payments_final = api.get(base + PATH + "/payments", headers=owner["headers"]).json()["payments"]
    assert [(x["amount_minor"], x["status"]) for x in payments_final] == [(total, "succeeded"), (total, "failed")]
    (refund_final,) = payments_final[0]["refunds"]
    assert (refund_final["status"], refund_final["record_reference"]) == ("recorded", "refund-" + run_payment["id"][:8])
    dunning_final = api.get(base + PATH + "/dunning", headers=owner["headers"]).json()
    assert [(x["attempt_no"], x["state"], x["outcome"]) for x in dunning_final["attempts"]] == [
        (1, "done", "paid"), (2, "stopped", None), (3, "stopped", None)]
    assert dunning_final["policy"] == {"retry_days": days, "version": 0}
    (out / "browser-observations-payments.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                           encoding="utf-8", newline="\n")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_owner_reads_the_note_of_a_refund_decision_through_the_page(api, agency, pay_clock, tmp_path):
    """The lists of the refunds carry the note a decider wrote with the decision: as text, after the state, and only when one
    was written."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    viewer = account(api, "Viewer")
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    out = Path(os.getenv("AMC_BILLING_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    # The names of this journey: a note that reads as a sentence, and one that carries markup and a run no line can break by
    # itself; the words the page writes before a note; and three reasons that tell the requests apart.
    sentence = "Đúng quy trình hoàn của sandbox: khách đã báo trước ngày chốt"
    markup = '<b>ghi chú</b> & "nghiệp vụ" của sandbox · mã-' + "x" * 48
    lead = " · ghi chú của quyết định: "
    first_reason, second_reason, third_reason = ("Khách hủy phần việc đã chốt của kỳ này", "Nhầm số tiền trong lần ghi của sandbox",
                                                 "Sandbox ghi lại lần thứ ba")

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def open_desk(actor):
                # The browser runs in UTC, the zone of the clock of the journey: a moment read from the page means the same
                # instant whatever the zone of the machine is.
                page = browser.new_page(viewport={"width": 1440, "height": 900}, timezone_id="UTC")
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/billing")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_role("button").click()
                return page

            def bill(page, number):
                return page.locator(f'#billing-invoices article[data-number="{number}"]')

            def refunds(page):
                """The requests for a refund as the section lists them."""
                return page.locator(".billing-refunds-list > ul > li")

            def under(page, reason):
                """The line of one request under its payment, in the list of the payments."""
                return page.locator(".billing-payments-list ul ul > li").filter(has_text=reason)

            def money(minor):
                """The way the page writes an amount of minor units: «1.990,00»."""
                digits = str(minor).zfill(3)
                head = digits.lstrip("-")[:-2]
                return ("-" if minor < 0 else "") + re.sub(r"\B(?=(\d{3})+(?!\d))", ".", head) + "," + digits[-2:]

            def settled(page, stage):
                # Reduced motion shortens every transition to a hundredth of a millisecond; a style read before it ends still shows
                # the theme that was just left, and finished transitions may stay listed while the page draws no frame.
                try:
                    page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
                except Error:
                    left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map(a => ({name: a.animationName || a.transitionProperty,
                        state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
                        time: String(a.currentTime)}))""")
                    raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None

            def sideways(page):
                """What lies beyond the right edge of the viewport, widest first (named in the failure of the reflow check)."""
                return page.evaluate("""() => [...document.querySelectorAll('#billing-desk *')]
                    .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
                    .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
                    .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""")

            def audit(page, stage):
                """The whole page as one member has it, the notes in their rows included: three widths, light and dark."""
                section = page.locator("#billing-desk")
                for width, height in ((1440, 900), (820, 1000), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    page.evaluate("window.scrollTo(0, 0)")
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        settled(page, stage)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page))
                        assert section.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
                        report = contrast(page, "#billing-desk", f"note-{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                                         "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                                         "reflow": True})
                        section.screenshot(path=out / f"note-{stage}-{width}-{mode}.png", animations="disabled")

            def held(payment):
                """The payment as the server holds it now, its requests for a refund included."""
                (found,) = [x for x in api.get(base + PATH + "/payments", headers=owner["headers"]).json()["payments"] if x["id"] == payment["id"]]
                return found

            def rest(payment):
                """What the page still offers to refund of a payment: its success less the refunds approved or recorded."""
                return payment["amount_minor"] - sum(r["amount_minor"] for r in payment["refunds"] if r["status"] in ("approved", "recorded"))

            def payment(amount, note):
                """One assumed payment of the open invoice with the outcome «Thành công», from the keyboard; the page then lists it."""
                count = desk.locator(".billing-payments-list > ul > li").count()
                form = desk.locator(".billing-payment")
                form.get_by_label("Hóa đơn").select_option(one["id"])
                form.get_by_label("Số tiền").fill(str(amount))
                form.get_by_label("Kết quả giả định").select_option("succeeded")
                form.get_by_label("Ghi chú").fill(note)
                form.get_by_role("button", name="Ghi một lần thanh toán giả định").press("Enter")
                expect(desk.locator(".billing-payments-list > ul > li")).to_have_count(count + 1)
                (written,) = [x for x in api.get(base + PATH + "/payments", headers=owner["headers"]).json()["payments"] if x["note"] == note]
                return written

            def ask(payment, amount, reason):
                """One request for a refund of a payment, from the keyboard; the form is found by what the page says is left of
                the payment."""
                count = refunds(manager).count()
                form = desk.locator(".billing-refund-ask").filter(has_text="còn được hoàn " + money(rest(payment)))
                expect(form).to_have_count(1)
                form.get_by_label("Số tiền").fill(str(amount))
                form.get_by_label("Lý do").fill(reason)
                form.get_by_role("button", name="Xin hoàn tiền").press("Enter")
                expect(refunds(manager)).to_have_count(count + 1)

            def decide(reason, button, note, step):
                """One decision on a request, from the keyboard. The action is gone with the request decided, so the focus stands
                on the heading of the refunds, where the note is read next; the row carries the note when one was written and
                says nothing about a note otherwise."""
                row = refunds(manager).filter(has_text=reason)
                expect(row).to_have_count(1)
                row.get_by_label("Ghi chú duyệt").fill(note)
                started = monotonic()
                row.get_by_role("button", name=button).press("Enter")
                expect(manager.locator(":focus")).to_have_attribute("id", "billing-refunds-title")
                if note:
                    expect(row).to_contain_text(lead + note)
                else:
                    expect(row).not_to_contain_text(lead)
                timing["steps"][step] = round((monotonic() - started) * 1000)

            # 1. The owner opens the desk, subscribes to Starter and issues the invoice of the first period from the keyboard.
            manager = open_desk(owner)
            desk = manager.locator("#billing-desk")
            desk.locator(".billing-new").get_by_role("button", name="Đăng ký").press("Enter")
            expect(bill(manager, 1).get_by_role("heading")).to_have_text("Hóa đơn số 1 · nháp")
            bill(manager, 1).get_by_role("button", name="Phát hành").press("Enter")
            expect(bill(manager, 1).get_by_role("heading")).to_have_text("Hóa đơn số 1 · đã phát hành")
            (one,) = [x for x in api.get(base + PATH + "/invoices", headers=owner["headers"]).json() if x["number"] == 1]
            total = one["total_minor"]  # every expected amount comes from what the API returned
            third = total // 3
            expect(desk.locator(".billing-refunds-list")).to_contain_text("Chưa có yêu cầu hoàn tiền nào.")

            # 2. One payment of the whole invoice. The owner asks a third of it back and approves the request with a note: the
            #    row of the request and its line under the payment carry the note, and the focus stands on the heading of the
            #    refunds. The owner then records the reference, and the invoice is open again.
            settled_pay = payment(total, "Đợt thanh toán đầu của sandbox")
            ask(settled_pay, third, first_reason)
            decide(first_reason, "Duyệt", sentence, "decide_to_note_ms")
            # Under the payment the line goes: the state, the reason, then the note.
            expect(under(manager, first_reason)).to_contain_text("đã duyệt · " + first_reason + lead + sentence)
            recording = refunds(manager).filter(has_text=first_reason)
            recording.get_by_label("Mã tham chiếu").fill("refund-" + settled_pay["id"][:8])
            recording.get_by_role("button", name="Ghi đã hoàn tiền").press("Enter")
            expect(bill(manager, 1)).to_contain_text("Hóa đơn số 1 · đã phát hành")
            # In the row the note stands between the reference of the recording and the moment of the decision, so that a state
            # and its reference stay next to each other; under the payment the note closes the line.
            expect(recording).to_contain_text("đã ghi · mã tham chiếu refund-" + settled_pay["id"][:8] + lead + sentence)
            expect(under(manager, first_reason)).to_contain_text("đã ghi · " + first_reason + " · mã tham chiếu refund-" + settled_pay["id"][:8] + lead + sentence)

            # 3. The invoice is open again for what was refunded: what it still owes stands in the credit ledger, the way the page
            #    reads it; a second payment of that pays it. The owner asks that second payment back and rejects the request with
            #    a note that carries markup and a run of characters no line can break by itself: the note stands as it was written,
            #    as text — the row of a rejected request holds no element.
            (owed,) = [x for x in api.get(base + PATH + "/credits", headers=owner["headers"]).json()["invoices"] if x["number"] == 1]
            assert owed["due_minor"] == third
            second_pay = payment(owed["due_minor"], "Đợt thanh toán sau hoàn của sandbox")
            ask(second_pay, second_pay["amount_minor"], second_reason)
            decide(second_reason, "Từ chối", markup, "reject_to_note_ms")
            expect(under(manager, second_reason)).to_contain_text("đã từ chối · " + second_reason + lead + markup)
            assert refunds(manager).filter(has_text=second_reason).locator("*").count() == 0

            # 4. A third request, on what is left of the first payment, is approved without any note: its row and its line under
            #    the payment say the state and go on with what comes next, without a word about a note.
            left = held(settled_pay)
            ask(left, rest(left), third_reason)
            decide(third_reason, "Duyệt", "", "decide_to_row_ms")
            expect(under(manager, third_reason)).to_contain_text("đã duyệt · " + third_reason)
            expect(under(manager, third_reason)).not_to_contain_text(lead)
            expect(refunds(manager)).to_have_count(3)
            audit(manager, "decided")

            # 5. The viewer reads the three rows and the lines under the payments, notes included, and is offered no action; a
            #    client contact has no way in.
            reader = open_desk(viewer)
            rdesk = reader.locator("#billing-desk")
            for box in ("#billing-payments", "#billing-refunds", "#billing-dunning"):
                expect(rdesk.locator(box)).to_be_visible()
                expect(rdesk.locator(box).get_by_role("button")).to_have_count(0)
                expect(rdesk.locator(box).locator("form")).to_have_count(0)
            expect(refunds(reader).filter(has_text=first_reason)).to_contain_text("đã ghi · mã tham chiếu refund-" + settled_pay["id"][:8] + lead + sentence)
            expect(refunds(reader).filter(has_text=second_reason)).to_contain_text("đã từ chối" + lead + markup)
            expect(refunds(reader).filter(has_text=second_reason).locator("*")).to_have_count(0)
            expect(refunds(reader).filter(has_text=third_reason)).not_to_contain_text(lead)
            expect(under(reader, second_reason)).to_contain_text("đã từ chối · " + second_reason + lead + markup)
            audit(reader, "read")
            reader.close()
            for contact in (alice, bob):
                assert api.get(base + PATH + "/payments", headers=contact["headers"]).status_code == 404

            # 6. The editor reads on the API as a reader may, but is offered none of the three sections on the page.
            assert api.get(base + PATH + "/payments", headers=editor["headers"]).status_code == 200
            worker = open_desk(editor)
            for box in ("#billing-payments", "#billing-refunds", "#billing-dunning"):
                expect(worker.locator(box)).to_be_hidden()
            worker.close()
            timing["browser"] = browser.version
            manager.close()
        finally:
            browser.close()
    # What the server holds after the journey: the invoice is paid by the second payment, the first request is recorded with
    # its note, the second is rejected with its note, the third is approved without one.
    (final,) = [x for x in api.get(base + PATH + "/invoices", headers=owner["headers"]).json() if x["number"] == 1]
    assert final["status"] == "paid"
    by_reason = {r["reason"]: (r["status"], r["decision_note"])
                 for p in api.get(base + PATH + "/payments", headers=owner["headers"]).json()["payments"] for r in p["refunds"]}
    assert by_reason == {first_reason: ("recorded", sentence), second_reason: ("rejected", markup), third_reason: ("approved", "")}
    (out / "browser-observations-refund-note.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                               encoding="utf-8", newline="\n")
