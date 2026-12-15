"""AD-60, part one: the execution panel of a handed-over communication brief, walked in Chromium by the staff member who researches
its prospects and by the client contact who decides on what they read.

Staff add a prospect on the research list from the page and move it to the shortlist. The contact decides by naming the version and
the digest shown next to the prospect; when staff edit the prospect after the contact read it, the decision the contact still holds
is refused and the list is read again before the next try. A rejection says why and stops counting once the content is edited. Staff
record what happened outside only on a shortlisted prospect the client approved at its current content. Every step is reached from
the keyboard. The contact of another client reads neither the brief nor its prospects; a staff member is offered no decision form and
the contact no form to add a prospect. A prospect card is checked at 1440 px, 820 px and 390 px, light and dark.

Second journey, drafts: a staff member adds a draft, the rule-based check names the quote and the figure the approved wording does
not hold, a new revision made from the digest read makes the earlier check stop counting, the mark «đã kiểm» is offered only when
the current revision is within scope and stops counting when the revision changes, a revision sent from a digest that moved on is
refused and the draft read again. The client contact reads the draft and the result of its check and is offered no form.
The helpers of both journeys are one function.

Third journey, agreement lines: a staff member adds a line on a prospect from the page and makes new revisions from the digest read; the
client contact approves by the revision and digest shown next to the line, an approval of a revision that moved on is refused and the line
read again; staff send the contract out and record it signed only after the client approved the current revision; a signed line takes no
new revision and offers no button.

The helpers of the journeys are one function."""
import hashlib
import json
import os
import re
from pathlib import Path
from time import monotonic
from types import SimpleNamespace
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
DRAFT_BRIEF = "Autumn serum launch, outreach to creators"
DRAFT_TITLE = "Thư ngỏ tới người tạo nội dung"
# One draft says a quote and a figure the approved wording does not hold; the other repeats none.
OUTSIDE = "Chúng tôi muốn cộng tác vì «sản phẩm bán chạy nhất thị trường» và 37% khách hàng quay lại."
WITHIN = "Chúng tôi muốn cộng tác vì người tạo nội dung có thể cho thấy lọ serum trong ba khung hình."
LINE_BRIEF = "Autumn serum launch, agreement lines"
# An agreement line names the consent form and the digest of the copy the client was shown, and a fee written in digits.
FORM = "Consent to use the creator's video in paid media"
DIGEST = "ab" * 32
LINE_FEE, LINE_FEE2, LINE_FEE3 = "20000000", "18000000", "15000000"
UNIT = "một bài đăng"
LABELS = {"kind": "Loại ứng viên", "name": "Tên ứng viên", "outlet": "Kênh hoặc báo", "topic": "Chủ đề", "region": "Khu vực", "language": "Ngôn ngữ",
          "audience": "Khách quan tâm", "fee": "Phí như đã biết", "source_note": "Ghi chú nguồn", "fit_reason": "Lý do phù hợp"}


def tools(browser, origin, problems, out, readings, title, tenant):
    """What both journeys of the execution panel use: a page signed in as one actor, the card of the brief and its panel, the audit of a
    block at three sizes in light and dark, and the small steps done from the keyboard.
    """
    def open_desk(actor):
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("pageerror", lambda error: problems.append(str(error)))
        page.goto(origin + "/?workspace=" + tenant + "#/influence")
        login = page.locator("#login-form")
        login.get_by_label("Email").fill(actor["email"])
        login.get_by_label("Mật khẩu").fill(actor["password"])
        login.get_by_role("button").click()
        expect(page.locator("#influence-title")).to_be_visible()
        return page

    def card_of(page):
        return page.locator("#influence-list article").filter(has_text=title)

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
        selector = '#influence-list article[data-id="' + block.get_attribute("data-id") + '"]'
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
    return SimpleNamespace(open_desk=open_desk, card_of=card_of, panel=panel, named=named, open_panel=open_panel, settled=settled, sideways=sideways,
                         audit=audit, confirm=confirm, fill=fill)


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
            journey = tools(browser, origin, problems, out, readings, TITLE, owner["tenant"])
            open_desk, card_of, panel, named, open_panel, audit, confirm, fill = (
                journey.open_desk, journey.card_of, journey.panel, journey.named, journey.open_panel, journey.audit,
                journey.confirm, journey.fill)

            # 1. A staff member opens the execution panel of the handed-over brief from the keyboard and adds a prospect.
            worker = open_desk(editor)
            card = card_of(worker)
            expect(card.locator(".influence-run > summary")).to_have_text("Pha thực thi")
            open_panel(worker)
            expect(panel(worker).locator(".influence-prospect")).to_have_count(0)
            expect(panel(worker)).to_contain_text("Chưa có ứng viên nào.")
            expect(card.locator(".influence-part > h3")).to_have_text(["Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận", "Việc của sự kiện", "Đo lường kết quả"])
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


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_write_drafts_and_the_check_stays_with_the_revision_it_read(api, agency, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    # A brief handed over before the page opens: one item, approved by the client at its only revision. Its wording is what every
    # quote and every figure of a draft is checked against.
    brief = create(api, base + PATH, owner, {"request_key": uuid4().hex, "client_id": next(iter(a["clients"])), "title": DRAFT_BRIEF})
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
            journey = tools(browser, origin, problems, out, readings, DRAFT_BRIEF, owner["tenant"])
            open_desk, audit = journey.open_desk, journey.audit

            def draft(page):
                return journey.card_of(page).locator(".influence-draft")

            def history(block):
                return [line.split(" · bởi ")[0] for line in block.locator(".influence-draft-checks ol li").all_text_contents()]

            def reveal(block, selector):
                """Open a closed part of a block from the keyboard; one that the audit left open stays open."""
                if not block.locator(selector).evaluate("el => el.open"):
                    block.locator(selector + " summary").focus()
                    block.locator(selector + " summary").press("Enter")
                expect(block.locator(selector)).to_have_attribute("open", "")

            # 1. A staff member adds a draft from the page: its first revision, with the digest that a check will name.
            worker = open_desk(editor)
            journey.open_panel(worker)
            expect(draft(worker)).to_have_count(0)
            expect(journey.card_of(worker).locator(".influence-run")).to_contain_text("Chưa có bản thảo nào.")
            form = journey.card_of(worker).locator("form.influence-draft-add")
            form.get_by_label("Loại bản thảo").select_option(label="Thư ngỏ")
            form.get_by_label("Tiêu đề").fill(DRAFT_TITLE)
            form.get_by_label("Nội dung").fill(OUTSIDE)
            started = monotonic()
            form.get_by_role("button", name="Thêm bản thảo").press("Enter")
            first = draft(worker)
            expect(first).to_have_count(1)
            timing["steps"]["add_draft_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(first.locator("h5")).to_have_text(DRAFT_TITLE + " · Thư ngỏ")
            expect(first).to_contain_text("Phiên bản: 1 · Mã nội dung (digest): ")
            assert re.search(r"[0-9a-f]{64}", first.inner_text()), first.inner_text()
            expect(first.locator(".influence-draft-content")).to_have_text(OUTSIDE)
            expect(first).to_contain_text("Kiểm phạm vi: chưa kiểm ở phiên bản hiện tại")
            expect(first).to_contain_text("Đã kiểm: chưa đánh dấu ở phiên bản hiện tại")
            expect(first.get_by_role("button", name="Đánh dấu đã kiểm")).to_have_count(0)
            expect(journey.card_of(worker).locator(".influence-run > summary")).to_have_text("Pha thực thi")
            expect(journey.card_of(worker).locator(".influence-part > h3")).to_have_text(["Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận", "Việc của sự kiện", "Đo lường kết quả"])
            expect(worker.locator("#influence-notice")).to_have_text("Đã thêm bản thảo: " + DRAFT_TITLE)
            expect(form.get_by_role("button", name="Thêm bản thảo")).to_be_focused()
            expect(form.get_by_label("Tiêu đề")).to_have_value("")

            # 2. The rule-based check names the quote and the figure that the approved wording does not hold; a draft outside
            #    scope cannot be marked as checked.
            started = monotonic()
            first.get_by_role("button", name="Kiểm phạm vi").press("Enter")
            expect(first).to_contain_text("Kiểm phạm vi: Ngoài phạm vi")
            timing["steps"]["scope_check_to_card_ms"] = round((monotonic() - started) * 1000)
            assert first.locator(".influence-findings li").all_inner_texts() == [
                "Trích dẫn «sản phẩm bán chạy nhất thị trường» không có trong nội dung khách đã duyệt",
                "Số liệu 37% không có trong nội dung khách đã duyệt"], first.inner_text()
            assert history(first) == ["Lần 1 · trên phiên bản 1 · Ngoài phạm vi · còn tính"], history(first)
            assert "bởi " + editor["id"][:8] + " lúc " in first.locator(".influence-draft-checks ol li").text_content()
            expect(first.get_by_role("button", name="Đánh dấu đã kiểm")).to_have_count(0)
            expect(first.get_by_role("button", name="Kiểm phạm vi")).to_be_focused()
            audit(worker, first, "draft-outside")

            # 3. A new revision made from the one the editor read: the check of the first revision no longer counts.
            reveal(first, ".influence-draft-revise")
            edit = first.locator("form.influence-redraft")
            edit.get_by_label("Nội dung mới").fill(WITHIN)
            edit.get_by_role("button", name="Lưu phiên bản 2").press("Enter")
            expect(first).to_contain_text("Phiên bản: 2 ·")
            expect(first.locator(".influence-draft-content").first).to_have_text(WITHIN)
            expect(first).to_contain_text("Kiểm phạm vi: chưa kiểm ở phiên bản hiện tại")
            assert history(first) == ["Lần 1 · trên phiên bản 1 · Ngoài phạm vi · không còn tính"], history(first)
            expect(first.locator(".influence-draft-checks summary")).to_have_text("Lịch sử kiểm (1)")
            expect(first.locator(".influence-versions summary")).to_have_text("Các phiên bản (2)")
            # The button that saved the revision is gone (the next one names another number), so the focus returns to the heading.
            expect(first.locator("h5")).to_be_focused()
            expect(worker.locator("#influence-notice")).to_have_text("Đã lưu phiên bản 2 của bản thảo: " + DRAFT_TITLE)
            expect(first.locator(".influence-draft-revise")).not_to_have_attribute("open", "")

            # 4. Checked again the revision is within scope, so the mark is offered; once marked, the line names the revision.
            first.get_by_role("button", name="Kiểm phạm vi").press("Enter")
            expect(first).to_contain_text("Kiểm phạm vi: Trong phạm vi")
            expect(first.locator(".influence-findings")).to_have_count(0)
            mark = first.get_by_role("button", name="Đánh dấu đã kiểm")
            expect(mark).to_be_enabled()
            mark.press("Enter")
            expect(first).to_contain_text("Đã kiểm: phiên bản 2 bởi " + editor["id"][:8] + " lúc ")
            expect(first.get_by_role("button", name="Đánh dấu đã kiểm")).to_have_count(0)
            expect(first.locator("h5")).to_be_focused()
            assert history(first) == ["Lần 2 · trên phiên bản 2 · Trong phạm vi · còn tính", "Lần 1 · trên phiên bản 1 · Ngoài phạm vi · không còn tính"], history(first)
            audit(worker, first, "draft-checked")

            # 5. A revision that repeats the current wording is refused, and what was typed stays.
            reveal(first, ".influence-draft-revise")
            edit = first.locator("form.influence-redraft")
            edit.get_by_label("Nội dung mới").fill(WITHIN)
            edit.get_by_role("button", name="Lưu phiên bản 3").press("Enter")
            expect(worker.locator("#influence-notice")).to_contain_text("changes nothing")
            expect(edit.get_by_role("button", name="Lưu phiên bản 3")).to_be_enabled()
            expect(edit.get_by_label("Nội dung mới")).to_have_value(WITHIN)
            expect(first).to_contain_text("Phiên bản: 2 ·")

            # 6. Another staff member adds the third revision meanwhile: the revision the page still holds is refused and the
            #    draft is read again; the mark named the second revision, so it no longer counts.
            digest = re.search(r"[0-9a-f]{64}", first.locator(".influence-draft-digest").inner_text()).group(0)
            create(api, place + "/drafts/" + first.get_attribute("data-id") + "/revisions", owner, {"base_revision": 2, "digest": digest, "content": OUTSIDE})
            edit.get_by_label("Nội dung mới").fill("Một lời ngỏ khác hẳn.")
            started = monotonic()
            edit.get_by_role("button", name="Lưu phiên bản 3").press("Enter")
            expect(worker.locator("#influence-notice")).to_contain_text("changed")
            expect(first).to_contain_text("Phiên bản: 3 ·")
            timing["steps"]["stale_revise_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(first).to_contain_text("Đã kiểm: chưa đánh dấu ở phiên bản hiện tại")
            expect(first.locator("h5")).to_be_focused()

            # 7. The third revision is outside scope again: a check says so, and no mark is offered for it.
            first.get_by_role("button", name="Kiểm phạm vi").press("Enter")
            expect(first).to_contain_text("Kiểm phạm vi: Ngoài phạm vi")
            expect(first.get_by_role("button", name="Đánh dấu đã kiểm")).to_have_count(0)
            assert history(first) == ["Lần 3 · trên phiên bản 3 · Ngoài phạm vi · còn tính", "Lần 2 · trên phiên bản 2 · Trong phạm vi · không còn tính",
                                      "Lần 1 · trên phiên bản 1 · Ngoài phạm vi · không còn tính"], history(first)
            worker.close()

            # 8. The contact reads the draft, its wording and the result of its check; no form and no action is offered.
            reader = open_desk(alice)
            journey.open_panel(reader)
            seen = draft(reader)
            expect(seen).to_contain_text("Phiên bản: 3 ·")
            expect(seen.locator(".influence-draft-content").first).to_have_text(OUTSIDE)
            expect(seen).to_contain_text("Kiểm phạm vi: Ngoài phạm vi")
            expect(seen).to_contain_text("Đã kiểm: chưa đánh dấu ở phiên bản hiện tại")
            expect(journey.card_of(reader).locator(".influence-run form")).to_have_count(0)
            expect(seen.get_by_role("button")).to_have_count(0)
            audit(reader, seen, "draft-read")
            reader.close()

            # 9. The contact of the other client reads neither the brief nor its drafts.
            stranger = open_desk(bob)
            expect(stranger.locator("#influence-list article")).to_have_count(0)
            expect(stranger.locator("#influence-list")).not_to_contain_text(DRAFT_BRIEF)
            timing["browser"] = browser.version
            stranger.close()
            assert not problems, problems
        finally:
            browser.close()
    listed = api.get(place + "/drafts", headers=owner["headers"])
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    one = listed.json()[0]
    assert (one["title"], one["kind"], one["current_revision"], one["scope"], one["checked"]) == (DRAFT_TITLE, "outreach", 3, "outside_scope", False)
    assert [(c["seq"], c["revision"], c["result"], c["counts"]) for c in one["checks"]] == [(1, 1, "outside_scope", False), (2, 2, "within_scope", False), (3, 3, "outside_scope", True)]
    assert [(r["revision"], r["state"], r["author_id"] == owner["id"]) for r in one["revisions"]] == [(1, "superseded", False), (2, "superseded", False), (3, "current", True)]
    (out / "browser-observations-drafts.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                          encoding="utf-8", newline="\n")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_record_an_agreement_line_and_the_client_approves_the_revision_they_read(api, agency, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    # A brief handed over before the page opens, and the prospect its agreement line stands on.
    brief = create(api, base + PATH, owner, {"request_key": uuid4().hex, "client_id": next(iter(a["clients"])), "title": LINE_BRIEF})
    place = base + PATH + "/" + brief["id"]
    create(api, place + "/items", owner, {"kind": "claim", "content": ITEM})
    item = api.get(place, headers=owner["headers"]).json()["items"][0]
    current = next(r for r in item["revisions"] if r["state"] == "current")
    create(api, place + "/items/" + item["id"] + "/approvals", alice, {"revision": current["revision"], "digest": current["digest"]})
    assert api.post(place + "/handover", headers=owner["headers"]).status_code == 200
    made = create(api, place + "/prospects", editor, {"request_key": uuid4().hex, **PROSPECT})
    out = Path(os.getenv("AMC_INFLUENCE_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    problems = []  # every uncaught error of a page of the journey; none is allowed
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            journey = tools(browser, origin, problems, out, readings, LINE_BRIEF, owner["tenant"])
            open_desk, audit = journey.open_desk, journey.audit

            def held(page):
                return journey.card_of(page).locator(".influence-agreement")

            def fill_line(form, fee):
                form.get_by_label("Mẫu đơn đồng ý").fill(FORM)
                form.get_by_label("Mã bản đơn đồng ý").fill(DIGEST)
                form.get_by_label("Phí").fill(fee)
                form.get_by_label("Đơn vị tiền").fill("VND")
                form.get_by_label("Đơn vị tính").fill(UNIT)

            def reveal(block, selector):
                """Open a closed part of a block from the keyboard; one that the audit left open stays open."""
                if not block.locator(selector).evaluate("el => el.open"):
                    block.locator(selector + " summary").focus()
                    block.locator(selector + " summary").press("Enter")
                expect(block.locator(selector)).to_have_attribute("open", "")

            def confirm(block):
                """The box that names the revision read is ticked from the keyboard; the button that sends the approval is returned."""
                box = block.locator("form.influence-agreement-approve").get_by_role("checkbox")
                box.focus()
                box.press("Space")
                expect(box).to_be_checked()
                return block.get_by_role("button", name="Ghi duyệt")

            def approvals(block):
                return [text.split(" · bởi ")[0] for text in block.locator(".influence-agreement-approvals ol li").all_text_contents()]

            # 1. A staff member adds an agreement line on a prospect from the page: its first revision, the contract drafted.
            worker = open_desk(editor)
            journey.open_panel(worker)
            expect(held(worker)).to_have_count(0)
            expect(journey.card_of(worker).locator(".influence-run")).to_contain_text("Chưa có dòng thỏa thuận nào.")
            expect(journey.card_of(worker).locator(".influence-part > h3")).to_have_text(["Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận", "Việc của sự kiện", "Đo lường kết quả"])
            form = journey.card_of(worker).locator("form.influence-agreement-add")
            form.get_by_label("Ứng viên").select_option(label=NAME + " · KOL")
            fill_line(form, LINE_FEE)
            started = monotonic()
            form.get_by_role("button", name="Thêm dòng thỏa thuận").press("Enter")
            first = held(worker)
            expect(first).to_have_count(1)
            timing["steps"]["add_line_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(first.locator("h5")).to_have_text("Dòng thỏa thuận · " + NAME)
            expect(first).to_contain_text("Phiên bản: 1 · Mã nội dung (digest): ")
            assert re.search(r"[0-9a-f]{64}", first.inner_text()), first.inner_text()
            expect(first).to_contain_text("Mẫu đơn đồng ý: " + FORM)
            expect(first).to_contain_text("Mã bản đơn đồng ý (digest): " + DIGEST)
            expect(first).to_contain_text("Phí: " + LINE_FEE + " VND · Đơn vị tính: " + UNIT)
            expect(first).to_contain_text("Hợp đồng: Đã soạn")
            expect(first).to_contain_text("Duyệt của khách: chưa có lần duyệt nào tính cho nội dung hiện tại")
            expect(first.get_by_role("button", name="Ghi đã gửi hợp đồng")).to_be_enabled()
            # A line that is still drafted is not offered as signed.
            expect(first.get_by_role("button", name="Ghi đã ký")).to_have_count(0)
            expect(worker.locator("#influence-notice")).to_have_text("Đã thêm dòng thỏa thuận với " + NAME)
            expect(form.get_by_role("button", name="Thêm dòng thỏa thuận")).to_be_focused()
            audit(worker, first, "agreement-drafted")

            # 2. A second revision from the revision and digest the editor read.
            reveal(first, ".influence-agreement-revise")
            edit = first.locator("form.influence-reline")
            edit.get_by_label("Phí").fill(LINE_FEE2)
            edit.get_by_role("button", name="Lưu phiên bản 2").press("Enter")
            expect(first).to_contain_text("Phiên bản: 2 ·")
            expect(first).to_contain_text("Phí: " + LINE_FEE2 + " VND")
            expect(first.locator("h5")).to_be_focused()
            worker.close()

            # 3. The contact confirms the revision and the digest shown next to the line and holds the form.
            reader = open_desk(alice)
            journey.open_panel(reader)
            seen = held(reader)
            expect(seen).to_contain_text("Phiên bản: 2 ·")
            button = confirm(seen)
            expect(button).to_be_enabled()

            # 4. Meanwhile staff make a third revision: the approval of the second is refused and the line is read again.
            worker = open_desk(editor)
            journey.open_panel(worker)
            mine = held(worker)
            reveal(mine, ".influence-agreement-revise")
            mine.locator("form.influence-reline").get_by_label("Phí").fill(LINE_FEE3)
            mine.locator("form.influence-reline").get_by_role("button", name="Lưu phiên bản 3").press("Enter")
            expect(mine).to_contain_text("Phiên bản: 3 ·")
            started = monotonic()
            button.press("Enter")
            expect(reader.locator("#influence-notice")).to_contain_text("changed")
            expect(seen).to_contain_text("Phiên bản: 3 ·")
            timing["steps"]["stale_approval_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(seen.locator("form.influence-agreement-approve").get_by_role("checkbox")).not_to_be_checked()
            expect(seen.get_by_role("button", name="Ghi duyệt")).to_be_focused()
            worker.close()

            # 5. The contact reads the third revision and approves it; the form goes and the history names the revision.
            started = monotonic()
            confirm(seen).press("Enter")
            expect(seen).to_contain_text("Duyệt của khách: Chấp thuận bởi " + alice["id"][:8] + " lúc ")
            timing["steps"]["approve_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(seen.locator("form.influence-agreement-approve")).to_have_count(0)
            expect(seen.locator(".influence-agreement-approvals summary")).to_have_text("Lịch sử duyệt (1)")
            assert approvals(seen) == ["Lần 1 · trên phiên bản 3 · còn tính"], approvals(seen)
            audit(reader, seen, "agreement-approved")
            reader.close()

            # 6. Staff send the contract out and then record it signed; a signed line takes no new revision and keeps no button.
            worker = open_desk(editor)
            journey.open_panel(worker)
            first = held(worker)
            first.get_by_role("button", name="Ghi đã gửi hợp đồng").press("Enter")
            expect(first).to_contain_text("Hợp đồng: Đã gửi ra ngoài")
            expect(first.get_by_role("button", name="Ghi đã ký")).to_be_enabled()
            first.get_by_role("button", name="Ghi đã ký").press("Enter")
            expect(first).to_contain_text("Hợp đồng: Đã ký")
            expect(first.get_by_role("button")).to_have_count(0)
            expect(first.locator(".influence-agreement-revise")).to_have_count(0)
            expect(first.locator("h5")).to_be_focused()
            audit(worker, first, "agreement-signed")
            worker.close()

            # 7. The contact reads the signed line after a reload and is offered no form and no button.
            reader = open_desk(alice)
            journey.open_panel(reader)
            seen = held(reader)
            expect(seen).to_contain_text("Hợp đồng: Đã ký")
            expect(seen.locator("form")).to_have_count(0)
            expect(seen.get_by_role("button")).to_have_count(0)
            reader.close()

            # 8. The contact of the other client reads neither the brief nor its agreement lines.
            stranger = open_desk(bob)
            expect(stranger.locator("#influence-list article")).to_have_count(0)
            expect(stranger.locator("#influence-list")).not_to_contain_text(LINE_BRIEF)
            timing["browser"] = browser.version
            stranger.close()
            assert not problems, problems
        finally:
            browser.close()
    listed = api.get(place + "/agreements", headers=owner["headers"])
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    one = listed.json()[0]
    assert (one["current_revision"], one["contract"], one["prospect_id"], one["author_id"]) == (3, "signed", made["id"], editor["id"])
    assert [(r["revision"], r["state"], r["fee_amount"]) for r in one["revisions"]] == [(1, "superseded", LINE_FEE), (2, "superseded", LINE_FEE2), (3, "current", LINE_FEE3)]
    assert [(x["revision"], x["counts"], x["by"] == alice["id"]) for x in one["approvals"]] == [(3, True, True)]
    assert one["approval"]["state"] == "approved"
    (out / "browser-observations-agreements.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                             encoding="utf-8", newline="\n")


# --- Part four of the page: event tasks ------------------------------------------------------------------------------------------------
WORK_BRIEF = "Autumn serum launch, event tasks"
WORK_TITLE, WORK_LATE = "Đặt lịch chụp hình sản phẩm", "Xác nhận địa điểm sự kiện"
WORK_DUE, WORK_PAST = "2026-12-20T09:30", "2020-01-01T09:30"  # written in the datetime-local control of the page


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_plan_event_tasks_and_finish_them_from_the_page(api, agency, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    mate = account(api, "Editor")
    invite_member(api, base, owner["headers"], mate["headers"], email=mate["email"], role="editor")
    # A brief handed over before the page opens.
    brief = create(api, base + PATH, owner, {"request_key": uuid4().hex, "client_id": next(iter(a["clients"])), "title": WORK_BRIEF})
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
            journey = tools(browser, origin, problems, out, readings, WORK_BRIEF, owner["tenant"])
            open_desk, audit = journey.open_desk, journey.audit

            def held(page):
                return journey.card_of(page).locator(".influence-task")

            def named(page, title):
                return held(page).filter(has_text=title)

            def reveal(block, selector):
                """Open a closed part of a block from the keyboard; one that is already open stays open."""
                if not block.locator(selector).evaluate("el => el.open"):
                    block.locator(selector + " summary").focus()
                    block.locator(selector + " summary").press("Enter")
                expect(block.locator(selector)).to_have_attribute("open", "")

            def plan(form, title, due):
                form.get_by_label("Tên việc").fill(title)
                form.get_by_label("Hạn").fill(due)
                form.get_by_label("Người phụ trách").select_option(value=editor["id"])

            # 1. A staff member plans a task from the page: its deadline, the staff member in charge and the version read.
            worker = open_desk(editor)
            journey.open_panel(worker)
            expect(held(worker)).to_have_count(0)
            expect(journey.card_of(worker).locator(".influence-tasks")).to_contain_text("Chưa có việc nào.")
            expect(journey.card_of(worker).locator(".influence-part > h3")).to_have_text(["Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận", "Việc của sự kiện", "Đo lường kết quả"])
            form = journey.card_of(worker).locator("form.influence-task-add")
            plan(form, WORK_TITLE, WORK_DUE)
            started = monotonic()
            form.get_by_role("button", name="Thêm việc").press("Enter")
            first = named(worker, WORK_TITLE)
            expect(held(worker)).to_have_count(1)
            timing["steps"]["add_task_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(first.locator("h5")).to_have_text(WORK_TITLE + " · Cần làm")
            expect(first).to_contain_text("Người phụ trách: Tôi · Hạn: ")
            # The deadline reads in the time zone of the browser, in the date format of every block of the page.
            expect(first).to_contain_text("Người phụ trách: Tôi · Hạn: 09:30 20/12/26")
            expect(first).to_contain_text("Phiên bản: 1 ·")
            expect(first.get_by_role("button", name="Ghi đã hoàn thành")).to_be_enabled()
            expect(worker.locator("#influence-notice")).to_have_text("Đã thêm việc: " + WORK_TITLE)
            expect(form.get_by_role("button", name="Thêm việc")).to_be_focused()
            audit(worker, first, "task-todo")

            # 2. A task whose deadline passed reads as overdue at the time of reading and stays a task to do.
            plan(form, WORK_LATE, WORK_PAST)
            form.get_by_role("button", name="Thêm việc").press("Enter")
            late = named(worker, WORK_LATE)
            expect(late.locator("h5")).to_have_text(WORK_LATE + " · Cần làm · quá hạn")
            expect(held(worker)).to_have_count(2)

            # 3. The staff member in charge changes from the version read; the other staff member is named by their code.
            reveal(first, ".influence-task-reassign")
            change = first.locator("form.influence-reassign")
            change.get_by_label("Người phụ trách").select_option("other")
            change.get_by_label("Mã nhân viên").fill(mate["id"])
            change.get_by_role("button", name="Lưu người phụ trách").press("Enter")
            expect(first).to_contain_text("Người phụ trách: mã " + mate["id"][:8])
            expect(first).to_contain_text("Phiên bản: 2 ·")
            expect(worker.locator("#influence-notice")).to_have_text("Đã đổi người phụ trách của việc: " + WORK_TITLE)
            expect(first.locator("h5")).to_be_focused()

            # 4. Another page of the same staff member still shows the second version: its finish is refused and the task is read again.
            second = open_desk(editor)
            journey.open_panel(second)
            stale = named(second, WORK_TITLE)
            expect(stale).to_contain_text("Phiên bản: 2 ·")
            reveal(first, ".influence-task-reassign")
            back = first.locator("form.influence-reassign")
            back.get_by_label("Người phụ trách").select_option(value=editor["id"])
            back.get_by_role("button", name="Lưu người phụ trách").press("Enter")
            expect(first).to_contain_text("Người phụ trách: Tôi")
            expect(first).to_contain_text("Phiên bản: 3 ·")
            started = monotonic()
            stale.get_by_role("button", name="Ghi đã hoàn thành").press("Enter")
            expect(second.locator("#influence-notice")).to_contain_text("changed")
            expect(stale).to_contain_text("Phiên bản: 3 ·")
            timing["steps"]["stale_finish_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(stale.get_by_role("button", name="Ghi đã hoàn thành")).to_be_focused()

            # 5. From what is current the task is finished once: no button and no change of the staff member in charge remain.
            started = monotonic()
            stale.get_by_role("button", name="Ghi đã hoàn thành").press("Enter")
            expect(stale.locator("h5")).to_have_text(WORK_TITLE + " · Đã hoàn thành")
            timing["steps"]["finish_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(stale).to_contain_text("Phiên bản: 4 ·")
            expect(stale.get_by_role("button")).to_have_count(0)
            expect(stale.locator(".influence-task-reassign")).to_have_count(0)
            expect(stale.locator("h5")).to_be_focused()
            audit(second, stale, "task-done")
            worker.close()
            second.close()

            # 6. The contact of the client reads the tasks after a reload and is offered neither a form nor a button.
            reader = open_desk(alice)
            journey.open_panel(reader)
            expect(held(reader)).to_have_count(2)
            seen = named(reader, WORK_TITLE)
            expect(seen.locator("h5")).to_have_text(WORK_TITLE + " · Đã hoàn thành")
            expect(seen).to_contain_text("Người phụ trách: mã " + editor["id"][:8])
            expect(journey.card_of(reader).locator(".influence-tasks")).to_contain_text(WORK_LATE + " · Cần làm · quá hạn")
            expect(journey.card_of(reader).locator(".influence-tasks form")).to_have_count(0)
            expect(journey.card_of(reader).locator(".influence-tasks button")).to_have_count(0)
            reader.close()

            # 7. The contact of the other client reads neither the brief nor its tasks.
            stranger = open_desk(bob)
            expect(stranger.locator("#influence-list article")).to_have_count(0)
            expect(stranger.locator("#influence-list")).not_to_contain_text(WORK_BRIEF)
            timing["browser"] = browser.version
            stranger.close()
            assert not problems, problems
        finally:
            browser.close()
    listed = api.get(place + "/tasks", headers=owner["headers"])
    assert listed.status_code == 200
    # Ordered by deadline: the task that is overdue first, the finished task after it.
    assert [(t["title"], t["status"], t["overdue"], t["version"], t["assignee_id"] == editor["id"], t["done_by"] == editor["id"]) for t in listed.json()] == [
        (WORK_LATE, "todo", True, 1, True, False), (WORK_TITLE, "done", False, 4, True, True)]
    (out / "browser-observations-tasks.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

# --- Part five of the page: measured outcomes ------------------------------------------------------------------------------------------
GAIN_BRIEF = "Autumn serum launch, measured outcomes"
POST_ADDRESS = "https://example.test/lananh/serum-launch"
RECEIPT_FILE = b"synthetic receipt: analytics export of the first post, 12 November 2026\n"
RECEIPT_SHA = hashlib.sha256(RECEIPT_FILE).hexdigest()
GAIN_FIGURES = {"Tiếp cận": "12500", "Lượt xem": "30400", "Tương tác": "1800", "Chia sẻ lại": "240"}
OTHER_GAIN = {"Tiếp cận": "8000", "Lượt xem": "15000", "Tương tác": "900", "Chia sẻ lại": "75"}
AGAIN_GAIN = {"Tiếp cận": "6000", "Lượt xem": "11000", "Tương tác": "700", "Chia sẻ lại": "60"}
WITHDRAW_REASON = "Số liệu của bài đăng này gõ nhầm từ báo cáo của tháng khác"


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_declare_outcomes_and_reconcile_one_with_a_receipt_from_the_page(api, agency, tmp_path):
    """A staff member declares what two posts reached, about two prospects, with the source of the figures and its date; the totals
    are the server's. A receipt file chosen on the page gives the digest that reconciles one outcome once; a second page that still
    shows the declared outcome is refused and reads it again. The contact of the client reads the figures and the digest of the
    receipt after a reload, and is offered no form and no button. An outcome recorded wrong is withdrawn with a reason from the
    keyboard; a second page that still shows it declared is refused and reads it again; the outcome is declared again."""
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    # A brief handed over before the page opens, with two prospects the staff researched.
    brief = create(api, base + PATH, owner, {"request_key": uuid4().hex, "client_id": next(iter(a["clients"])), "title": GAIN_BRIEF})
    place = base + PATH + "/" + brief["id"]
    create(api, place + "/items", owner, {"kind": "claim", "content": ITEM})
    item = api.get(place, headers=owner["headers"]).json()["items"][0]
    current = next(r for r in item["revisions"] if r["state"] == "current")
    create(api, place + "/items/" + item["id"] + "/approvals", alice, {"revision": current["revision"], "digest": current["digest"]})
    assert api.post(place + "/handover", headers=owner["headers"]).status_code == 200
    lan_anh = create(api, place + "/prospects", editor, PROSPECT | {"request_key": uuid4().hex})
    minh_quan = create(api, place + "/prospects", editor, OTHER | {"request_key": uuid4().hex})
    out = Path(os.getenv("AMC_INFLUENCE_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [[1440, 900], [820, 1000], [390, 844]], "themes": ["light", "dark"], "steps": {}}
    readings = []
    problems = []  # every uncaught error of a page of the journey; none is allowed
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            journey = tools(browser, origin, problems, out, readings, GAIN_BRIEF, owner["tenant"])
            open_desk, audit = journey.open_desk, journey.audit

            def held(page):
                return journey.card_of(page).locator(".influence-outcome")

            def named(page, about):
                return held(page).filter(has_text=about)

            def declare(form, about, figures):
                form.get_by_label("Về").select_option(value=about)
                form.get_by_label("Địa chỉ bài đăng").fill(POST_ADDRESS)
                form.get_by_label("Ngày đăng").fill("2026-11-05")
                for label, value in figures.items():
                    form.get_by_label(label, exact=True).fill(value)
                form.get_by_label("Nguồn số liệu").fill("Báo cáo phân tích của kênh")
                form.get_by_label("Ngày của nguồn").fill("2026-11-12")

            def open_proof(block):
                """Open the reconcile part of a block from the keyboard; one that is already open stays open."""
                if not block.locator(".influence-outcome-reconcile").evaluate("el => el.open"):
                    block.locator(".influence-outcome-reconcile summary").focus()
                    block.locator(".influence-outcome-reconcile summary").press("Enter")
                expect(block.locator(".influence-outcome-reconcile")).to_have_attribute("open", "")

            def prove(block):
                """A receipt file chosen on the block: the page writes the digest of the file into the field of the digest."""
                block.locator("form.influence-reconcile input[type=file]").set_input_files({"name": "receipt.txt", "mimeType": "text/plain", "buffer": RECEIPT_FILE})
                expect(block.get_by_label("Mã biên lai")).to_have_value(RECEIPT_SHA)

            def open_undo(block):
                """Open the withdraw part of a block from the keyboard; one that is already open stays open."""
                if not block.locator(".influence-outcome-withdraw").evaluate("el => el.open"):
                    block.locator(".influence-outcome-withdraw summary").focus()
                    block.locator(".influence-outcome-withdraw summary").press("Enter")
                expect(block.locator(".influence-outcome-withdraw")).to_have_attribute("open", "")

            # 1. A staff member declares what a post reached, about a prospect, with the source of the figures and its date.
            worker = open_desk(editor)
            journey.open_panel(worker)
            expect(held(worker)).to_have_count(0)
            expect(journey.card_of(worker).locator(".influence-outcomes")).to_contain_text("Chưa có kết quả đo nào.")
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text("Đã đối soát: 0 kết quả")
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text("Đã khai, chưa đối soát: 0 kết quả")
            expect(journey.card_of(worker).locator(".influence-part > h3")).to_have_text(["Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận", "Việc của sự kiện", "Đo lường kết quả"])
            form = journey.card_of(worker).locator("form.influence-outcome-add")
            declare(form, lan_anh["id"], GAIN_FIGURES)
            started = monotonic()
            form.get_by_role("button", name="Ghi kết quả đo").press("Enter")
            lan = named(worker, "Ứng viên: " + NAME)
            expect(held(worker)).to_have_count(1)
            timing["steps"]["add_outcome_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(lan.locator("h5")).to_have_text("Ứng viên: " + NAME + " · Đã khai, chưa đối soát")
            # The figures read with the grouping of the language of the page; a date reads day, month, year.
            expect(lan).to_contain_text("Tiếp cận: 12.500 · Lượt xem: 30.400 · Tương tác: 1.800 · Chia sẻ lại: 240")
            expect(lan).to_contain_text("Bài đăng: " + POST_ADDRESS + " · Ngày đăng: 05/11/2026")
            expect(lan).to_contain_text("Nguồn số liệu: Báo cáo phân tích của kênh · Ngày của nguồn: 12/11/2026")
            expect(lan).to_contain_text("Phiên bản: 1 ·")
            expect(worker.locator("#influence-notice")).to_have_text("Đã ghi kết quả đo: Ứng viên: " + NAME)
            expect(form.get_by_role("button", name="Ghi kết quả đo")).to_be_focused()
            audit(worker, lan, "outcome-declared")

            # 2. A second outcome about the other prospect: the totals are the server's, added when they are read.
            declare(form, minh_quan["id"], OTHER_GAIN)
            form.get_by_role("button", name="Ghi kết quả đo").press("Enter")
            quan = named(worker, "Ứng viên: " + SECOND)
            expect(quan.locator("h5")).to_have_text("Ứng viên: " + SECOND + " · Đã khai, chưa đối soát")
            expect(held(worker)).to_have_count(2)
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text(
                "Đã khai, chưa đối soát: 2 kết quả · tiếp cận 20.500, lượt xem 45.400, tương tác 2.700, chia sẻ lại 315")

            # 3. A second page of the same staff member still shows the first outcome as declared.
            other = open_desk(editor)
            journey.open_panel(other)
            stale = named(other, "Ứng viên: " + NAME)
            expect(stale).to_contain_text("Phiên bản: 1 ·")

            # 4. The receipt file chosen on the first page gives its digest; the outcome is reconciled once from the version read.
            open_proof(lan)
            prove(lan)
            started = monotonic()
            lan.get_by_role("button", name="Ghi đã đối soát").press("Enter")
            expect(lan.locator("h5")).to_have_text("Ứng viên: " + NAME + " · Đã đối soát")
            timing["steps"]["reconcile_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(lan).to_contain_text("Mã biên lai: " + RECEIPT_SHA)
            expect(lan).to_contain_text("Phiên bản: 2 ·")
            expect(lan.get_by_role("button")).to_have_count(0)
            expect(worker.locator("#influence-notice")).to_have_text("Đã đối soát kết quả đo: Ứng viên: " + NAME)
            expect(lan.locator("h5")).to_be_focused()

            # 5. The second page still offers the reconcile of the first version: it is refused and the outcome is read again.
            open_proof(stale)
            prove(stale)
            started = monotonic()
            stale.get_by_role("button", name="Ghi đã đối soát").press("Enter")
            expect(other.locator("#influence-notice")).to_contain_text("already reconciled")
            expect(stale.locator("h5")).to_have_text("Ứng viên: " + NAME + " · Đã đối soát")
            timing["steps"]["stale_reconcile_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(stale).to_contain_text("Phiên bản: 2 ·")
            expect(stale.get_by_role("button")).to_have_count(0)
            expect(stale.locator("h5")).to_be_focused()

            # 6. The totals follow: one outcome reconciled, one still declared.
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text(
                "Đã đối soát: 1 kết quả · tiếp cận 12.500, lượt xem 30.400, tương tác 1.800, chia sẻ lại 240")
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text(
                "Đã khai, chưa đối soát: 1 kết quả · tiếp cận 8.000, lượt xem 15.000, tương tác 900, chia sẻ lại 75")
            audit(worker, lan, "outcome-reconciled")
            # The reconciled outcome takes no change: it offers no withdraw part.
            expect(lan.locator(".influence-outcome-withdraw")).to_have_count(0)

            # 7. The second outcome, recorded wrong, is withdrawn with a reason from the keyboard: the card reads «Đã rút lại»
            #    with the reason, offers no button, and the declared total falls to nothing.
            expect(quan.locator(".influence-outcome-withdraw")).to_have_count(1)
            open_undo(quan)
            quan.get_by_label("Lý do rút lại").fill(WITHDRAW_REASON)
            started = monotonic()
            quan.locator("form.influence-withdraw button").press("Enter")
            expect(quan.locator("h5")).to_have_text("Ứng viên: " + SECOND + " · Đã rút lại")
            timing["steps"]["withdraw_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(quan).to_contain_text("Lý do: " + WITHDRAW_REASON)
            expect(quan).to_contain_text("bởi " + editor["id"][:8])
            expect(quan).to_contain_text("Phiên bản: 2 ·")
            expect(quan.get_by_role("button")).to_have_count(0)
            expect(worker.locator("#influence-notice")).to_have_text("Đã rút lại kết quả đo: Ứng viên: " + SECOND)
            expect(quan.locator("h5")).to_be_focused()
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text(
                "Đã khai, chưa đối soát: 0 kết quả · tiếp cận 0, lượt xem 0, tương tác 0, chia sẻ lại 0")
            audit(worker, quan, "outcome-withdrawn")

            # 8. The second page still offers the withdrawal of the first version: it is refused and the outcome is read again.
            old = named(other, "Ứng viên: " + SECOND)
            open_undo(old)
            old.get_by_label("Lý do rút lại").fill("Lý do của trang còn giữ phiên bản cũ")
            started = monotonic()
            old.locator("form.influence-withdraw button").press("Enter")
            expect(other.locator("#influence-notice")).to_contain_text("already withdrawn")
            expect(old.locator("h5")).to_have_text("Ứng viên: " + SECOND + " · Đã rút lại")
            timing["steps"]["stale_withdraw_to_card_ms"] = round((monotonic() - started) * 1000)
            expect(old).to_contain_text("Phiên bản: 2 ·")
            expect(old.get_by_role("button")).to_have_count(0)
            expect(old.locator("h5")).to_be_focused()

            # 9. The outcome is declared again about the same prospect: three cards — declared, reconciled and withdrawn.
            declare(form, minh_quan["id"], AGAIN_GAIN)
            form.get_by_role("button", name="Ghi kết quả đo").press("Enter")
            expect(held(worker)).to_have_count(3)
            again = worker.locator('.influence-outcome[data-status="declared"]')
            expect(again).to_have_count(1)
            expect(again.locator("h5")).to_have_text("Ứng viên: " + SECOND + " · Đã khai, chưa đối soát")
            expect(again).to_contain_text("Phiên bản: 1 ·")
            expect(worker.locator("#influence-notice")).to_have_text("Đã ghi kết quả đo: Ứng viên: " + SECOND)
            expect(form.get_by_role("button", name="Ghi kết quả đo")).to_be_focused()
            expect(journey.card_of(worker).locator(".influence-outcome-totals")).to_contain_text(
                "Đã khai, chưa đối soát: 1 kết quả · tiếp cận 6.000, lượt xem 11.000, tương tác 700, chia sẻ lại 60")
            worker.close()
            other.close()

            # 10. The contact of the client reads the figures, the totals, the digest of the receipt and the withdrawn card after
            #     a reload, and is offered neither a form nor a button.
            reader = open_desk(alice)
            journey.open_panel(reader)
            expect(held(reader)).to_have_count(3)
            seen = named(reader, "Ứng viên: " + NAME)
            expect(seen.locator("h5")).to_have_text("Ứng viên: " + NAME + " · Đã đối soát")
            expect(seen).to_contain_text("Mã biên lai: " + RECEIPT_SHA)
            pulled = reader.locator('.influence-outcome[data-status="withdrawn"]')
            expect(pulled).to_have_count(1)
            expect(pulled.locator("h5")).to_have_text("Ứng viên: " + SECOND + " · Đã rút lại")
            expect(pulled).to_contain_text("Lý do: " + WITHDRAW_REASON)
            expect(journey.card_of(reader).locator(".influence-outcome-totals")).to_contain_text("Đã đối soát: 1 kết quả")
            expect(journey.card_of(reader).locator(".influence-outcome-totals")).to_contain_text("Đã khai, chưa đối soát: 1 kết quả")
            expect(journey.card_of(reader).locator(".influence-outcomes form")).to_have_count(0)
            expect(journey.card_of(reader).locator(".influence-outcomes button")).to_have_count(0)
            reader.close()

            # 11. The contact of the other client reads neither the brief nor its outcomes.
            stranger = open_desk(bob)
            expect(stranger.locator("#influence-list article")).to_have_count(0)
            expect(stranger.locator("#influence-list")).not_to_contain_text(GAIN_BRIEF)
            timing["browser"] = browser.version
            stranger.close()
            assert not problems, problems
        finally:
            browser.close()
    listed = api.get(place + "/outcomes", headers=owner["headers"])
    assert listed.status_code == 200
    assert sorted(o["prospect_id"] for o in listed.json()) == sorted([lan_anh["id"], minh_quan["id"], minh_quan["id"]])
    states = {(o["status"], o["version"], o["reach"], o["receipt_digest"]) for o in listed.json()}
    assert states == {("reconciled", 2, 12500, RECEIPT_SHA), ("withdrawn", 2, 8000, None), ("declared", 1, 6000, None)}, states
    withdrawn = next(o for o in listed.json() if o["status"] == "withdrawn")
    assert (withdrawn["withdraw_reason"], withdrawn["withdrawn_by"]) == (WITHDRAW_REASON, editor["id"])
    summary = api.get(place + "/outcomes/summary", headers=owner["headers"]).json()
    assert (summary["reconciled"]["count"], summary["reconciled"]["reach"], summary["declared"]["count"], summary["declared"]["reach"]) == (1, 12500, 1, 6000)
    (out / "browser-observations-outcomes.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
