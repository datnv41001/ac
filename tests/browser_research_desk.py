"""C8a · Two researchers, an independent reader, and a second brand on the real SQLite-backed desk."""
from datetime import date, timedelta
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from agency_fixtures import create
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_icp_profile import SQLITE, opened
from browser_visual_checks import contrast
from test_icp_profile import Desk
from test_research_desk import publish_source


SOURCES = [
    ("Nhóm khảo sát", "Phỏng vấn tại quầy", "Có 12 khách hỏi về giao hàng vào buổi sáng."),
    ("Nhóm vận hành", "Ghi chép giao hàng", "Đã nhận 12 yêu cầu giao buổi sáng."),
]
EXTRA = "Ghi chú ngoài đoạn trích, chỉ dùng khi đối chiếu."
IDEA = "Có 12 yêu cầu giao sớm."


def inspect_layout(page):
    for width in (1440, 820, 390):
        page.set_viewport_size({"width": width, "height": 900})
        for theme in ("light", "dark"):
            page.emulate_media(color_scheme=theme)
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            report = contrast(page, "#research-desk", f"{width}-{theme}")
            assert not report["failed"] and not report["unresolved"], report
            if folder := os.getenv("AMC_RESEARCH_SHOTS"):
                page.locator("#research-desk").screenshot(path=Path(folder) / f"research-{width}-{theme}.png", animations="disabled")


def add_source(form, i, publisher, title, excerpt):
    if i:
        form.get_by_role("button", name="Thêm nguồn").press("Enter")
    fields = form.locator("fieldset").nth(i)
    fields.get_by_label("Nhà phát hành").fill(publisher)
    fields.get_by_label("Tên tài liệu").fill(title)
    fields.get_by_label("Ngày tài liệu").fill((date.today() - timedelta(days=1)).isoformat())
    fields.get_by_label("Quyền sử dụng").fill("Được phép phân tích nội bộ")
    body = fields.get_by_label("Nội dung tài liệu")
    body.fill(f"{title}\n\n{excerpt}\n{EXTRA}")
    body.focus()
    body.press("Control+Home")
    body.press("ArrowDown")
    body.press("ArrowDown")
    body.press("Shift+End")
    assert body.evaluate("t => t.value.slice(t.selectionStart, t.selectionEnd)") == excerpt
    fields.get_by_role("button", name="Dùng câu đã chọn").press("Enter")
    expect(fields).to_contain_text("Đoạn 2")


@SQLITE
def test_excerpt_selection_challenge_transfer_and_brand_boundary(api):
    d = Desk(api, "Research", "Trà xanh")
    viewer = d.join("Observer", "viewer")
    customer = d.path.split("/clients/")[1].split("/")[0]
    sister = create(api, d.base + "/brands", d.owner, {"client_id": customer, "name": "Nhãn hàng khác"})["id"]
    for i, (publisher, title, excerpt) in enumerate(SOURCES):
        publish_source(api, d.owner, d.path, f"panel-{i}", dict(publisher=publisher, document=title, excerpt=excerpt))
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page, _ = opened(browser, origin, d, d.author, 1440)
            desk = page.locator("#research-desk")
            expect(desk).to_contain_text("Chưa có ý nào.")
            desk.locator("#research-new > summary").press("Enter")
            form = desk.locator("#research-form")
            for i, row in enumerate(SOURCES):
                add_source(form, i, *row)
            idea = form.get_by_label("Ý rút ra")
            save = form.get_by_role("button", name="Lưu ý nghiên cứu")
            idea.fill("Có 13 yêu cầu giao sớm.")
            with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/research-desk")) as bad:
                save.press("Enter")
            assert bad.value.status == 422
            expect(idea).to_have_value("Có 13 yêu cầu giao sớm.")
            idea.fill(IDEA)
            save.press("Enter")
            expect(desk.locator("#research-notice")).to_have_text("Đã lưu ý nghiên cứu.")
            expect(desk.locator("#research-list summary")).to_contain_text("Chưa đạt")
            desk.locator("#research-list summary").press("Enter")
            expect(desk.locator("#research-list")).to_contain_text(SOURCES[0][2])
            expect(desk.get_by_role("button", name="Gửi phản biện")).to_have_count(0)
            assert EXTRA not in desk.text_content()
            assert all(EXTRA not in value for value in desk.locator("textarea").evaluate_all("fields => fields.map(f => f.value)"))

            peer, _ = opened(browser, origin, d, d.owner, 820)
            card = peer.locator("#research-list")
            card.locator("summary").press("Enter")
            card.get_by_label("Cách hiểu khác").fill("Có thể chỉ là một nhóm khách đặt hai lần.")
            card.get_by_label("Điều còn thiếu").fill("Cần đối chiếu thời gian lấy mẫu.")
            card.get_by_role("button", name="Gửi phản biện").press("Enter")
            expect(peer.locator("#research-notice")).to_have_text("Đã lưu phản biện.")
            expect(card.locator("summary")).to_contain_text("Đạt")
            card.locator("summary").press("Enter")
            transfer = card.get_by_role("button", name="Chuyển sang quan sát")
            expect(transfer).to_be_visible()
            inspect_layout(peer)
            transfer.press("Enter")
            expect(peer.locator("#research-notice")).to_have_text("Đã chuyển sang quan sát.")
            expect(card.locator("summary")).to_contain_text("Đã chuyển")

            guest, _ = opened(browser, origin, d, viewer, 390)
            shown = guest.locator("#research-desk")
            expect(shown.locator("#research-list")).to_contain_text(IDEA)
            shown.locator("#research-list summary").press("Enter")
            expect(shown.locator("form:visible")).to_have_count(0)
            guest.locator("#knowledge-brand").select_option(sister)
            expect(shown).to_contain_text("Chưa có ý nào.")
            expect(shown).not_to_contain_text(IDEA)
            assert page.failures == peer.failures == guest.failures == []
        finally:
            browser.close()
