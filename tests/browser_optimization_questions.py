"""On the campaign screen one approver registers a question after reading its size and days, reads it on its day, and another one accepts it."""
import json
import os

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import agency, api  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_visual_checks import contrast
from test_optimization_questions import RFQ, Desk
from test_spend_lock import approved_plan


def looks_right(page):
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme)
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        seen = contrast(page, "#optimization-questions", theme)
        assert not seen["failed"], json.dumps([theme, seen["failed"]])
    for control in page.locator("#optimization-questions :is(button,summary,input,select)").all():
        if control.is_visible():
            assert control.bounding_box()["height"] >= 44


def sign_in(browser, origin, desk, person, width=1440, errors=None):
    page = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce").new_page()
    page.on("pageerror", lambda e: errors is None or errors.append(str(e)))
    page.goto(origin + "/?workspace=" + desk.tenant + "#/campaigns")
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(person["email"])
    login.get_by_label("Mật khẩu").fill(person["password"])
    login.get_by_role("button").click()
    page.locator("#engine-select").select_option(desk.cid)
    return page


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_an_answer_of_an_earlier_plan_offers_no_decision(api, agency, monkeypatch):  # noqa: F811
    desk = Desk(api, agency, RFQ, monkeypatch)
    asked = desk.register()
    desk.travel(asked["starts_on"], 3600)
    desk.visitors("old-page", asked["per_group"], 1)
    desk.visitors("new-page", asked["per_group"], asked["per_group"])
    desk.travel(asked["schedule"][-1]["opens_on"])
    desk.send("propose_optimization", desk.owner, proposal_id=desk.look(asked)["id"])
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            row = sign_in(browser, origin, desk, desk.approver).locator("#optimization-questions article")
            expect(row.get_by_role("button", name="Duyệt đề xuất này")).to_be_visible()
            desk.offset = desk.offset * 0  # the brief of the fixture ends before the planned day
            approved_plan(api, desk.owner, desk.base, desk.root, desk.approved["manifests"]["landing"]["id"], 1, 30000)
            row = sign_in(browser, origin, desk, desk.approver).locator("#optimization-questions article")
            expect(row).to_contain_text("Câu trả lời này thuộc về kế hoạch cũ")
            expect(row.get_by_role("button", name="Duyệt đề xuất này")).to_have_count(0)
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_a_question_goes_from_its_size_to_an_accepted_answer(api, agency, monkeypatch, width):  # noqa: F811
    desk = Desk(api, agency, RFQ, monkeypatch)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        errors = []
        try:
            def screen(person):
                return sign_in(browser, origin, desk, person, width, errors)

            page = screen(desk.owner)
            part = page.locator("#optimization-questions")
            expect(part.locator(".questions-standing")).to_contain_text("HOLD")
            expect(part.locator(".questions-standing")).to_contain_text("Chưa có câu hỏi nào được đăng ký")
            # an action scheduled meanwhile on the same screen can be chosen without opening the page again
            desk.send("schedule", desk.owner, action_id="third-page", deliverable_id=desk.document, expected_revision=1, expected_digest="a" * 64,
                      cost_vnd=0, due_at=desk.now())
            part.get_by_role("button", name="Tải lại").click()
            expect(part.locator("option[value=third-page]")).to_have_count(2)
            part.get_by_text("Đặt câu hỏi mới", exact=True).focus()
            page.keyboard.press("Enter")
            form = part.locator("form").first
            form.locator("select").nth(0).select_option("old-page")
            form.locator("select").nth(1).select_option("new-page")
            for label, value in (("Vì sao phương án mới", "Trang mới <b>nêu rõ</b> thời gian giao hàng "), ("Tỷ lệ hiện tại", "10"), ("Mức tăng nhỏ nhất", "60"),
                                 ("Số khách mỗi ngày", "6"), ("Theo dõi mỗi khách", "3")):
                form.get_by_label(label).fill(value)
            form.get_by_label("Đếm điều gì").select_option("rfq.qualified")
            expect(part.get_by_role("button", name="Đăng ký câu hỏi")).to_have_count(0)  # the size is read first
            part.get_by_role("button", name="Tải lại").click()
            expect(page.locator("#questions-notice")).to_contain_text("Đóng biểu mẫu")
            expect(form.get_by_label("Tỷ lệ hiện tại")).to_have_value("10")  # typed text stays
            form.get_by_label("Số lần xem kết quả").select_option("4")
            form.get_by_role("button", name="Xem cỡ mẫu và số ngày").click()
            expect(part.get_by_text("khách mỗi nhóm, tổng")).to_be_visible()
            expect(part.get_by_text("chỉ đủ cho 1 lần xem")).to_be_visible()
            form.get_by_label("Số lần xem kết quả").select_option("1")
            form.get_by_label("Tỷ lệ hiện tại").fill("12")
            expect(part.get_by_role("button", name="Đăng ký câu hỏi")).to_have_count(0)  # other terms, another size
            form.get_by_label("Tỷ lệ hiện tại").fill("10")
            form.get_by_label("Tỷ lệ hiện tại").press("Enter")
            looks_right(page)
            part.get_by_role("button", name="Đăng ký câu hỏi").click()
            expect(page.locator("#questions-notice")).to_be_focused()
            [asked] = desk.listed()["questions"]
            assert (asked["baseline_bp"], asked["lift_bp"], asked["follow_up_days"]) == (1000, 6000, 3)
            row = part.locator("article")
            expect(row).to_contain_text("Trang mới <b>nêu rõ</b> thời gian giao hàng")
            expect(row).to_contain_text("Lần xem kế tiếp")
            expect(row.get_by_role("button", name="Xem kết quả theo kế hoạch")).to_have_count(0)

            desk.travel(asked["starts_on"], 3600)
            n = asked["per_group"]
            desk.visitors("old-page", n, 1)
            desk.visitors("new-page", n, n)
            desk.travel(asked["schedule"][0]["opens_on"])
            page = screen(desk.owner)
            part = page.locator("#optimization-questions")
            expect(part.locator(".questions-standing")).to_contain_text("Đã đến ngày xem kết quả")
            part.get_by_role("button", name="Xem kết quả theo kế hoạch").click()
            expect(part.locator(".questions-standing")).to_have_text("Đổi sang phương án mới")
            expect(part.locator("article")).to_contain_text(f"Bản đang dùng: 1 trên {n} khách. Phương án mới: {n} trên {n} khách.")
            looks_right(page)
            part.get_by_role("button", name="Đề xuất làm theo câu trả lời này").click()
            expect(part.get_by_text("Đã đề xuất. Cần một người duyệt khác.")).to_be_visible()

            theirs = screen(desk.approver).locator("#optimization-questions")
            theirs.get_by_role("button", name="Duyệt đề xuất này").click()
            expect(theirs.get_by_text("Đã được một người khác duyệt.")).to_be_visible()
        finally:
            browser.close()
    assert not errors
    [ready] = desk.listed()["approved"]
    assert (ready["verdict"], ready["approved_by"]) == ("change", desk.approver["id"])
