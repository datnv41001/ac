"""C9 in the browser: notes are pasted, each sentence is taken or let go by keyboard alone, what is missing is asked for, and the person
in charge finds the task in «Việc chờ bạn» and closes it. Three widths, light and dark. All names and notes are made up."""
import json
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_post_board import choose, reach
from browser_visual_checks import contrast, no_motion
from test_claim_desk import reader
from test_meeting_tasks import MET, Meeting

MARKUP = "<img src=x onerror=document.title='x'>"
NOTES = f"""Họp đầu tuần {MARKUP}
Lan viết bài Zalo về ghế gỗ, xong thứ sáu tuần sau.
Anh Bình gửi báo giá cho đại lý thứ sáu tới.
Cần chụp lại ảnh gian hàng.
Anh Bình không nhận việc này.
Khách khen ghế mới.
Ai phụ trách in tờ rơi?"""
READINGS = []


@pytest.fixture
def desk(api, agency):
    return Meeting(api, agency)


@pytest.fixture
def screen(desk):
    """Opens a screen for one person in a browser far from Vietnam."""
    errors = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None, args=["--lang=en-US"])

        def enter(actor, view="campaigns"):
            page = browser.new_context(viewport={"width": 1440, "height": 900}, timezone_id="America/Los_Angeles", locale="en-US", reduced_motion="reduce").new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"{origin}/?workspace={desk.owner['tenant']}#/{view}")
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(actor["email"])
            login.get_by_label("Mật khẩu").fill(actor["password"])
            login.get_by_label("Mật khẩu").press("Enter")
            expect(page.locator("#workspace")).to_be_visible()
            expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
            if view == "campaigns":
                choose(page, page.get_by_label("Thương hiệu của cuộc họp"), desk.brand)
            return page

        yield enter
        browser.close()
    assert not errors, errors


def audit(page, stage, tmp_path):
    out = Path(os.getenv("AMC_MEETING_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    block = page.locator("#meeting-tasks")
    for width, height in ((1440, 900), (820, 1000), (390, 844)):
        page.set_viewport_size({"width": width, "height": height})
        for mode in ("light", "dark"):
            page.emulate_media(color_scheme=mode, reduced_motion="reduce")
            expect(page.locator("html")).to_have_attribute("data-theme", mode)
            page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width)
            report = contrast(page, "#meeting-tasks", f"{stage}-{width}-{mode}")
            assert not report["failed"] and not report["unresolved"], report
            assert not no_motion(page)
            small = block.locator("button:visible,select:visible,input:visible,summary:visible").evaluate_all(
                "els => els.filter(e => e.getBoundingClientRect().height < 44).map(e => e.outerHTML.slice(0, 90))")
            assert not small, (stage, width, small)
            READINGS.append({"stage": stage, "width": width, "theme": mode, "minimum_ratio": report["minimum_ratio"]})
            block.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")
    (out / "metrics.json").write_text(json.dumps({"synthetic": True, "readings": READINGS}, indent=2), encoding="utf-8")
    page.set_viewport_size({"width": 1440, "height": 900})


def press(page, target):
    reach(page, target)
    page.keyboard.press("Enter")


def paste(page, text, day=MET):
    """Opens the form and reads the notes. The date field of this browser takes month, day and year."""
    block = page.locator("#meeting-tasks")
    if not page.locator("#meeting-tasks-new").evaluate("node => node.open"):
        press(page, page.locator("#meeting-tasks-new > summary"))
    reach(page, block.get_by_label("Ngày họp"))
    page.keyboard.type(day.strftime("%m%d%Y"))
    assert block.get_by_label("Ngày họp").input_value() == day.isoformat()
    reach(page, block.get_by_label("Ghi chép cuộc họp"))
    page.keyboard.press("Control+a")
    page.keyboard.insert_text(text)
    press(page, block.get_by_role("button", name="Tìm việc"))


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_notes_become_tasks_one_by_one_and_the_person_in_charge_closes_theirs(desk, screen, tmp_path):
    twin = reader(desk.api, desk.owner, "editor")
    desk.name(twin, "Trần Bình")
    lan = screen(desk.lan)
    block, listed, told = lan.locator("#meeting-tasks"), lan.locator("#meeting-tasks-list"), lan.locator("#meeting-tasks-read-notice")
    expect(listed).to_have_text("Chưa có việc sau họp. Lập ở Dán ghi chép.")
    paste(lan, NOTES)
    expect(told).to_contain_text("Tìm thấy 2 câu giống việc.")
    expect(told).to_be_focused()
    expect(block).to_contain_text("AMC không giữ ghi chép này. Chỉ câu gốc của việc bạn nhận được lưu lại.")
    expect(block.get_by_role("button", name="Nhận tất cả")).to_have_count(0)
    post, quote = (block.get_by_role("region", name=f"Đề xuất {n} trên 2") for n in (1, 2))
    expect(post.locator("blockquote")).to_have_text("«Lan viết bài Zalo về ghế gỗ, xong thứ sáu tuần sau.»")
    expect(post.get_by_label("Hạn", exact=True)).to_have_value("2027-01-08")
    expect(post.get_by_label("Người làm")).to_have_value(desk.lan["id"])
    expect(post.get_by_label("Đưa vào")).to_have_value("post")
    expect(post.get_by_label("Kênh của bài")).to_have_value("zalo")
    # the sentences that refuse, or are refused by the next one, and the question stand apart
    for reason, words in (("Câu sau nói lại ý này", "Cần chụp lại ảnh gian hàng."), ("Câu hỏi", "Ai phụ trách in tờ rơi?")):
        expect(block.get_by_role("region", name=reason)).to_contain_text(words)
    look = block.locator("summary", has_text="Xem ghi chép")
    press(lan, look)
    assert block.locator("mark").all_inner_texts() == ["Lan viết bài Zalo về ghế gỗ, xong thứ sáu tuần sau.", "Anh Bình gửi báo giá cho đại lý thứ sáu tới."]
    expect(block.locator(".meeting-notes")).to_contain_text(MARKUP)
    assert block.locator("img").count() == 0
    audit(lan, "proposals", tmp_path)

    # a post becomes a card, and the board shows it at once
    choose(lan, lan.get_by_label("Thương hiệu của lịch"), desk.brand)
    press(lan, post.get_by_role("button", name="Nhận việc này"))
    expect(post).to_contain_text("Đã nhận")
    expect(lan.locator("#post-board-view .post-tile")).to_contain_text("Lan viết bài Zalo về ghế gỗ")
    expect(quote.get_by_role("heading")).to_be_focused()

    # two people of one name and two Fridays: nothing is filled in, both are asked for
    expect(quote.get_by_label("Người làm")).to_have_value("")
    expect(quote.get_by_label("Hạn", exact=True)).to_have_value("")
    expect(quote).to_contain_text("Có 2 đồng nghiệp hợp với tên «Bình».")
    press(lan, quote.get_by_role("button", name="Nhận việc này", exact=True))
    expect(quote.get_by_role("status")).to_have_text("Chưa có người làm và hạn. Hãy điền, hoặc bấm «Nhận việc này, điền sau».")
    expect(quote.get_by_label("Người làm")).to_be_focused()
    audit(lan, "asked", tmp_path)
    choose(lan, quote.get_by_label("Người làm"), desk.binh["id"])
    press(lan, quote.get_by_role("group", name="Chọn hạn").get_by_role("button", name="Thứ sáu 08/01/2027"))
    expect(quote.get_by_label("Hạn", exact=True)).to_have_value("2027-01-08")
    press(lan, quote.get_by_role("button", name="Nhận việc này", exact=True))
    expect(listed.get_by_role("article")).to_have_count(2)

    # the question is taken on purpose, with the person and the day left open
    asked = block.get_by_role("region", name="Câu hỏi")
    press(lan, asked.get_by_role("button", name="Vẫn lập việc"))
    expect(asked.get_by_role("heading")).to_be_focused()
    press(lan, asked.get_by_role("button", name="Nhận việc này", exact=True))
    press(lan, asked.get_by_role("button", name="Nhận việc này, điền sau"))
    expect(listed.get_by_role("article")).to_have_count(3)
    expect(listed).to_contain_text("Chưa có người làm")
    expect(listed).to_contain_text("Chưa có hạn")
    audit(lan, "list", tmp_path)

    # the same notes again: taken sentences are known
    paste(lan, NOTES)
    expect(block.locator("#meeting-tasks-result").get_by_text("Đã nhận trước đây")).to_have_count(3)
    expect(block.get_by_role("button", name="Nhận việc này")).to_have_count(0)
    assert len(desk.tasks()) == 3

    # the colleague reads it in the overview, follows it, and closes it
    binh = screen(desk.binh, "overview")
    link = binh.locator("#my-work-list").get_by_role("link", name="Việc sau họp: Anh Bình gửi báo giá cho đại lý thứ sáu tới")
    expect(binh.locator("#my-work-list .item")).to_contain_text("Bạn được giao việc này sau họp")
    press(binh, link)
    expect(binh.locator("#meeting-tasks")).to_be_focused()
    expect(binh.get_by_label("Thương hiệu của cuộc họp")).to_have_value(desk.brand)
    task = binh.locator("#meeting-tasks-list").get_by_role("article").filter(has_text="Anh Bình gửi báo giá")
    press(binh, task.get_by_role("button", name="Đã xong"))
    expect(binh.locator("#meeting-tasks-notice")).to_contain_text("Đã xong «Anh Bình gửi báo giá")
    expect(binh.locator("#meeting-tasks-notice")).to_be_focused()
    expect(binh.locator("#meeting-tasks-list summary", has_text="Đã xong hoặc đã bỏ (1)")).to_be_visible()
    expect(binh.locator("#meeting-tasks-list").get_by_role("button", name="Đã xong: Ai phụ trách")).to_have_count(0)  # not theirs
    binh.evaluate("location.hash='#/overview'")
    expect(binh.locator("#my-work-list")).to_have_text("Không có việc nào chờ bạn.")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_dropped_sentence_comes_back_a_lost_answer_keeps_the_notes_and_a_viewer_only_reads(desk, screen, tmp_path):
    lan = screen(desk.lan)
    audit(lan, "empty", tmp_path)
    block = lan.locator("#meeting-tasks")
    lan.route("**/meeting-tasks/readings", lambda route: route.abort())
    paste(lan, "Bình gửi báo giá cho đại lý trước 15/01/2027.")
    expect(lan.locator("#meeting-tasks-read-notice")).to_contain_text("Ghi chép vẫn còn ở ô trên.")
    lan.unroute("**/meeting-tasks/readings")
    lan.locator("#refresh").click()  # the workspace is read again, the pasted words stay
    expect(block.get_by_label("Ghi chép cuộc họp")).to_have_value("Bình gửi báo giá cho đại lý trước 15/01/2027.")
    press(lan, block.get_by_role("button", name="Tìm việc"))
    only = block.get_by_role("region", name="Đề xuất 1 trên 1")
    expect(only.get_by_label("Hạn", exact=True)).to_have_value("2027-01-14")
    expect(only).to_contain_text("nên hạn là hết ngày liền trước")
    press(lan, only.get_by_role("button", name="Bỏ", exact=True))
    expect(only).to_contain_text("Không lưu gì từ câu này.")
    assert desk.tasks() == []
    press(lan, only.get_by_role("button", name="Lấy lại"))
    expect(only.get_by_label("Hạn", exact=True)).to_have_value("2027-01-14")
    press(lan, only.get_by_role("button", name="Nhận việc này", exact=True))
    article = block.get_by_role("article")
    expect(article).to_have_count(1)
    press(lan, article.locator("summary", has_text="Sửa việc"))
    reach(lan, article.get_by_label("Việc", exact=True))
    lan.keyboard.press("Control+a")
    lan.keyboard.type("Báo giá ghế")
    audit(lan, "edit", tmp_path)
    press(lan, article.get_by_role("button", name="Lưu việc", exact=True))
    expect(article.get_by_role("heading")).to_have_text("Báo giá ghế")

    # the words of the task stand earlier in the notes as well, after a letter outside the basic plane: only its own sentence is marked
    paste(lan, "Khách chê lần trước xưởng in tờ rơi bị mờ 😀.\n\ufeffHai bên thống nhất.\n- in tờ rơi")
    press(lan, block.locator("summary", has_text="Xem ghi chép"))
    expect(block.locator("mark")).to_have_text("in tờ rơi")
    assert block.locator("mark").evaluate("node => node.previousSibling.textContent").endswith("thống nhất.\n- ")
    # an editor does not take over the task of a colleague, and takes back what they dropped themselves
    article.locator("summary", has_text="Sửa việc").click()
    expect(article.get_by_label("Người làm")).to_be_disabled()
    expect(article).to_contain_text("Chỉ người làm hoặc người quản trị giao việc này cho người khác được.")
    audit(lan, "fixed", tmp_path)
    article.locator("summary", has_text="Sửa việc").click()
    only.get_by_role("button", name="Bỏ", exact=True).click()
    press(lan, article.get_by_role("button", name="Bỏ việc"))
    expect(lan.locator("#meeting-tasks-notice")).to_contain_text("Đã bỏ «Báo giá ghế».")
    lan.locator(".meeting-closed > summary").click()
    press(lan, article.get_by_role("button", name="Mở lại"))
    expect(lan.locator("#meeting-tasks-notice")).to_contain_text("Đã mở lại «Báo giá ghế».")

    viewer = screen(desk.viewer)
    expect(viewer.locator("#meeting-tasks-list").get_by_role("article")).to_contain_text("Báo giá ghế")
    expect(viewer.locator("#meeting-tasks-new")).to_be_hidden()
    expect(viewer.locator("#meeting-tasks-list").get_by_role("button")).to_have_count(0)
    customer = screen(desk.contact, "reviews")
    expect(customer.locator("#meeting-tasks")).to_be_hidden()
