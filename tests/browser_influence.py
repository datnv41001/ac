"""Module MKT-14 (AD-09): the communication-brief page, walked in Chromium by the staff member who writes it, the tenant owner
and the client contact who approves each item.

The staff member writes a brief from the page and adds its items: a claim, image rights and a statement. The owner changes the
image rights, which adds a revision; the contact who still sees the first revision cannot approve it (the server answers that the
item changed and the list is read again); the contact approves the current revisions and the owner hands the brief over. Every
step is reached from the keyboard. The list of each member holds only what the member may see: the contact of another client
reads neither the brief nor its title, and is offered no form to write one; a staff member is offered no approval. A card is
checked at 1440 px, 820 px and 390 px, light and dark."""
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

PATH = "/influence/briefs"
TITLE = "KOL announcement for the summer collection"
FOREIGN = "Own brief of another client"
FIRST, SECOND = "The KOL may reuse three photos of the collection", "The KOL may reuse three photos and one backstage clip"
CLAIM, STATEMENT = "Cleans for twelve hours, measured on twenty users", "I have used the serum every morning for a month"
ITEMS = (("Claim", CLAIM), ("Quyền hình ảnh", FIRST), ("Phát ngôn", STATEMENT))


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_write_and_the_client_approves_each_item_before_the_handover_through_the_page(api, agency, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    client_id = next(iter(a["clients"]))
    create(api, base + PATH, owner, {"request_key": uuid4().hex, "client_id": next(iter(b["clients"])), "title": FOREIGN})
    out = Path(os.getenv("AMC_INFLUENCE_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def open_desk(actor):
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/influence")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_role("button").click()
                expect(page.locator("#influence-title")).to_be_visible()
                expect(page.locator('[data-route="influence"]')).to_have_attribute("aria-current", "page")
                return page

            def brief(page):
                return page.locator("#influence-list article").filter(has_text=TITLE)

            def item(card, kind):
                return card.locator('[data-kind="' + kind + '"]')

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
                return page.evaluate("""() => [...document.querySelectorAll('#influence-desk *')]
                    .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
                    .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
                    .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""")

            def audit(page, card, stage, kind, history):
                """Every history of the card is opened from the keyboard; the card and the item named are checked at each size."""
                selector = '#influence-list article[data-id="' + card.get_attribute("data-id") + '"]'
                summaries = card.locator("summary")
                for n in range(summaries.count()):
                    if not summaries.nth(n).evaluate("el => el.closest('details').open"):
                        summaries.nth(n).focus()
                        summaries.nth(n).press("Enter")
                block = item(card, kind)
                for width, height in ((1440, 900), (820, 1000), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    block.locator("summary").focus()
                    expect(block.locator("summary")).to_be_focused()
                    card.scroll_into_view_if_needed()
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        settled(page, stage)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page))
                        assert card.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
                        assert block.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
                        report = contrast(page, selector, f"{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                                         "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                                         "reflow": True})
                        card.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")
                assert block.locator("ol li").all_inner_texts() == history

            def confirm(page, block, number):
                box = block.get_by_role("checkbox")
                box.focus()
                box.press("Space")
                expect(box).to_be_checked()
                button = block.get_by_role("button", name="Duyệt bản " + str(number))
                expect(button).to_be_enabled()
                return button

            # 1. A staff member writes a brief for one client and one brand; it has no item yet and cannot be handed over.
            worker = open_desk(editor)
            desk = worker.locator("#influence-desk")
            expect(desk.locator("#influence-list article")).to_have_count(1)
            desk.locator("#influence-new summary").click()
            form = desk.locator("#influence-form")
            form.get_by_label("Khách hàng").select_option(client_id)
            brand = form.get_by_label("Thương hiệu")
            assert brand.locator("option").count() == 3, brand.locator("option").all_inner_texts()
            brand.select_option(label="Brand A 0")
            brand_id = brand.input_value()
            form.get_by_label("Tiêu đề").fill(TITLE)
            started = monotonic()
            form.get_by_role("button", name="Lập brief").press("Enter")
            card = brief(worker)
            expect(card).to_have_count(1)
            timing["steps"]["write_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card).to_contain_text("Trạng thái: Bản nháp")
            expect(card).to_contain_text("Thương hiệu: Brand A 0")
            expect(card).to_contain_text("Chưa có mục nào.")
            expect(card.get_by_role("button", name="Bàn giao brief")).to_be_disabled()
            expect(card.get_by_role("heading", name=TITLE)).to_be_focused()
            expect(worker.locator("#influence-notice")).to_have_text("Đã lập brief: " + TITLE)

            # 2. The same staff member adds a claim, image rights and a statement: each is its first revision and waits for the client.
            for n, (name, content) in enumerate(ITEMS, start=1):
                local = card.locator("form.influence-add")
                local.get_by_label("Loại mục").select_option(label=name)
                local.get_by_label("Nội dung mục mới").fill(content)
                started = monotonic()
                local.get_by_role("button", name="Thêm mục").press("Enter")
                expect(card.locator(".influence-item")).to_have_count(n)
                timing["steps"]["add_to_list_ms_" + str(n)] = round((monotonic() - started) * 1000)
                expect(card.get_by_role("button", name="Thêm mục")).to_be_focused()
                expect(worker.locator("#influence-notice")).to_have_text("Đã thêm mục: " + name)
            # A staff member approves nothing from this page.
            expect(card.get_by_role("checkbox")).to_have_count(0)
            assert [block.get_attribute("data-kind") for block in card.locator(".influence-item").all()] == ["claim", "image", "statement"]
            expect(card).to_contain_text("Còn 3 mục chờ duyệt ở bản hiện tại.")
            expect(card.get_by_role("button", name="Bàn giao brief")).to_be_disabled()
            # The digest the client will approve by is on the page, in full.
            digest_length = card.evaluate("el => (el.textContent.match(/[0-9a-f]{64}/) || [''])[0].length")
            assert digest_length == 64, digest_length
            # The reminder about the advertising notice stands at the statement only.
            expect(card.locator(".influence-ad-notice")).to_have_count(1)
            expect(item(card, "statement").locator(".influence-ad-notice")).to_contain_text("Lời nhắc, không phải kết luận pháp lý")
            audit(worker, card, "written", "image", ["Bản 1 · Bản hiện tại · chưa duyệt · " + FIRST])
            worker.close()

            # 3. The contact reads the first revisions and keeps the page open.
            reader = open_desk(alice)
            expect(reader.locator("#influence-list article")).to_have_count(1)
            expect(reader.locator("#influence-list")).not_to_contain_text(FOREIGN)
            expect(reader.locator("#influence-new")).to_be_hidden()
            card = brief(reader)
            expect(card.get_by_role("button", name="Lập bản mới")).to_have_count(0)
            expect(card.get_by_role("button", name="Thêm mục")).to_have_count(0)
            expect(card.get_by_role("button", name="Bàn giao brief")).to_have_count(0)
            expect(card.get_by_role("checkbox")).to_have_count(3)
            assert item(card, "image").get_by_role("button", name="Duyệt bản 1").count() == 1

            # 4. The contact approves the claim from the page they still have open.
            card = brief(reader)
            started = monotonic()
            confirm(reader, item(card, "claim"), 1).press("Enter")
            claim = item(card, "claim")
            expect(claim).to_contain_text("Đã duyệt bởi " + alice["id"][:8])
            timing["steps"]["approve_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(claim.get_by_role("heading")).to_be_focused()
            expect(claim.get_by_role("checkbox")).to_have_count(0)
            expect(reader.locator("#influence-notice")).to_have_text("Đã duyệt bản 1 của mục Claim")
            expect(card).to_contain_text("Còn 2 mục chờ duyệt ở bản hiện tại.")
            # The screen the contact approves from: the text of the current revision, its digest, the box and the button.
            audit(reader, card, "pending", "claim", ["Bản 1 · Bản hiện tại · đã duyệt bởi " + alice["id"][:8] + " · " + CLAIM])

            # 5. The owner changes the image rights: a second revision, and the first one is superseded. A revision that changes
            #    nothing is refused and what was typed stays.
            manager = open_desk(owner)
            card = brief(manager)
            rights = item(card, "image")
            rights.get_by_role("button", name="Lập bản mới").press("Enter")
            expect(manager.locator("#influence-notice")).to_contain_text("changes nothing")
            expect(rights.get_by_role("button", name="Lập bản mới")).to_be_enabled()
            expect(rights).to_contain_text("Bản hiện tại: 1")
            rights.get_by_label("Nội dung của bản mới").fill(SECOND)
            started = monotonic()
            rights.get_by_role("button", name="Lập bản mới").press("Enter")
            expect(rights).to_contain_text("Bản hiện tại: 2")
            timing["steps"]["revise_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(rights.get_by_role("button", name="Lập bản mới")).to_be_focused()
            expect(manager.locator("#influence-notice")).to_have_text("Đã lập bản 2 của mục Quyền hình ảnh")
            audit(manager, card, "revised", "image", ["Bản 1 · Đã bị thay · chưa duyệt · " + FIRST, "Bản 2 · Bản hiện tại · chưa duyệt · " + SECOND])
            manager.close()

            # 6. The contact approves the image rights they still see, the first revision: refused, and the page shows the second.
            card = brief(reader)
            rights = item(card, "image")
            expect(rights).to_contain_text(FIRST)
            stale = confirm(reader, rights, 1)
            started = monotonic()
            stale.press("Enter")
            expect(reader.locator("#influence-notice")).to_contain_text("changed")
            expect(rights).to_contain_text("Bản hiện tại: 2")
            timing["steps"]["stale_approve_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(rights.get_by_role("button", name="Duyệt bản 2")).to_be_visible()
            expect(rights.get_by_role("heading")).to_be_focused()
            expect(rights.get_by_role("checkbox")).not_to_be_checked()

            # 7. The contact reads the second revision and approves it, then the statement: every item is approved.
            confirm(reader, rights, 2).press("Enter")
            expect(rights).to_contain_text("Đã duyệt bởi " + alice["id"][:8])
            expect(reader.locator("#influence-notice")).to_have_text("Đã duyệt bản 2 của mục Quyền hình ảnh")
            # The approver reads the reminder the writer read, and can approve all the same.
            expect(item(card, "statement").locator(".influence-ad-notice")).to_contain_text("ngay trước và trong khi quảng cáo không?")
            confirm(reader, item(card, "statement"), 1).press("Enter")
            expect(card).to_contain_text("Mọi mục đều đã được duyệt ở bản hiện tại.")
            expect(card.get_by_role("checkbox")).to_have_count(0)
            reader.close()

            # 8. The owner reads the brief again and hands it over from the keyboard: it takes no item, revision or approval now.
            manager = open_desk(owner)
            card = brief(manager)
            hand = card.get_by_role("button", name="Bàn giao brief")
            expect(hand).to_be_enabled()
            started = monotonic()
            hand.press("Enter")
            expect(card).to_contain_text("Trạng thái: Đã bàn giao")
            timing["steps"]["handover_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card).to_contain_text("bởi " + owner["id"][:8])
            expect(card.get_by_role("button")).to_have_count(0)
            expect(card.get_by_role("heading", name=TITLE)).to_be_focused()
            expect(manager.locator("#influence-notice")).to_have_text("Đã bàn giao brief: " + TITLE)
            audit(manager, card, "handed", "image", ["Bản 1 · Đã bị thay · chưa duyệt · " + FIRST, "Bản 2 · Bản hiện tại · đã duyệt bởi " + alice["id"][:8] + " · " + SECOND])
            manager.close()

            # 9. The contact reads the handed-over brief: every item approved, both revisions readable, nothing left to approve.
            reader = open_desk(alice)
            card = brief(reader)
            expect(card).to_contain_text("Trạng thái: Đã bàn giao")
            expect(card.get_by_role("checkbox")).to_have_count(0)
            expect(card.get_by_role("button")).to_have_count(0)
            headings = card.locator(".influence-item h4").all_inner_texts()
            assert [h.split(" · ")[:2] for h in headings] == [["Claim", "Bản hiện tại: 1"], ["Quyền hình ảnh", "Bản hiện tại: 2"], ["Phát ngôn", "Bản hiện tại: 1"]], headings
            assert all(" · Đã duyệt bởi " + alice["id"][:8] + " lúc " in h for h in headings), headings
            expect(card).to_contain_text(FIRST)
            expect(card).to_contain_text(SECOND)
            reader.close()

            # 10. The contact of the other client reads that client's brief only.
            stranger = open_desk(bob)
            expect(stranger.locator("#influence-list article")).to_have_count(1)
            expect(stranger.locator("#influence-list")).not_to_contain_text(TITLE)
            expect(stranger.locator("#influence-list")).to_contain_text(FOREIGN)
            expect(stranger.locator("#influence-new")).to_be_hidden()
            timing["browser"] = browser.version
            stranger.close()
        finally:
            browser.close()
    listed = api.get(base + PATH, headers=owner["headers"])
    assert listed.status_code == 200
    mine = next(x for x in listed.json() if x["title"] == TITLE)
    assert mine["client_id"] == client_id and mine["brand_id"] == brand_id and mine["author_id"] == editor["id"]
    assert mine["status"] == "handed_over" and mine["handed_over_by"] == owner["id"] and mine["handed_over_at"]
    assert mine["ready"] is False and mine["waiting"] == {"claim": 0, "image": 0, "statement": 0}
    assert [i["kind"] for i in mine["items"]] == ["claim", "image", "statement"] and [i["approved"] for i in mine["items"]] == [True, True, True]
    rights = mine["items"][1]
    assert rights["current_revision"] == 2 and [r["state"] for r in rights["revisions"]] == ["superseded", "current"]
    assert [r["approved_by"] for r in rights["revisions"]] == [None, alice["id"]]
    assert sorted(x["title"] for x in listed.json()) == sorted([TITLE, FOREIGN])
    assert [x["title"] for x in api.get(base + PATH, headers=bob["headers"]).json()] == [FOREIGN]
    assert [x["title"] for x in api.get(base + PATH, headers=alice["headers"]).json()] == [TITLE]
    (out / "browser-observations.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8", newline="\n")
