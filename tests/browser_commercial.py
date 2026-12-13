"""Module AGY-03 (AD-07): the statement-of-work page, walked in Chromium by the staff member who writes it, the tenant owner and
the client contact who signs it.

The staff member writes a statement of work from the page; the owner changes its price, which adds a revision; the contact who
still sees the first revision cannot sign it (the server answers that it changed and the list is read again); the contact signs
the current revision and the statement of work is in force. Every step is reached from the keyboard. The list of each member
holds only what the member may see: the contact of another client reads neither the statement of work nor its title, and is
offered no form to write one. A card is checked at 1440 px, 820 px and 390 px, light and dark."""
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

PATH = "/commercial/sows"
TITLE = "Landing page for the spring launch"
SCOPE = "One landing page and two variants, copy included"
FOREIGN = "Own statement of work of another client"
REASON = "The client asked for two more variants"
FIRST, SECOND = "12.000.000,00 VND", "12.500.000,00 VND"


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_write_and_a_client_contact_signs_the_current_revision_through_the_page(api, agency, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    create(api, base + PATH, owner, {"request_key": uuid4().hex, "client_id": next(iter(b["clients"])), "title": FOREIGN, "scope": "Only the contact of this client may read it.",
                                    "price_amount": "9000000", "currency": "VND"})
    out = Path(os.getenv("AMC_COMMERCIAL_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def open_desk(actor):
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/commercial")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_role("button").click()
                expect(page.locator("#commercial-title")).to_be_visible()
                expect(page.locator('[data-route="commercial"]')).to_have_attribute("aria-current", "page")
                return page

            def statement(page):
                return page.locator("#commercial-list article").filter(has_text=TITLE)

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
                return page.evaluate("""() => [...document.querySelectorAll('#commercial-desk *')]
                    .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
                    .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
                    .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""")

            def audit(page, card, stage, history):
                selector = '#commercial-list article[data-id="' + card.get_attribute("data-id") + '"]'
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
                        settled(page, stage)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page))
                        assert card.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
                        report = contrast(page, selector, f"{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                                         "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                                         "reflow": True})
                        card.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")
                assert card.locator("ol li").all_inner_texts() == history

            def sign(page, card):
                box = card.get_by_role("checkbox")
                box.focus()
                box.press("Space")
                expect(box).to_be_checked()

            # 1. A staff member writes a statement of work; its first revision waits for the client.
            worker = open_desk(editor)
            desk = worker.locator("#commercial-desk")
            expect(desk.locator("#commercial-list article")).to_have_count(1)
            desk.locator("#commercial-new summary").click()
            form = desk.locator("#commercial-form")
            form.get_by_label("Khách hàng").select_option(next(iter(a["clients"])))
            form.get_by_label("Tiêu đề").fill(TITLE)
            form.get_by_label("Phạm vi").fill(SCOPE)
            form.get_by_label("Giá").fill("12000000")
            form.get_by_label("Tiền tệ (mã ba chữ cái)").fill("vnd")
            assert form.get_by_label("Tiền tệ (mã ba chữ cái)").input_value() == "VND"
            started = monotonic()
            form.get_by_role("button", name="Lập hợp đồng").press("Enter")
            card = statement(worker)
            expect(card).to_have_count(1)
            timing["steps"]["write_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card).to_contain_text("Bản hiện tại: 1 · Chưa có hiệu lực")
            expect(card).to_contain_text("Giá: " + FIRST)
            expect(card).to_contain_text("Phạm vi: " + SCOPE)
            expect(card).to_contain_text("Chưa ký")
            expect(card.get_by_role("button", name="Ký bản 1")).to_have_count(0)
            expect(card.get_by_role("button", name="Lập bản mới")).to_be_visible()
            expect(card.get_by_role("heading", name=TITLE)).to_be_focused()
            expect(worker.locator("#commercial-notice")).to_have_text("Đã lập hợp đồng: " + TITLE)
            audit(worker, card, "written", ["Bản 1 · Bản hiện tại · " + FIRST + " · chưa ký"])
            worker.close()

            # 2. The contact reads the first revision and keeps the page open.
            reader = open_desk(alice)
            expect(reader.locator("#commercial-list article")).to_have_count(1)
            expect(reader.locator("#commercial-list")).not_to_contain_text(FOREIGN)
            expect(reader.locator("#commercial-new")).to_be_hidden()
            card = statement(reader)
            expect(card).to_contain_text("Bản hiện tại: 1 · Chưa có hiệu lực")
            # The digest the contact will sign is on the page, in full.
            digest_length = card.evaluate("el => (el.textContent.match(/[0-9a-f]{64}/) || [''])[0].length")
            assert digest_length == 64, digest_length
            expect(card.get_by_role("checkbox")).to_be_visible()

            # 3. The owner changes the price: a second revision, and the first one is superseded.
            manager = open_desk(owner)
            card = statement(manager)
            card.get_by_label("Giá").fill("12500000")
            assert card.get_by_label("Phạm vi").input_value() == SCOPE
            card.get_by_label("Lý do thay đổi").fill(REASON)
            started = monotonic()
            card.get_by_role("button", name="Lập bản mới").press("Enter")
            expect(card).to_contain_text("Bản hiện tại: 2 · Chưa có hiệu lực")
            timing["steps"]["revise_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card.get_by_role("button", name="Lập bản mới")).to_be_focused()
            audit(manager, card, "revised", ["Bản 1 · Đã bị thay · " + FIRST + " · chưa ký", "Bản 2 · Bản hiện tại · " + SECOND + " · " + REASON + " · chưa ký"])
            manager.close()

            # 4. The contact signs what they still see, the first revision: refused, and the page shows the second one.
            card = statement(reader)
            sign(reader, card)
            started = monotonic()
            card.get_by_role("button", name="Ký bản 1").press("Enter")
            expect(reader.locator("#commercial-notice")).to_contain_text("changed")
            expect(card).to_contain_text("Bản hiện tại: 2 · Chưa có hiệu lực")
            timing["steps"]["stale_sign_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card.get_by_role("button", name="Ký bản 2")).to_be_visible()
            expect(card.get_by_role("heading", name=TITLE)).to_be_focused()
            # The screen the contact signs from: the terms of the current revision, the box that confirms them and the button.
            expect(card.get_by_role("checkbox")).not_to_be_checked()
            audit(reader, card, "unsigned", ["Bản 1 · Đã bị thay · " + FIRST + " · chưa ký", "Bản 2 · Bản hiện tại · " + SECOND + " · " + REASON + " · chưa ký"])

            # 5. The contact reads the second revision and signs it: the statement of work is in force.
            sign(reader, card)
            started = monotonic()
            card.get_by_role("button", name="Ký bản 2").press("Enter")
            expect(card).to_contain_text("Bản hiện tại: 2 · Có hiệu lực")
            expect(card).to_contain_text("Đã ký bởi " + alice["id"][:8])
            timing["steps"]["sign_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card.get_by_role("button")).to_have_count(0)
            expect(card.get_by_role("heading", name=TITLE)).to_be_focused()
            audit(reader, card, "signed", ["Bản 1 · Đã bị thay · " + FIRST + " · chưa ký",
                                           "Bản 2 · Bản hiện tại · " + SECOND + " · " + REASON + " · đã ký bởi " + alice["id"][:8]])
            reader.close()

            # 6. The contact of the other client reads that client's statement of work only.
            stranger = open_desk(bob)
            expect(stranger.locator("#commercial-list article")).to_have_count(1)
            expect(stranger.locator("#commercial-list")).not_to_contain_text(TITLE)
            expect(stranger.locator("#commercial-list")).to_contain_text(FOREIGN)
            timing["browser"] = browser.version
            stranger.close()
        finally:
            browser.close()
    listed = api.get(base + PATH, headers=owner["headers"])
    assert listed.status_code == 200
    mine = next(x for x in listed.json() if x["title"] == TITLE)
    assert mine["client_id"] == next(iter(a["clients"])) and mine["author_id"] == editor["id"] and mine["current_revision"] == 2 and mine["effective"] is True
    assert [r["state"] for r in mine["revisions"]] == ["superseded", "current"] and [r["signed_by"] for r in mine["revisions"]] == [None, alice["id"]]
    assert sorted(x["title"] for x in listed.json()) == sorted([TITLE, FOREIGN])
    assert [x["title"] for x in api.get(base + PATH, headers=bob["headers"]).json()] == [FOREIGN]
    assert [x["title"] for x in api.get(base + PATH, headers=alice["headers"]).json()] == [TITLE]
    (out / "browser-observations.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8", newline="\n")
