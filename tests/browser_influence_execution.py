"""AD-60, part one: the execution panel of a handed-over communication brief, walked in Chromium by the staff member who researches
its prospects and by the client contact who decides on what they read.

Staff add a prospect on the research list from the page and move it to the shortlist. The contact decides by naming the version and
the digest shown next to the prospect; when staff edit the prospect after the contact read it, the decision the contact still holds
is refused and the list is read again before the next try. A rejection says why and stops counting once the content is edited. Staff
record what happened outside only on a shortlisted prospect the client approved at its current content. Every step is reached from
the keyboard. The contact of another client reads neither the brief nor its prospects; a staff member is offered no decision form and
the contact no form to add a prospect. A prospect card is checked at 1440 px, 820 px and 390 px, light and dark."""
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
TITLE = "Autumn serum launch with three creators"
ITEM = "The creators may show the serum bottle in three frames"
NAME, SECOND = "Lan Anh", "Minh Quân"
FEE, OTHER_FEE = "20 triệu", "25 triệu"
PROSPECT = {"kind": "kol", "name": NAME, "outlet": "TikTok @lananh", "topic": "Quy trình chăm sóc da", "region": "Hồ Chí Minh", "language": "Tiếng Việt",
            "audience": "Nữ từ 18 đến 30 tuổi", "fee": FEE, "source_note": "Danh sách KOL của phòng mua truyền thông", "fit_reason": "Đã làm việc với ngành mỹ phẩm hai lần"}
OTHER = {"kind": "media", "name": SECOND, "outlet": "Beauty Weekly", "topic": "Bộ sưu tập mùa thu", "region": "Toàn quốc", "language": "Tiếng Việt",
         "audience": "Độc giả làm đẹp", "fee": "15 triệu", "source_note": "Báo gửi báo giá qua thư", "fit_reason": "Phù hợp với nhóm đọc mục mỹ phẩm"}
REASON = "Phí cao hơn ngân sách đã duyệt của khách"
LABELS = {"kind": "Loại ứng viên", "name": "Tên ứng viên", "outlet": "Kênh hoặc báo", "topic": "Chủ đề", "region": "Khu vực", "language": "Ngôn ngữ",
          "audience": "Khách quan tâm", "fee": "Phí như đã biết", "source_note": "Ghi chú nguồn", "fit_reason": "Lý do phù hợp"}


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_research_prospects_and_the_client_decides_on_what_they_read_through_the_page(api, agency, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    # A brief handed over before the page opens: one item, approved by the client at its only revision.
    brief = create(api, base + PATH, owner, {"request_key": uuid4().hex, "client_id": next(iter(a["clients"])), "title": TITLE})
    place = base + PATH + "/" + brief["id"]
    create(api, place + "/items", owner, {"kind": "claim", "content": ITEM})
    item = api.get(place, headers=owner["headers"]).json()["items"][0]
    current = next(r for r in item["revisions"] if r["state"] == "current")
    create(api, place + "/items/" + item["id"] + "/approvals", alice, {"revision": current["revision"], "digest": current["digest"]})
    assert api.post(place + "/handover", headers=owner["headers"]).status_code == 200
    out = Path(os.getenv("AMC_INFLUENCE_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    problems = []  # every uncaught error of a page of the journey; none is allowed
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def open_desk(actor):
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.on("pageerror", lambda error: problems.append(str(error)))
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/influence")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_role("button").click()
                expect(page.locator("#influence-title")).to_be_visible()
                return page

            def card_of(page):
                return page.locator("#influence-list article").filter(has_text=TITLE)

            def panel(page):
                return card_of(page).locator(".influence-run")

            def named(page, name):
                return card_of(page).locator(".influence-prospect").filter(has_text=name)

            def open_panel(page):
                summary = panel(page).locator("summary")
                summary.focus()
                summary.press("Enter")
                expect(panel(page)).to_have_attribute("open", "")

            def settled(page, stage):
                # Under reduced motion a style read before a transition ends still shows the theme that was just left.
                try:
                    page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
                except Error:
                    left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map(a => ({name: a.animationName || a.transitionProperty,
                        state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
                        time: String(a.currentTime)}))""")
                    raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None

            def sideways(page, selector):
                """What lies beyond the right edge of the viewport, widest first (named in the failure of the reflow check)."""
                return page.evaluate("""selector => [...document.querySelectorAll(selector)]
                    .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
                    .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
                    .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""", selector)

            def audit(page, block, stage):
                """Every history of the prospect is opened from the keyboard; the card is checked at each size, light and dark."""
                selector = '#influence-list .influence-prospect[data-id="' + block.get_attribute("data-id") + '"]'
                summaries = block.locator("summary")
                for n in range(summaries.count()):
                    if not summaries.nth(n).evaluate("el => el.closest('details').open"):
                        summaries.nth(n).focus()
                        summaries.nth(n).press("Enter")
                heading = block.locator("h5")
                for width, height in ((1440, 900), (820, 1000), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    heading.focus()
                    expect(heading).to_be_focused()
                    block.scroll_into_view_if_needed()
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        settled(page, stage)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page, "#influence-desk *"))
                        for part in (panel(page).locator(".influence-run-body"), block):
                            assert part.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page, "#influence-desk *"))
                        report = contrast(page, selector, f"{stage}-{width}-{mode}")
                        assert not report["failed"] and not report["unresolved"], report
                        assert not no_motion(page)
                        readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                                         "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0, "reflow": True})
                        block.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")

            def confirm(page, block):
                box = block.locator("form.influence-decide").get_by_role("checkbox")
                box.focus()
                box.press("Space")
                expect(box).to_be_checked()
                return block.get_by_role("button", name="Ghi quyết định")

            def fill(page, form, values):
                form.get_by_label("Loại ứng viên").select_option(label={"kol": "KOL", "koc": "KOC", "media": "Báo đài"}[values["kind"]])
                for field, label in LABELS.items():
                    if field != "kind":
                        form.get_by_label(label).fill(values[field])

            # 1. A staff member opens the execution panel of the handed-over brief from the keyboard and adds a prospect.
            worker = open_desk(editor)
            card = card_of(worker)
            expect(card.locator(".influence-run > summary")).to_have_text("Pha thực thi · Ứng viên")
            open_panel(worker)
            expect(panel(worker).locator(".influence-prospect")).to_have_count(0)
            expect(panel(worker)).to_contain_text("Chưa có ứng viên nào.")
            form = card.locator("form.influence-prospect-add")
            fill(worker, form, PROSPECT)
            started = monotonic()
            form.get_by_role("button", name="Thêm ứng viên").press("Enter")
            first = named(worker, NAME)
            expect(first).to_have_count(1)
            timing["steps"]["add_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(first.locator("h5")).to_have_text(NAME + " · KOL · Danh sách nghiên cứu")
            expect(first).to_contain_text("Phiên bản: 1 · Mã nội dung (digest): ")
            assert first.evaluate("el => (el.textContent.match(/[0-9a-f]{64}/) || [''])[0].length") == 64
            expect(first).to_contain_text("Quyết định của khách: chưa có quyết định nào tính cho nội dung hiện tại")
            expect(first).to_contain_text("Kết quả ngoài hệ thống: chưa ghi")
            expect(first).to_contain_text("Ghi nhận lúc ")
            expect(first.get_by_role("button", name="Thêm vào danh sách chọn")).to_be_enabled()
            expect(first.get_by_role("button", name="Ghi đã liên hệ")).to_have_count(0)
            # A staff member decides nothing here and cannot record an outcome on the research list.
            expect(card.locator("form.influence-decide")).to_have_count(0)
            expect(worker.locator("#influence-notice")).to_have_text("Đã thêm ứng viên: " + NAME)
            expect(form.get_by_role("button", name="Thêm ứng viên")).to_be_focused()
            expect(form.get_by_label("Tên ứng viên")).to_have_value("")
            # An edit that changes nothing is refused, and what was typed stays.
            first.locator(".influence-prospect-edit summary").press("Enter")
            edit = first.locator("form.influence-edit")
            edit.get_by_role("button", name="Lưu nội dung đã sửa").press("Enter")
            expect(worker.locator("#influence-notice")).to_contain_text("changes nothing")
            expect(edit.get_by_role("button", name="Lưu nội dung đã sửa")).to_be_enabled()
            expect(edit.get_by_label("Phí như đã biết")).to_have_value(FEE)
            first.locator(".influence-prospect-edit summary").press("Enter")
            audit(worker, first, "researched")

            # 2. The staff member moves the prospect to the shortlist.
            started = monotonic()
            first.get_by_role("button", name="Thêm vào danh sách chọn").press("Enter")
            expect(first.locator("h5")).to_have_text(NAME + " · KOL · Danh sách chọn")
            timing["steps"]["shortlist_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(first).to_contain_text("Phiên bản: 2 ·")
            # The action that moved the list is gone, so the focus returns to the heading of the prospect.
            expect(first.locator("h5")).to_be_focused()
            expect(worker.locator("#influence-notice")).to_have_text("Đã chuyển ứng viên " + NAME + " sang Danh sách chọn")
            worker.close()

            # 3. The contact reads the shortlisted prospect and confirms the version and the digest shown next to it; they are
            #    offered no form to add or edit a prospect.
            reader = open_desk(alice)
            card = card_of(reader)
            open_panel(reader)
            first = named(reader, NAME)
            expect(first).to_contain_text("Phiên bản: 2 ·")
            expect(card.locator("form.influence-prospect-add")).to_have_count(0)
            expect(first.locator(".influence-prospect-edit")).to_have_count(0)
            held = confirm(reader, first)
            expect(held).to_be_enabled()

            # 4. The staff member edits the prospect meanwhile: a third version.
            worker = open_desk(editor)
            open_panel(worker)
            mine = named(worker, NAME)
            mine.locator(".influence-prospect-edit summary").press("Enter")
            edit = mine.locator("form.influence-edit")
            edit.get_by_label("Phí như đã biết").fill(OTHER_FEE)
            edit.get_by_role("button", name="Lưu nội dung đã sửa").press("Enter")
            expect(mine).to_contain_text("Phiên bản: 3 ·")
            expect(mine.locator("h5")).to_be_focused()
            expect(worker.locator("#influence-notice")).to_have_text("Đã lưu phiên bản 3 của ứng viên: " + NAME)
            worker.close()

            # 5. The contact decides on the second version they still hold: refused, and the page shows the third before the next try.
            first = named(reader, NAME)
            started = monotonic()
            held.press("Enter")
            expect(reader.locator("#influence-notice")).to_contain_text("changed")
            assert not problems, problems
            expect(first).to_contain_text("Phiên bản: 3 ·")
            timing["steps"]["stale_decide_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(first.locator("form.influence-decide").get_by_role("checkbox")).not_to_be_checked()
            expect(first.get_by_role("button", name="Ghi quyết định")).to_be_focused()
            expect(first).to_contain_text("Phí như đã biết: " + OTHER_FEE)
            started = monotonic()
            confirm(reader, first).press("Enter")
            expect(first).to_contain_text("Quyết định của khách: Chấp thuận bởi " + alice["id"][:8] + " lúc ")
            expect(reader.locator("#influence-notice")).to_have_text("Đã ghi quyết định: Chấp thuận phiên bản 3 của ứng viên " + NAME)
            timing["steps"]["decide_to_list_ms"] = round((monotonic() - started) * 1000)
            audit(reader, first, "approved")
            assert first.locator("ol li").all_inner_texts()[0].startswith("Quyết định 1 · Chấp thuận · trên phiên bản 3 · còn tính · bởi " + alice["id"][:8] + " lúc ")

            # 6. A second prospect is shortlisted by the API; the contact rejects it from the page and has to say why.
            made = create(api, place + "/prospects", editor, {"request_key": uuid4().hex, **OTHER})
            listed = api.put(place + "/prospects/" + made["id"] + "/status", headers=editor["headers"], json={"status": "shortlisted", "expected_version": 1})
            assert listed.status_code == 200, listed.text
            reader.reload()
            login = reader.locator("#login-form")
            login.get_by_label("Email").fill(alice["email"])
            login.get_by_label("Mật khẩu").fill(alice["password"])
            login.get_by_role("button").click()
            expect(reader.locator("#influence-title")).to_be_visible()
            card = card_of(reader)
            expect(card).to_have_count(1)
            open_panel(reader)
            second = named(reader, SECOND)
            expect(second).to_contain_text("Phiên bản: 2 ·")
            form = second.locator("form.influence-decide")
            form.get_by_label("Quyết định").select_option(label="Từ chối")
            assert form.get_by_label("Lý do từ chối").evaluate("el => el.required") is True
            form.get_by_label("Lý do từ chối").fill(REASON)
            confirm(reader, second).press("Enter")
            expect(second).to_contain_text("Quyết định của khách: Từ chối bởi " + alice["id"][:8] + " lúc ")
            reader.close()

            # 7. Staff record what happened outside on the approved prospect only: contacted, then agreed; the content is then fixed.
            worker = open_desk(editor)
            open_panel(worker)
            first, second = named(worker, NAME), named(worker, SECOND)
            expect(second.get_by_role("button", name="Ghi đã liên hệ")).to_have_count(0)
            started = monotonic()
            first.get_by_role("button", name="Ghi đã liên hệ").press("Enter")
            expect(first).to_contain_text("Kết quả ngoài hệ thống: Đã liên hệ lúc ")
            timing["steps"]["contacted_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(first).to_contain_text("bởi " + editor["id"][:8])
            expect(first).to_contain_text("Phiên bản: 4 ·")
            expect(first.get_by_role("button", name="Ghi đã liên hệ")).to_have_count(0)
            first.get_by_role("button", name="Ghi đã thỏa thuận").press("Enter")
            expect(first).to_contain_text("Kết quả ngoài hệ thống: Đã thỏa thuận lúc ")
            expect(first).to_contain_text("Phiên bản: 5 ·")
            expect(first.get_by_role("button")).to_have_count(0)
            expect(first.locator(".influence-prospect-edit")).to_have_count(0)
            expect(first.locator("h5")).to_be_focused()
            # An edit of the rejected prospect makes the rejection stop counting.
            second.locator(".influence-prospect-edit summary").press("Enter")
            second.locator("form.influence-edit").get_by_label("Phí như đã biết").fill("12 triệu")
            second.locator("form.influence-edit").get_by_role("button", name="Lưu nội dung đã sửa").press("Enter")
            expect(second).to_contain_text("Phiên bản: 3 ·")
            expect(second).to_contain_text("Quyết định của khách: chưa có quyết định nào tính cho nội dung hiện tại")
            audit(worker, second, "edited")
            history = second.locator("ol li").all_inner_texts()
            assert len(history) == 1 and history[0].startswith("Quyết định 1 · Từ chối · trên phiên bản 2 · không còn tính · lý do: " + REASON), history
            audit(worker, first, "agreed")
            worker.close()

            # 8. The contact of the other client reads neither the brief nor its prospects.
            stranger = open_desk(bob)
            expect(stranger.locator("#influence-list article")).to_have_count(0)
            expect(stranger.locator("#influence-list")).not_to_contain_text(TITLE)
            expect(stranger.locator(".influence-run")).to_have_count(0)
            timing["browser"] = browser.version
            stranger.close()
            assert not problems, problems
        finally:
            browser.close()
    listed = api.get(place + "/prospects", headers=owner["headers"])
    assert listed.status_code == 200
    mine = {x["name"]: x for x in listed.json()}
    assert sorted(mine) == sorted([NAME, SECOND])
    first, second = mine[NAME], mine[SECOND]
    assert (first["status"], first["version"], first["outcome"], first["fee"]) == ("shortlisted", 5, "agreed", OTHER_FEE)
    assert first["approval"]["state"] == "approved" and first["approval"]["by"] == alice["id"] and first["approval"]["at"]
    assert [(d["decision"], d["version"], d["counts"]) for d in first["decisions"]] == [("approved", 3, True)]
    assert (first["outcome_by"], first["author_id"]) == (editor["id"], editor["id"])
    assert (second["status"], second["version"], second["outcome"], second["approval"]) == ("shortlisted", 3, None, None)
    assert [(d["decision"], d["version"], d["counts"], d["reason"]) for d in second["decisions"]] == [("rejected", 2, False, REASON)]
    (out / "browser-observations.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8", newline="\n")
