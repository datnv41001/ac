"""Independent approval, revised pricing, manual consent and a second landing RFQ with withdrawn stock."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import contrast, no_motion
from test_channel_editions import workforce as workforce_fixture
from test_rfq_quote_lines import add_product
from test_rfq_quotes import OWNER, SALES, accept_manual, sqlite_quotes, stop_stock
from test_sales_journey_reliability import grant

workforce = workforce_fixture


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_sales_reprices_then_closes_two_distinct_opportunities(api, workforce, monkeypatch, tmp_path):
    out = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "rfq-quotes"
    out.mkdir(parents=True, exist_ok=True)
    views, timings, errors = [], {}, []

    def capture(page, stage, target):
        section = page.locator(target)
        for width, height in ((1440, 900), (820, 1180), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                section.evaluate("e => e.scrollIntoView({block:'center'})")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert section.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                label = f"{stage}-{width}-{theme}"
                audit = contrast(page, target, label)
                assert not audit["failed"] and not audit["unresolved"], audit
                assert not no_motion(page)
                views.append(dict(stage=stage, width=width, height=height, theme=theme,
                                  checked=audit["checked"], minimum_ratio=audit["minimum_ratio"]))
                section.screenshot(path=out / f"{label}.png", animations="disabled")

    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        root = base + "/campaigns/" + plan["campaign_id"]
        desk = root + "/business-desk"
        a, b = first["entity_id"], second["entity_id"]
        manual = accept_manual(api, root, plan, owner, operator, sales, "manual-counter")["id"]
        consent_time = (datetime.now(timezone.utc) - timedelta(minutes=3)).replace(second=0, microsecond=0)
        summary_text = "Khách đồng ý nhận báo giá cho năm hộp tại quầy."

        def selector(rid):
            return f'#desk-cases details.rfq-quote[data-rfq="{rid}"]'

        def enter(page, actor):
            form = page.locator("#login-form")
            form.get_by_label("Email").fill(actor["email"])
            form.get_by_label("Mật khẩu").fill(actor["password"])
            form.get_by_label("Mật khẩu").press("Enter")
            panel = page.locator("#campaign-role-desk")
            panel.get_by_label("Chiến dịch bàn giao").select_option(plan["campaign_id"])
            expect(page.locator(selector(a))).to_be_visible()
            expect(page.locator(selector(b))).to_be_visible()
            return panel.get_by_label("Vai trò đang làm việc")

        def read(page, rid, state, refresh=False):
            if refresh:
                with page.expect_response(lambda r: desk in r.url and r.url.endswith("/inbox")):
                    page.get_by_role("button", name="Đọc lại bàn giao", exact=True).click()
            section = page.locator(selector(rid))
            expect(section).to_have_attribute("data-state", state)
            summary = section.locator("summary")
            expect(summary).to_contain_text("Cơ hội và báo giá")
            summary.press("Enter")
            expect(summary).to_be_focused()
            expect(section).to_have_js_property("open", True)
            return section

        def decide(page, rid, step, label, state, stage, digest=None):
            section = page.locator(selector(rid))
            path = desk + "/" + (OWNER if step == "approve" else SALES) + "/decisions"
            button = section.get_by_role("button", name=label, exact=True)
            started = monotonic()
            with page.expect_response(lambda r: r.url.endswith(path) and r.request.method == "POST") as result:
                if step in ("win", "approve"):
                    button.tap()
                else:
                    button.press("Enter")
            response = result.value
            body = response.request.post_data_json
            assert (body["kind"], body["step"], body["rfq_id"]) == ("quotation", step, rid)
            assert body.get("quote_digest") == digest
            if rid == manual and step == "draft":
                assert "amount_vnd" not in body and len(body["lines"]) == 3
                assert body["lines"][0] == {"product_id": plan["product_id"], "unit": plan["selling_unit"], "quantity": "5"}
                assert body["lines"][1]["amount_vnd"] == 160_000
                assert body["manual_consent"] == {
                    "channel": "showroom", "version": "v1", "evidence": summary_text,
                    "given_at": consent_time.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                }
            else:
                assert "manual_consent" not in body
            if state == "conflict":
                assert response.status == 409
                expect(section.get_by_role("status")).to_contain_text("Đọc lại bàn giao")
                expect(button).to_be_disabled()
            else:
                assert response.ok, response.status
                value = response.json()["value"]
                assert value["revision"] == body["expected_revision"] + 1
                assert value["opportunity"]["status"] == state
                expect(section).to_have_attribute("data-state", state)
                expect(section.locator("summary")).to_be_focused()
                expect(section).to_have_js_property("open", True)
            timings[stage + "_ms"] = round((monotonic() - started) * 1000)
            if state != "conflict":
                return value["opportunity"]

        with local_api() as origin, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
            try:
                def workspace(actor):
                    page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                    enter(page, actor)
                    return page

                seller = workspace(sales)
                request = read(seller, a, "open")
                print_name = "In báo giá"
                print_button = request.get_by_role("button", name=print_name, exact=True)
                seller.evaluate("""() => {
                    window.papers = [];
                    window.print = () => {
                        const paper = document.querySelector('#rfq-print');
                        const shown = [...document.body.children].filter(el => el.getClientRects().length).map(el => el.id);
                        const ground = [document.documentElement, document.body].map(el => getComputedStyle(el)).map(s => s.backgroundColor + ' ' + s.backgroundImage);
                        window.papers.push({shown, ground, text: paper.innerText});
                    };
                }""")
                expect(seller.locator('#desk-cases option:is([value="quote"],[value="order"])')).to_have_count(0)
                save = "Lưu bản báo giá"
                draft = decide(seller, a, "draft", save, "draft", "draft")
                v1, = draft["versions"]
                expect(print_button).to_have_count(0)
                expect(request).to_contain_text("2.150.000 VND")
                expect(request.locator('form[data-step="approve"]')).to_have_count(0)
                grant(api, desk, owner, sales, OWNER)
                seller.get_by_role("button", name="Đọc lại bàn giao", exact=True).click()
                role = seller.locator("#campaign-role-desk").get_by_label("Vai trò đang làm việc")
                role.select_option(OWNER)
                expect(role).to_have_value(OWNER)
                read(seller, a, "draft")
                expect(request).to_contain_text("Cần người khác duyệt")
                expect(request.locator("button")).to_have_count(0)

                manager = workspace(owner)
                review = read(manager, a, "draft")
                expect(review.locator('form[data-step="draft"]')).to_have_count(0)
                decide(manager, a, "approve", "Duyệt bản 1", "approved", "approve_v1", v1["digest"])
                role.select_option(SALES)
                expect(role).to_have_value(SALES)
                read(seller, a, "approved")
                expect(request.get_by_label("Lý do chốt đơn")).to_be_visible()
                # Reject an otherwise successful response that expired while travelling to the browser.
                def expired(route):
                    response = route.fetch()
                    assert response.ok
                    route.fulfill(response=response, json=response.json() | {"valid_until": "2000-01-01T00:00:00Z"})

                sheet_path = desk + "/" + SALES + "/rfqs/" + a + "/quote-sheet?quote_digest="
                seller.route("**" + sheet_path + v1["digest"], expired, times=1)
                print_button.press("Enter")
                expect(request.get_by_role("status")).to_contain_text("Đọc lại bàn giao")
                expect(request.locator('form[data-step="win"] button')).to_be_disabled()
                assert seller.evaluate("window.papers.length") == 0
                expect(seller.locator("#rfq-print")).to_have_count(0)
                request.get_by_label("Tổng đề xuất (VND)").fill("2100000")
                revised = decide(seller, a, "draft", save, "draft", "revise")
                assert revised["id"] == draft["id"]
                _, v2 = revised["versions"]
                assert v2["amount_vnd"] == 2_100_000 and v1["digest"] != v2["digest"]
                expect(request.locator('form[data-step="win"]')).to_have_count(0)
                read(manager, a, "draft", refresh=True)
                expect(review).to_contain_text("Bản 2 · 2.100.000 VND")
                expect(review).to_contain_text("Tổng theo nguồn · 2.150.000 VND")
                expect(review).to_contain_text("Giảm 50.000 VND so với nguồn")
                expect(review).to_contain_text("Số lượng 5 hộp")
                assert review.inner_text().count("Xác nhận số lượng trước khi đặt.") == 1
                expect(review.locator(".rfq-versions li")).to_have_count(2)
                expect(review.locator(".rfq-versions li").first).to_contain_text("Đã thay thế")
                capture(manager, "approve-revised", selector(a))
                decide(manager, a, "approve", "Duyệt bản 2", "approved", "approve_v2", v2["digest"])
                expect(review.get_by_role("button", name=print_name, exact=True)).to_have_count(0)
                read(seller, a, "approved", refresh=True)
                seller.emulate_media(media="print")
                for n in (1, 2):
                    with seller.expect_response(lambda r: r.url.endswith(sheet_path + v2["digest"])) as checked:
                        print_button.press("Enter")
                    assert checked.value.ok and checked.value.request.method == "GET"
                    seller.wait_for_function("n => window.papers.length === n", arg=n)
                    paper = seller.evaluate("window.papers.at(-1)")
                    assert paper["shown"] == ["rfq-print"]
                    assert paper["ground"] == ["rgb(255, 255, 255) none"] * 2  # white to the end, also when backgrounds are printed
                    assert all(word in paper["text"] for word in (
                        "Bản thử, chưa gửi khách", "Kính gửi", v2["digest"][:12], "Bản 2", "2.100.000 VND",
                        "2.150.000 VND", "-50.000 VND", "430.000 VND", "Chưa giữ hàng, chưa hẹn ngày giao.",
                        checked.value.json()["product"], checked.value.json()["payment"]))
                    assert not any(private in paper["text"] for private in (v2["digest"], sales["id"], owner["id"], a, "PRIVATE_SYNTHETIC"))
                    expect(seller.locator("#rfq-print")).to_have_count(0)
                    assert seller.evaluate("!document.body.hasAttribute('data-rfq-print')")
                seller.emulate_media(media="screen")
                win = "Khách xác nhận phương án điều chỉnh."
                request.get_by_label("Lý do chốt đơn").fill(win)
                capture(seller, "close-sale", selector(a))
                won = decide(seller, a, "win", "Ghi nhận chốt đơn", "won", "win", v2["digest"])
                assert won["id"] == draft["id"] and won["reason"] == win
                expect(request.locator("button")).to_have_count(0)

                counter = read(seller, manual, "open")
                form = counter.locator('form[data-step="draft"]')
                channel = form.get_by_label("Kênh xác nhận")
                when = form.get_by_label("Thời điểm đồng ý")
                evidence = form.get_by_label("Tóm tắt lời khách")
                expect(form.locator(":invalid")).to_have_count(3)
                form.get_by_role("button", name=save).press("Enter")
                expect(channel).to_be_focused()
                channel.select_option("showroom")
                local = consent_time.astimezone(timezone(timedelta(hours=7)))
                when.fill(local.strftime("%Y-%m-%dT%H:%M"))
                evidence.fill("   ")
                expect(form.locator(":invalid")).to_have_count(1)
                evidence.fill(summary_text)
                capture(seller, "manual-consent", selector(manual))
                scoped = plan | {"scope": first["value"]["landing_source"]}
                additional = [add_product(api, owner, base, scoped, sku=sku, name=name, price=price)
                              for sku, name, price in (("GLUE-2", "Keo dán", 100_000), ("TRIM-3", "Nẹp viền", 150_000))]
                form.get_by_role("button", name="Sửa số lượng hoặc thêm mặt hàng").press("Enter")
                rows = form.locator(".rfq-line-input")
                expect(rows).to_have_count(1)
                expect(form.get_by_label("Tổng đề xuất (VND)")).to_have_count(0)
                for _ in additional:
                    form.get_by_role("button", name="Thêm dòng", exact=True).press("Enter")
                expect(rows).to_have_count(3)
                for row in (rows.nth(1), rows.nth(2)):
                    row.get_by_label("Mặt hàng").select_option(label="Keo dán · box")
                    row.get_by_label("Số lượng").fill("2")
                expect(form.locator("select:invalid")).to_have_count(1)
                rows.nth(2).get_by_label("Mặt hàng").select_option(label="Nẹp viền · box")
                rows.nth(1).get_by_label("Thành tiền đề xuất").fill("160000")
                expect(form.locator(":invalid")).to_have_count(0)
                capture(seller, "manual-lines", selector(manual))
                proposal = decide(seller, manual, "draft", save, "draft", "manual_draft")
                expect(channel).to_have_count(0)
                expect(counter).to_contain_text("Đồng ý nhận báo giá · Cửa hàng")
                version, = proposal["versions"]
                assert version["amount_vnd"] == 2_610_000
                assert [line["product_id"] for line in version["lines"]] == [plan["product_id"], *(item["product_id"] for item in additional)]
                manual_review = read(manager, manual, "draft", refresh=True)
                expect(manual_review.locator(".rfq-line")).to_have_count(3)
                expect(manual_review.locator(".rfq-line").nth(1)).to_contain_text("Keo dán · 160.000 VND")
                expect(manual_review).not_to_contain_text(summary_text)
                decide(manager, manual, "approve", "Duyệt bản 1", "approved", "manual_approve", version["digest"])
                read(seller, manual, "approved", refresh=True)
                seller.emulate_media(media="print")
                manual_path = desk + "/" + SALES + "/rfqs/" + manual + "/quote-sheet?quote_digest="
                with seller.expect_response(lambda r: r.url.endswith(manual_path + version["digest"])) as loaded:
                    counter.get_by_role("button", name=print_name, exact=True).press("Enter")
                assert loaded.value.ok and len(loaded.value.json()["lines"]) == 3
                seller.wait_for_function("n => window.papers.length === n", arg=3)
                printed = seller.evaluate("window.papers.at(-1)")
                assert printed["shown"] == ["rfq-print"]
                assert all(part in printed["text"] for part in ("Dòng 2 · Keo dán", "Dòng 3 · Nẹp viền", "2.610.000 VND", "160.000 VND"))
                assert summary_text not in printed["text"]
                seller.emulate_media(media="screen")
                counter.get_by_label("Lý do chốt đơn").fill("Khách đồng ý phương án tại quầy.")
                decide(seller, manual, "win", "Ghi nhận chốt đơn", "won", "manual_win", version["digest"])
                expect(counter.locator("button")).to_have_count(0)

                other = read(seller, b, "open")
                pending = decide(seller, b, "draft", save, "draft", "second")
                assert pending["id"] != won["id"]
                review_b = read(manager, b, "draft", refresh=True)
                expect(review_b.get_by_role("button", name="Duyệt bản 1")).to_be_enabled()
                stop_stock(api, owner, base, second)
                decide(manager, b, "approve", "Duyệt bản 1", "conflict", "withdrawn", pending["versions"][0]["digest"])
                limited = decide(seller, b, "draft", save, "draft", "no_stock")
                assert "stock" in limited["versions"][-1]["terms"]["missing"]
                expect(other.locator(".rfq-stop")).to_contain_text("tồn kho")
                read(manager, b, "draft", refresh=True)
                expect(review_b.locator(".rfq-stop")).to_contain_text("tồn kho")
                expect(review_b.locator("button")).to_have_count(0)
                loss = "Khách dừng vì chưa xác nhận được tồn kho."
                other.get_by_label("Lý do mất cơ hội").fill(loss)
                capture(seller, "missing-stock", selector(b))
                lost = decide(seller, b, "lose", "Ghi nhận mất cơ hội", "lost", "lost")
                assert lost["reason"] == loss and lost["id"] == pending["id"]

                seller.reload()
                enter(seller, sales)
                read(seller, a, "won")
                read(seller, b, "lost")
                read(seller, manual, "won")
                expect(request).to_contain_text(win)
                expect(request).not_to_contain_text(loss)
                expect(other).to_contain_text(loss)
                expect(other).not_to_contain_text(win)
                expect(request.locator(".rfq-versions li")).to_have_count(2)
                expect(seller.locator("#desk-cases .rfq-quote button")).to_have_count(0)
                assert not errors, errors
                (out / "metrics.json").write_text(json.dumps({
                    "browser": browser.version, "synthetic": True, "database": "SQLite",
                    "timings": timings, "views": views,
                }, indent=2), encoding="utf8")
            finally:
                browser.close()

    sqlite_quotes(api, workforce, monkeypatch, inspect)
