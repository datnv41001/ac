"""The section «Nguồn cần xem lại»: groups, the affected work with links, plain empty, loading and error states, and nothing left after a switch."""
import json
import os

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import agency, api, create  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_visual_checks import contrast
from identity_fixtures import invite_member
from test_claim_desk import reader
from test_knowledge_watch import SQLITE, Shop
from test_workforce import workforce  # noqa: F401

ODD = 'Quy định đổi trả <img src=x onerror="window.ran=1">'


def sign_in(page, origin, person, tenant):
    page.goto(origin + "/?workspace=" + tenant + "#/knowledge")
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(person["email"])
    login.get_by_label("Mật khẩu").fill(person["password"])
    login.get_by_role("button").click()
    expect(page.locator("#workspace")).to_be_visible()


def choose(page, client_id, brand):  # noqa: F811
    page.locator("#knowledge-client").select_option(client_id)
    page.locator("#knowledge-brand").select_option(brand)


def looks_right(page):
    for theme in ("light", "dark"):
        page.emulate_media(color_scheme=theme)
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        # Chromium restyles in steps after a change of theme: measure what was painted, not a step between.
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        seen = contrast(page, "#knowledge-watch", theme)
        assert not seen["failed"], json.dumps([theme, seen["failed"]])
    for control in page.locator("#knowledge-watch :is(button,summary,a)").all():
        if control.is_visible():
            assert control.bounding_box()["height"] >= 44


@SQLITE
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_a_person_finds_what_ends_and_the_work_behind_it(api, workforce, width):  # noqa: F811
    s = Shop(api, workforce).two_campaigns()
    s.make("doi-tra", "policy", {"placement": s.placement, "warranty": ODD, "valid_until": s.until.isoformat()})
    sister = create(api, s.base + "/brands", s.owner, {"client_id": s.scope.client, "name": "Bút mực Phố Giấy"})["id"]
    editor = reader(api, s.owner, "editor")
    # The owner also belongs to a second agency, to switch the workspace.
    invite_member(api, "/api/tenants/" + s.bob["tenant"], s.bob["headers"], s.owner["headers"], email=s.owner["email"], role="viewer")
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce").new_page()
            errors, sent = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda request: sent.append(request.method) if "knowledge-watch" in request.url and "/api/" in request.url else None)
            sign_in(page, origin, s.owner, s.owner["tenant"])
            watch, status = page.locator("#knowledge-watch"), page.locator("#knowledge-watch-status")
            expect(watch).to_be_hidden()  # no brand is chosen
            choose(page, s.scope.client, s.scope.brand)
            expect(watch.get_by_role("heading", name="Nguồn cần xem lại")).to_be_visible()
            expect(watch.get_by_text("Tài liệu viết tay không gắn nguồn")).to_be_visible()
            week, month, gone = (watch.locator("section").filter(has=page.get_by_role("heading", name=name, exact=True)) for name in (
                "Hết hạn trong 7 ngày", "Hết hạn trong 30 ngày", "Đã mất hiệu lực nhưng còn việc dựa vào"))
            price = week.locator("summary").filter(has_text="Sổ tay A5 · 20.000 VND / cái")
            expect(price).to_contain_text("2 việc dựa vào")
            expect(week.locator("summary").filter(has_text=ODD)).to_contain_text("Chưa có việc nào dựa vào")
            expect(month).to_contain_text("Không có mục nào khác hết hạn")
            expect(gone).to_contain_text("Không có mục nào.")

            price.press("Enter")  # by keyboard
            lines = week.locator("details[open] li")
            expect(lines).to_have_count(2)
            expect(lines.nth(0)).to_contain_text("Chiến dịch: Launch · Khách đang xem")
            expect(lines.nth(0)).to_contain_text("Đã gửi khách: bản 1")
            expect(lines.nth(1)).to_contain_text("Chiến dịch: Kỳ tựu trường · Chờ duyệt nội bộ")
            expect(lines.nth(1)).to_contain_text("Chưa gửi khách")
            looks_right(page)

            s.end(s.price, "withdrawn")
            watch.get_by_role("button", name="Tải lại").press("Enter")
            moved = gone.locator("summary").filter(has_text="Sổ tay A5 · 20.000 VND / cái")
            expect(moved).to_contain_text("Đã thu hồi từ")
            expect(moved).to_contain_text("2 việc dựa vào")
            expect(week.locator("summary").filter(has_text="20.000 VND")).to_have_count(0)
            moved.click()
            gone.get_by_role("link", name="Mở mục Phê duyệt").first.click()
            expect(page.locator("#review-panel")).to_be_visible()
            expect(watch).to_be_hidden()
            assert "campaign=" + s.scope.campaign in page.url
            page.go_back()
            expect(moved).to_be_visible()

            # Another brand shows its own state, an error says so and can be tried again.
            page.locator("#knowledge-brand").select_option(sister)
            expect(week).to_contain_text("Không có mục nào hết hạn trong 7 ngày tới.")
            expect(watch.locator("summary")).to_have_count(0)
            held = []
            page.route("**/knowledge-watch?*", lambda route: held.append(route))
            watch.get_by_role("button", name="Tải lại").click()
            expect(status).to_have_text("Đang tải các nguồn cần xem lại…")
            page.wait_for_function("document.querySelector('#knowledge-watch-board').childElementCount === 0")
            held[0].fulfill(status=503, content_type="application/json", body=json.dumps({"detail": "down"}))
            expect(status).to_have_text("Chưa tải được dữ liệu. Kiểm tra kết nối rồi thử lại.")

            # The list of work says that it could not be read and can be asked again.
            page.unroute("**/knowledge-watch?*")
            page.locator("#knowledge-brand").select_option(s.scope.brand)
            page.route("**/work", lambda route: route.fulfill(status=503, content_type="application/json", body=json.dumps({"detail": "down"})))
            moved.click()
            expect(gone.get_by_role("alert")).to_have_text("Chưa tải được dữ liệu. Kiểm tra kết nối rồi thử lại.")
            page.unroute("**/work")
            gone.get_by_role("button", name="Thử lại").click()
            expect(gone.locator("details[open] li")).to_have_count(2)

            # A list that was cut inside the first 7 days does not claim that nothing else ends within 30.
            def cut(route):
                answer = route.fetch()
                route.fulfill(response=answer, json=answer.json() | {"more": {"ending": True, "lost": False}})

            page.route("**/knowledge-watch?*", cut)
            watch.get_by_role("button", name="Tải lại").click()
            expect(week).to_contain_text("Danh sách dài hơn số mục đang hiện")
            expect(month).not_to_contain_text("Không có mục nào khác")
            page.unroute("**/knowledge-watch?*")
            held.clear()
            page.locator("#knowledge-brand").select_option(sister)
            expect(week).to_contain_text("Không có mục nào hết hạn trong 7 ngày tới.")
            page.route("**/knowledge-watch?*", lambda route: held.append(route))

            # An answer that arrives after the workspace was switched is dropped.
            page.locator("#knowledge-brand").select_option(s.scope.brand)
            expect(status).to_have_text("Đang tải các nguồn cần xem lại…")
            page.locator("#workspace-select").evaluate("(select, tenant) => {select.value=tenant; select.dispatchEvent(new Event('change',{bubbles:true}));}",
                                                       s.bob["tenant"])
            expect(page.locator("#knowledge-org")).to_have_text("ReaderB")
            page.unroute("**/knowledge-watch?*")
            for route in held:
                try:
                    route.continue_()
                except Exception:  # the request was cancelled by the switch
                    pass
            page.wait_for_timeout(300)
            assert "Sổ tay A5" not in watch.inner_html()
            assert set(sent) == {"GET"} and not errors and page.evaluate("window.ran") is None

            page = browser.new_context(viewport={"width": width, "height": 900}).new_page()
            sign_in(page, origin, editor, s.owner["tenant"])
            choose(page, s.scope.client, s.scope.brand)
            expect(page.locator("#knowledge-watch-board")).to_contain_text("Có thể còn nguồn hoặc việc hạn chế mà bạn không được xem.")
        finally:
            browser.close()
