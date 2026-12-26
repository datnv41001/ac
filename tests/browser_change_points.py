"""WF-21 on the screen: a customer marks passages on «Phê duyệt» by selection, by list and by keyboard; the editor answers each one before QA; the customer
reads every answer beside the changed text."""
import os

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import agency, api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_handoff_outcome import SQLITE, looks_right, signed_in
from test_change_points import OFFER
from test_review_changes import desk  # noqa: F401

MARKUP = 'Ghi rõ quận <img src=x onerror="window.ran=1">'
SELECT = """words=>{const text=document.querySelector('#review-panel article > pre.review-preview').firstChild, at=text.data.indexOf(words), range=new Range();
range.setStart(text,at);range.setEnd(text,at+words.length);getSelection().removeAllRanges();getSelection().addRange(range)}"""
TITLE, TEXT = OFFER[0], "👋 " + OFFER[1]  # a picture counts as two units on the page and as one character on the server


def shot(page, selector, name):
    if folder := os.getenv("POINTS_SHOTS"):
        page.locator(selector).screenshot(path=f"{folder}/{name}.png")


@SQLITE
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_marked_points_reach_the_editor_and_their_answers_come_back(api, desk, width):  # noqa: F811
    d, tenant = desk, desk.owner["tenant"]
    path = d.draft((TITLE, TEXT))
    v1 = d.share(path)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            with signed_in(browser, origin, d.alice, tenant, "reviews", width) as page:
                expect(page.locator("#change-points")).to_be_hidden()
                panel, notice = page.locator("#review-panel"), page.locator("#notice")
                panel.get_by_role("button", name="v1").press("Enter")
                form = panel.locator(".change-points form")
                pick, chosen = form.get_by_label("Đoạn cần sửa"), form.get_by_role("status")
                add = form.get_by_role("button", name="Thêm điểm cần sửa")
                add.press("Enter")
                expect(notice).to_have_text("Hãy chọn đoạn cần sửa trước.")
                expect(pick).to_be_focused()
                # By keyboard: typing in the list finds the sentence.
                page.keyboard.type("Bảo hành")
                expect(chosen).to_have_text("Bảo hành: 12 tháng.")
                add.press("Enter")
                expect(notice).to_have_text("Hãy chọn lý do cần sửa.")
                expect(form.get_by_label("Cần sửa vì")).to_be_focused()
                page.keyboard.type("Bỏ đoạn")
                page.keyboard.press("Tab")
                page.keyboard.press("Tab")
                page.keyboard.press("Enter")
                points = panel.locator(".change-points ol > li")
                expect(points).to_have_count(1)
                expect(form.get_by_label("Cần sửa vì")).to_have_value("")
                expect(points).to_contain_text("Bỏ đoạn này")
                # By selection in the text; the words of the person are shown as text.
                page.evaluate(SELECT, "miễn phí nội thành")
                expect(chosen).to_have_text("miễn phí nội thành")
                form.get_by_label("Cần sửa vì").select_option("other")
                add.press("Enter")
                expect(notice).to_have_text("Hãy nói rõ điều cần sửa (ít nhất 5 ký tự).")
                form.get_by_label("Nói rõ hơn").fill(MARKUP)
                # Another action draws the panel again; what was typed and chosen stays.
                page.get_by_label("Ý kiến của bạn").fill("Đang đọc")
                page.get_by_role("button", name="Gửi bình luận").press("Enter")
                expect(page.get_by_text("Bình luận — Đang đọc")).to_be_visible()
                expect(chosen).to_have_text("miễn phí nội thành")
                expect(form.get_by_label("Nói rõ hơn")).to_have_value(MARKUP)
                add.press("Enter")
                expect(points).to_have_count(2)
                expect(points.last).to_contain_text(MARKUP)
                expect(form.get_by_label("Nói rõ hơn")).to_have_value("")
                looks_right(page, "#review-panel")
                for control in form.locator("select,textarea").all():
                    assert control.bounding_box()["height"] >= 44
                shot(page, "#review-panel", f"mark-{width}")
                page.get_by_label("Ý kiến của bạn").fill("Xem hai điểm đã đánh dấu")
                page.get_by_role("button", name="Yêu cầu sửa", exact=True).press("Enter")
                expect(page.get_by_text("Khách yêu cầu sửa — Xem hai điểm đã đánh dấu")).to_be_visible()
                expect(form).to_have_count(0)
                expect(points).to_have_count(2)

            with signed_in(browser, origin, d.editor, tenant, "reviews", width) as page:
                work, notice = page.locator("#change-points"), page.locator("#notice")
                expect(work.locator("h4 .state-chip")).to_have_text("Còn 2/2 điểm chưa trả lời")
                expect(work).to_contain_text(MARKUP)
                work.get_by_role("button", name="Mở bản để sửa").press("Enter")
                expect(page.get_by_label("Bản làm việc")).to_be_focused()
                last = work.locator("form").nth(1)
                last.get_by_label("Đã làm gì").fill("Danh sách quận nằm ở phụ lục.")
                page.get_by_label("Nội dung khách sẽ xem").fill(TEXT.replace("\nBảo hành: 12 tháng.", ""))
                page.get_by_role("button", name="Lưu bản sửa").press("Enter")
                expect(work).to_contain_text("Đoạn này không còn trong bài.")
                # The draft was saved and every panel drawn again: the half-written answer is still there. So it is after a refused reload.
                expect(last.get_by_label("Đã làm gì")).to_have_value("Danh sách quận nằm ở phụ lục.")
                page.get_by_role("button", name="Gửi QA").press("Enter")
                expect(notice).to_contain_text("còn điểm được yêu cầu sửa chưa có câu trả lời")
                expect(page.locator("#change-points-title")).to_be_focused()
                last.get_by_label("Kết quả").select_option("not_done")
                last.get_by_role("button", name="Lưu câu trả lời").press("Enter")
                expect(work.locator("h4 .state-chip")).to_have_text("Còn 1/2 điểm chưa trả lời")
                first = work.locator("form").first
                first.get_by_label("Kết quả").select_option("done")
                first.get_by_role("button", name="Lưu câu trả lời").press("Enter")
                expect(work.locator("h4 .state-chip")).to_have_text("Đã trả lời đủ")
                expect(first.get_by_role("button", name="Lưu câu trả lời")).to_be_focused()
                first.get_by_label("Đã làm gì").fill("Đang gõ dở")
                page.route("**/change-points", lambda route: route.fulfill(status=429, body="{}"))
                page.get_by_role("button", name="Đánh giá phiên bản này").or_(page.get_by_role("button", name="Lưu bản sửa")).first.press("Enter")
                expect(work.locator(".change-failed")).to_be_visible()
                expect(first.get_by_label("Đã làm gì")).to_have_value("Đang gõ dở")
                page.unroute("**/change-points")
                work.get_by_role("button", name="Thử lại").press("Enter")
                expect(work.locator(".change-failed")).to_have_count(0)
                expect(first.get_by_label("Đã làm gì")).to_have_value("Đang gõ dở")
                looks_right(page, "#change-points")
                shot(page, "#change-points", f"answer-{width}")

            v2 = d.share(path)
            assert (v1["version"], v2["version"]) == (1, 2)
            with signed_in(browser, origin, d.alice, tenant, "reviews", width) as page:
                panel = page.locator("#review-panel")
                panel.get_by_role("button", name="v2").press("Enter")
                expect(page.get_by_role("button", name="Duyệt phiên bản này")).to_be_visible()
                rows = panel.locator("section.change-points > .claim-comparison")
                expect(rows).to_have_count(2)
                expect(rows.first).to_contain_text("Đoạn này không còn trong bài.")
                expect(rows.first.locator(".state-chip")).to_have_text("Đã sửa")
                expect(rows.last.locator(".state-chip")).to_have_text("Không sửa")
                expect(rows.last).to_contain_text("Danh sách quận nằm ở phụ lục.")
                expect(rows.last.locator("pre")).to_have_text("Vận chuyển: miễn phí nội thành.")
                looks_right(page, "#review-panel")
                shot(page, "#review-panel", f"read-{width}")
                # Approved with a remark: the editor still finds it, and it leaves the list with an answer.
                form = panel.locator(".change-points form")
                form.get_by_label("Đoạn cần sửa").select_option("0")
                form.get_by_label("Cần sửa vì").select_option("tone")
                form.get_by_role("button", name="Thêm điểm cần sửa").press("Enter")
                expect(panel.locator(".change-points ol > li")).to_have_count(1)
                page.get_by_role("button", name="Duyệt phiên bản này").press("Enter")
                expect(page.get_by_role("button", name="Duyệt phiên bản này")).to_have_count(0)

            with signed_in(browser, origin, d.editor, tenant, "reviews", width) as page:
                work = page.locator("#change-points")
                expect(work).to_contain_text("Phiên bản này đã được duyệt nhưng còn điểm cần xem.")
                expect(work.locator("form")).to_have_count(1)
                work.get_by_label("Kết quả").select_option("not_done")
                work.get_by_label("Đã làm gì").fill("Tiêu đề theo mẫu của công ty.")
                work.get_by_role("button", name="Lưu câu trả lời").press("Enter")
                expect(work).to_be_hidden()
                expect(page.locator("#review-panel h2").first).to_be_focused()
        finally:
            browser.close()
