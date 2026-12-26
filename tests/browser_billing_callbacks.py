"""WF-24 on the billing page: the owner books the callbacks that fit with one press, closes one that does not with a note, and reads the
reconciliation reach zero; from the keyboard, at 1440, 820 and 390 px, light and dark. A viewer is shown none of it."""
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from test_billing_callbacks import Shop
from test_billing_payments import staff

MARKUP = "<img src=x onerror=alert(1)>"


def look(page, stage, out):
    for width, height in ((1440, 900), (820, 1000), (390, 844)):
        page.set_viewport_size({"width": width, "height": height})
        for mode in ("light", "dark"):
            page.emulate_media(color_scheme=mode, reduced_motion="reduce")
            expect(page.locator("html")).to_have_attribute("data-theme", mode)
            page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode)
            report = contrast(page, "#billing-callbacks", f"{stage}-{width}-{mode}")
            assert not report["failed"] and not report["unresolved"], (stage, width, mode, report)
            assert not no_motion(page)
            small = page.locator("#billing-callbacks").evaluate(
                "el => [...el.querySelectorAll('button,input,summary')].filter(x => x.getBoundingClientRect().height < 44).map(x => x.outerHTML)")
            assert not small, (stage, width, small)
            page.locator("#billing-callbacks").screenshot(path=out / f"{stage}-{width}-{mode}.png", animations="disabled")
    page.set_viewport_size({"width": 1440, "height": 900})


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_the_owner_books_what_fits_and_works_the_list_off_from_the_keyboard(api, agency, tmp_path):
    owner, base, _ = agency
    shop, viewer = Shop(api, owner, base), staff(api, base, owner, "Viewer", "viewer")
    shop.got("payment", "evt-pay")
    shop.got("payment", "evt-dollar", currency="USD", payment_ref="PAY-usd")
    shop.got("payment", "evt-odd", invoice_ref=MARKUP, payment_ref="PAY-odd")
    out = Path(os.getenv("AMC_BILLING_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def enter(actor):
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/billing")
                page.locator("#login-form").get_by_label("Email").fill(actor["email"])
                page.locator("#login-form").get_by_label("Mật khẩu").fill(actor["password"])
                page.locator("#login-form").get_by_role("button").click()
                return page

            page = enter(owner)
            desk = page.locator("#billing-callbacks")
            expect(desk.locator(".billing-callback-result")).to_have_text("Chưa khớp. Chênh lệch giữa cổng và sổ: 3.980,00.", timeout=20000)
            # The desk is drawn while the loading screen still covers it; what is measured below must be on show.
            expect(desk.locator("h3")).to_be_visible(timeout=20000)
            page.wait_for_load_state("networkidle")
            expect(desk.locator(".billing-callback-ready li")).to_contain_text("Thanh toán 1.990,00 · hóa đơn số 1 · mã giao dịch PAY-1")
            expect(desk.locator(".billing-callback")).to_have_count(2)
            expect(desk).to_contain_text(MARKUP)
            assert desk.locator("img").count() == 0
            look(page, "waiting", out)
            # A note that is being typed outlives the booking, which reads the whole page again.
            odd = desk.locator(".billing-callback", has_text="PAY-odd")
            odd.get_by_label("Đã xử lý thế nào").fill("Cổng gửi nhầm, đã báo họ")
            desk.get_by_role("button", name="Ghi 1 báo về vào sổ").focus()
            page.keyboard.press("Enter")
            expect(page.locator("#billing-notice")).to_have_text("Đã ghi 1 trên 1 báo về vào sổ")
            expect(desk.locator("h3")).to_be_focused()
            expect(page.locator("#billing-payments")).to_contain_text("mã tham chiếu PAY-1")
            expect(page.locator("#billing-payments")).to_contain_text("theo báo về của cổng thanh toán")
            expect(page.locator("#billing-payments")).not_to_contain_text("callback:")
            expect(odd.get_by_label("Đã xử lý thế nào")).to_have_value("Cổng gửi nhầm, đã báo họ")
            odd.get_by_label("Đã xử lý thế nào").press("Enter")
            expect(desk.locator(".billing-callback")).to_have_count(1)
            dollar = desk.locator(".billing-callback", has_text="PAY-usd")
            expect(dollar).to_contain_text("Sai loại tiền")
            expect(dollar).to_contain_text("199.000 USD")
            dollar.get_by_label("Đã xử lý thế nào").fill("Khách trả nhầm, cổng đã trả lại")
            dollar.get_by_role("button", name="Đóng với ghi chú").press("Enter")
            expect(desk.locator(".billing-callback-result")).to_have_text("Khớp: không còn chênh lệch nào chưa giải thích.")
            desk.locator("summary").press("Enter")
            expect(desk.locator(".billing-callback-done li")).to_have_count(3)
            look(page, "done", out)
            reader = enter(viewer)
            expect(reader.locator("#billing-payments")).to_contain_text("mã tham chiếu PAY-1", timeout=20000)
            expect(reader.locator("#billing-callbacks")).to_be_hidden()
        finally:
            browser.close()
    assert [p["reference"] for p in shop.payments()] == ["PAY-1"] and shop.read()["reconciliation"]["balanced"]
