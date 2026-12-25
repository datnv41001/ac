"""Preview, a moved target and the spend lock on the campaign screen, by keyboard on a phone (AIO-05, MKT-10)."""
import os
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright
import pytest

from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from campaign_planner_fixtures import CASES
from test_channel_editions import sqlite_channel, workforce  # noqa: F401 -- real campaign scope
from test_effect_preview import Gateway

ROOT, MARKUP = Path(__file__).parents[1], "<img src=x onerror=window.markupRan=1>"


def test_every_translated_refusal_still_exists_on_the_server():
    script = (ROOT / "app/static/campaign-operations.js").read_text("utf8")
    known = re.findall(r"^    \['([A-Z][^']+)',", script, re.M)
    server = "".join(p.read_text("utf8") for p in (ROOT / "app").glob("*.py"))
    assert known and [text for text in known if text not in server] == []


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_an_action_is_previewed_moved_and_executed_by_keyboard(api, workforce, monkeypatch):  # noqa: F811
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    owner = workforce[0]
    desk = Gateway(api, workforce[3], owner, doc, snap, plan, editor)
    desk.authorized("bai-dang")
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page, faults = browser.new_page(viewport={"width": 390, "height": 844}), []
            page.on("pageerror", lambda error: faults.append(str(error)))
            page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(desk.authorizer["email"])
            login.get_by_label("Mật khẩu").fill(desk.authorizer["password"])
            login.get_by_role("button").click()
            panel = page.locator("#campaign-engine")
            panel.locator("#engine-select").select_option(plan["campaign_id"])
            row = panel.locator(".engine-row").filter(has_text="bai-dang")

            def press(name):
                row.get_by_role("button", name=name, exact=True).focus()
                page.keyboard.press("Enter")

            press("Xem trước đầu ra")
            expect(row).to_contain_text("Bản xem trước · Trang web (mô phỏng)")
            expect(row).to_be_focused()  # the screen was read again and the keyboard is still at this action
            expect(row).to_contain_text(desk.assets["landing"]["fields"]["headline"])

            # The owner moves the target while this screen is open: the refusal is readable and beside the button.
            desk.send("retarget_action", "bai-dang", target=desk.target("social"))
            press("Chạy mô phỏng")
            refusal = row.locator(".engine-error")
            expect(refusal).to_have_text("Đích đến đã đổi sau khi xem trước. Tải lại trạng thái, cho phép chạy rồi xem trước lại.")
            expect(refusal).to_be_in_viewport()
            expect(row.get_by_role("button", name="Chạy mô phỏng", exact=True)).to_be_focused()
            panel.get_by_role("button", name="Tải lại trạng thái").press("Enter")
            expect(row).to_contain_text("Bản xem trước cũ, không còn dùng được")
            press("Cho phép chạy")
            expect(row).to_contain_text("Xem trước lại rồi mới chạy được.")
            expect(row.get_by_role("button", name="Chạy mô phỏng", exact=True)).to_have_count(0)
            press("Xem trước lại")
            expect(row).to_contain_text("Bản xem trước · Bài mạng xã hội (mô phỏng)")
            press("Chạy mô phỏng")
            expect(row).to_contain_text("Đã thực thi mô phỏng")

            # A refused proposal keeps what was typed and says why; what users type stays text.
            lock = panel.get_by_text("Khóa dự báo, trần chi và người chịu trách nhiệm · chưa khóa", exact=True)
            lock.press("Enter")
            panel.get_by_text("Đề xuất khóa chi mới (bạn là người chịu trách nhiệm)", exact=True).press("Enter")
            form = panel.locator("form").filter(has=page.get_by_role("button", name="Gửi đề xuất khóa chi"))
            for field, value in zip(form.locator("input").all(), ("900000", "9", "8", MARKUP, "1", "2", MARKUP, MARKUP), strict=True):
                field.fill(value)
            for number, value, reason in ((1, "9", "Chi dự báo thấp nhất đang lớn hơn chi dự báo cao nhất."),
                                          (1, "7", "Trần chi vượt ngân sách của kế hoạch đã duyệt.")):
                form.locator("input").nth(number).fill(value)
                form.get_by_role("button").press("Enter")
                expect(form.locator(".engine-error")).to_contain_text(reason)
                expect(form.locator(".engine-error")).to_be_in_viewport()
            expect(form.locator("input").last).to_have_value(MARKUP)
            form.locator("input").first.fill("400000")
            form.get_by_role("button").press("Enter")
            expect(lock).to_be_focused()
            lock.press("Enter")
            panel.get_by_text("Bản đề xuất 1 đang chờ duyệt", exact=True).press("Enter")
            expect(panel.get_by_text(MARKUP + " (ước tính): 1 đến 2", exact=True)).to_be_visible()
            for width in (1440, 820, 390):
                page.set_viewport_size({"width": width, "height": 900})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            assert page.evaluate("window.markupRan") is None and faults == []
        finally:
            browser.close()
    assert next(a for a in desk.view()["actions"] if a["id"] == "bai-dang")["sandbox_output"]["destination"] == "sandbox_social"
