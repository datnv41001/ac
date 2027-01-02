"""On the screens people already open: more attempts for an action that used up its own, and a document sent again as it is."""
from datetime import datetime, timedelta
import os
from pathlib import Path
import re

from playwright.sync_api import expect
import pytest

from browser_c3_content_gate import client  # noqa: F401 -- file-backed browser database
from browser_decision_screens import MARKUP, SQLITE, screen
from browser_handoff_outcome import looks_right
from browser_open_points import fits, press
from campaign_planner_fixtures import CASES
from test_channel_editions import sqlite_channel, workforce  # noqa: F401
from test_effect_preview import Gateway
from test_handoff_outcome import Journey

ROOT = Path(__file__).parents[1]


def shot(part, name):
    if folder := os.getenv("RUN_AGAIN_SHOTS"):
        part.screenshot(path=f"{folder}/{name}.png")


@pytest.mark.parametrize("script", ["run-again.js", "handoff-desk.js"])
def test_every_translated_refusal_still_exists_on_the_server(script):
    known = re.findall(r"^    \['([A-Z][^']+)',", (ROOT / "app/static" / script).read_text("utf8"), re.M)
    server = "".join((ROOT / "app" / name).read_text("utf8") for name in ("run_again.py", "delivery.py"))
    assert known and [text for text in known if text not in server] == []


@SQLITE
def test_an_approver_opens_more_attempts_by_keyboard(api, workforce, monkeypatch):  # noqa: F811
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, CASES[1])
    owner = workforce[0]
    desk = Gateway(api, workforce[3], owner, doc, snap, plan, editor)
    for action in ("bai-dang", "bai-khac"):
        desk.authorized(action)
        for _ in range(3):
            desk.send("execute", action, outcome="temporary_failure")

    def opened(page):
        panel = page.locator("#campaign-engine")
        panel.locator("#engine-select").select_option(plan["campaign_id"])
        return panel, lambda action: panel.locator(f'.engine-row[data-entity="{action}"]')

    more = "Cho phép thêm 3 lượt thử"
    with screen(owner, owner["tenant"], "campaigns") as page:  # the scheduler reads who is needed and gets no button
        _, row = opened(page)
        expect(row("bai-dang")).to_contain_text("Đã dùng hết lượt thử nên việc này không tự chạy lại.")
        expect(row("bai-dang")).to_contain_text("cần một người duyệt khác cho phép thêm lượt thử")
        for name in (more, "Thử lại"):
            expect(row("bai-dang").get_by_role("button", name=name, exact=True)).to_have_count(0)
    with screen(desk.authorizer, owner["tenant"], "campaigns") as page:
        panel, row = opened(page)
        press(page, row("bai-dang").get_by_role("button", name=more, exact=True))
        expect(row("bai-dang")).to_contain_text("Đợt thử 2: đã dùng 0/3 lượt.")
        expect(row("bai-dang")).to_be_focused()
        expect(row("bai-dang").get_by_role("button", name=more, exact=True)).to_have_count(0)
        press(page, row("bai-dang").get_by_text("Các đợt thử trước (1)", exact=True))
        expect(row("bai-dang")).to_contain_text("Đợt 1: đã dùng 3/3 lượt · Trang web · cho phép chạy: bạn · kết thúc lúc ")
        fits(page, row("bai-dang"))
        shot(row("bai-dang"), "attempts-390")
        for theme in ("light", "dark"):
            page.emulate_media(color_scheme=theme)
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
        press(page, row("bai-dang").get_by_role("button", name="Chạy mô phỏng", exact=True))
        expect(row("bai-dang")).to_contain_text("Đã thực thi mô phỏng")

        # a colleague moved the other action while this screen was open: neither the move nor the permission lands on top of it
        seen = next(a for a in desk.view()["actions"] if a["id"] == "bai-khac")
        desk.send("retarget_action", "bai-khac", target=desk.target("landing"), expected_revision=seen["revision"])
        for name in (more, "Lưu đích đến mới"):
            if name != more:
                press(page, row("bai-khac").get_by_text("Đổi đích đến", exact=True))
            press(page, row("bai-khac").get_by_role("button", name=name, exact=True))
            expect(row("bai-khac").locator(".engine-error").last).to_contain_text("Có người vừa đổi việc này sau khi bạn mở màn hình.")
        press(page, panel.get_by_role("button", name="Tải lại trạng thái"))
        expect(row("bai-khac")).to_contain_text("Các đợt thử trước (1)")
        press(page, row("bai-khac").get_by_role("button", name="Cho phép chạy", exact=True))
        expect(row("bai-khac")).to_contain_text("Đợt thử 2: đã dùng 0/3 lượt.")
    rows = {a["id"]: a for a in desk.view()["actions"]}
    assert (rows["bai-dang"]["state"], rows["bai-dang"]["attempts"], rows["bai-khac"]["attempt_budget"]["number"]) == ("executed", 1, 2)


@SQLITE
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_a_refused_document_is_sent_again_from_the_desk(api, workforce, width):  # noqa: F811
    j = Journey(api, workforce)
    j.work()
    j.qa()
    j.rights(j.alice)
    first = j.share()
    assert j.decide(j.alice, first, "rejected", "Chưa thấy giá").status_code == 200
    tenant = j.owner["tenant"]
    with screen(j.editor, tenant, "deliverables") as page:  # an editor corrects; sending is the decision of an approver
        expect(page.locator("#handoff-desk .state-chip")).to_have_text("Khách trả lại để sửa")
        expect(page.get_by_text("Gửi lại đúng bản này", exact=True)).to_have_count(0)
    with screen(j.owner, tenant, "deliverables") as page:
        page.set_viewport_size({"width": width, "height": 900})
        row = page.locator("#handoff-desk .handoff-row")
        # The desk can mount before the workspace removes its loading cover.
        expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
        expect(row).to_be_visible()
        state = page.locator("#handoff-state")
        if width == 390:
            with page.expect_response(lambda r: "/handoffs?state=returned_by_customer" in r.url):
                state.select_option("returned_by_customer")
            expect(row).to_be_visible()
        press(page, row.get_by_text("Gửi lại đúng bản này", exact=True))
        deadline, message = row.get_by_label("Hạn trả lời mới"), row.get_by_label("Lời nhắn cho khách")
        send = row.get_by_role("button", name="Gửi lại cho khách")
        deadline.fill((datetime.now() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"))
        message.fill("Giá ở trang hai. " + MARKUP)
        search = page.locator("#handoff-search")
        search.fill("tìm bản khác")
        search.press("Enter")
        stay = page.get_by_role("button", name="Ở lại", exact=True)
        expect(stay).to_be_visible()
        stay.press("Enter")
        expect(search).to_have_value("")
        state.select_option("with_customer")
        expect(stay).to_be_visible()
        stay.press("Enter")
        expect(state).to_have_value("returned_by_customer" if width == 390 else "")
        expect(message).to_have_value("Giá ở trang hai. " + MARKUP)
        press(page, send)
        expect(row.get_by_role("alert")).to_have_text("Chưa gửi lại được. Hạn trả lời phải ở sau thời điểm này.")
        page.emulate_media(reduced_motion="reduce")  # colours are read at rest, not in the middle of the change of theme
        looks_right(page, "#handoff-desk")
        shot(page.locator("#handoff-desk"), f"resend-{width}")
        # a draft saved on another screen draws this desk again: the text, the deadline and the open form are still there
        page.evaluate("location.hash='/reviews'")
        panel = page.locator("#review-panel")
        press(page, panel.get_by_text("Soạn và bàn giao cho khách", exact=True))
        panel.get_by_label("Tiêu đề gửi khách").fill("Tờ rơi phòng khám")
        panel.get_by_label("Nội dung khách sẽ xem").fill("Đặt lịch trước 24 giờ.")
        page.evaluate("document.querySelector('#handoff-desk .handoff-row').dataset.old='1'")
        press(page, panel.get_by_role("button", name="Tạo bản nháp"))
        expect(page.locator("#handoff-desk .handoff-row:not([data-old])")).to_have_count(1)
        page.evaluate("location.hash='/deliverables'")
        expect(message).to_have_value("Giá ở trang hai. " + MARKUP)
        deadline.fill((datetime.now() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M"))
        press(page, send)
        if width == 390:
            expect(page.locator("#handoff-status")).to_contain_text("Đã gửi lại cho khách.", timeout=20000)
            expect(row).to_have_count(0)
            expect(state).to_be_focused()
            expect(state).to_have_value("returned_by_customer")
            state.select_option("with_customer")
        expect(row.locator(".state-chip")).to_have_text("Chờ khách quyết định", timeout=20000)
        expect(row).to_contain_text("Đã gửi phiên bản 2 (lần lưu 1), cùng nội dung với phiên bản 1 lúc ")
        if width != 390:
            expect(row).to_be_focused()
        expect(row.get_by_text("Gửi lại đúng bản này", exact=True)).to_have_count(0)
        expect(page.locator("#review-panel").get_by_role("button", name=first["title"], include_hidden=True)).to_have_count(2)  # the list of sendings was read again
        # The previous rejection belongs to v1 even after the agency sends v2.
        press(page, row.get_by_role("button", name="Xem bản khách đã phản hồi"))
        article = page.locator("#review-panel article")
        expect(article).to_contain_text("Chưa thấy giá")
        assert "review=" + first["id"] in page.url
        page.go_back()
        press(page, row.get_by_role("button", name="Xem bản đã gửi"))
        expect(article).to_contain_text("Phiên bản 2")
        assert "review=" + first["id"] not in page.url
    with screen(j.alice, tenant, "reviews") as page:
        page.set_viewport_size({"width": width, "height": 900})
        page.locator("#review-panel").get_by_role("button", name="v2").press("Enter")
        expect(page.get_by_text("Gửi lại đúng nội dung của phiên bản 1, không có thay đổi. Giá ở trang hai. " + MARKUP)).to_be_visible()
        page.get_by_role("button", name="Duyệt phiên bản này").press("Enter")
        expect(page.locator("#review-panel").get_by_role("button", name="v2 · Khách đã duyệt")).to_be_visible(timeout=20000)
    assert j.at_run()["state"] == "customer_approved"
