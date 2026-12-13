"""AD-56: the page of the webhook endpoints and of the events received, walked in Chromium by the tenant owner, a staff member, a
client contact and the owner of another tenant.

The owner creates an endpoint from the page and reads its signing secret once: the secret is on the page only until its panel is
closed, and is nowhere after a reload, in no list and in no notice. A provider then delivers signed events to the same server;
the page lists each with its one effect and none of the refused ones. The owner revokes the endpoint from the keyboard, and a
delivery to it is refused. A staff member reads both lists and is offered neither the form nor the revoke; a client contact has
no link and no page; the owner of another tenant reads an empty page. Every step is reached from the keyboard. The page and the
panel of the secret are checked at 1440 px, 820 px and 390 px, light and dark."""
import hmac
import json
import os
from pathlib import Path
from time import monotonic, time

import pytest
from playwright.sync_api import Error, expect, sync_playwright

from agency_fixtures import account, create, invite_member
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion

PROVIDER = "sandbox-ad"
ENDPOINTS, EVENTS = "/webhooks/endpoints", "/webhooks/events"
SPEND, POST, MAIL, INVOICE = (
    {"id": "spend-1", "type": "spend", "amount": 125000, "campaign_ref": "campaign-summer", "currency": "VND"},
    {"id": "post-1", "type": "post", "channel": "facebook", "post_ref": "post-9"},
    {"id": "mail-1", "type": "mail", "mail_ref": "letter-3", "recipient_count": 240},
    {"id": "invoice-1", "type": "invoice", "amount": 9000000, "currency": "VND", "invoice_ref": "INV-7"},
)
DELIVERIES = (SPEND, POST, MAIL, INVOICE)
# The page shows the newest event first.
KINDS = ["Hóa đơn · sandbox-ad", "Thư · sandbox-ad", "Đăng bài · sandbox-ad", "Chi tiêu quảng cáo · sandbox-ad"]
EFFECTS = ["Hóa đơn INV-7 trị giá 9.000.000 VND", "Thư letter-3 gửi 240 người", "Bài đăng post-9 trên facebook",
           "Chi tiêu 125.000 VND của chiến dịch campaign-summer"]
VIEWPORTS = ((1440, 900), (820, 1000), (390, 844))


def deliver(api, endpoint_id, secret, body, sign=True):
    """One delivery as a provider makes it: the exact bytes are what the signature covers, so they are sent as serialized."""
    raw = json.dumps(body).encode()
    stamp = str(int(time()))
    given = "sha256=" + hmac.new(secret.encode(), stamp.encode() + b"." + raw, "sha256").hexdigest()
    headers = {"X-AMC-Webhook-Endpoint": endpoint_id, "X-AMC-Webhook-Timestamp": stamp,
               "X-AMC-Webhook-Signature": given if sign else "sha256=" + "0" * 64}
    return api.post("/api/webhooks/" + PROVIDER, content=raw, headers=headers)


def enter(page, actor):
    """The sign-in form, from the keyboard."""
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(actor["email"])
    password = login.get_by_label("Mật khẩu")
    password.fill(actor["password"])
    password.press("Enter")


def sign_in(page, origin, actor, workspace):
    """From the keyboard; the workspace is the tenant whose page is opened, which for an invited member is not their own."""
    page.goto(origin + "/?workspace=" + workspace + "#/webhooks")
    enter(page, actor)


def settled(page, stage):
    # Reduced motion shortens every transition to a hundredth of a millisecond; a style read before it ends still shows the theme
    # that was just left, and finished transitions may stay listed while the page draws no frame.
    try:
        page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
    except Error:
        left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map(a => ({name: a.animationName || a.transitionProperty,
            state: a.playState, target: a.effect?.target?.tagName + '#' + a.effect?.target?.id + '.' + a.effect?.target?.className,
            time: String(a.currentTime)}))""")
        raise AssertionError(f"{stage} {page.viewport_size}: animations left in the document: {left}") from None


def sideways(page):
    """What lies beyond the right edge of the viewport, widest first (named in the failure of the reflow check)."""
    return page.evaluate("""() => [...document.querySelectorAll('#webhook-desk *')]
        .filter(el => el.getBoundingClientRect().right > innerWidth + 1)
        .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right).slice(0, 5)
        .map(el => el.tagName + '.' + el.className + ' right=' + Math.round(el.getBoundingClientRect().right))""")


def audit(page, stage, out, readings):
    """The page as it stands is checked at each size in both themes: nothing scrolls sideways, every text keeps its contrast,
    nothing moves under reduced motion; one picture per size and theme."""
    desk = page.locator("#webhook-desk")
    page.locator("#webhook-title").scroll_into_view_if_needed()
    for width, height in VIEWPORTS:
        page.set_viewport_size({"width": width, "height": height})
        for mode in ("light", "dark"):
            page.emulate_media(color_scheme=mode, reduced_motion="reduce")
            expect(page.locator("html")).to_have_attribute("data-theme", mode)
            settled(page, stage)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode, sideways(page))
            assert desk.evaluate("el => el.scrollWidth <= el.clientWidth+1"), (stage, width, mode, sideways(page))
            report = contrast(page, "#webhook-desk", f"{stage}-{width}-{mode}")
            assert not report["failed"] and not report["unresolved"], (stage, width, mode, report)
            assert not no_motion(page)
            readings.append({"stage": stage, "viewport": [width, height], "theme": mode, "text_samples": report["checked"],
                             "minimum_ratio": report["minimum_ratio"], "contrast_failures": 0, "unresolved": 0, "running_motion": 0,
                             "reflow": True})
            desk.screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_the_owner_reads_the_secret_once_reads_the_events_and_revokes_from_the_keyboard(api, agency, tmp_path):
    owner, base, _ = agency
    out = Path(os.getenv("AMC_WEBHOOK_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    timing = {"synthetic": True, "viewports": [list(size) for size in VIEWPORTS], "themes": ["light", "dark"], "steps": {}}
    readings = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            # The clipboard is read back only because this context was allowed to; the page itself asks for nothing.
            context = browser.new_context(viewport={"width": 1440, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
            page = context.new_page()
            sign_in(page, origin, owner, owner["tenant"])
            desk = page.locator("#webhook-desk")
            # The first sign-in of a cold server and browser opens the workspace of an agency in more than five seconds.
            expect(page.locator("#webhook-title")).to_be_visible(timeout=20000)
            expect(page.locator('[data-route="webhooks"]')).to_have_attribute("aria-current", "page")
            # 1. The empty page; a name the server refuses keeps what was typed; the accepted name opens the panel of the secret.
            expect(desk.locator("#webhook-list")).to_have_text("Chưa có điểm nhận nào.")
            expect(desk.locator("#webhook-events")).to_have_text("Chưa có sự kiện nào.")
            desk.locator("#webhook-new summary").focus()
            desk.locator("#webhook-new summary").press("Enter")
            form = desk.locator("#webhook-form")
            form.get_by_label("Nhà cung cấp").fill("Sandbox Ad")
            form.get_by_role("button", name="Lập điểm nhận").press("Enter")
            expect(desk.locator("#webhook-notice")).to_have_text(
                "Không thực hiện được: Dữ liệu chưa hợp lệ. Kiểm tra các trường bắt buộc và định dạng đã nhập.")
            expect(form.get_by_label("Nhà cung cấp")).to_have_value("Sandbox Ad")
            assert api.get(base + ENDPOINTS, headers=owner["headers"]).json() == []
            form.get_by_label("Nhà cung cấp").fill(PROVIDER)
            started = monotonic()
            form.get_by_role("button", name="Lập điểm nhận").press("Enter")
            panel = desk.locator("#webhook-secret")
            expect(panel).to_be_visible()
            timing["steps"]["create_to_secret_ms"] = round((monotonic() - started) * 1000)
            secret = panel.get_by_label("Bí mật ký").input_value()
            assert len(secret) == 64 and set(secret) <= set("0123456789abcdef"), secret
            expect(panel.get_by_role("heading")).to_be_focused()
            expect(panel).to_contain_text("Bí mật chỉ hiện lần này")
            # The clipboard holds the secret after the copy button, and the page says so.
            panel.get_by_role("button", name="Sao chép bí mật").press("Enter")
            expect(panel.locator("#webhook-secret-status")).to_have_text("Đã sao chép bí mật vào bộ nhớ tạm.")
            assert page.evaluate("navigator.clipboard.readText()") == secret
            audit(page, "secret", out, readings)
            # 2. Closing the panel drops the secret from the page; the list holds the endpoint without it.
            panel.get_by_role("button", name="Đã lưu, đóng").press("Enter")
            expect(panel).to_be_hidden()
            expect(page.locator("body")).not_to_contain_text(secret)
            assert secret not in page.content()
            card = desk.locator("#webhook-list article")
            expect(card).to_have_count(1)
            expect(card).to_contain_text("Trạng thái: Đang nhận")
            expect(card.get_by_role("heading", name=PROVIDER)).to_be_focused()
            expect(desk.locator("#webhook-notice")).to_have_text("Đã lập điểm nhận: " + PROVIDER)
            endpoint = api.get(base + ENDPOINTS, headers=owner["headers"]).json()[0]
            assert "secret" not in endpoint and endpoint["provider"] == PROVIDER
            # 3. After a reload the page asks for the sign-in again: the app keeps no session across a reload. Signed in anew on
            #    the same page it knows the endpoint and nothing of the secret.
            page.reload()
            expect(page.locator("#login-form")).to_be_visible()
            enter(page, owner)
            expect(page.locator("#webhook-title")).to_be_visible(timeout=20000)
            expect(desk.locator("#webhook-list article")).to_have_count(1)
            assert secret not in page.content()
            expect(desk.locator("#webhook-secret")).to_be_hidden()
            # 4. A provider delivers four signed events and one of them again; a delivery signed with another secret is refused.
            #    The page lists the four, each with its one effect, and none of the refused.
            for body in DELIVERIES:
                assert deliver(api, endpoint["id"], secret, body).status_code == 201
            assert deliver(api, endpoint["id"], secret, SPEND).status_code == 200
            assert deliver(api, endpoint["id"], "f" * 64, INVOICE | {"id": "invoice-2"}).status_code == 401
            started = monotonic()
            desk.get_by_role("button", name="Đọc lại").press("Enter")
            events = desk.locator("#webhook-events article")
            expect(events).to_have_count(4)
            timing["steps"]["reload_to_events_ms"] = round((monotonic() - started) * 1000)
            assert events.locator("h4").all_inner_texts() == KINDS
            assert events.locator(".webhook-effect").all_inner_texts() == EFFECTS
            expect(desk.locator("#webhook-events")).not_to_contain_text("invoice-2")
            audit(page, "active", out, readings)
            # 5. The owner revokes the endpoint from the keyboard: a confirmation on the card comes first.
            card = desk.locator("#webhook-list article")
            card.locator("summary").focus()
            card.locator("summary").press("Enter")
            box = card.get_by_role("checkbox")
            box.focus()
            box.press("Space")
            expect(box).to_be_checked()
            confirm = card.get_by_role("button", name="Xác nhận thu hồi")
            expect(confirm).to_be_enabled()
            started = monotonic()
            confirm.press("Enter")
            expect(card).to_contain_text("Trạng thái: Đã thu hồi lúc")
            timing["steps"]["revoke_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card).to_contain_text("bởi " + owner["id"][:8])
            expect(card.get_by_role("button")).to_have_count(0)
            expect(card.get_by_role("heading", name=PROVIDER)).to_be_focused()
            expect(desk.locator("#webhook-notice")).to_have_text("Đã thu hồi điểm nhận: " + PROVIDER)
            audit(page, "revoked", out, readings)
            # 6. A delivery to a revoked endpoint is refused and the list of events does not grow.
            assert deliver(api, endpoint["id"], secret, SPEND | {"id": "spend-2"}).status_code == 401
            desk.get_by_role("button", name="Đọc lại").press("Enter")
            expect(desk.locator("#webhook-events article")).to_have_count(4)
            timing["browser"] = browser.version
            context.close()
        finally:
            browser.close()
    listed = api.get(base + ENDPOINTS, headers=owner["headers"])
    assert listed.status_code == 200 and len(listed.json()) == 1
    mine = listed.json()[0]
    assert mine["id"] == endpoint["id"] and mine["revoked_by"] == owner["id"] and mine["revoked_at"]
    logged = api.get(base + EVENTS, headers=owner["headers"])
    assert [(x["kind"], x["provider_event_id"]) for x in logged.json()] == [("spend", "spend-1"), ("post", "post-1"), ("mail", "mail-1"), ("invoice", "invoice-1")]
    assert secret not in listed.text + logged.text
    (out / "browser-observations.json").write_text(json.dumps(timing | {"readings": readings}, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8", newline="\n")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_staff_read_both_lists_without_any_action_and_a_client_contact_or_another_tenant_reads_nothing(api, agency):
    owner, base, ((alice, a), _) = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    stranger = account(api, "OtherAgency")
    made = create(api, base + ENDPOINTS, owner, {"provider": PROVIDER})
    assert deliver(api, made["id"], made["secret"], MAIL).status_code == 201
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            # 1. A staff member who is not the owner reads both lists and is offered neither the form nor the revoke.
            worker = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(worker, origin, editor, owner["tenant"])
            desk = worker.locator("#webhook-desk")
            expect(worker.locator("#webhook-title")).to_be_visible(timeout=20000)
            card = desk.locator("#webhook-list article")
            expect(card).to_contain_text("Trạng thái: Đang nhận")
            expect(card.get_by_role("button")).to_have_count(0)
            expect(desk.locator("#webhook-new")).to_be_hidden()
            expect(desk.locator("#webhook-events .webhook-effect")).to_have_text("Thư letter-3 gửi 240 người")
            expect(worker.get_by_role("button", name="Đọc lại")).to_be_visible()
            worker.close()
            # 2. A client contact of the tenant: no link, no page and no name of the provider.
            reader = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(reader, origin, alice, owner["tenant"])
            expect(reader.locator("body")).to_have_attribute("data-access", "portal", timeout=20000)
            expect(reader.locator("#login-form")).to_be_hidden()
            expect(reader.locator('[data-route="webhooks"]')).to_be_hidden()
            expect(reader.locator("#webhook-desk")).to_be_hidden()
            expect(reader.locator("body")).not_to_contain_text(PROVIDER)
            reader.close()
            # 3. The owner of another tenant opens the page of their own tenant: empty, and nothing of the first tenant on it.
            foreign = browser.new_page(viewport={"width": 1440, "height": 900})
            sign_in(foreign, origin, stranger, stranger["tenant"])
            expect(foreign.locator("#webhook-title")).to_be_visible(timeout=20000)
            expect(foreign.locator("#webhook-list")).to_have_text("Chưa có điểm nhận nào.")
            expect(foreign.locator("#webhook-events")).to_have_text("Chưa có sự kiện nào.")
            expect(foreign.locator("body")).not_to_contain_text(PROVIDER)
            foreign.close()
        finally:
            browser.close()
    # The server decides the same way without the page.
    assert api.get(base + ENDPOINTS, headers=editor["headers"]).status_code == 200
    assert api.get(base + ENDPOINTS, headers=alice["headers"]).status_code == 404
    assert api.get(base + EVENTS, headers=stranger["headers"]).status_code == 404
    assert api.post(base + ENDPOINTS + "/" + made["id"] + "/revoke", headers=editor["headers"]).status_code == 404
