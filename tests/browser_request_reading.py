"""«Yêu cầu bằng lời»: written, corrected and carried into the two forms a person then sends, in Chromium (AD-28)."""
import json
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import account, api, create  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_visual_checks import contrast
from c3_task_fixtures import internal_workspace
from identity_fixtures import invite_member

SQLITE = pytest.mark.parametrize("api", ["sqlite"], indirect=True)
OUT = os.getenv("AMC_REQUEST_EVIDENCE")
WORDS = ("Mình muốn ra mắt cà phê rang mới của An Nhiên cho dân văn phòng ở Đà Nẵng, chạy trong 2 tháng trên Facebook. "
         "Mỗi tháng chi 15 triệu. <img src=x onerror=\"window.ran=1\"> nhé")


def opened(browser, origin, person, tenant, width, height=900):
    page = browser.new_context(viewport={"width": width, "height": height}, reduced_motion="reduce").new_page()
    page.failures, page.writes = [], []
    page.on("pageerror", lambda error: page.failures.append(str(error)))
    page.on("request", lambda request: page.writes.append(request.url.split("/api/")[1]) if request.method != "GET" and "/api/tenants/" in request.url else None)
    page.goto(origin + "/?workspace=" + tenant + "#/campaigns")
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(person["email"])
    login.get_by_label("Mật khẩu").fill(person["password"])
    login.get_by_role("button").click()
    expect(page.locator("#workspace")).to_be_visible()
    expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
    return page, page.locator("#request-reader")


def looks_right(page, part, name, flat=True):
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme)
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        if flat:  # the audit cannot read words on a gradient, which the older task panel has
            seen = contrast(page, part, theme)
            assert seen["checked"] >= 5 and not seen["failed"], json.dumps([theme, seen], ensure_ascii=False)
        if OUT:
            Path(OUT).mkdir(parents=True, exist_ok=True)
            page.locator(part).screenshot(path=str(Path(OUT) / f"{name}-{page.viewport_size['width']}-{theme}.png"))
    for control in page.locator(f"{part} :is(button,summary,select,textarea,input)").all():
        if control.is_visible():
            assert control.bounding_box()["height"] >= 44, control.evaluate("node => node.outerHTML")


def reach(page, control, text=None):
    """Tab to a control the way a person without a mouse does, then type into it or press Enter."""
    for _ in range(80):
        if control.evaluate("node => node === document.activeElement"):
            break
        page.keyboard.press("Tab")
    expect(control).to_be_focused()
    if text is None:
        page.keyboard.press("Enter")
    else:
        page.keyboard.press("Control+a")
        page.keyboard.press("Delete")
        page.keyboard.type(text)


@SQLITE
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_words_become_a_campaign_and_a_task_with_limits(api, width):  # noqa: F811
    actor, base, customer, brand, campaign = internal_workspace(api)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page, desk = opened(browser, origin, actor, actor["tenant"], width)
            expect(desk).to_be_visible()
            expect(desk.locator("form")).to_be_hidden()  # campaigns exist, so the list stays near the top
            fold = desk.locator("summary")
            fold.focus()
            page.keyboard.press("Enter")
            box = desk.get_by_label("Yêu cầu của bạn")
            reach(page, box, WORDS)
            reach(page, desk.get_by_role("button", name="Đọc yêu cầu"))
            notice = page.locator("#request-reader-notice")
            expect(notice).to_be_focused()
            expect(notice).to_contain_text("Đã có đủ các ý chính.")
            expect(desk.get_by_label("Trần chi phí truyền thông (đồng)")).to_have_value("30000000")
            expect(desk).to_contain_text("15.000.000 đồng mỗi tháng × 2 tháng = 30.000.000 đồng.")
            days = desk.get_by_label("Số ngày chạy")
            expect(days).to_have_value("60")
            row = desk.locator(".item", has=page.get_by_label("Nhóm khách hàng"))
            expect(row.locator(".state-chip")).to_have_text("Đã đọc")
            expect(desk.locator(".item", has=page.get_by_label("Con số cần đạt")).locator(".state-chip")).to_have_text("Chưa nêu")  # wanted, not needed
            people = desk.get_by_label("Nhóm khách hàng")
            reach(page, people, "")
            expect(row.locator(".state-chip")).to_have_text("Còn thiếu")
            expect(notice).to_contain_text("Còn thiếu 1 ý để lập kế hoạch: Nhóm khách hàng.")
            reach(page, people, "nhân viên văn phòng tại Hải Châu")
            expect(row.locator(".state-chip")).to_have_text("Bạn đã sửa")
            assert page.evaluate("window.ran") is None and desk.locator("img").count() == 0
            looks_right(page, "#request-reader", "request-reader")
            assert [url.split("/")[-1] for url in page.writes] == ["request-readings"]  # reading and correcting created nothing

            # A number the task form would refuse stays here, with its reason.
            reach(page, days, "400")
            reach(page, desk.get_by_role("button", name="Điền vào phiếu tạo chiến dịch"))
            expect(notice).to_contain_text("cần số nguyên từ 1 đến 180")
            expect(days).to_be_focused()
            reach(page, days, "45")

            reach(page, desk.get_by_role("button", name="Điền vào phiếu tạo chiến dịch"))
            form = page.locator("#campaign-form")
            expect(form).to_be_visible()
            expect(page.locator("#notice")).to_contain_text("chưa lưu")
            expect(form.locator("[name=brand_id]")).to_have_value(brand)
            expect(form.locator("[name=name]")).to_have_value("Cà phê rang mới của An Nhiên")
            expect(form.locator("[name=brief]")).to_have_value(WORDS + "\n\nĐã xem lại:\n- Mục tiêu: Ra mắt cà phê rang mới của An Nhiên cho dân văn phòng ở Đà Nẵng\n"
                "- Sản phẩm hoặc dịch vụ: cà phê rang mới của An Nhiên\n- Nhóm khách hàng: nhân viên văn phòng tại Hải Châu\n- Kênh: Facebook\n- Địa bàn: Đà Nẵng\n"
                "- Trần chi phí truyền thông (đồng): 30.000.000\n- Số ngày chạy: 45")
            expect(form.get_by_role("button")).to_be_focused()
            assert len(page.writes) == 1  # still nothing created
            with page.expect_response(lambda r: r.url.endswith("/campaigns") and r.request.method == "POST") as made:
                page.keyboard.press("Enter")
            assert made.value.status == 201, made.value.text()
            expect(page.locator("#notice")).to_have_text("Đã tạo chiến dịch.")

            page.evaluate("location.hash='#/campaigns'")
            expect(desk).to_be_visible()
            expect(page.locator("#campaigns-list")).to_contain_text("Cà phê rang mới của An Nhiên")
            panel = page.locator("#workforce-panel")
            expect(panel).not_to_have_attribute("inert", "")
            to_task = desk.get_by_role("button", name="Điền vào phiếu giao việc Marketing")
            panel.evaluate("node => node.inert=true")  # as while it is read again: a form filled now would be drawn over
            reach(page, to_task)
            expect(notice).to_contain_text("đang được tải lại")
            panel.evaluate("node => node.inert=false")
            reach(page, to_task)
            task = page.locator("#workforce-panel [data-task-entry]")
            expect(task).to_be_visible()
            expect(task.locator("[name=max_media_budget_vnd]")).to_have_value("30000000")
            expect(task.locator("[name=max_duration_days]")).to_have_value("45")
            expect(task.locator("[name=channel]")).to_have_value("Facebook")
            expect(task.locator("[name=buyer_action]")).to_have_value("")  # how people buy was not said, so the person chooses
            looks_right(page, "#workforce-panel [data-task-entry]", "task-form", flat=False)
            task.locator("[name=campaign]").select_option(made.value.json()["id"])
            task.locator("[name=buyer_action]").select_option("purchase")
            reach(page, task.locator("[name=requirements]"), "Nói rõ cách pha")
            reach(page, task.locator("[name=acceptance_criteria]"), "Có nút đặt mua")
            send = task.get_by_role("button", name="Xác nhận yêu cầu công việc")
            reach(page, task.locator("[name=max_duration_days]"), "")
            reach(page, send)
            expect(task.locator("[role=status]")).to_contain_text("Hai giới hạn đi cùng nhau.")
            reach(page, task.locator("[name=max_duration_days]"), "45")
            with page.expect_response(lambda r: r.url.endswith("/internal-tasks")) as sent:
                reach(page, send)
            assert sent.value.status == 201, sent.value.text()
            assert sent.value.request.post_data_json["intent"]["campaign_limits"] == {"max_media_budget_vnd": 30000000, "max_duration_days": 45}
            assert not page.failures, page.failures
        finally:
            browser.close()


@SQLITE
def test_an_empty_workspace_opens_the_block_and_a_lost_answer_keeps_the_words(api):  # noqa: F811
    owner, viewer = account(api, "AgencyA"), account(api, "Viewer")
    base = "/api/tenants/" + owner["tenant"]
    customer = create(api, base + "/clients", owner, {"name": "Client A"})["id"]
    brand = create(api, base + "/brands", owner, {"client_id": customer, "name": "Lá Me"})["id"]
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page, desk = opened(browser, origin, owner, owner["tenant"], 390)
            box = desk.get_by_label("Yêu cầu của bạn")
            expect(box).to_be_visible()  # nothing to list yet, so this is the first step
            box.fill("Vì sao quảng cáo Facebook không có đơn, tôi có 5 triệu")
            page.route("**/request-readings", lambda route: route.abort())
            desk.get_by_role("button", name="Đọc yêu cầu").click()
            expect(page.locator("#request-reader-notice")).to_contain_text("Lời bạn viết vẫn còn ở ô trên.")
            expect(box).to_have_value("Vì sao quảng cáo Facebook không có đơn, tôi có 5 triệu")
            page.unroute("**/request-readings")
            desk.get_by_role("button", name="Đọc yêu cầu").click()
            expect(desk.get_by_role("link", name="Tri thức, phần «Số liệu đã nhập»")).to_be_visible()
            expect(page.locator("#request-reader-notice")).to_contain_text("Còn thiếu")
            # An agency hands work over by a client brief, and there is no campaign yet.
            expect(desk.get_by_role("button", name="Điền vào phiếu giao việc Marketing")).to_be_hidden()

            # A form that already holds text is replaced only after a yes.
            desk.get_by_label("Sản phẩm hoặc dịch vụ").fill("áo lanh")
            page.evaluate("document.querySelector('#campaign-form [name=name]').value='Đang viết dở'")
            page.once("dialog", lambda dialog: dialog.dismiss())
            desk.get_by_role("button", name="Điền vào phiếu tạo chiến dịch").click()
            expect(desk).to_be_visible()
            assert page.locator("#campaign-form [name=name]").input_value() == "Đang viết dở"
            page.once("dialog", lambda dialog: dialog.accept())
            desk.get_by_role("button", name="Điền vào phiếu tạo chiến dịch").click()
            expect(page.locator("#campaign-form [name=name]")).to_have_value("Áo lanh")
            expect(page.locator("#campaign-brand")).to_have_value(brand)
            expect(page.locator("#campaign-form [name=objective]")).to_be_focused()  # the one field the words did not give
            assert not page.failures, page.failures

            reader, hidden = opened(browser, origin, viewer, owner["tenant"], 1440)
            expect(reader.locator("#campaigns-list")).to_be_visible()
            expect(hidden).to_be_hidden()
        finally:
            browser.close()
