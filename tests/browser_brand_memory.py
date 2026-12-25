"""Brand memory on the campaign screen, by keyboard: an editor writes a lesson, an approver decides, a later campaign offers it, a correction ends it."""
from datetime import date, timedelta
import os
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import account
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from knowledge_fixtures import call, accepted, revision, scope
from test_brand_memory import campaign, learned, offer, staff

ROOT, MARKUP = Path(__file__).parents[1], "Say cold brew <img src=x onerror=window.markupRan=1>"


def test_every_translated_refusal_still_exists_on_the_server():
    script = (ROOT / "app/static/brand-memory.js").read_text("utf8")
    known = re.findall(r"^    \['([A-Z][^']+)',", script, re.M)
    server = "".join((ROOT / "app" / name).read_text("utf8") for name in ("brand_memory.py", "knowledge_authority.py"))
    assert len(known) > 5 and [text for text in known if text not in server] == []
    assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", script)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_lesson_is_written_approved_offered_and_corrected_by_keyboard(api, tmp_path):
    owner = account(api, "MemoryScreen")
    editor, path = staff(api, owner, "editor", "MemoryWriter"), scope(api, owner, "Coffee roaster")
    campaign(api, owner, path, "Spring launch")
    later = campaign(api, owner, path, "Trade fair in autumn")
    voice = revision(api, owner, path, "voice", "guidelines", {"guidance": "Short sentences"}, visibility="internal")
    until = (date.today() + timedelta(days=60)).isoformat()
    out = Path(os.getenv("MEMORY_SCREENSHOTS", tmp_path))
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            faults = []

            def enter(actor, name=None, link=""):
                page = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="America/Los_Angeles").new_page()
                page.on("pageerror", lambda error: faults.append(str(error)))
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns" + link)
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(actor["email"])
                login.get_by_label("Mật khẩu").fill(actor["password"])
                login.get_by_role("button").click()
                panel = page.locator("#brand-memory")
                if name:
                    panel.get_by_label("Chiến dịch sắp làm").select_option(label=name)
                return page, panel

            page, panel = enter(editor, "Spring launch")
            expect(panel).to_contain_text("Chưa có điều nào được duyệt cho chiến dịch này.")
            panel.get_by_text("Ghi một điều mới học", exact=True).press("Enter")
            form = panel.locator("form").last
            form.get_by_label("Điều đã học").fill(MARKUP + " 0901 234 567")
            form.get_by_label("Vì sao cần nhớ").fill("The owner corrected two drafts")
            form.get_by_label("Nguồn").select_option(voice["id"])
            expect(form.get_by_label("Ai nói, trong dịp nào")).to_be_hidden()
            form.get_by_label("Dùng đến hết ngày").fill(until)
            form.get_by_label("Chỉ dùng cho chủ đề").fill("trade fair, wholesale")
            form.get_by_role("button", name="Gửi để duyệt").press("Enter")
            expect(form.locator(".engine-error")).to_contain_text("Bỏ số điện thoại")
            form.get_by_label("Điều đã học").fill(MARKUP)
            form.get_by_role("button", name="Gửi để duyệt").press("Enter")
            expect(panel.locator("#memory-notice")).to_have_text("Đã ghi nhận.")
            expect(panel.locator("#memory-notice")).to_be_focused()
            expect(panel).to_contain_text("Cần một người khác duyệt.")
            expect(panel.get_by_role("button", name="Duyệt", exact=True)).to_have_count(0)

            boss, desk = enter(owner, link="?campaign=" + later["id"])  # the link of the overview opens the campaign with its memory
            expect(desk.get_by_label("Chiến dịch sắp làm")).to_have_value(later["id"])
            item = desk.locator("article").filter(has_text=MARKUP)
            item.get_by_label("Lý do quyết định").fill("Agreed with the brand owner")
            item.get_by_role("button", name="Duyệt", exact=True).press("Enter")
            expect(desk.get_by_role("heading", name="Nên nhớ khi làm chiến dịch này (1)")).to_be_visible()
            expect(item).to_contain_text("Được gợi ý vì chiến dịch có nhắc đến: trade fair.")
            expect(item).to_contain_text("Nguồn: tài liệu voice")
            expect(item).to_contain_text("Học từ chiến dịch Spring launch")
            assert [i["text"] for i in offer(api, owner, later)["items"]] == [MARKUP]
            for width, height in ((1440, 900), (820, 1000), (390, 844)):
                boss.set_viewport_size({"width": width, "height": height})
                for mode in ("light", "dark"):
                    boss.emulate_media(color_scheme=mode)
                    expect(boss.locator("html")).to_have_attribute("data-theme", mode)
                    assert boss.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    desk.screenshot(path=out / f"memory-{width}-{mode}.png", animations="disabled")
            small = desk.locator("button:visible, summary:visible, select:visible, input:visible, textarea:visible").evaluate_all(
                "nodes => nodes.filter(n => n.getBoundingClientRect().height < 44).map(n => n.outerHTML.slice(0, 90))")
            assert small == []

            # The first campaign does not name the topic: the lesson stands apart there, with its state.
            panel.get_by_label("Chiến dịch sắp làm").select_option("")
            panel.get_by_label("Chiến dịch sắp làm").select_option(label="Spring launch")
            panel.get_by_text("Không gợi ý cho chiến dịch này (1)", exact=True).press("Enter")
            mine = panel.locator("article")
            expect(mine).to_contain_text("Đang dùng. Chỉ dùng cho chủ đề: trade fair, wholesale.")
            mine.get_by_text("Sửa lại", exact=True).press("Enter")
            mine.get_by_label("Điều đã học").fill("Say cold brew on labels only")
            mine.get_by_role("button", name="Gửi bản sửa").press("Enter")
            expect(panel.get_by_role("heading", name="Chờ duyệt (1)")).to_be_visible()
            assert offer(api, owner, later)["items"] == []

            # The approver still has the old text on screen: the click is refused, the screen reads again and shows the new one.
            item.get_by_label("Lý do quyết định").fill("Old text")
            item.get_by_role("button", name="Thôi dùng").press("Enter")
            expect(desk.locator("#memory-notice")).to_contain_text("vừa đổi")
            fresh = desk.locator("article").filter(has_text="on labels only")
            fresh.get_by_label("Lý do quyết định").fill("Agreed again")
            fresh.get_by_role("button", name="Duyệt", exact=True).press("Enter")
            expect(desk.get_by_role("heading", name="Nên nhớ khi làm chiến dịch này (1)")).to_be_visible()
            accepted(call(api, owner, path, f"/revisions/{voice['id']}/events", expected_digest=voice["digest"], expected_sequence=1,
                          state="withdrawn", reason="Synthetic"))
            boss.locator("#refresh").click()
            expect(desk).to_contain_text("Chưa có điều nào được duyệt cho chiến dịch này.")
            desk.get_by_text("Không gợi ý cho chiến dịch này (1)", exact=True).press("Enter")
            expect(desk.locator("article")).to_contain_text("Nguồn không còn hiệu lực")
            learned(api, editor, owner, path)
            boss.locator("#refresh").click()
            expect(desk.locator("article").first).to_contain_text("Nguồn: Brand owner, weekly call (2/3/2026)")  # a day is a day in every time zone
            desk.get_by_text("Ghi một điều mới học", exact=True).press("Enter")
            draft = desk.locator("form").last.get_by_label("Điều đã học")
            draft.fill("Half written")
            boss.locator("#refresh").click()
            boss.wait_for_timeout(1000)  # long enough for a wrong reload to wipe the form
            expect(draft).to_have_value("Half written")
            desk.get_by_text("Ghi một điều mới học", exact=True).press("Enter")
            why = desk.get_by_label("Lý do quyết định").first
            why.fill("Half a reason")
            boss.locator("#refresh").click()
            boss.wait_for_timeout(1000)  # long enough for a wrong reload to wipe the form
            expect(why).to_have_value("Half a reason")
            assert boss.evaluate("window.markupRan") is None and page.evaluate("window.markupRan") is None and faults == []
        finally:
            browser.close()
