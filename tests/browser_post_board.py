"""C1 in the browser: a post lives from an idea to its hour by keyboard alone, with the approval of a second person; dragging does the same
and never approves; half past eleven on the 31st in Vietnam lies on the 31st in a browser of any zone; typed text survives a colleague."""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from test_post_board import TEXT, Board

VIETNAM = timezone(timedelta(hours=7))
LATE = datetime.now(VIETNAM).replace(hour=23, minute=30, second=0, microsecond=0) + timedelta(days=2)
while LATE.day != 31:
    LATE += timedelta(days=1)


def monday(moment):
    return moment.date() - timedelta(days=moment.weekday())


WEEKS = (monday(LATE) - monday(datetime.now(VIETNAM))).days // 7


@pytest.fixture
def desk(api, agency):
    return Board(api, agency)


@pytest.fixture
def screen(desk, tmp_path):
    """Opens the campaigns screen for one person in a browser of the given zone, signed in with the keyboard."""
    errors = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None, args=["--lang=en-US"])

        def enter(actor, zone="Asia/Ho_Chi_Minh"):
            page = browser.new_context(viewport={"width": 1440, "height": 900}, timezone_id=zone, locale="en-US").new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"{origin}/?workspace={desk.owner['tenant']}#/campaigns")
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(actor["email"])
            login.get_by_label("Mật khẩu").fill(actor["password"])
            login.get_by_label("Mật khẩu").press("Enter")
            expect(page.locator("#workspace")).to_be_visible()
            if actor is not desk.contact:
                choose(page, page.get_by_label("Thương hiệu của lịch"), desk.brand)
            return page

        yield enter
        browser.close()
    assert not errors, errors


READINGS = []


def audit(page, stage, tmp_path):
    out = Path(os.getenv("AMC_POST_BOARD_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    block = page.locator("#post-board")
    for width, height in ((1440, 900), (820, 1000), (390, 844)):
        page.set_viewport_size({"width": width, "height": height})
        for mode in ("light", "dark"):
            page.emulate_media(color_scheme=mode, reduced_motion="reduce")
            expect(page.locator("html")).to_have_attribute("data-theme", mode)
            page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width)
            report = contrast(page, "#post-board", f"{stage}-{width}-{mode}")
            assert not report["failed"] and not report["unresolved"], report
            assert not no_motion(page)
            small = block.locator("button:visible,select:visible,input:visible,summary:visible").evaluate_all(
                "els => els.filter(e => e.getBoundingClientRect().height < 44).map(e => e.outerHTML.slice(0, 90))")
            assert not small, (stage, width, small)
            READINGS.append({"stage": stage, "width": width, "theme": mode, "minimum_ratio": report["minimum_ratio"]})
            block.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")
    (out / "metrics.json").write_text(json.dumps({"synthetic": True, "readings": READINGS}, indent=2), encoding="utf-8")
    page.set_viewport_size({"width": 1440, "height": 900})


def reach(page, target, back=False):
    """Tab to a control, as somebody without a mouse does."""
    expect(target).to_be_visible()
    for _ in range(150):
        if target.evaluate("e => e === document.activeElement"):
            return target
        page.keyboard.press("Shift+Tab" if back else "Tab")
    raise AssertionError("the keyboard does not reach it")


def choose(page, target, value):
    reach(page, target)
    for _ in range(target.locator("option").count()):
        if target.input_value() == value:
            return
        page.keyboard.press("ArrowDown")
    assert target.input_value() == value


def type_time(page, target, moment):
    reach(page, target)
    page.keyboard.type(moment.strftime("%m%d%Y%I%M%p"))  # the field moves on by itself after each part
    assert target.input_value() == moment.strftime("%Y-%m-%dT%H:%M")


def tile(page, title="Ghế gỗ sồi"):
    return page.locator("#post-board-view .post-tile").filter(has=page.get_by_role("button", name=title, exact=True))


def move(page, state):
    """«Chuyển sang…» of the open card, by keyboard."""
    head = page.locator("#post-board-card .post-head")
    reach(page, head.locator("summary"), back=True)
    page.keyboard.press("Enter")
    choose(page, head.get_by_label("Trạng thái mới"), state)
    page.keyboard.press("Tab")
    expect(head.get_by_role("button", name="Chuyển", exact=True)).to_be_focused()
    page.keyboard.press("Enter")


def column(page, state):
    return page.locator(f'#post-board-view [data-state="{state}"]')


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_post_lives_from_an_idea_to_its_hour_by_keyboard_alone(desk, screen, tmp_path):
    mine = screen(desk.lan, "America/Los_Angeles")
    board, card, notice = mine.locator("#post-board"), mine.locator("#post-board-card"), mine.locator("#post-board-notice")
    expect(mine.locator("#post-board-view")).to_have_text("Chưa có bài nào. Lập ở Thêm bài.")
    audit(mine, "empty", tmp_path)
    # 1. an idea
    reach(mine, mine.locator("#post-board-new > summary"))
    mine.keyboard.press("Enter")
    reach(mine, mine.locator("#post-board-form").get_by_label("Tiêu đề"))
    mine.keyboard.type("Ghế gỗ sồi")
    choose(mine, mine.locator("#post-board-form").get_by_label("Kênh"), "instagram")
    reach(mine, mine.locator("#post-board-form").get_by_role("button", name="Thêm bài"))
    mine.keyboard.press("Enter")
    expect(notice).to_have_text("Đã thêm «Ghế gỗ sồi» vào «Ý tưởng».")
    expect(tile(mine).get_by_role("button", name="Ghế gỗ sồi", exact=True)).to_be_focused()
    # 2. the text, the person and the hour
    mine.keyboard.press("Enter")
    expect(card.get_by_role("heading", name="Ghế gỗ sồi")).to_be_focused()
    choose(mine, card.get_by_label("Người làm"), desk.lan["id"])
    type_time(mine, card.get_by_label("Giờ đăng dự kiến"), LATE)
    reach(mine, card.get_by_label("Chữ bài"))
    mine.keyboard.type("Ghế giao trong 5 ngày.")
    reach(mine, card.get_by_role("button", name="Lưu bài"))
    mine.keyboard.press("Enter")
    expect(notice).to_have_text("Đã lưu «Ghế gỗ sồi».")
    expect(column(mine, "writing")).to_contain_text(f"Instagram · đăng 23:30 {['Thứ hai', 'Thứ ba', 'Thứ tư', 'Thứ năm', 'Thứ sáu', 'Thứ bảy', 'Chủ nhật'][LATE.weekday()]} {LATE:%d/%m}")
    audit(mine, "writing", tmp_path)
    move(mine, "waiting")
    expect(notice).to_have_text("Đã chuyển «Ghế gỗ sồi» sang «Chờ duyệt».")
    # 3. the writer finds no way to approve, a second person returns it with a reason
    expect(card).to_contain_text("Bạn viết bản này, nên một người khác duyệt.")
    expect(card.get_by_role("button", name="Duyệt đúng bản này")).to_have_count(0)
    second = screen(desk.binh, "Pacific/Auckland")
    theirs, told = second.locator("#post-board-card"), second.locator("#post-board-notice")
    reach(second, tile(second).get_by_role("button", name="Ghế gỗ sồi", exact=True))
    second.keyboard.press("Enter")
    expect(theirs.locator("blockquote")).to_have_text("Ghế giao trong 5 ngày.")
    reach(second, theirs.get_by_label("Điều cần sửa"))
    audit(second, "review", tmp_path)
    second.keyboard.type("Thêm kích thước")
    reach(second, theirs.get_by_role("button", name="Trả lại"))
    second.keyboard.press("Enter")
    expect(told).to_have_text("Đã trả lại «Ghế gỗ sồi».")
    # 4. the writer corrects it; the card was open all the time
    reach(mine, mine.locator("#post-board-reload"), back=True)
    mine.keyboard.press("Enter")
    expect(card.locator(".post-review")).to_contain_text("trả lại: Thêm kích thước")
    reach(mine, card.get_by_label("Chữ bài"))
    mine.keyboard.press("Control+End")
    mine.keyboard.type(" Dài 45 cm.")
    reach(mine, card.get_by_role("button", name="Lưu bài"))
    mine.keyboard.press("Enter")
    expect(notice).to_have_text("Đã lưu «Ghế gỗ sồi».")
    move(mine, "waiting")
    expect(notice).to_contain_text("sang «Chờ duyệt»")
    # 5. the second person approves exactly that text
    reach(second, second.locator("#post-board-reload"), back=True)
    second.keyboard.press("Enter")
    expect(theirs.locator("blockquote")).to_have_text("Ghế giao trong 5 ngày. Dài 45 cm.")
    reach(second, theirs.get_by_role("button", name="Duyệt đúng bản này"))
    second.keyboard.press("Enter")
    expect(told).to_have_text("Đã duyệt «Ghế gỗ sồi».")
    expect(theirs.locator(".post-review")).to_contain_text("Tôi đã duyệt đúng bản chữ này")
    # 6. its hour is arranged, and in the week it lies on the 31st in both browsers
    reach(mine, mine.locator("#post-board-reload"), back=True)
    mine.keyboard.press("Enter")
    expect(column(mine, "approved")).to_contain_text("Ghế gỗ sồi")
    move(mine, "scheduled")
    expect(notice).to_contain_text("sang «Đã lên giờ»")
    for page in (mine, second):
        reach(page, page.get_by_role("tab", name="Bảng"), back=page is mine)
        page.keyboard.press("ArrowRight")
        expect(page.get_by_role("tab", name="Lịch tuần")).to_be_focused()
        for _ in range(WEEKS):
            reach(page, page.get_by_role("button", name="Tuần sau"))
            page.keyboard.press("Enter")
        on = page.locator("#post-board-view [data-day]").filter(has_text="Ghế gỗ sồi")
        if page is second:
            reach(page, page.locator("#post-board-reload"), back=True)
            page.keyboard.press("Enter")
        expect(on).to_have_count(1)
        expect(on).to_have_attribute("data-day", LATE.date().isoformat())
        expect(on).to_contain_text("23:30 · Instagram")
        expect(on.locator("h3")).to_contain_text("31/")
    expect(tile(second)).to_contain_text("Đã lên giờ")
    audit(mine, "week", tmp_path)
    # 7. another hour and the end, from the tile
    reach(mine, tile(mine).locator("summary"))
    mine.keyboard.press("Enter")
    type_time(mine, tile(mine).get_by_label("Ngày giờ đăng mới"), LATE - timedelta(hours=14))
    reach(mine, tile(mine).get_by_role("button", name="Đổi giờ"))
    mine.keyboard.press("Enter")
    expect(notice).to_contain_text("vào 09:30")
    expect(tile(mine)).to_contain_text("09:30 · Instagram")
    reach(mine, tile(mine).locator("summary"))
    mine.keyboard.press("Enter")
    choose(mine, tile(mine).get_by_label("Trạng thái mới"), "dropped")
    mine.keyboard.press("Tab")
    mine.keyboard.press("Enter")
    expect(notice).to_contain_text("sang «Bỏ»")
    expect(tile(mine)).to_have_count(0)
    reach(mine, mine.get_by_role("tab", name="Lịch tuần"), back=True)
    mine.keyboard.press("ArrowLeft")
    expect(column(mine, "dropped")).to_contain_text("Ghế gỗ sồi")
    # an editor reads no amount of money on the board, and no place for a post that went out is shown before there is a log of them
    assert not board.evaluate("e => /ngân sách|₫|VND|Đã đăng/i.test(e.textContent)")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_dragging_changes_the_state_and_the_day_and_never_approves(desk, screen, tmp_path):
    desk.add(desk.lan, title="Bàn trà", text=TEXT, person_id=desk.lan["id"], publish_at=LATE.isoformat())
    desk.add(desk.binh, title="Đèn bàn", channel="zalo")
    page = screen(desk.lan, "America/Los_Angeles")
    page.set_viewport_size({"width": 1440, "height": 2400})  # a drag does not scroll here
    page.locator("#post-board").scroll_into_view_if_needed()
    notice = page.locator("#post-board-notice")
    tile(page, "Bàn trà").drag_to(column(page, "waiting"))
    expect(notice).to_have_text("Đã chuyển «Bàn trà» sang «Chờ duyệt».")
    tile(page, "Bàn trà").drag_to(column(page, "approved"))
    expect(notice).to_contain_text("Không kéo vào «Đã duyệt» được")
    expect(column(page, "waiting")).to_contain_text("Bàn trà")
    tile(page, "Đèn bàn").drag_to(column(page, "waiting"))
    expect(notice).to_contain_text("Bài chưa có chữ")
    options = tile(page, "Bàn trà")
    options.locator("summary").click()
    assert options.get_by_label("Trạng thái mới").locator("option").all_text_contents() == ["Ý tưởng", "Đang viết", "Bỏ"]
    # filters
    page.get_by_label("Lọc theo kênh").select_option("zalo")
    expect(page.locator(".post-tile")).to_have_count(1)
    page.get_by_label("Lọc theo người").select_option(desk.lan["id"])
    expect(page.locator("#post-board-view")).to_contain_text("Không có bài nào khớp bộ lọc.")
    page.get_by_label("Lọc theo kênh").select_option("")
    expect(tile(page, "Bàn trà")).to_be_visible()
    page.get_by_label("Lọc theo người").select_option("")
    # the week: a day keeps the hour, a post without an hour gets one and the person is told
    page.get_by_role("tab", name="Lịch tuần").click()
    for _ in range(WEEKS):
        page.get_by_role("button", name="Tuần sau").click()
    target = LATE - timedelta(days=LATE.weekday()) if LATE.weekday() else LATE + timedelta(days=1)
    day = page.locator(f'#post-board-view [data-day="{target.date().isoformat()}"]')
    tile(page, "Bàn trà").drag_to(day)
    expect(day).to_contain_text("23:30 · Facebook")
    tile(page, "Đèn bàn").drag_to(day)
    expect(notice).to_contain_text("tạm để 09:00")
    expect(day).to_contain_text("09:00 · Zalo")
    audit(page, "week-full", tmp_path)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_typed_text_survives_a_faster_colleague_and_a_refresh(desk, screen, tmp_path):
    made = desk.add(desk.lan, text=TEXT, title="Bàn trà")
    page = screen(desk.lan)
    card, notice = page.locator("#post-board-card"), page.locator("#post-board-notice")
    tile(page, "Bàn trà").get_by_role("button", name="Bàn trà", exact=True).click()
    text = card.get_by_label("Chữ bài")
    text.fill("Chữ của Lan")
    assert desk.edit(desk.binh, made, text="Chữ của Bình", title="Bàn trà mới").status_code == 200
    card.get_by_role("button", name="Lưu bài").click()
    expect(notice).to_contain_text("Chưa lưu: người khác vừa đổi bài này.")
    expect(text).to_have_value("Chữ của Lan")
    expect(card.locator("form .post-alert")).to_contain_text("Chữ của Bình")
    expect(card.get_by_label("Tiêu đề")).to_have_value("Bàn trà mới")  # not touched here, so the newest value
    assert desk.read(made)["text"] == "Chữ của Bình"
    audit(page, "overtaken", tmp_path)
    page.get_by_role("button", name="Làm mới workspace", exact=True).click()
    expect(text).to_have_value("Chữ của Lan")
    # another card or another brand is opened only when the person lets the text go
    page.locator("#post-board-brand").select_option(desk.second_brand)
    page.get_by_role("button", name="Ở lại").click()
    expect(text).to_have_value("Chữ của Lan")
    card.get_by_role("button", name="Lưu thay bản mới").click()
    expect(notice).to_have_text("Đã lưu «Bàn trà mới».")
    assert (desk.read(made)["text"], desk.read(made)["title"]) == ("Chữ của Lan", "Bàn trà mới")
    # an approved text that is changed goes back to writing, and the person is told why
    now = desk.read(made)
    assert desk.move(desk.lan, now, "waiting").status_code == desk.review(desk.binh, now | {"revision": now["revision"] + 1}).status_code == 200
    page.locator("#post-board-reload").click()
    expect(card.locator(".post-head .state-chip")).to_have_text("Đã duyệt")
    text.fill("Giá khác")
    card.get_by_role("button", name="Lưu bài").click()
    expect(notice).to_contain_text("bài về «Đang viết» và cần duyệt lại")
    expect(column(page, "writing")).to_contain_text("Bàn trà mới")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_reader_changes_nothing_and_the_contact_of_a_customer_is_shown_nothing(desk, screen):
    desk.add(desk.lan, text=TEXT, title="Bàn trà")
    page = screen(desk.viewer)
    tile(page, "Bàn trà").get_by_role("button", name="Bàn trà", exact=True).click()
    expect(page.locator("#post-board-card blockquote")).to_have_text(TEXT)
    for control in ("#post-board-new", "#post-board .post-move", "#post-board .post-edit", "#post-board [draggable=true]"):
        expect(page.locator(control).locator("visible=true")).to_have_count(0)
    # the second brand of the same customer has its own board
    page.locator("#post-board-brand").select_option(desk.second_brand)
    expect(page.locator("#post-board-view")).to_contain_text("Chưa có bài nào.")
    expect(page.locator("#post-board-card")).to_be_hidden()
    guest = screen(desk.contact)
    expect(guest.locator("#post-board")).to_be_hidden()
    assert not guest.evaluate("performance.getEntriesByType('resource').some(e => e.name.includes('/clients/') && e.name.includes('/post-board'))")
