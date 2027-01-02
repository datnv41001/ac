"""Module SAA-09 (AD-06): the support desk page, walked in Chromium by a client contact, the tenant owner and the staff
member who owns the incident.

The contact reports an incident from the page and reads it with its two limits; the owner names the owner; that staff member
acknowledges it and states the recovery condition; the contact confirms the condition; the staff member resolves the incident.
Every step is reached from the keyboard. The list of each member holds only what the member may see: the contact of another
client reads neither the incident nor its title. A card is checked at 1440 px, 820 px and 390 px, light and dark."""
import json
import os
from pathlib import Path
from time import monotonic
from uuid import uuid4

import pytest
from playwright.sync_api import Error, expect, sync_playwright

from agency_fixtures import account, create, invite_member
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from staff_words import colleague

PATH = "/support/incidents"
TITLE = "Landing page shows last year's price"
FOREIGN = "Own incident of another client"
CONDITION = "The landing page shows the approved price"
NOTE = "Checked the page at ten: the approved price is shown"
HISTORY = ["Báo sự cố", "Giao owner", "Tiếp nhận", "Thêm điều kiện khôi phục", "Xác nhận điều kiện", "Đóng sự cố"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_reporter_and_owner_close_an_incident_through_the_page(api, agency, tmp_path):
    owner, base, ((alice, a), (bob, _)) = agency
    fixer = account(api, "Fixer")
    invite_member(api, base, owner["headers"], fixer["headers"], email=fixer["email"], role="editor")
    create(api, base + PATH, bob, {"request_key": uuid4().hex, "title": FOREIGN, "detail": "Only the contact of this client may read it.",
                                   "kind": "billing", "severity": "p3"})
    out = Path(os.getenv("AMC_SUPPORT_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def sign_in(page, actor):
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_role("button").click()
                expect(page.locator("#support-title")).to_be_visible()

            def open_support(actor):
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/support")
                sign_in(page, actor)
                expect(page.locator('[data-route="support"]')).to_have_attribute("aria-current", "page")
                return page

            def incident(page):
                return page.locator("#support-list article").filter(has_text=TITLE)

            def settled(page, stage):
                try:
                    page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
                except Error:
                    left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map(a => ({name: a.animationName || a.transitionProperty,
                        state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
                        time: String(a.currentTime)}))""")
                    raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None

            def audit(page, card, stage, history):
                # A staff member lists every incident of the tenant, so the reading names this card alone.
                selector = '#support-list article[data-id="' + card.get_attribute("data-id") + '"]'
                card.locator("summary").focus()
                card.locator("summary").press("Enter")
                expect(card.locator("ol")).to_be_visible()
                for width, height in ((1440, 900), (820, 1000), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    card.locator("summary").focus()
                    expect(card.locator("summary")).to_be_focused()
                    card.scroll_into_view_if_needed()
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        # Reduced motion shortens every transition to a hundredth of a millisecond; a style read before it ends
                        # still shows the theme that was just left, so the reading waits for every transition to finish. A headless
                        # page draws no frame while it waits, so finished transitions may stay listed; they are not motion.
                        settled(page, stage)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                        assert card.evaluate("el => el.scrollWidth <= el.clientWidth+1")
                        report = contrast(page, selector, f"{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                                         "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                                         "reflow": True})
                        card.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")
                assert [line.split(" · ")[1] for line in card.locator("ol li").all_inner_texts()] == history

            reporter = open_support(alice)
            desk = reporter.locator("#support-desk")
            expect(desk.get_by_text("Chưa có sự cố nào.")).to_be_visible()
            desk.locator("#support-new summary").click()
            form = desk.locator("#support-form")
            assert form.get_by_label("Khách hàng").count() == 0
            form.get_by_label("Tiêu đề").fill(TITLE)
            form.get_by_label("Mô tả").fill("Since nine the price block shows the old list.")
            form.get_by_label("Loại").select_option("quality")
            form.get_by_label("Mức độ").select_option("p2")
            started = monotonic()
            form.get_by_role("button", name="Gửi báo sự cố").press("Enter")
            card = incident(reporter)
            expect(card).to_have_count(1)
            timing["steps"]["report_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card).to_contain_text("P2 · quan trọng · Chất lượng · Mở · SLA: Trong hạn")
            expect(card).to_contain_text("Hạn tiếp nhận")
            expect(card).to_contain_text("Owner: Chưa có")
            expect(card).to_contain_text("Người báo: Tôi")
            expect(reporter.locator("#support-list")).not_to_contain_text(FOREIGN)
            expect(card.get_by_role("button")).to_have_count(0)
            expect(card.get_by_role("heading", name=TITLE)).to_be_focused()
            expect(reporter.locator("#support-notice")).to_have_text("Đã báo sự cố: " + TITLE)
            audit(reporter, card, "reported", HISTORY[:1])
            reporter.close()

            manager = open_support(owner)
            expect(manager.locator("#support-list article")).to_have_count(2)
            card = incident(manager)
            card.get_by_label("Giao cho đồng nghiệp").select_option(fixer["id"])
            started = monotonic()
            card.get_by_role("button", name="Giao owner").press("Enter")
            expect(card).to_contain_text("Owner: " + colleague(fixer, "editor"))
            timing["steps"]["owner_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card.get_by_role("button", name="Giao owner")).to_be_focused()
            manager.close()

            worker = open_support(fixer)
            card = incident(worker)
            started = monotonic()
            card.get_by_role("button", name="Tiếp nhận").press("Enter")
            expect(card).to_contain_text("Đã tiếp nhận · SLA: Trong hạn")
            timing["steps"]["acknowledge_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card.get_by_role("heading", name=TITLE)).to_be_focused()
            assert card.get_by_label("Ghi chú xác nhận").count() == 0 and card.get_by_role("button", name="Giao owner").count() == 0
            card.get_by_label("Điều kiện khôi phục").fill(CONDITION)
            card.get_by_role("button", name="Thêm điều kiện").press("Enter")
            expect(card).to_contain_text("1. " + CONDITION + " — chưa xác nhận")
            expect(card.get_by_role("button", name="Thêm điều kiện")).to_be_focused()
            expect(card.get_by_role("button", name="Đóng sự cố")).to_be_visible()
            audit(worker, card, "waiting", HISTORY[:4])
            worker.close()

            reporter = open_support(alice)
            card = incident(reporter)
            card.get_by_label("Ghi chú xác nhận").fill(NOTE)
            started = monotonic()
            card.get_by_role("button", name="Xác nhận điều kiện 1").press("Enter")
            expect(card).to_contain_text("đã xác nhận bởi Tôi: " + NOTE)
            timing["steps"]["confirm_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card.get_by_role("button")).to_have_count(0)
            reporter.close()

            worker = open_support(fixer)
            card = incident(worker)
            started = monotonic()
            card.get_by_role("button", name="Đóng sự cố").press("Enter")
            expect(card).to_contain_text("Đã khôi phục · SLA: Đóng trong hạn")
            timing["steps"]["resolve_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card.get_by_role("button")).to_have_count(0)
            expect(card.get_by_role("heading", name=TITLE)).to_be_focused()
            audit(worker, card, "resolved", HISTORY)
            worker.close()

            reporter = open_support(alice)
            expect(reporter.locator("#support-list article")).to_have_count(1)
            expect(incident(reporter)).to_contain_text("Đã khôi phục")
            timing["browser"] = browser.version
            reporter.close()
        finally:
            browser.close()
    listed = api.get(base + PATH, headers=owner["headers"])
    assert listed.status_code == 200
    mine = next(x for x in listed.json() if x["title"] == TITLE)
    assert mine["client_id"] == next(iter(a["clients"])) and mine["reporter_id"] == alice["id"] and mine["owner_id"] == fixer["id"]
    assert [c["confirmed_by"] for c in mine["conditions"]] == [alice["id"]]
    assert [e["kind"] for e in mine["events"]] == ["reported", "owner_assigned", "acknowledged", "condition_added", "condition_confirmed", "resolved"]
    assert [x["title"] for x in api.get(base + PATH, headers=bob["headers"]).json()] == [FOREIGN]
    assert [x["title"] for x in api.get(base + PATH, headers=alice["headers"]).json()] == [TITLE]
    (out / "browser-observations.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8", newline="\n")
