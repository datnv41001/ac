"""E3: two people use the real campaign API, including partial acceptance and a compensating revision."""
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from agency_fixtures import agency, api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- isolated file-backed SQLite
from browser_handoff_outcome import SQLITE, signed_in
from browser_visual_checks import contrast
from test_review_changes import desk  # noqa: F401


def check_layout(page, block):
    for width in (1440, 820, 390):
        page.set_viewport_size({"width": width, "height": 900})
        for mode in ("light", "dark"):
            page.emulate_media(color_scheme=mode)
            expect(page.locator("html")).to_have_attribute("data-theme", mode)
            page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            assert block.locator("pre").evaluate_all("rows => rows.every(row=>row.scrollWidth <= row.clientWidth + 1)")
            report = contrast(page, "#change-sets", f"{width}-{mode}")
            assert not report["failed"] and not report["unresolved"], report
            if folder := os.getenv("AMC_CHANGE_SET_SHOTS"):
                block.screenshot(path=Path(folder) / f"approval-{width}-{mode}.png", animations="disabled")


@SQLITE
def test_independent_review_and_undo_in_one_campaign(api, desk):  # noqa: F811
    tenant = desk.owner["tenant"]
    reviewer = desk.join("Reviewer", "admin")
    campaign, other = sorted(desk.data["campaigns"])
    titles = ["Gửi mẫu", "Đổi lịch", "Tư vấn"]
    draft = [desk.draft((title, f"Bản đầu {i}")) for i, title in enumerate(titles)]
    changes = ["Gửi mẫu vào thứ hai.", "Đổi lịch vào thứ ba.", "Tư vấn vào thứ tư."]
    reason = 'Khớp lịch mới <img src=x onerror="window.ran=1">'

    def versions():
        rows = api.get(desk.base + f"/campaigns/{campaign}/change-sets", headers=reviewer["headers"])
        rows.raise_for_status()
        by_id = {row["target_id"]: row for row in rows.json()["targets"]}
        return [(r["revision"], r["before"]) for r in (by_id[path.rsplit("/", 1)[1]] for path in draft)]

    def open_list(page):
        expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
        panel = page.locator("#change-sets")
        panel.get_by_label("Chiến dịch cần duyệt").select_option(campaign)
        return panel

    original = versions()
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            with signed_in(browser, origin, desk.editor, tenant, "deliverables", 820) as page:
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                expect(page.locator("#change-sets")).to_be_hidden()
            with signed_in(browser, origin, desk.owner, tenant, "deliverables", 1440) as page:
                panel = open_list(page)
                expect(panel.get_by_text("Không có thay đổi chờ duyệt.")).to_be_visible()
                panel.get_by_text("Đề xuất thay đổi", exact=True).press("Enter")
                form = panel.locator("#change-sets-new form")
                picker = form.get_by_label("Đối tượng")
                for i, title in enumerate(titles):
                    labels = picker.locator("option").all_text_contents()
                    picker.select_option(label=next(label for label in labels if title in label))
                    form.get_by_role("button", name="Thêm mục").press("Enter")
                    item = form.locator("article").nth(i)
                    expect(item.locator("pre")).to_have_text(original[i][1])
                    item.get_by_label("Nội dung mới").fill(changes[i])
                    page.keyboard.press("Tab")
                    expect(item.get_by_label("Lý do")).to_be_focused()
                    page.keyboard.insert_text(reason)
                # Reject switching the campaign while there are unsaved edits.
                selector = panel.get_by_label("Chiến dịch cần duyệt")
                selector.select_option(other)
                page.get_by_role("button", name="Ở lại").press("Enter")
                expect(selector).to_have_value(campaign)
                expect(form.get_by_label("Nội dung mới").last).to_have_value(changes[-1])
                form.get_by_role("button", name="Gửi duyệt").press("Enter")
                panel.locator("summary").filter(has_text=re.compile("^Chờ duyệt")).press("Enter")
                expect(panel.get_by_text("Chờ người khác duyệt.")).to_be_visible()
                expect(panel.get_by_role("checkbox")).to_have_count(0)
                assert versions() == original

            with signed_in(browser, origin, reviewer, tenant, "deliverables", 1440) as page:
                panel = open_list(page)
                panel.locator("summary").filter(has_text=re.compile("^Chờ duyệt")).press("Enter")
                expect(panel.get_by_text(reason, exact=True)).to_have_count(3)
                expect(panel.locator("img")).to_have_count(0)
                for i in (0, 2):
                    expect(panel.get_by_text(changes[i], exact=True)).to_be_visible()
                    panel.get_by_label(f"Nhận mục {i + 1}").press("Space")
                check_layout(page, panel)
                panel.get_by_role("button", name="Nhận 2 mục").press("Enter")
                expect(panel.get_by_text("Không có thay đổi chờ duyệt.")).to_be_visible()
                assert versions() == [(rev + 1, changes[i]) if i != 1 else (rev, text) for i, (rev, text) in enumerate(original)]
                panel.get_by_text("Lịch sử (1)", exact=True).press("Enter")
                panel.locator("summary").filter(has_text=re.compile("^Đã nhận 2/3")).press("Enter")
                expect(panel.get_by_text("Đã từ chối", exact=True)).to_be_visible()
                panel.get_by_role("button", name="Hoàn tác các mục đã nhận").press("Enter")
                expect(panel.locator("#change-sets-notice")).to_contain_text("Đã hoàn tác.")
                assert versions() == [(rev + (2 if i != 1 else 0), text) for i, (rev, text) in enumerate(original)]
                panel.get_by_text("Lịch sử (1)", exact=True).press("Enter")
                panel.locator("summary").filter(has_text=re.compile("^Đã hoàn tác")).press("Enter")
                expect(panel.get_by_role("button", name="Hoàn tác các mục đã nhận")).to_have_count(0)
        finally:
            browser.close()
