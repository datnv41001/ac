"""Module SAA-05 (AD-08): the subscription page, walked in Chromium by the tenant owner, a staff member with the role editor, a staff
member with the role viewer and a client contact.

The owner subscribes the tenant from the page; the editor grants work twice; the owner changes the plan, which waits for the next
period, and cancels, which keeps the entitlement until the period ends; a second page of the owner, opened before both decisions,
cannot carry either of them on what it still sees (the server answers that the subscription moved on and the page is read again);
the editor still grants work after the cancellation; once the clock has passed the end of the period a grant is refused and the page
shows that the subscription has ended. Every step is reached from the keyboard. Each member is offered only what the API accepts from
their role: the editor is offered no decision on the plan or the cancellation, the viewer no action, and a client contact has nothing
on this page. The page is checked at 1440 px, 820 px and 390 px, light and dark."""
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
    from app import billing

    held = Clock()
    monkeypatch.setattr(billing, "clock", held)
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
