"""AD-57: the help center, support tickets and feature flags page (#/support-ops), walked in Chromium by a staff editor, a client
contact, the contact of another client, a read-only staff viewer, an administrator and the owner of another tenant.

The editor writes a client-visible article, publishes it, publishes a staff-only article, archives a draft, then opens a ticket,
assigns it, answers with a staff-only note and a public answer, resolves it and escalates another ticket to an AD-06 incident.
The client contact reads only the published client-visible article, opens a ticket, reads the first ticket without the staff-only
note, answers publicly and reopens it; the editor resolves and closes both tickets. The administrator creates a flag and turns
it on with a reason. Audited at 1440 px, 820 px and 390 px, light and dark, all from the keyboard."""
import json
import os
from pathlib import Path
from time import monotonic
from uuid import uuid4

import pytest
from playwright.sync_api import Error, expect, sync_playwright

from agency_fixtures import account, create, invite_member
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion

ARTICLES, TICKETS, FLAGS = "/support/articles", "/support/tickets", "/support/feature-flags"
CLIENT_GUIDE = "Cách duyệt một bản giao"
INTERNAL_GUIDE = "Quy trình nội bộ khi khách khiếu nại"
DRAFT_ONLY = "Bài nháp chưa xuất bản"
TICKET_MAIN = "Không xuất được báo cáo tháng"
TICKET_ESCALATE = "Toàn bộ trang đích không mở được"
TICKET_CLIENT = "Muốn đổi màu nút trên trang đích"
INTERNAL_NOTE = "Ghi chú nội bộ: cache của khách này bị cũ."
PUBLIC_ANSWER = "Chúng tôi đã làm mới dữ liệu, anh chị thử xuất lại giúp."
CLIENT_REPLY = "Vẫn lỗi khi xuất file PDF."
FLAG_KEY = "workspace.compact_cards"
VIEWPORTS = ((1440, 900), (820, 1000), (390, 844))


def enter(page, actor):
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(actor["email"])
    password = login.get_by_label("Mật khẩu")
    password.fill(actor["password"])
    password.press("Enter")


def sign_in(page, origin, actor, workspace):
    page.goto(origin + "/?workspace=" + workspace + "#/support-ops")
    enter(page, actor)


def settled(page, stage):
    try:
        page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
    except Error:
        left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map(a => ({name: a.animationName || a.transitionProperty,
            state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
            time: String(a.currentTime)}))""")
        raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None


def sideways(page):
    return page.evaluate("""() => [...document.querySelectorAll('#support-ops *')]
        .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
        .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
        .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""")


def audit(page, stage, out, readings):
    desk = page.locator("#support-ops")
    for width, height in VIEWPORTS:
        page.set_viewport_size({"width": width, "height": height})
        for mode in ("light", "dark"):
            page.emulate_media(color_scheme=mode, reduced_motion="reduce")
            expect(page.locator("html")).to_have_attribute("data-theme", mode)
            settled(page, stage)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page))
            assert desk.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
            report = contrast(page, "#support-ops", f"{stage}-{width}-{mode}")
            assert not report["failed"] and not report["unresolved"], (stage, width, mode, report)
            assert not no_motion(page)
            readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                             "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                             "reflow": True})
            desk.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")


def card(page, area, title):
    return page.locator(f"#support-ops-{area}-list article.support-card").filter(has_text=title)


def press(page, locator, key="Enter"):
    locator.focus()
    locator.press(key)


def write_article(page, slug, category, title, body, audience=None):
    desk = page.locator("#support-ops")
    if desk.locator("#support-ops-article-new").get_attribute("open") is None:
        press(page, desk.locator("#support-ops-article-new summary"))
    form = desk.locator("#support-ops-article-form")
    form.locator('[data-field="slug"]').fill(slug)
    form.locator('[data-field="category"]').fill(category)
    form.locator('[data-field="title"]').fill(title)
    form.locator('[data-field="body"]').fill(body)
    if audience:
        form.locator('[data-field="audience"]').select_option(audience)
    press(page, form.locator('button[type=submit]'))


def open_ticket(page, title, detail, priority="normal", customer=None):
    desk = page.locator("#support-ops")
    if desk.locator("#support-ops-ticket-new").get_attribute("open") is None:
        press(page, desk.locator("#support-ops-ticket-new summary"))
    form = desk.locator("#support-ops-ticket-form")
    form.locator('[data-field="title"]').fill(title)
    form.locator('[data-field="detail"]').fill(detail)
    form.locator('[data-field="priority"]').select_option(priority)
    if customer:
        form.locator('[data-field="client"]').select_option(customer)
    started = monotonic()
    press(page, form.locator('button[type=submit]'))
    expect(card(page, "ticket", title)).to_have_count(1)
    return round((monotonic() - started) * 1000)


def reply(page, ticket, body, visibility=None):
    press(page, ticket.locator(".support-reply-new summary"))
    form = ticket.locator(".support-reply-new form")
    form.locator('[data-field="body"]').fill(body)
    if visibility:
        form.locator('[data-field="visibility"]').select_option(visibility)
    press(page, form.locator('button[type=submit]'))


def act(page, ticket, label):
    press(page, ticket.locator(".support-actions button").filter(has_text=label))


def next_tab(page, selector):
    press(page, page.locator(selector), "ArrowRight")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_run_help_center_tickets_and_flags_while_client_reads_and_replies_from_keyboard(api, agency, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    admin = account(api, "FlagAdmin")
    invite_member(api, base, owner["headers"], admin["headers"], email=admin["email"], role="admin")
    viewer = account(api, "Viewer")
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    out = Path(os.getenv("AMC_SUPPORT_OPS_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [list(size) for size in VIEWPORTS], "themes": ["light", "dark"], "steps": {}}
    readings = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            # 1. The editor writes and publishes a client-visible article, publishes a staff-only article and archives a draft.
            worker = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(worker, origin, editor, owner["tenant"])
            desk = worker.locator("#support-ops")
            expect(worker.locator("#support-ops-title")).to_be_visible(timeout=20000)
            expect(worker.locator('[data-route="support-ops"]')).to_have_attribute("aria-current", "page")
            expect(worker.locator("#support-ops-articles")).to_be_visible()
            expect(worker.locator("#support-ops-tickets")).to_be_hidden()
            expect(worker.locator("#support-ops-tab-articles")).to_have_attribute("aria-selected", "true")
            expect(desk.locator("#support-ops-article-list")).to_have_text("Chưa có bài trợ giúp nào.")
            started = monotonic()
            write_article(worker, "cach-duyet-ban-giao", "bắt đầu", CLIENT_GUIDE,
                          "Mở «Phê duyệt», chọn bản giao, đọc từng dòng rồi chọn Duyệt hoặc Yêu cầu sửa.")
            timing["steps"]["write_article_ms"] = round((monotonic() - started) * 1000)
            guide = card(worker, "article", CLIENT_GUIDE)
            expect(guide).to_have_count(1)
            expect(guide).to_contain_text("Nháp · bắt đầu · Khách hàng và nhân viên · Bản 1")
            act(worker, guide, "Xuất bản")
            expect(guide).to_contain_text("Đã xuất bản · bắt đầu · Khách hàng và nhân viên · Bản 2")
            write_article(worker, "quy-trinh-noi-bo-khieu-nai", "nội bộ", INTERNAL_GUIDE,
                          "Khiếu nại tiền tố SAA phải chuyển cho trưởng nhóm trong một giờ.", "staff_only")
            internal = card(worker, "article", INTERNAL_GUIDE)
            act(worker, internal, "Xuất bản")
            expect(internal).to_contain_text("Đã xuất bản · nội bộ · Chỉ nhân viên · Bản 2")
            write_article(worker, "bai-nhap-chua-xuat-ban", "nháp", DRAFT_ONLY, "Nội dung chưa rà soát.")
            draft = card(worker, "article", DRAFT_ONLY)
            act(worker, draft, "Lưu trữ")
            expect(draft).to_contain_text("Đã lưu trữ · nháp · Khách hàng và nhân viên · Bản 2")
            expect(draft.locator(".support-actions")).to_have_count(0)
            expect(desk.locator("#support-ops-article-list article.support-card")).to_have_count(3)
            audit(worker, "support-ops-staff-articles", out, readings)

            # 2. Tickets: open, assign, start, answer with a staff-only note and a public answer, resolve.
            next_tab(worker, "#support-ops-tab-articles")
            expect(worker.locator("#support-ops-tab-tickets")).to_have_attribute("aria-selected", "true")
            expect(worker.locator("#support-ops-tickets")).to_be_visible()
            expect(worker.locator("#support-ops-articles")).to_be_hidden()
            timing["steps"]["open_ticket_ms"] = open_ticket(worker, TICKET_MAIN, "Bấm Xuất báo cáo thì hiện ô trống.", "normal", next(iter(a["clients"])))
            main = card(worker, "ticket", TICKET_MAIN)
            expect(main).to_contain_text("Mới · Ưu tiên Thường")
            expect(main).to_contain_text("Khách hàng: Client A")
            expect(main).to_contain_text("Người phụ trách: chưa gán")
            press(worker, main.locator(".support-assign summary"))
            main.locator(".support-assign select").select_option(editor["id"])
            expect(main.locator(".support-assign select")).to_have_value(editor["id"])
            press(worker, main.locator(".support-assign button"))
            expect(main).to_contain_text("Người phụ trách: Tôi")
            act(worker, main, "Bắt đầu xử lý")
            expect(main).to_contain_text("Đang xử lý · Ưu tiên Thường")
            reply(worker, main, INTERNAL_NOTE, "staff_only")
            expect(main.locator(".support-replies")).to_contain_text("Trao đổi (1)")
            expect(main).to_contain_text("Ghi chú nội bộ")
            reply(worker, main, PUBLIC_ANSWER, "public")
            expect(main.locator(".support-replies")).to_contain_text("Trao đổi (2)")
            act(worker, main, "Đánh dấu đã giải quyết")
            expect(main).to_contain_text("Đã giải quyết · Ưu tiên Thường")
            act(worker, main, "Mở lại")
            expect(main).to_contain_text("Đang xử lý · Ưu tiên Thường")
            # Resolved again: only a resolved ticket can be reopened, and the client reopens it from their side.
            act(worker, main, "Đánh dấu đã giải quyết")
            expect(main).to_contain_text("Đã giải quyết · Ưu tiên Thường")
            # A second ticket is opened for nobody and escalated to an AD-06 incident; the card names the incident afterwards.
            open_ticket(worker, TICKET_ESCALATE, "Trang đích trả lỗi 502 từ sáng sớm.", "high")
            other = card(worker, "ticket", TICKET_ESCALATE)
            press(worker, other.locator(".support-escalate summary"))
            other.locator(".support-escalate select[data-field=kind]").select_option("outage")
            other.locator(".support-escalate select[data-field=severity]").select_option("p1")
            started = monotonic()
            press(worker, other.locator(".support-escalate button"))
            expect(other).to_contain_text("Đã nâng cấp thành sự cố")
            timing["steps"]["escalate_to_incident_ms"] = round((monotonic() - started) * 1000)
            expect(other.locator(".support-escalate")).to_have_count(0)
            worker.close()

            # 3. The client contact reads only the published client-visible article; the flags tab does not exist for them.
            reader = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(reader, origin, alice, owner["tenant"])
            expect(reader.locator("#support-ops-title")).to_be_visible(timeout=20000)
            expect(reader.locator("#support-ops-tab-flags")).to_be_hidden()
            expect(reader.locator("#support-ops-lead")).not_to_contain_text("nội bộ")
            expect(reader.locator("#support-ops-article-new")).to_be_hidden()
            expect(reader.locator("#support-ops-article-list article.support-card")).to_have_count(1)
            expect(reader.locator("#support-ops-article-list")).to_contain_text(CLIENT_GUIDE)
            expect(reader.locator("#support-ops-article-list")).not_to_contain_text(INTERNAL_GUIDE)
            expect(reader.locator("#support-ops-article-list")).not_to_contain_text(DRAFT_ONLY)
            expect(reader.locator("#support-ops-article-list .support-actions")).to_have_count(0)
            audit(reader, "support-ops-client-articles", out, readings)
            next_tab(reader, "#support-ops-tab-articles")
            expect(reader.locator("#support-ops-tickets")).to_be_visible()
            seen = card(reader, "ticket", TICKET_MAIN)
            # The staff-only note is filtered by the server, so the client counts one reply and keeps the server's numbering.
            expect(seen.locator(".support-replies")).to_contain_text("Trao đổi (1)")
            expect(seen.locator(".support-reply-meta")).to_contain_text("#2 ·")
            expect(seen).to_contain_text(PUBLIC_ANSWER)
            expect(seen).not_to_contain_text(INTERNAL_NOTE)
            # One step button for the client (the reply form's own button sits inside a details block); no staff tools.
            expect(seen.locator(".support-actions > button")).to_have_count(1)
            expect(seen.locator(".support-assign")).to_have_count(0)
            expect(seen.locator(".support-escalate")).to_have_count(0)
            expect(seen).to_contain_text("Đã giải quyết · Ưu tiên Thường")
            # The ticket opened for nobody is not theirs to read.
            expect(reader.locator("#support-ops-ticket-list")).not_to_contain_text(TICKET_ESCALATE)
            timing["steps"]["client_open_ticket_ms"] = open_ticket(reader, TICKET_CLIENT, "Nút trên trang đích nên màu xanh.")
            expect(card(reader, "ticket", TICKET_CLIENT)).to_contain_text("Mới · Ưu tiên Thường")
            expect(reader.locator("#support-ops-ticket-list article.support-card")).to_have_count(2)
            reply(reader, seen, CLIENT_REPLY)
            expect(seen.locator(".support-replies")).to_contain_text("Trao đổi (2)")
            expect(seen.locator(".support-reply-meta")).to_have_count(2)
            expect(seen.locator(".support-reply-meta").last).to_contain_text("#3 ·")
            expect(seen.locator(".support-reply-meta").last).to_contain_text("· Tôi")
            expect(seen.locator(".support-reply-new select option")).to_have_count(1)
            act(reader, seen, "Vẫn còn lỗi, mở lại")
            expect(seen).to_contain_text("Đang xử lý · Ưu tiên Thường")
            audit(reader, "support-ops-client-tickets", out, readings)
            # Reload and sign in again: the reading is what the server holds.
            reader.reload()
            expect(reader.locator("#login-form")).to_be_visible()
            enter(reader, alice)
            expect(reader.locator("#support-ops-title")).to_be_visible(timeout=20000)
            next_tab(reader, "#support-ops-tab-articles")
            expect(card(reader, "ticket", TICKET_MAIN)).to_contain_text("Đang xử lý · Ưu tiên Thường")
            expect(card(reader, "ticket", TICKET_MAIN)).not_to_contain_text(INTERNAL_NOTE)
            reader.close()

            # 4. The editor resolves and closes both tickets; a closed ticket takes no more replies.
            closer = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(closer, origin, editor, owner["tenant"])
            expect(closer.locator("#support-ops-title")).to_be_visible(timeout=20000)
            # Staff read the flags tab without the write controls; only the administrator gets those (part 5).
            expect(closer.locator("#support-ops-tab-flags")).to_be_visible()
            expect(closer.locator("#support-ops-flag-new")).to_be_hidden()
            next_tab(closer, "#support-ops-tab-articles")
            for title in (TICKET_MAIN, TICKET_CLIENT):
                item = card(closer, "ticket", title)
                act(closer, item, "Đánh dấu đã giải quyết")
                expect(item).to_contain_text("Đã giải quyết")
                act(closer, item, "Đóng phiếu")
                expect(item).to_contain_text("Đã đóng")
                expect(item.locator(".support-actions")).to_have_count(0)
                expect(item.locator(".support-reply-new")).to_have_count(0)
            closer.close()

            # 5. The administrator creates a flag and turns it on with a reason; the history keeps both changes.
            manager = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(manager, origin, admin, owner["tenant"])
            expect(manager.locator("#support-ops-title")).to_be_visible(timeout=20000)
            next_tab(manager, "#support-ops-tab-articles")
            next_tab(manager, "#support-ops-tab-tickets")
            expect(manager.locator("#support-ops-tab-flags")).to_have_attribute("aria-selected", "true")
            expect(manager.locator("#support-ops-flags")).to_be_visible()
            press(manager, manager.locator("#support-ops-flag-new summary"))
            flag_form = manager.locator("#support-ops-flag-form")
            flag_form.locator('[data-field="flag_key"]').fill(FLAG_KEY)
            flag_form.locator('[data-field="description"]').fill("Bố cục thẻ gọn trong không gian làm việc")
            flag_form.locator('[data-field="reason"]').fill("Chuẩn bị cho buổi hướng dẫn nội bộ")
            started = monotonic()
            press(manager, flag_form.locator('button[type=submit]'))
            flag = card(manager, "flag", FLAG_KEY)
            expect(flag).to_have_count(1)
            timing["steps"]["create_flag_ms"] = round((monotonic() - started) * 1000)
            expect(flag).to_contain_text("Đang tắt · Bản 1")
            expect(flag.locator("h4")).to_be_focused()
            toggle = flag.locator(".support-toggle")
            press(manager, toggle.locator('input[type=checkbox]'), "Space")
            toggle.locator('[data-field="reason"]').fill("Bật thử cho nhóm kiểm thử trong tuần này")
            started = monotonic()
            press(manager, toggle.locator('button[type=submit]'))
            expect(flag).to_contain_text("Đang bật · Bản 2")
            timing["steps"]["toggle_flag_ms"] = round((monotonic() - started) * 1000)
            press(manager, flag.locator(".support-history summary"))
            expect(flag.locator(".support-history p")).to_have_count(2)
            audit(manager, "support-ops-admin-flags", out, readings)
            manager.close()

            # 6. The read-only viewer reads articles, tickets and flags and has no write control.
            observer = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(observer, origin, viewer, owner["tenant"])
            expect(observer.locator("#support-ops-title")).to_be_visible(timeout=20000)
            expect(observer.locator("#support-ops-article-new")).to_be_hidden()
            expect(observer.locator("#support-ops-article-list .support-actions")).to_have_count(0)
            next_tab(observer, "#support-ops-tab-articles")
            expect(observer.locator("#support-ops-ticket-new")).to_be_hidden()
            expect(observer.locator("#support-ops-ticket-list .support-actions")).to_have_count(0)
            expect(card(observer, "ticket", TICKET_MAIN)).to_contain_text(INTERNAL_NOTE)
            next_tab(observer, "#support-ops-tab-tickets")
            expect(observer.locator("#support-ops-flags")).to_be_visible()
            expect(observer.locator("#support-ops-flag-new")).to_be_hidden()
            expect(observer.locator("#support-ops-flag-list .support-toggle")).to_have_count(0)
            expect(card(observer, "flag", FLAG_KEY)).to_contain_text("Đang bật · Bản 2")
            audit(observer, "support-ops-viewer-flags", out, readings)
            observer.close()
        finally:
            browser.close()
    timing["readings"] = readings
    (out / "browser-support-ops-observations.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    listed = [row.get("title") for row in api.get(base + "/support/incidents", headers=owner["headers"]).json()]
    assert TICKET_ESCALATE in listed


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_other_client_and_other_tenant_read_nothing_of_the_first(api, agency):
    owner, base, ((alice, a), (bob, b)) = agency
    stranger = account(api, "Stranger")
    create(api, base + TICKETS, alice, {"request_key": uuid4().hex, "title": TICKET_MAIN, "detail": "Only the contact of this client.", "priority": "normal"})
    create(api, base + ARTICLES, owner, {"slug": "huong-dan-chung", "category": "bắt đầu", "title": CLIENT_GUIDE, "body": "Hướng dẫn chung.", "audience": "client_visible"})
    guide = api.get(base + ARTICLES, headers=owner["headers"]).json()[0]
    assert api.post(f"{base}{ARTICLES}/{guide['id']}/publish", headers=owner["headers"]).status_code == 200
    create(api, base + TICKETS, bob, {"request_key": uuid4().hex, "title": TICKET_CLIENT, "detail": "Own ticket of client B.", "priority": "low"})
    assert api.get(base + FLAGS, headers=bob["headers"]).status_code == 404
    assert api.get(base + FLAGS, headers=stranger["headers"]).status_code == 404

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            # The contact of the other client reads the shared article and only their own ticket.
            other = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(other, origin, bob, owner["tenant"])
            expect(other.locator("#support-ops-title")).to_be_visible(timeout=20000)
            expect(other.locator("#support-ops-article-list")).to_contain_text(CLIENT_GUIDE)
            other.locator("#support-ops-tab-tickets").focus()
            other.locator("#support-ops-tab-tickets").press("Enter")
            expect(other.locator("#support-ops-ticket-list article.support-card")).to_have_count(1)
            expect(other.locator("#support-ops-ticket-list")).to_contain_text(TICKET_CLIENT)
            expect(other.locator("#support-ops-ticket-list")).not_to_contain_text(TICKET_MAIN)
            other.close()

            # The owner of another tenant reads no article and no ticket of the first tenant.
            outside = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(outside, origin, stranger, stranger["tenant"])
            expect(outside.locator("#support-ops-title")).to_be_visible(timeout=20000)
            expect(outside.locator("#support-ops-article-list")).to_have_text("Chưa có bài trợ giúp nào.")
            outside.locator("#support-ops-tab-tickets").focus()
            outside.locator("#support-ops-tab-tickets").press("Enter")
            expect(outside.locator("#support-ops-ticket-list")).to_have_text("Chưa có phiếu hỗ trợ nào.")
            outside.close()
        finally:
            browser.close()
