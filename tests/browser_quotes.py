"""AD-58 (part one): the service catalog, quotes, client order and statement-of-work handoff page, walked in Chromium by a staff
editor, a client contact, a read-only staff viewer, the contact of another client and the owner of another tenant.

The editor adds and changes catalog entries, creates a draft quote with lines, edits it, sends it, and withdraws another quote.
The client contact has no catalog section and sees only the sent quotes of their own client (no drafts, no other client's quotes);
they decline one sent quote and order the other by its digest with a PO reference from the keyboard. The editor then writes the
statement of work from the order with one action and follows the link to the commercial screen where the new statement waits for
signoff. Every step is reached from the keyboard; the staff view, the client view and the ordered-with-SOW view are audited at
1440 px, 820 px and 390 px, light and dark."""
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

SERVICES, QUOTES, SOWS = "/commercial/service-items", "/commercial/quotes", "/commercial/sows"
SVC_A, SVC_B = "Thiết kế landing page", "Viết nội dung chuyển đổi"
QUOTE_MAIN = "Gói ra mắt mùa xuân"
QUOTE_DECLINE = "Gói bổ sung tháng sau"
QUOTE_DRAFT = "Báo giá nháp nội bộ"
QUOTE_WITHDRAW = "Báo giá rút lại"
QUOTE_FOREIGN = "Báo giá của khách khác"
PO_REF = "PO-2026-083"
VIEWPORTS = ((1440, 900), (820, 1000), (390, 844))


def enter(page, actor):
    """Sign in from the keyboard."""
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(actor["email"])
    password = login.get_by_label("Mật khẩu")
    password.fill(actor["password"])
    password.press("Enter")


def sign_in(page, origin, actor, workspace):
    """Open the quotes screen for the given workspace and sign in from the keyboard."""
    page.goto(origin + "/?workspace=" + workspace + "#/quotes")
    enter(page, actor)


def settled(page, stage):
    # Under reduced motion wait until no animation is still running (finished transitions may remain listed).
    try:
        page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
    except Error:
        left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map(a => ({name: a.animationName || a.transitionProperty,
            state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
            time: String(a.currentTime)}))""")
        raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None


def sideways(page):
    """Elements overflowing the right edge of the viewport, widest first."""
    return page.evaluate("""() => [...document.querySelectorAll('#quote-desk *')]
        .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
        .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
        .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""")


def audit(page, stage, out, readings):
    """Check reflow, contrast and reduced motion at 1440 px, 820 px and 390 px, light and dark; capture one screenshot per view."""
    desk = page.locator("#quote-desk")
    page.locator("#quote-title").scroll_into_view_if_needed()
    for width, height in VIEWPORTS:
        page.set_viewport_size({"width": width, "height": height})
        for mode in ("light", "dark"):
            page.emulate_media(color_scheme=mode, reduced_motion="reduce")
            expect(page.locator("html")).to_have_attribute("data-theme", mode)
            settled(page, stage)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page))
            assert desk.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
            report = contrast(page, "#quote-desk", f"{stage}-{width}-{mode}")
            assert not report["failed"] and not report["unresolved"], (stage, width, mode, report)
            assert not no_motion(page)
            readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                             "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                             "reflow": True})
            desk.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")


def quote_card(page, title):
    return page.locator("#quote-list article").filter(has_text=title)


def service_card(page, name):
    return page.locator("#quote-service-list article").filter(has_text=name)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_manage_catalog_quotes_and_sow_while_client_orders_or_declines_from_keyboard(api, agency, tmp_path):
    owner, base, ((alice, a), (bob, b)) = agency
    client_a, client_b = next(iter(a["clients"])), next(iter(b["clients"]))
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    out = Path(os.getenv("AMC_QUOTE_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [list(size) for size in VIEWPORTS], "themes": ["light", "dark"], "steps": {}}
    readings = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            # 1. Staff editor opens the empty page, creates two services, edits the second price, creates/edits/sends a quote,
            #    and creates/withdraws another quote, all from the keyboard.
            worker = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(worker, origin, editor, owner["tenant"])
            desk = worker.locator("#quote-desk")
            expect(worker.locator("#quote-title")).to_be_visible(timeout=20000)
            expect(worker.locator('[data-route="quotes"]')).to_have_attribute("aria-current", "page")
            expect(desk.locator("#quote-service-list")).to_have_text("Chưa có dịch vụ nào.")
            expect(desk.locator("#quote-list")).to_have_text("Chưa có báo giá nào.")

            desk.locator("#quote-service-new summary").focus()
            desk.locator("#quote-service-new summary").press("Enter")
            sform = desk.locator("#quote-service-form")
            for name, unit, price, desc in (
                (SVC_A, "trang", "5000000", "Thiết kế giao diện chuyển đổi"),
                (SVC_B, "gói", "3500000", "Bộ nội dung ra mắt"),
            ):
                sform.locator('[data-field="name"]').fill(name)
                sform.locator('[data-field="unit"]').fill(unit)
                sform.locator('[data-field="price"]').fill(price)
                sform.locator('[data-field="currency"]').fill("vnd")
                sform.locator('[data-field="description"]').fill(desc)
                sform.get_by_role("button", name="Thêm dịch vụ").press("Enter")
                expect(service_card(worker, name)).to_have_count(1)
            expect(desk.locator("#quote-service-list article")).to_have_count(2)

            # Edit the second service's price through its card.
            svc2 = service_card(worker, SVC_B)
            svc2.locator("details summary").focus()
            svc2.locator("details summary").press("Enter")
            svc2.locator('[data-field="price"]').fill("4000000")
            svc2.get_by_role("button", name="Lưu dịch vụ").press("Enter")
            expect(svc2).to_contain_text("4.000.000,00 VND")

            # Read catalog ids so the select options can be chosen deterministically.
            catalog = {x["name"]: x["id"] for x in api.get(base + SERVICES, headers=editor["headers"]).json()}
            assert set(catalog) == {SVC_A, SVC_B}

            # Create a draft quote with two lines from the keyboard.
            desk.locator("#quote-new summary").focus()
            desk.locator("#quote-new summary").press("Enter")
            qform = desk.locator("#quote-form")
            qform.locator('[data-field="client"]').select_option(client_a)
            qform.locator('[data-field="title"]').fill(QUOTE_MAIN)
            qform.locator('[data-field="cover_note"]').fill("Triển khai trong hai tuần")
            qform.locator('[data-field="currency"]').fill("VND")
            qform.locator(".quote-line-row").nth(0).locator('[data-field="service"]').select_option(catalog[SVC_A])
            qform.locator(".quote-line-row").nth(0).locator('[data-field="quantity"]').fill("1")
            qform.get_by_role("button", name="Thêm dòng").press("Enter")
            qform.locator(".quote-line-row").nth(1).locator('[data-field="service"]').select_option(catalog[SVC_B])
            qform.locator(".quote-line-row").nth(1).locator('[data-field="quantity"]').fill("1")
            started = monotonic()
            qform.get_by_role("button", name="Lập báo giá nháp").press("Enter")
            main_card = quote_card(worker, QUOTE_MAIN)
            expect(main_card).to_have_count(1)
            timing["steps"]["create_quote_ms"] = round((monotonic() - started) * 1000)
            expect(main_card).to_contain_text("Trạng thái: Nháp")
            expect(main_card).to_contain_text("Tổng cộng: 9.000.000,00 VND")
            expect(main_card).to_contain_text("Phiên bản dòng: 1")

            # Edit the draft quote (quantity 1 -> 2 on line 1) by digest, then send it.
            main_card.locator(".quote-edit summary").focus()
            main_card.locator(".quote-edit summary").press("Enter")
            main_card.locator(".quote-edit .quote-line-row").nth(0).locator('[data-field="quantity"]').fill("2")
            main_card.locator(".quote-edit").get_by_role("button", name="Lưu thay đổi báo giá").press("Enter")
            expect(main_card).to_contain_text("Tổng cộng: 14.000.000,00 VND")
            expect(main_card).to_contain_text("Phiên bản dòng: 2")

            started = monotonic()
            main_card.get_by_role("button", name="Gửi báo giá").press("Enter")
            expect(main_card).to_contain_text("Trạng thái: Đã gửi")
            timing["steps"]["send_quote_ms"] = round((monotonic() - started) * 1000)
            expect(main_card.get_by_role("button", name="Gửi báo giá")).to_have_count(0)
            expect(main_card.locator(".quote-edit")).to_have_count(0)

            # Seed three more quotes via API (one sent for Client A to decline, one draft for Client A, one sent for Client B)
            # plus one draft quote that the editor withdraws from the keyboard.
            for cid, title, send_it in (
                (client_a, QUOTE_DECLINE, True),
                (client_a, QUOTE_DRAFT, False),
                (client_b, QUOTE_FOREIGN, True),
                (client_a, QUOTE_WITHDRAW, False),
            ):
                made = create(api, base + QUOTES, editor, {
                    "request_key": uuid4().hex, "client_id": cid, "title": title, "cover_note": "Ghi chú", "currency": "VND",
                    "lines": [{"service_item_id": catalog[SVC_A], "quantity": 1}, {"service_item_id": catalog[SVC_B], "quantity": 1}],
                })
                if send_it:
                    assert api.post(f"{base}{QUOTES}/{made['id']}/send", headers=editor["headers"]).status_code == 200

            desk.get_by_role("button", name="Đọc lại").press("Enter")
            wcard = quote_card(worker, QUOTE_WITHDRAW)
            expect(wcard).to_have_count(1)
            wcard.locator(".quote-withdraw summary").focus()
            wcard.locator(".quote-withdraw summary").press("Enter")
            wbox = wcard.locator(".quote-withdraw").get_by_role("checkbox")
            wbox.focus()
            wbox.press("Space")
            wcard.locator(".quote-withdraw").get_by_role("button", name="Xác nhận rút báo giá").press("Enter")
            expect(wcard).to_contain_text("Trạng thái: Đã rút")
            audit(worker, "staff", out, readings)
            worker.close()

            # 2. Client contact Alice opens #/quotes: no catalog, no drafts, no Client B quote; declines one, orders the other.
            reader = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(reader, origin, alice, owner["tenant"])
            expect(reader.locator("#quote-title")).to_be_visible(timeout=20000)
            expect(reader.locator("#quote-catalog-section")).to_be_hidden()
            expect(reader.locator("#quote-new")).to_be_hidden()
            expect(reader.locator("#quote-list")).not_to_contain_text(QUOTE_DRAFT)
            expect(reader.locator("#quote-list")).not_to_contain_text(QUOTE_WITHDRAW)
            expect(reader.locator("#quote-list")).not_to_contain_text(QUOTE_FOREIGN)
            expect(quote_card(reader, QUOTE_MAIN)).to_have_count(1)
            expect(quote_card(reader, QUOTE_DECLINE)).to_have_count(1)
            audit(reader, "client-sent", out, readings)

            # Decline QUOTE_DECLINE from keyboard.
            dcard = quote_card(reader, QUOTE_DECLINE)
            dcard.locator(".quote-decline summary").focus()
            dcard.locator(".quote-decline summary").press("Enter")
            dbox = dcard.locator(".quote-decline").get_by_role("checkbox")
            dbox.focus()
            dbox.press("Space")
            dcard.locator(".quote-decline").get_by_role("button", name="Xác nhận từ chối").press("Enter")
            expect(dcard).to_contain_text("Trạng thái: Đã từ chối")
            expect(dcard.get_by_role("button")).to_have_count(0)

            # Order QUOTE_MAIN with full digest visible and PO reference from keyboard.
            ocard = quote_card(reader, QUOTE_MAIN)
            digest_len = ocard.evaluate("el => (el.textContent.match(/[0-9a-f]{64}/) || [''])[0].length")
            assert digest_len == 64, digest_len
            ocard.locator('[data-field="po_reference"]').fill(PO_REF)
            obox = ocard.locator(".quote-order").get_by_role("checkbox")
            obox.focus()
            obox.press("Space")
            expect(obox).to_be_checked()
            started = monotonic()
            ocard.locator(".quote-order").get_by_role("button", name="Đặt hàng").press("Enter")
            expect(ocard).to_contain_text("Trạng thái: Đã đặt hàng")
            timing["steps"]["client_order_ms"] = round((monotonic() - started) * 1000)
            expect(reader.locator("#quote-notice")).to_contain_text(QUOTE_MAIN)
            expect(ocard.locator(".quote-order")).to_have_count(0)

            # Reload asks for sign-in again; after signing in, ordered and declined states persist.
            reader.reload()
            expect(reader.locator("#login-form")).to_be_visible()
            enter(reader, alice)
            expect(reader.locator("#quote-title")).to_be_visible(timeout=20000)
            expect(quote_card(reader, QUOTE_MAIN)).to_contain_text("Trạng thái: Đã đặt hàng")
            expect(quote_card(reader, QUOTE_DECLINE)).to_contain_text("Trạng thái: Đã từ chối")
            reader.close()

            # 3. Editor returns, clicks "Lập SOW từ đơn hàng", verifies link to #/commercial shows the created SOW.
            worker2 = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(worker2, origin, editor, owner["tenant"])
            expect(worker2.locator("#quote-title")).to_be_visible(timeout=20000)
            mcard = quote_card(worker2, QUOTE_MAIN)
            expect(mcard).to_contain_text("Trạng thái: Đã đặt hàng")
            started = monotonic()
            mcard.get_by_role("button", name="Lập SOW từ đơn hàng").press("Enter")
            expect(mcard.get_by_role("link", name="Mở hợp đồng phạm vi công việc")).to_be_visible()
            timing["steps"]["order_to_sow_ms"] = round((monotonic() - started) * 1000)
            expect(mcard.get_by_role("button", name="Lập SOW từ đơn hàng")).to_have_count(0)
            audit(worker2, "ordered-sow", out, readings)

            # Follow the link to #/commercial and confirm the SOW is listed with the exact total.
            mcard.get_by_role("link", name="Mở hợp đồng phạm vi công việc").focus()
            mcard.get_by_role("link", name="Mở hợp đồng phạm vi công việc").press("Enter")
            expect(worker2.locator("#commercial-title")).to_be_visible(timeout=10000)
            sow_card = worker2.locator("#commercial-list article").filter(has_text=QUOTE_MAIN)
            expect(sow_card).to_have_count(1)
            expect(sow_card).to_contain_text("14.000.000,00 VND")
            timing["browser"] = browser.version
            worker2.close()
        finally:
            browser.close()

    # Server-side state checks.
    quotes = {x["title"]: x for x in api.get(base + QUOTES, headers=owner["headers"]).json()}
    assert quotes[QUOTE_MAIN]["state"] == "ordered" and quotes[QUOTE_MAIN]["total_minor"] == 1400000000 and quotes[QUOTE_MAIN]["sow_id"]
    assert quotes[QUOTE_DECLINE]["state"] == "declined"
    assert quotes[QUOTE_WITHDRAW]["state"] == "withdrawn"
    sows = {x["id"]: x for x in api.get(base + SOWS, headers=owner["headers"]).json()}
    assert quotes[QUOTE_MAIN]["sow_id"] in sows and sows[quotes[QUOTE_MAIN]["sow_id"]]["revisions"][0]["price_amount"] == "14000000.00"
    (out / "browser-observations.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8", newline="\n")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_viewer_reads_only_and_other_client_or_tenant_reads_nothing_of_the_first(api, agency):
    owner, base, ((alice, a), (bob, b)) = agency
    client_a, client_b = next(iter(a["clients"])), next(iter(b["clients"]))
    viewer = account(api, "Viewer")
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    stranger = account(api, "OtherAgency")
    svc1 = create(api, base + SERVICES, owner, {"request_key": uuid4().hex, "name": SVC_A, "description": "", "unit": "trang", "unit_price_minor": 500000000, "currency": "VND"})
    svc2 = create(api, base + SERVICES, owner, {"request_key": uuid4().hex, "name": SVC_B, "description": "", "unit": "gói", "unit_price_minor": 400000000, "currency": "VND"})
    qa = create(api, base + QUOTES, owner, {"request_key": uuid4().hex, "client_id": client_a, "title": QUOTE_MAIN, "cover_note": "", "currency": "VND",
                                            "lines": [{"service_item_id": svc1["id"], "quantity": 1}, {"service_item_id": svc2["id"], "quantity": 1}]})
    qb = create(api, base + QUOTES, owner, {"request_key": uuid4().hex, "client_id": client_b, "title": QUOTE_FOREIGN, "cover_note": "", "currency": "VND",
                                            "lines": [{"service_item_id": svc1["id"], "quantity": 1}, {"service_item_id": svc2["id"], "quantity": 1}]})
    assert api.post(f"{base}{QUOTES}/{qa['id']}/send", headers=owner["headers"]).status_code == 200
    assert api.post(f"{base}{QUOTES}/{qb['id']}/send", headers=owner["headers"]).status_code == 200
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            # 1. Read-only staff viewer sees catalog and both quotes, with zero write controls.
            vp = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(vp, origin, viewer, owner["tenant"])
            expect(vp.locator("#quote-title")).to_be_visible(timeout=20000)
            expect(vp.locator("#quote-service-new")).to_be_hidden()
            expect(vp.locator("#quote-new")).to_be_hidden()
            expect(vp.locator("#quote-service-list article")).to_have_count(2)
            expect(vp.locator("#quote-service-list").get_by_role("button")).to_have_count(0)
            expect(vp.locator("#quote-list article")).to_have_count(2)
            expect(vp.locator("#quote-list").get_by_role("button")).to_have_count(0)
            vp.close()

            # 2. Client B contact Bob sees only Client B's quote, no catalog, nothing of Client A.
            bp = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(bp, origin, bob, owner["tenant"])
            expect(bp.locator("#quote-title")).to_be_visible(timeout=20000)
            expect(bp.locator("#quote-catalog-section")).to_be_hidden()
            expect(bp.locator("#quote-list article")).to_have_count(1)
            expect(bp.locator("#quote-list")).to_contain_text(QUOTE_FOREIGN)
            expect(bp.locator("#quote-list")).not_to_contain_text(QUOTE_MAIN)
            bp.close()

            # 3. Another tenant's owner sees an empty catalog and empty quote list.
            fp = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(fp, origin, stranger, stranger["tenant"])
            expect(fp.locator("#quote-title")).to_be_visible(timeout=20000)
            expect(fp.locator("#quote-service-list")).to_have_text("Chưa có dịch vụ nào.")
            expect(fp.locator("#quote-list")).to_have_text("Chưa có báo giá nào.")
            expect(fp.locator("body")).not_to_contain_text(QUOTE_MAIN)
            fp.close()
        finally:
            browser.close()
    assert api.get(base + SERVICES, headers=bob["headers"]).status_code == 404
    assert api.get(base + QUOTES, headers=stranger["headers"]).status_code == 404
    viewer_withdraw = api.post(f"{base}{QUOTES}/{qa['id']}/withdraw", headers=viewer["headers"])
    assert viewer_withdraw.status_code == 404
