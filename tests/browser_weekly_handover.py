"""E8b in the browser: an approver hands the late work of a week to colleagues with a new day, and each of them accepts their own part.

Every test walks the real server on a file-backed SQLite database; only the failed read and the rarer reasons are answered by the test."""
import json
import os
import re
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_visual_checks import contrast, no_motion
from test_claim_desk import reader
from test_weekly_handover import Week, today

LATE = {"landing": "Trang đích", "seo": "SEO", "calendar": "Lịch nội dung"}
MARKUP = "<img src=x onerror=document.title='x'> Chờ duyệt chữ"
NONE = re.compile("không có việc trễ")
WORK = re.compile(r"/weekly-handovers/20\d\d-\d\d-\d\d/work$")
pytestmark = pytest.mark.parametrize("api", ["sqlite"], indirect=True)


def vn(value):
    return "/".join(reversed(value.split("-")))


class Desk(Week):
    """Three late units, two named editors and a second approver."""
    def __init__(self, api, agency, browser, origin):
        super().__init__(api, agency)
        self.browser, self.origin, self.errors = browser, origin, []
        self.cid = self.root.rsplit("/", 1)[1]
        self.helper, self.lead = reader(api, self.owner, "editor"), reader(api, self.owner, "admin")
        for person, name in ((self.editor, "Lan Anh"), (self.helper, "Quốc Bình")):
            assert api.put(f"/api/tenants/{self.owner['tenant']}/staff/me", headers=person["headers"], json={"name": name}).status_code == 200

    def late(self):
        self.sandbox("delay_work_order", package_id="landing", slip_days=2, reason=MARKUP)
        return self

    def enter(self, person, width=1440, theme="light", route=None):
        page = self.browser.new_context(viewport={"width": width, "height": 900}, color_scheme=theme, reduced_motion="reduce").new_page()
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.goto(f"{self.origin}/?workspace={self.owner['tenant']}{route or '#/campaigns?campaign=' + self.cid}")
        login = page.locator("#login-form")
        login.get_by_label("Email").fill(person["email"])
        login.get_by_label("Mật khẩu").fill(person["password"])
        login.get_by_label("Mật khẩu").press("Enter")
        expect(page.locator("#workspace")).to_be_visible()
        expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
        return page


@pytest.fixture
def desk(api, agency):  # noqa: F811
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            made = Desk(api, agency, browser, origin)
            yield made
            assert not made.errors, made.errors
        finally:
            browser.close()


def panel(page):
    box = page.locator("#weekly-handover")
    expect(box).to_be_visible()
    expect(box).not_to_have_attribute("aria-busy", "true")
    return box


def unit(box, package):
    return box.locator("fieldset.handover-line").filter(has=box.page.locator("legend", has_text=re.compile(f"^{LATE[package]}$")))


def fill(box, package, person=None, days=3, note="Làm tiếp"):
    row = unit(box, package)
    if person:
        row.get_by_label("Người nhận").select_option(person["id"])
    row.get_by_label("Ngày mới").fill((today() + timedelta(days=days)).isoformat())
    row.get_by_label("Ghi chú").fill(note)
    return row


def test_work_is_not_handed_over_while_one_unit_misses_something_and_each_person_accepts_their_part(desk):
    page = desk.late().enter(desk.owner)
    box = panel(page)
    items = {i["package_id"]: i for i in desk.work().json()["items"]}
    assert set(items) == set(LATE)
    for package, item in items.items():
        row = unit(box, package)
        expect(row).to_contain_text("Ngày hứa ban đầu: " + vn(item["planned_due"]))
        expect(row).to_contain_text("Đã dời đến " + vn(item["due"]))
    expect(unit(box, "landing")).to_contain_text("Lý do: " + MARKUP)
    expect(unit(box, "seo")).to_contain_text("Phải chờ việc trễ: Trang đích.")
    words = unit(box, "landing").get_by_label("Người nhận").locator("option").all_text_contents()
    assert {"Tôi", "Lan Anh · Biên tập viên", "Quốc Bình · Biên tập viên"} <= set(words) and not any("@" in word for word in words)

    # Three late units, two filled in: nothing is sent, and the page points at the third row only.
    sent = []
    page.on("request", lambda r: sent.append(r.url) if r.method == "POST" and r.url.endswith("/weekly-handovers") else None)
    fill(box, "landing", desk.editor)
    fill(box, "calendar", desk.helper, 6, "Xếp lại lịch")
    button = box.get_by_role("button", name="Giao việc", exact=True)
    button.click()
    expect(box.locator("#handover-form-notice")).to_have_text("Chưa gửi. Còn thiếu ở 1 trong 3 việc: SEO.")
    expect(unit(box, "seo").locator(".engine-error")).to_have_text("Còn thiếu: người nhận, ngày mới, ghi chú.")
    expect(unit(box, "seo").get_by_label("Người nhận")).to_be_focused()
    expect(box.locator("fieldset .engine-error:visible")).to_have_count(1)
    # A day that has passed is as good as none; the words follow what is typed.
    row = fill(box, "seo", desk.editor, -1)
    expect(row.locator(".engine-error")).to_have_text("Còn thiếu: ngày mới từ hôm nay trở đi.")
    button.click()
    expect(row.get_by_label("Ngày mới")).to_be_focused()
    assert not sent and desk.listed().json() == []
    fill(box, "seo")
    expect(row.locator(".engine-error")).to_be_hidden()
    button.click()
    expect(box.locator("#handover-notice")).to_have_text("Đã giao bản 1. Chờ 2 người bấm «Tôi nhận».")
    expect(box.locator("#handover-notice")).to_be_focused()
    [made] = desk.listed().json()
    assert {row["package_id"]: (row["receiver_id"], row["new_due"]) for row in made["lines"]} == {
        "landing": (desk.editor["id"], (today() + timedelta(days=3)).isoformat()), "seo": (desk.editor["id"], (today() + timedelta(days=3)).isoformat()),
        "calendar": (desk.helper["id"], (today() + timedelta(days=6)).isoformat())}
    sheet = box.locator(".handover-sheet")
    expect(sheet).to_contain_text("Tôi giao lúc")
    # The new day stands beside the promise, never in its place.
    line = sheet.locator(".handover-row").filter(has_text="Lịch nội dung").filter(has_text="Quốc Bình")
    expect(line).to_contain_text("Ngày mới: " + vn((today() + timedelta(days=6)).isoformat()))
    expect(line).to_contain_text("Ngày hứa ban đầu: " + vn(items["calendar"]["planned_due"]))
    expect(box.get_by_role("button", name="Tôi nhận")).to_have_count(0)  # the approver took nothing
    assert page.locator("#weekly-handover img").count() == 0 and page.title() != "x"

    # Another person cannot accept for the one named: no button, and the server refuses the request as well.
    assert desk.accept(made, desk.lead).status_code == desk.accept(made, desk.owner).status_code == 404
    other = panel(desk.enter(desk.lead))
    expect(other.locator(".handover-sheet")).to_be_visible()
    expect(other.get_by_role("button", name="Tôi nhận")).to_have_count(0)
    mine = panel(desk.enter(desk.editor))
    expect(mine.locator("#handover-mine")).to_have_text("Phần của bạn: Trang đích, SEO.")
    mine.get_by_role("button", name="Tôi nhận").press("Enter")
    expect(mine.locator("#handover-notice")).to_have_text("Bạn đã nhận phần việc của mình.")
    expect(mine.get_by_role("button", name="Tôi nhận")).to_have_count(0)
    expect(mine.locator(".state-chip", has_text="Đã nhận")).to_have_count(2)
    expect(mine.locator(".state-chip", has_text="Chưa nhận")).to_have_count(1)

    # A newer handover replaces the first: what was accepted there has to be accepted again.
    late = panel(desk.enter(desk.helper))
    page.locator("#refresh").click()
    expect(sheet.locator(".state-chip", has_text="Đã nhận")).to_have_count(2)
    expect(box.locator("#handover-work")).to_contain_text("Mọi việc còn mở đã có trong bản 1")
    box.locator("#handover-new > summary").click()
    expect(unit(box, "landing").get_by_label("Ghi chú")).to_have_value("Làm tiếp")  # the handover in force is the start of the next
    fill(box, "landing", days=5)
    box.get_by_role("button", name="Giao bản 2, thay bản 1").click()
    expect(box.locator("#handover-notice")).to_contain_text("Đã giao bản 2")
    late.get_by_role("button", name="Tôi nhận").click()
    expect(late.locator("#handover-notice")).to_contain_text("đã được thay thế")
    expect(late.get_by_role("heading", name="Bàn giao bản 2")).to_be_visible()
    again = panel(desk.enter(desk.editor))
    expect(again.get_by_role("button", name="Tôi nhận")).to_be_visible()
    old = again.locator("details", has_text="Bản đã thay thế: 1")
    old.locator("summary").click()
    expect(old.locator(".handover-sheet")).to_contain_text("đã thay thế")
    expect(old.locator(".state-chip", has_text="Đã nhận")).to_have_count(2)
    expect(old.get_by_role("button", name="Tôi nhận")).to_have_count(0)


def test_of_two_approvers_one_hands_over_and_the_other_reads_again_and_loses_nothing(desk):
    desk.late()
    first, second = desk.enter(desk.owner), desk.enter(desk.lead)
    for page, note in ((first, "Bản của chủ"), (second, "Bản của quản trị")):
        for package in LATE:
            fill(panel(page), package, desk.editor, note=note)
    panel(first).get_by_role("button", name="Giao việc", exact=True).click()
    expect(panel(first).locator("#handover-notice")).to_contain_text("Đã giao bản 1")
    box = panel(second)
    box.get_by_role("button", name="Giao việc", exact=True).click()
    notice = box.locator("#handover-notice")
    expect(notice).to_contain_text("Chưa giao được. Danh sách việc hoặc số bản vừa đổi")
    expect(notice).to_be_focused()
    expect(box.get_by_role("heading", name="Bàn giao bản 1")).to_be_visible()
    for package in LATE:
        expect(unit(box, package).get_by_label("Ghi chú")).to_have_value("Bản của quản trị")
        expect(unit(box, package).get_by_label("Người nhận")).to_have_value(desk.editor["id"])
    assert [h["revision"] for h in desk.listed().json()] == [1]

    # The work itself changes: the row that is new is the only one that misses something, the typed rows stay, also over a refresh.
    desk.sandbox("delay_work_order", package_id="ad", slip_days=1, reason="Chờ ảnh")
    box.get_by_role("button", name="Giao bản 2, thay bản 1").click()
    expect(notice).to_contain_text("phần bạn nhập vẫn còn")
    expect(box.locator("fieldset.handover-line")).to_have_count(4)
    second.locator("#refresh").click()
    expect(box).not_to_have_attribute("aria-busy", "true")
    expect(unit(box, "seo").get_by_label("Ghi chú")).to_have_value("Bản của quản trị")
    box.get_by_role("button", name="Giao bản 2, thay bản 1").click()
    expect(box.locator("#handover-form-notice")).to_have_text("Chưa gửi. Còn thiếu ở 1 trong 4 việc: Quảng cáo.")

    # Choosing another week asks before the typed text goes.
    weeks = box.get_by_label("Tuần giao lại việc")
    weeks.select_option(index=1)
    second.get_by_role("button", name="Ở lại").click()
    expect(weeks).to_have_value(desk.monday)
    expect(unit(box, "seo").get_by_label("Ghi chú")).to_have_value("Bản của quản trị")

    # A colleague who may no longer take work: the row is named, the rest stays.
    from test_campaign_role_desk import change_fixture_membership
    ad = box.locator("fieldset.handover-line").filter(has_text="Chờ ảnh").filter(has=second.locator("legend", has_text="Quảng cáo"))
    ad.get_by_label("Người nhận").select_option(desk.helper["id"])
    ad.get_by_label("Ngày mới").fill(today().isoformat())
    ad.get_by_label("Ghi chú").fill("Đổi ảnh")
    change_fixture_membership(desk.api, desk.owner["tenant"], desk.helper["id"], "viewer")
    box.get_by_role("button", name="Giao bản 2, thay bản 1").click()
    expect(notice).to_contain_text("Có người không còn nhận việc được")
    expect(ad.locator(".engine-error")).to_have_text("Còn thiếu: người nhận.")
    expect(ad.get_by_label("Ghi chú")).to_have_value("Đổi ảnh")
    expect(box.locator("fieldset .engine-error:visible")).to_have_count(1)


def test_a_handover_made_between_the_two_reads_is_shown_before_it_can_be_replaced(desk):
    desk.late()
    page = desk.enter(desk.lead, route="#/overview")

    def overtake(route):  # the list was read without it; a colleague hands over before the work is read
        assert desk.hand(desk.work().json(), [desk.line(package, note="Của đồng nghiệp") for package in LATE]).status_code == 201
        route.continue_()
    page.route(WORK, overtake, times=1)
    page.evaluate("hash => { location.hash = hash; }", f"#/campaigns?campaign={desk.cid}")
    box = panel(page)
    expect(box.get_by_role("heading", name="Bàn giao bản 1")).to_be_visible()
    expect(box.locator(".handover-sheet")).to_contain_text("Của đồng nghiệp")
    box.get_by_text("Giao lại việc còn mở", exact=True).click()
    expect(box.get_by_role("button", name="Giao bản 2, thay bản 1")).to_be_visible()
    expect(unit(box, "seo").get_by_label("Ghi chú")).to_have_value("Của đồng nghiệp")


def test_a_lost_answer_keeps_the_text_and_the_second_try_makes_no_second_handover(desk):
    page = desk.late().enter(desk.owner)
    box = panel(page)
    for package in LATE:
        fill(box, package, desk.editor)

    def lose(route):
        route.fetch()  # the server saves it; its answer never arrives
        route.abort()
    page.route("**/weekly-handovers", lambda route: lose(route) if route.request.method == "POST" else route.continue_(), times=1)
    box.get_by_role("button", name="Giao việc", exact=True).click()
    expect(box.locator("#handover-form-notice")).to_contain_text("Phần bạn nhập vẫn còn")
    expect(unit(box, "seo").get_by_label("Ghi chú")).to_have_value("Làm tiếp")
    box.get_by_role("button", name="Giao việc", exact=True).click()
    expect(box.locator("#handover-notice")).to_contain_text("Đã giao bản 1")
    assert len(desk.listed().json()) == 1


def test_only_this_week_and_the_last_can_be_chosen_an_editor_hands_nothing_over_and_a_failed_read_says_so(desk):
    page = desk.enter(desk.owner)
    box = panel(page)
    monday = date.fromisoformat(desk.monday)
    weeks = box.get_by_label("Tuần giao lại việc")
    assert weeks.locator("option").evaluate_all("all => all.map(o => o.value)") == [desk.monday, (monday - timedelta(days=7)).isoformat()]
    expect(box.locator("#handover-work")).to_have_text("Tuần này không có việc trễ.")
    expect(box.locator("form")).to_have_count(0)
    weeks.select_option(index=1)
    expect(box.locator("#handover-work")).to_have_text("Tuần trước không có việc trễ.")
    assert desk.work(week=(monday - timedelta(days=21)).isoformat()).status_code == 409

    # The read fails: the sentence about no late work goes away and comes back only with an answer.
    for broken in (WORK, re.compile("/weekly-handovers$")):
        page.route(broken, lambda route: route.fulfill(status=503, json={"detail": "Máy chủ đang bận."}))
        box.get_by_role("button", name="Tải lại").click()
        expect(box.locator("#handover-notice")).to_contain_text("Chưa đọc được việc của tuần.")
        expect(box).not_to_contain_text(NONE)
        page.unroute(broken)
        box.get_by_role("button", name="Tải lại").press("Enter")
        expect(box.locator("#handover-work")).to_contain_text(NONE)

    # A campaign without an approved plan has no work at all: that is said in its own words, and no question is refused on the way.
    refused = []
    page.on("response", lambda r: refused.append(r.url) if "/api/" in r.url and r.status >= 400 else None)
    other = box.get_by_label("Chiến dịch giao lại việc")
    other.select_option(next(iter(desk.other["campaigns"])))
    expect(box.locator("#handover-work")).to_have_text("Chiến dịch chưa có kế hoạch được duyệt nên chưa có việc để giao lại.")
    expect(box).not_to_contain_text(NONE)
    assert not refused
    other.select_option(desk.cid)
    expect(box.locator("#handover-work")).to_contain_text(NONE)

    desk.late()
    work = desk.work().json()
    lines = [desk.line(package) for package in LATE]
    mine = panel(desk.enter(desk.editor))
    expect(mine.locator("#handover-list")).to_have_text("Tuần này chưa có bàn giao nào.")
    expect(mine.locator("form")).to_have_count(0)
    expect(mine).not_to_contain_text(NONE)
    assert desk.hand(work, lines, desk.editor).status_code == 404 and desk.work(desk.editor).status_code == 404
    guest = desk.enter(desk.customer, route="#/reviews")
    expect(guest.locator("#weekly-handover")).to_be_hidden()
    assert not guest.evaluate("performance.getEntriesByType('resource').some(e => e.name.includes('weekly-handovers'))")
    watcher = reader(desk.api, desk.owner, "viewer")
    desk.hand(work, lines)
    seen = panel(desk.enter(watcher))
    expect(seen.locator(".handover-sheet")).to_contain_text("Lan Anh")
    expect(seen.get_by_role("button", name="Tôi nhận")).to_have_count(0)


def test_a_link_opens_the_week_and_the_waiting_part(desk):
    """What «Việc chờ bạn» (D4) links to: the campaign, the panel and the week; no link opens a week that is over."""
    desk.late()
    last = (date.fromisoformat(desk.monday) - timedelta(days=7)).isoformat()
    made = desk.hand(desk.work().json(), [desk.line(package) for package in LATE]).json()
    page = desk.enter(desk.editor, route="#/overview")

    def follow(week):
        page.evaluate("hash => { location.hash = hash; }", f"#/campaigns?campaign={desk.cid}&area=handover&week={week}")
        return panel(page)
    # the row of the person's own list leads to the button, in the week of the handover
    row = page.locator("#my-work-list a").filter(has_text="Nhận bàn giao")
    expect(row).to_have_count(1)
    row.click()
    box = panel(page)
    expect(box.get_by_label("Tuần giao lại việc")).to_have_value(desk.monday)
    expect(box.get_by_role("button", name="Tôi nhận")).to_be_focused()
    page.keyboard.press("Enter")
    expect(box.locator("#handover-notice")).to_have_text("Bạn đã nhận phần việc của mình.")
    assert all(row["accepted_at"] for row in desk.listed().json()[0]["lines"]) and made["revision"] == 1
    follow(last)
    expect(box.get_by_label("Tuần giao lại việc")).to_have_value(last)
    follow((date.fromisoformat(desk.monday) - timedelta(days=21)).isoformat())
    expect(box.locator("#handover-notice")).to_contain_text("Chỉ xem được tuần này và tuần trước")
    box.get_by_label("Tuần giao lại việc").select_option(desk.monday)
    expect(box.locator(".handover-sheet")).to_be_visible()
    # The menu leads here too, without a link of its own: the panel reads when its screen opens.
    page.locator('a[data-route="overview"]').first.click()
    page.locator('a[data-route="campaigns"]').first.click()
    expect(panel(page).locator(".handover-sheet")).to_be_visible()


def test_the_whole_handover_is_done_with_the_keyboard_at_390(desk):
    page = desk.late().enter(desk.owner, 390)
    box = panel(page)

    def reach(target):
        for _ in range(40):
            if target.evaluate("e => e === document.activeElement"):
                return
            page.keyboard.press("Tab")
        raise AssertionError("not reached with Tab: " + str(target))
    box.get_by_label("Chiến dịch giao lại việc").focus()
    for package in LATE:
        row = unit(box, package)
        reach(row.get_by_label("Người nhận"))
        page.keyboard.type("Lan")
        expect(row.get_by_label("Người nhận")).to_have_value(desk.editor["id"])
        reach(row.get_by_label("Ngày mới"))
        target = today() + timedelta(days=4)
        page.keyboard.type(target.strftime("%m%d%Y"))
        expect(row.get_by_label("Ngày mới")).to_have_value(target.isoformat())
        reach(row.get_by_label("Ghi chú"))
        if package != "calendar":
            page.keyboard.type("Làm tiếp")
    send = box.get_by_role("button", name="Giao việc", exact=True)
    reach(send)
    page.keyboard.press("Enter")
    expect(unit(box, "calendar").get_by_label("Ghi chú")).to_be_focused()  # the one thing still missing
    page.keyboard.type("Xếp lại lịch")
    reach(send)
    page.keyboard.press("Enter")
    expect(box.locator("#handover-notice")).to_contain_text("Đã giao bản 1")
    mine = desk.enter(desk.editor, 390)
    box = panel(mine)
    box.get_by_label("Tuần giao lại việc").focus()
    button = box.get_by_role("button", name="Tôi nhận")
    for _ in range(10):
        mine.keyboard.press("Tab")
        if button.evaluate("e => e === document.activeElement"):
            break
    mine.keyboard.press("Space")
    expect(box.locator("#handover-notice")).to_have_text("Bạn đã nhận phần việc của mình.")
    expect(box.locator("#handover-notice")).to_be_focused()


def test_every_state_is_readable_at_three_widths_and_in_both_themes(desk, tmp_path):
    out = Path(os.getenv("AMC_HANDOVER_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    readings = []

    def audit(page, stage):
        block = panel(page)
        for width, height in ((1440, 900), (820, 1000), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for mode in ("light", "dark"):
                page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", mode)
                page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                report = contrast(page, "#weekly-handover", f"{stage}-{width}-{mode}")
                assert not report["failed"] and not report["unresolved"], report
                assert not no_motion(page)
                small = block.locator("button:visible,select:visible,input:visible,textarea:visible,summary:visible").evaluate_all(
                    "els => els.filter(e => e.getBoundingClientRect().height < 43.5).map(e => e.outerHTML.slice(0, 90))")
                assert not small, small
                readings.append({"stage": stage, "width": width, "theme": mode, "minimum_ratio": report["minimum_ratio"]})
                block.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")
        page.set_viewport_size({"width": 1440, "height": 900})

    page = desk.enter(desk.owner)
    expect(panel(page).locator(".empty")).to_be_visible()
    audit(page, "empty")
    desk.late()

    # The reasons that need days to pass or a customer to answer: the real list with the facts of three units changed.
    def rarer(route):
        answer = route.fetch()
        body = answer.json()
        for item in body["items"]:
            item.update({"landing": {"status": "rejected", "delayed_by": [], "reasons": []},
                         "seo": {"planned_due": "2026-12-20", "due": (today() - timedelta(days=3)).isoformat()},
                         "calendar": {"open": False, "status": "fixture_accepted", "rework": {"entries": 2, "seconds": 610}}}[item["package_id"]])
        route.fulfill(response=answer, json=body)
    page.route(WORK, rarer)
    panel(page).get_by_role("button", name="Tải lại").click()
    box = panel(page)
    expect(unit(box, "landing")).to_contain_text("Khách trả lại.")
    expect(unit(box, "seo")).to_contain_text("Ngày hứa ban đầu: 20/12/2026")
    expect(unit(box, "seo")).to_contain_text("Quá hạn 3 ngày.")
    expect(unit(box, "calendar")).to_have_count(0)
    done = box.locator("details", has_text="Đã xong sau khi làm lại: 1 việc")
    done.locator("summary").click()
    expect(done).to_contain_text("Phải làm lại 2 lần, 11 phút.")
    fill(box, "landing", desk.editor)
    box.get_by_role("button", name="Giao việc", exact=True).click()
    expect(box.locator("#handover-form-notice")).to_contain_text("Còn thiếu ở 1 trong 2 việc: SEO")
    audit(page, "missing")
    page.context.close()

    first = desk.hand(desk.work().json(), [desk.line(package, note="Chờ chữ cuối") for package in LATE]).json()
    desk.accept(first)
    desk.hand(desk.work().json(), [desk.line("landing"), desk.line("seo", desk.helper), desk.line("calendar", desk.lead)], key=uuid4().hex)
    mine = desk.enter(desk.editor)
    box = panel(mine)
    box.locator("details summary").click()
    expect(box.locator(".handover-sheet")).to_have_count(2)
    audit(mine, "waiting")
    lead = desk.enter(desk.lead)
    expect(panel(lead).get_by_role("button", name="Tôi nhận")).to_be_visible()
    audit(lead, "approver")
    (out / "metrics.json").write_text(json.dumps({"synthetic": True, "browser": desk.browser.version, "readings": readings}, indent=2), encoding="utf-8")
