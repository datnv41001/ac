"""AD-42 on the screen: a customer decides on a shared document and the editor of the agency finds the answer, its reason and the draft to correct."""
from contextlib import contextmanager
import os

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import agency, api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_visual_checks import contrast
from test_handoff_outcome import SQLITE, Journey
from test_workforce import workforce  # noqa: F401

REASON = 'Thiếu giá bán <img src=x onerror="window.ran=1">'


@contextmanager
def signed_in(browser, origin, person, tenant, where, width):
    context = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce")
    page, errors = context.new_page(), []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(origin + "/?workspace=" + tenant + "#/" + where)
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(person["email"])
    login.get_by_label("Mật khẩu").fill(person["password"])
    login.get_by_role("button").click()
    expect(page.locator("#workspace")).to_be_visible()
    yield page
    assert not errors and page.evaluate("window.ran") is None
    context.close()


def looks_right(page, selector):
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme)
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        page.evaluate("()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        seen = contrast(page, selector, theme)
        assert not seen["failed"], seen["failed"]
    for control in page.locator(selector + " :is(button,summary)").all():
        assert control.bounding_box()["height"] >= 44


@SQLITE
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_the_answer_of_the_customer_reaches_the_editor(api, workforce, width):  # noqa: F811
    j = Journey(api, workforce)
    j.work()
    j.qa()
    review = j.share()
    tenant, did = j.owner["tenant"], j.doc.rsplit("/", 1)[1]
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            # Without the right the customer reads the document and finds nothing to decide with.
            j.rights(j.alice, can_decide=False)
            with signed_in(browser, origin, j.alice, tenant, "reviews", width) as page:
                page.locator("#review-panel").get_by_role("button", name=review["title"]).press("Enter")
                expect(page.get_by_role("button", name="Gửi bình luận")).to_be_visible()
                expect(page.get_by_role("button", name="Từ chối", exact=True)).to_have_count(0)
                page.evaluate("location.hash='/workforce'")
                expect(page.locator("#handoff-runs")).to_be_hidden()
            j.rights(j.alice)
            with signed_in(browser, origin, j.alice, tenant, "reviews", width) as page:
                page.locator("#review-panel").get_by_role("button", name=review["title"]).press("Enter")
                page.get_by_label("Ý kiến của bạn").fill(REASON)
                page.get_by_role("button", name="Từ chối", exact=True).press("Enter")
                expect(page.get_by_text("Khách từ chối — " + REASON)).to_be_visible()

            with signed_in(browser, origin, j.editor, tenant, "deliverables", width) as page:
                row = page.locator("#handoff-desk .handoff-row")
                for again in (False, True):  # the same after a reload of the workspace
                    expect(row).to_have_count(1)
                    if again:
                        page.evaluate("document.querySelector('#handoff-desk .handoff-row').remove()")
                        page.locator("#refresh").press("Enter")
                    expect(row.locator(".state-chip")).to_have_text("Khách trả lại để sửa")
                    expect(row.get_by_text("Lý do: " + REASON, exact=True)).to_be_visible()
                    expect(row).to_contain_text("Khách từ chối phiên bản 1 (lần lưu 1) lúc ")
                    expect(row.get_by_text("Việc tiếp theo: sửa theo lý do của khách, gửi QA, rồi gửi khách bản mới.", exact=True)).to_be_visible()
                    seen, repair = (row.get_by_role("button", name=name, exact=True).bounding_box() for name in ("Xem bản đã gửi", "Mở bản cần sửa"))
                    assert seen["height"] == repair["height"]
                    expect(row).to_contain_text("Client A")
                    expect(row.locator("img")).to_have_count(0)
                origin_of = row.locator("summary")
                origin_of.focus()
                page.keyboard.press("Enter")
                expect(row.get_by_text("Bản khách nhận: phiên bản 1 (lần lưu 1), gửi lúc")).to_be_visible()
                expect(row.get_by_text("Kế hoạch: tài liệu này không được làm từ một kế hoạch chiến dịch.")).to_be_visible()
                looks_right(page, "#handoff-desk")
                if folder := os.getenv("HANDOFF_SHOTS"):
                    page.locator("#handoff-desk").screenshot(path=f"{folder}/handoff-{width}.png")
                page.evaluate("location.hash='/workforce'")
                runs = page.locator("#handoff-runs .handoff-row")
                expect(runs).to_contain_text("Lượt chạy " + j.run[:8])
                expect(runs.locator(".state-chip")).to_have_text("Khách trả lại để sửa")
                looks_right(page, "#handoff-runs")
                # The two lists of runs say the same as the handoff screen, not where the worker left the run.
                page.locator("#workforce-panel").get_by_text("Điều phối Marketing AI", exact=True).press("Enter")
                expect(page.locator("#workforce-panel").get_by_role("heading", name="· Khách trả lại để sửa")).to_be_visible()
                page.evaluate("location.hash='/overview'")
                page.locator("#command-campaign").select_option(j.scope.campaign)
                expect(page.locator("#command-runs .state-chip")).to_have_text("Khách trả lại để sửa")
                expect(page.locator("#command-runs .state-chip")).to_have_attribute("data-tone", "attention")
                page.evaluate("location.hash='/deliverables'")
                row.get_by_role("button", name="Mở bản cần sửa").press("Enter")
                pick = page.get_by_label("Bản làm việc")
                expect(pick).to_be_focused()
                expect(pick).to_have_value(did)
                expect(page.locator("#notice")).to_have_text("Khách trả lại phiên bản 1. Lý do: " + REASON)
                page.get_by_label("Nội dung khách sẽ xem").fill("Sổ tay A5, 80 trang, giá 20.000 đồng.")
                page.get_by_role("button", name="Lưu bản sửa").press("Enter")
                page.evaluate("location.hash='/deliverables'")
                expect(row.locator(".state-chip")).to_have_text("Đang sửa")
                expect(row).to_contain_text("Lần trước: Khách từ chối phiên bản 1")
        finally:
            browser.close()
    assert j.at_run()["state"] == "editing"
