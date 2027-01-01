"""The owner of the business reads one screen and follows a figure to its source (AD-27): four widths, light and dark, by keyboard."""
import os
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import agency, api, create  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_billing_payments import issued_invoice
from test_claim_desk import reader
from test_owner_overview import Walk, ago

MARKUP = "<img src=x onerror=document.title='x'> Đợt Tết"
MEASURE = """() => {const shown=e=>e.getClientRects().length>0, root=document.querySelector('#owner-overview');
  const bg=e=>{for(;e;e=e.parentElement){const c=getComputedStyle(e).backgroundColor;if(!c.endsWith(', 0)'))return c;}return 'rgb(255,255,255)';};
  const light=c=>{const [r,g,b]=c.match(/[\\d.]+/g).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4;});return .2126*r+.7152*g+.0722*b;};
  const ratio=e=>{const a=light(getComputedStyle(e).color),b=light(bg(e));return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);};
  return {wide:document.documentElement.scrollWidth-document.documentElement.clientWidth,
    low:[...root.querySelectorAll('a,button,select,summary')].filter(shown).filter(e=>e.getBoundingClientRect().height<43.5).map(e=>e.textContent),
    pale:[...root.querySelectorAll('h2,h3,h4,p,small,strong,span,b,a,li,summary')].filter(e=>shown(e)&&e.textContent.trim()).filter(e=>ratio(e)<4.5).map(e=>e.textContent)};}"""


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_the_owner_reads_the_month_and_follows_a_figure_to_its_source(api, agency, monkeypatch):  # noqa: F811
    walk = Walk(api, agency, CASES[0], monkeypatch)
    walk.plan()
    walk.send("approve_spend_lock", walk.approver, expected_digest=walk.lock(10000)["digest"])
    walk.schedule("search", 8500)
    walk.run("search")
    walk.schedule("display", 1000)
    walk.request("first", ago(seconds=2))
    walk.serve("first", ago(seconds=1), 500_000)
    walk.send("delay_work_order", walk.owner, package_id="landing", slip_days=2, reason="Ảnh đến muộn")
    create(api, walk.base + "/campaigns", walk.owner, {"brand_id": walk.brand, "name": MARKUP, "brief": "Tóm tắt giả lập", "objective": "Mục tiêu giả lập"})
    editor = reader(api, walk.owner, "editor")
    walk.request("second", ago(seconds=1))
    text = create(api, walk.base + "/deliverables", editor, {"campaign_id": walk.cid, "title": "Bài giới thiệu xưởng", "content": {}})
    accepted(api.post(walk.base + "/deliverables/" + text["id"] + "/submit", headers=editor["headers"]))
    invoice = issued_invoice(api, walk.base, walk.owner)
    paid = accepted(api.post(walk.base + "/billing/invoices/" + invoice["id"] + "/payments", headers=walk.owner["headers"],
                             json={"amount_minor": 1000, "simulated_outcome": "succeeded", "request_key": uuid4().hex}))["payment"]
    accepted(api.post(walk.base + "/billing/payments/" + paid["id"] + "/refunds", headers=walk.owner["headers"],
                      json={"amount_minor": 500, "reason": "Trả nhầm", "request_key": uuid4().hex}))
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def enter(person, route="#/overview", width=1440, theme="light"):
                page = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=theme).new_page()
                page.errors = []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.goto(origin + "/?workspace=" + walk.owner["tenant"] + route)
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(person["email"])
                login.get_by_label("Mật khẩu").fill(person["password"])
                login.get_by_role("button").click()
                expect(page.locator("#workspace")).to_be_visible()
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                return page

            def tile(page, name):
                return page.locator(f"[data-figure={name}]")

            page = enter(walk.owner)
            page.locator(".sidebar [data-route=owner]").click()
            expect(page.get_by_role("heading", name="Doanh nghiệp của bạn")).to_be_visible()
            expect(tile(page, "money").locator("strong")).to_have_text("8.500 đ")
            expect(tile(page, "money")).to_contain_text("Trần 10.000 đ, đã dùng 8.500 đ, còn 1.500 đ")
            expect(tile(page, "money")).to_contain_text("4 trên 5 chiến dịch chưa có số liệu")
            expect(page.locator(".owner-shared")).to_have_text("4 trên 5 chiến dịch thiếu cả 4 chỉ số chính.")
            expect(page.locator(".owner-tile .owner-gap:visible")).to_have_count(0)
            expect(tile(page, "work")).to_contain_text("đang làm")
            expect(tile(page, "customers").locator("strong")).to_have_text("2 yêu cầu")
            expect(tile(page, "revenue").locator("strong")).to_have_text("500.000 đ")
            expect(page.locator("#owner-overview")).to_contain_text("tiền mô phỏng")
            expect(page.locator("#owner-risks")).to_contain_text("Sắp hết trần chi: đã dùng 85% của 10.000 đ")
            expect(page.locator("#owner-risks")).to_contain_text("lâu nhất 2 ngày")
            expect(page.locator("#owner-decisions")).to_contain_text("chưa gồm việc duyệt hồ sơ doanh nghiệp")  # what the list leaves out is said
            # Consecutive tasks share a visible campaign heading. Billing stays outside that group.
            campaign = next(c["name"] for c in walk.get("/campaigns") if c["id"] == walk.cid)
            for target, size in (("#owner-decisions", 2), ("#owner-risks", 3)):
                group = page.locator(target + " > .owner-group")
                expect(group.locator("h4")).to_have_text(campaign)
                expect(group.locator("small")).to_have_count(0)
                links = group.get_by_role("link")
                expect(links).to_have_count(size)
                for dest in links.all():
                    assert campaign in dest.get_attribute("aria-label")
                    assert walk.cid in dest.get_attribute("href")
                links.first.focus()
                page.keyboard.press("Tab")
                expect(links.nth(1)).to_be_focused()
                billing = page.locator(target + ' > .owner-list a[href="#/billing"]')
                expect(billing).to_have_count(1)
                assert campaign not in billing.get_attribute("aria-label")
            # Each destination has one keyboard stop and one full-row hit area.
            for row in page.locator(".owner-list li:visible").all():
                dest = row.get_by_role("link")
                expect(dest).to_have_count(1)
                assert dest.bounding_box()["width"] >= row.bounding_box()["width"] - 1
                assert dest.bounding_box()["height"] >= 44
                label = dest.get_attribute("aria-label")
                text = dest.locator("span").inner_text()
                assert text in label
                assert "Mở để quyết" not in dest.inner_text() and "Mở để xem" not in dest.inner_text()
                if dest.locator("small").count():
                    assert dest.locator("small").inner_text() in label
            action = page.locator("#owner-decisions li").filter(has_text="«display»")
            expect(action).to_be_hidden()
            page.locator("#owner-decisions .owner-other summary").press("Enter")
            expect(action).to_be_visible()
            grouped = page.locator("#owner-decisions .owner-other .owner-group a")
            for link in grouped.all():
                assert campaign in link.get_attribute("aria-label")
                assert link.bounding_box()["height"] >= 44
            expect(action).to_contain_text("Chờ người khác")  # the owner scheduled it

            # A name with markup stays text; each campaign without a record says so.
            source = tile(page, "revenue").locator(":scope > details > summary")
            expect(source).to_have_accessible_name("Doanh thu ghi nhận 500.000 đ Nguồn số liệu")
            expect(source).to_have_accessible_description(
                "Sau hoàn tiền và hủy đơn · 4 trên 5 chiến dịch thiếu cả 4 chỉ số chính.")
            source.focus()
            page.keyboard.press("Space")
            expect(source).to_be_focused()
            expect(tile(page, "revenue")).to_contain_text("Chưa đo hiệu quả đầu tư")
            expect(tile(page, "revenue").locator("li:visible")).to_have_count(1)
            page.keyboard.press("Space")
            expect(tile(page, "revenue").locator("li:visible")).to_have_count(0)
            page.keyboard.press("Enter")
            row = tile(page, "revenue").locator("li").filter(has_text="Đợt Tết")
            expect(row).to_be_hidden()
            expect(tile(page, "revenue").locator("li:visible")).to_have_count(1)
            missing = tile(page, "revenue").locator(".owner-empty-sources")
            expect(missing.locator("summary")).to_contain_text("4 trên 5 chiến dịch chưa có số liệu")
            missing.locator("summary").press("Enter")
            expect(row).to_be_visible()
            expect(row).to_contain_text(MARKUP)
            expect(row).to_contain_text("Chưa có số liệu")
            assert page.locator("#owner-overview img").count() == 0

            expect(tile(page, "revenue").locator("details .owner-gap")).to_be_visible()
            # An earlier month has no record: no zero is shown. While it loads, what stands below the figures does not move.
            held = []
            page.route("**/owner-overview*", lambda route: held.append(route))
            source.click()
            top = page.locator("#owner-decisions").bounding_box()["y"]
            page.get_by_label("Tháng", exact=True).select_option(index=5)
            expect(tile(page, "money").locator("strong")).to_have_text("Đang tải…")
            expect(source).to_have_accessible_name("Doanh thu ghi nhận Đang tải… Nguồn số liệu")
            expect(source).not_to_contain_text("500.000 đ")
            expect(source).to_have_accessible_description("")
            assert abs(page.locator("#owner-decisions").bounding_box()["y"] - top) < 1
            expect(page.locator(".owner-shared")).to_have_count(0)
            expect(missing).to_have_count(0)
            expect(page.locator(".owner-group")).to_have_count(0)
            held.pop().continue_()
            for name in ("money", "work", "customers", "revenue"):
                expect(tile(page, name).locator("strong")).to_have_text("Chưa có số liệu")
            assert abs(page.locator("#owner-decisions").bounding_box()["y"] - top) < 1
            expect(missing).to_have_count(1)
            expect(missing).not_to_have_attribute("open", "")
            page.unroute("**/owner-overview*")
            page.get_by_label("Tháng", exact=True).select_option(index=0)
            expect(tile(page, "money").locator("strong")).to_have_text("8.500 đ")
            other = next(c["name"] for c in walk.get("/clients") if c["id"] != walk.client)
            page.get_by_label("Xem số của", exact=True).select_option(label=other)
            expect(tile(page, "money").locator("strong")).to_have_text("Chưa có số liệu")
            expect(page.locator("#owner-decisions")).not_to_contain_text("«display»")
            expect(page.locator(".owner-group")).to_have_count(0)
            expect(page.locator(".owner-now")).not_to_contain_text(campaign)

            # Four equal counts may refer to different campaigns. Show separate gaps in that case.
            def different_coverage(route):
                response = route.fetch()
                data = response.json()
                rows = data["campaigns"]
                paid = next(c for c in rows if c["spent_vnd"] is not None)
                other_row = next(c for c in rows if c["spent_vnd"] is None)
                other_row["spent_vnd"], paid["spent_vnd"] = paid["spent_vnd"], None
                # Equal display names must never merge different campaigns or reorder the first and last.
                risk = data["risks"][1]
                risk["source"] = dict(risk["source"], campaign=other_row["id"])
                route.fulfill(response=response, json=data)

            page.route("**/owner-overview*", different_coverage)
            page.get_by_label("Xem số của", exact=True).select_option(label="Tất cả khách hàng")
            expect(tile(page, "money").locator("strong")).to_have_text("8.500 đ")
            expect(page.locator(".owner-shared")).to_have_count(0)
            expect(page.locator(".owner-brief .owner-gap:visible")).to_have_count(4)
            expect(page.locator("#owner-risks .owner-group")).to_have_count(0)
            expect(page.locator("#owner-risks .owner-list small")).to_have_text([campaign] * 3)
            names = page.locator("#owner-risks .owner-list a")
            assert [walk.cid in names.nth(i).get_attribute("href") for i in range(3)] == [True, False, True]
            # A cap is valuable even without a month's spend.
            money = tile(page, "money")
            money.locator(":scope > details > summary").click()
            capped = money.locator("li").filter(has_text="Trần 10.000 đ")
            expect(capped).to_be_visible()
            expect(capped).to_contain_text("Chưa có số liệu")
            money.locator(":scope > details > summary").click()
            page.unroute("**/owner-overview*")
            page.get_by_label("Xem số của", exact=True).select_option(label=other)
            expect(tile(page, "money").locator("strong")).to_have_text("Chưa có số liệu")

            # A failed read says so, shows no figure and can be tried again.
            page.route("**/owner-overview*", lambda route: route.abort())
            page.get_by_label("Xem số của", exact=True).select_option(label="Tất cả khách hàng")
            expect(page.locator("#owner-overview")).to_contain_text("Chưa tải được số liệu")
            expect(tile(page, "money").locator("strong")).to_have_text("Chưa tải được")
            page.unroute("**/owner-overview*")
            page.get_by_role("button", name="Tải lại").click()

            # The approver may decide the action: by keyboard to the place where it is decided.
            assert page.errors == []
            theirs = enter(walk.approver, "#/owner")
            action = theirs.locator("#owner-decisions li").filter(has_text="«display»")
            expect(action).to_contain_text("Chờ bạn")
            action.get_by_role("link").focus()
            theirs.keyboard.press("Enter")
            expect(theirs.locator("#engine-area-execution")).to_be_focused()
            expect(theirs.locator("#engine-select")).to_have_value(walk.cid)
            expect(theirs.locator("#engine-area-execution")).to_contain_text("display")
            theirs.go_back()
            expect(tile(theirs, "money").locator("strong")).to_have_text("8.500 đ")
            # Every kind of link opens the place that shows what it was about.
            sales, work = "#engine-area-sales", "#engine-area-production"
            for box, name, place, shown in (
                    ("[data-figure=money]", "Tiền đã chi", "#engine-area-execution", "search"), ("[data-figure=work]", "Công việc", work, "Tiến độ theo bộ phận"),
                    ("[data-figure=customers]", "Khách và yêu cầu", sales, "second"), ("[data-figure=revenue]", "Doanh thu", sales, "first"),
                    ("#owner-risks", "Sắp hết trần chi", "#engine-area-execution", "search"), ("#owner-risks", "việc trễ", work, "Trang đích"),
                    ("#owner-risks", "hóa đơn thuê bao", "#billing-desk", "Hóa đơn theo kỳ (1)"),
                    ("#owner-decisions", "Giao người phụ trách cho 1 yêu cầu", sales, "second"),
                    ("#owner-decisions", "Bài giới thiệu xưởng", "#review-panel", "Bài giới thiệu xưởng"),
                    ("#owner-decisions", "yêu cầu hoàn tiền", "#billing-desk", "Trả nhầm"),
                    ("#owner-decisions", "ra bên ngoài", "#actions-list", "proposed")):
                if box.startswith("["):
                    theirs.locator(box + " > details > summary").click()
                row = theirs.locator(box + " li").filter(has=theirs.locator(f"a[aria-label*='{name}'][href*='{walk.cid}'], a[aria-label*='{name}'][href='#/billing']"))
                if box == "#owner-decisions" and not row.first.is_visible():
                    theirs.locator("#owner-decisions .owner-other summary").press("Enter")
                row.first.get_by_role("link").click()
                expect(theirs.locator(place)).to_be_visible()
                expect(theirs.locator(place)).to_contain_text(shown)
                theirs.go_back()
                expect(tile(theirs, "money").locator("strong")).to_have_text("8.500 đ")
                theirs.locator("#owner-decisions li").first.wait_for(state="attached")
            expect(theirs.locator("#owner-decisions li").filter(has_text="ra bên ngoài").first).to_contain_text("Chỉ xem")
            assert theirs.errors == []

            for width in (1440, 820, 390, 320):
                for theme in ("light", "dark"):
                    view = enter(walk.owner, "#/owner", width, theme)
                    expect(tile(view, "money").locator("strong")).to_have_text("8.500 đ")
                    headings = view.locator(".owner-group h4:visible")
                    expect(headings).to_have_text([campaign, campaign])
                    expect(view.locator(".owner-now .owner-list a:visible")).to_have_count(7)
                    expect(view.get_by_role("link", name="Đối chiếu bản dịch")).to_have_attribute("href", "#/deliverables?translations=all")
                    assert view.evaluate(MEASURE) == {"wide": 0, "low": [], "pale": []}
                    if folder := os.getenv("OWNER_SHOTS"):
                        view.screenshot(path=f"{folder}/dashboard-{width}-{theme}.png", full_page=True)
                    # The amount is the disclosure. All four figures keep their notes in the closed view.
                    controls = view.locator(".owner-tile > details > summary")
                    expect(controls).to_have_count(4)
                    for control in controls.all():
                        expect(control.locator("strong")).to_be_visible()
                        expect(control.locator(".owner-line")).to_be_visible()
                        assert control.bounding_box()["height"] >= 44
                        assert control.locator(".owner-source-title").bounding_box()["height"] <= 1
                    tile(view, "money").locator("strong").click()
                    assert tile(view, "money").locator(".owner-source-title").bounding_box()["height"] > 12
                    expect(tile(view, "money").locator(".owner-empty-sources summary")).to_be_visible()
                    found = view.evaluate(MEASURE)
                    assert found == {"wide": 0, "low": [], "pale": []}, (width, theme, found)
                    if folder := os.getenv("OWNER_SHOTS"):
                        view.screenshot(path=f"{folder}/owner-{width}-{theme}.png", full_page=True)
                    view.context.close()

            # An editor has no link to the screen, and the address alone shows nothing.
            worker = enter(editor, "#/owner")
            expect(worker.locator(".sidebar [data-route=owner]")).to_be_hidden()
            expect(worker.locator("#owner-overview")).to_contain_text("Chỉ chủ doanh nghiệp và quản trị viên")
            assert worker.locator("[data-figure]").count() == 0 and worker.errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_owner_reopens_the_same_memory_link_after_a_manual_brand_change(api):  # noqa: F811
    from time import perf_counter
    from urllib.parse import parse_qs, urlsplit

    from agency_fixtures import account
    from knowledge_fixtures import scope
    from test_brand_memory import campaign, staff, write

    owner = account(api, "MemoryOwner")
    editor = staff(api, owner, "editor", "MemoryAuthor")
    path_a = scope(api, owner, "Xưởng gốm")
    path_b = scope(api, owner, "Xưởng mộc")
    a = campaign(api, owner, path_a, "Bộ ấm trà")
    b = campaign(api, owner, path_b, "Bàn ăn")
    note_a = "Dùng tên men ngọc cho bộ ấm trà"
    note_b = "Ghi rõ loại gỗ của bàn ăn"
    accepted(write(api, editor, path_a, note_a, learned_in=a["id"]))
    accepted(write(api, owner, path_b, note_b, learned_in=b["id"]))

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900}, color_scheme="light", has_touch=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/?workspace=" + owner["tenant"] + "#/owner")
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(owner["email"])
            login.get_by_label("Mật khẩu").fill(owner["password"])
            login.get_by_role("button").press("Enter")
            expect(page.locator("#workspace")).to_be_visible()
            expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
            waiting = page.locator("#owner-decisions")
            link = waiting.get_by_role("link", name="Xem xét bộ nhớ thương hiệu")
            expect(link).to_have_count(1)
            expect(waiting).not_to_contain_text(note_a)
            expect(waiting).not_to_contain_text(note_b)
            href = link.get_attribute("href")
            assert href.startswith("#/campaigns?")
            assert parse_qs(urlsplit(href[1:]).query) == {"brand": [a["brand_id"]], "campaign": [a["id"]], "area": ["memory"]}
            desk = page.locator("#brand-memory")
            picker = desk.locator("#memory-campaign")
            for width, height in ((1440, 900), (820, 1000), (390, 844)):
                page.set_viewport_size({"width": width, "height": height})
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    expect(link).to_be_visible()
                    assert link.bounding_box()["height"] >= 44
                    assert page.evaluate(MEASURE) == {"wide": 0, "low": [], "pale": []}
                    if folder := os.getenv("OWNER_SHOTS"):
                        page.screenshot(path=f"{folder}/owner-memory-{width}-{theme}.png", full_page=True, animations="disabled")
                    started = perf_counter()
                    if width == 1440:
                        link.click()
                    else:
                        link.tap()
                    expect(picker).to_have_value(a["id"])
                    expect(desk).to_contain_text(note_a)
                    expect(picker).to_be_focused()
                    if folder:
                        with open(f"{folder}/memory-timing.txt", "a", encoding="utf8") as timings:
                            print(width, theme, round((perf_counter() - started) * 1000), file=timings)
                    page.go_back()
                    expect(link).to_be_visible()

            def open_a():
                expect(link).to_have_attribute("href", href)
                link.focus()
                page.keyboard.press("Enter")
                expect(picker).to_have_value(a["id"])
                expect(desk).to_contain_text(note_a)
                expect(desk).not_to_contain_text(note_b)
                expect(picker).to_be_focused()
                expect(desk.get_by_role("button", name="Duyệt", exact=True)).to_be_visible()

            open_a()
            picker.select_option(b["id"])
            expect(desk).to_contain_text(note_b)
            expect(desk).not_to_contain_text(note_a)
            expect(desk.get_by_role("button", name="Duyệt", exact=True)).to_have_count(0)

            # The URL still names A. Wait for fresh picker options to prove a passive refresh kept B.
            added = campaign(api, owner, path_b, "Ghế ăn")
            page.locator("#refresh").press("Enter")
            expect(picker.locator(f'option[value="{added["id"]}"]')).to_have_count(1)
            expect(picker).to_have_value(b["id"])
            expect(desk).to_contain_text(note_b)

            # A second explicit visit must override that manual choice, even with an identical URL.
            page.go_back()
            open_a()
            # A collapsed writing form remains a draft on the same campaign.
            summary = desk.get_by_text("Ghi một điều mới học", exact=True)
            summary.press("Enter")
            draft = desk.locator("#memory-board > details").get_by_label("Điều đã học")
            draft.fill("Cần kiểm thêm màu men")
            summary.press("Enter")
            page.go_back()
            open_a()
            summary.press("Enter")
            expect(draft).to_have_value("Cần kiểm thêm màu men")
            draft.fill("")
            summary.press("Enter")
            reason = desk.get_by_label("Lý do quyết định")
            reason.fill("Đã xem mẫu men")
            picker.select_option(b["id"])
            page.get_by_role("dialog").get_by_role("button", name="Ở lại").press("Enter")
            expect(picker).to_have_value(a["id"])
            expect(reason).to_have_value("Đã xem mẫu men")
            expect(desk).not_to_contain_text(note_b)
            page.locator("#refresh").press("Enter")
            page.get_by_role("dialog").get_by_role("button", name="Ở lại").press("Enter")
            expect(reason).to_have_value("Đã xem mẫu men")
            expect(picker).to_have_value(a["id"])
            desk.get_by_role("button", name="Duyệt", exact=True).press("Enter")
            expect(desk.locator("#memory-notice")).to_have_text("Đã ghi nhận.")
            page.go_back()
            expect(waiting).to_contain_text("Không có việc nào chờ quyết định.")
            expect(link).to_have_count(0)
            assert errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_owner_approves_a_current_tool_proposal_for_the_selected_client(api, agency, tmp_path):  # noqa: F811
    from pathlib import Path
    from time import perf_counter
    from urllib.parse import parse_qs, urlsplit

    from test_tool_broker import Desk, WRITER

    owner, base, ((_, first), (_, second)) = agency
    editor, admin = reader(api, owner, "editor"), reader(api, owner, "admin")
    first_id, second_id = next(iter(first["clients"])), next(iter(second["clients"]))
    desk, other = [Desk(api, base + "/campaigns/" + sorted(scope["campaigns"])[0], owner) for scope in (first, second)]
    original = accepted(desk.propose(editor, WRITER, ["campaign_brief"]))
    mine = accepted(desk.propose(owner, WRITER, ["approved_facts"]))
    neighbour = accepted(other.propose(editor, WRITER, ["brand_memory"]))
    out = Path(os.getenv("OWNER_SHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    errors, queue_requests = [], []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900}, color_scheme="light", has_touch=True)
            page.on("pageerror", lambda error: errors.append(str(error)))

            def is_queue(request):
                return request.method == "GET" and urlsplit(request.url).path == base + "/ai-tool-queue"

            page.on("request", lambda request: queue_requests.append(request.url) if is_queue(request) else None)
            page.goto(origin + "/?workspace=" + owner["tenant"] + "#/owner")
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(owner["email"])
            login.get_by_label("Mật khẩu").fill(owner["password"])
            login.get_by_role("button").press("Enter")
            expect(page.locator("#workspace")).to_be_visible()
            expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
            customer = page.get_by_label("Xem số của", exact=True)
            load = page.locator("#owner-decisions #ai-tool-queue-load")
            queue = page.locator("#ai-tool-queue")
            review = page.locator("#ai-tool-review")
            note = page.locator("#ai-tool-note")
            approve = page.locator("#ai-tool-approve")
            status = page.locator("#ai-tool-status")

            def choose(ident):
                with page.expect_response(lambda r: urlsplit(r.url).path == base + "/owner-overview"
                                          and parse_qs(urlsplit(r.url).query).get("client_id") == [ident]):
                    customer.select_option(ident)
                expect(load).to_be_enabled()
                expect(queue.locator("button[data-proposal]")).to_have_count(0)

            def fetch(ident, proposal):
                expect(customer).to_have_value(ident)
                with page.expect_response(lambda r: is_queue(r.request)) as observed:
                    load.press("Enter")
                response = observed.value
                assert response.ok and parse_qs(urlsplit(response.url).query)["client_id"] == [ident]
                button = queue.locator(f'button[data-proposal="{proposal["id"]}"]')
                expect(button).to_be_visible()
                expect(queue.locator("button[data-proposal]")).to_have_count(1)
                expect(queue.locator(f'button[data-proposal="{mine["id"]}"]')).to_have_count(0)
                return button

            def decide(proposal, reason):
                note.fill(reason)
                expect(approve).to_be_enabled()
                endpoint = desk.root + "/ai-tools/" + WRITER + "/decisions"
                with page.expect_response(lambda r: r.url.endswith(endpoint) and r.request.method == "POST") as observed:
                    approve.press("Enter")
                response = observed.value
                payload = response.request.post_data_json
                assert payload["key"] and payload["decision"] == "approve" and payload["note"] == reason
                assert (payload["proposal_id"], payload["proposal_digest"], payload["expected_revision"]) == (
                    proposal["id"], proposal["digest"], proposal["base_revision"])
                return response

            choose(second_id)
            assert not queue_requests
            fetch(second_id, neighbour)
            choose(first_id)
            fetch(first_id, original).press("Enter")
            expect(review).to_contain_text(original["note"])
            # Another approver accepts the competing proposal while the owner is still reading.
            current = accepted(desk.approve(admin, WRITER, mine))
            assert current["revision"] == 1
            assert decide(original, "Đã kiểm tra yêu cầu ban đầu.").status == 409
            expect(status).to_contain_text("đã thay đổi")
            latest = accepted(desk.post(editor, WRITER, "proposals", expected_revision=1, tools=["campaign_brief", "approved_facts"],
                                        note="Đối chiếu thông tin chiến dịch với các dữ kiện đã duyệt trước khi viết."))

            for width, height in ((1440, 900), (820, 1000), (390, 844)):
                page.set_viewport_size({"width": width, "height": height})
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    choose(second_id)
                    choose(first_id)
                    button = fetch(first_id, latest)
                    expect(note).to_be_hidden()
                    start = perf_counter()
                    if width == 1440:
                        button.press("Enter")
                    else:
                        button.tap()
                    expect(review).to_contain_text(latest["note"])
                    expect(note).to_be_visible()
                    elapsed = round((perf_counter() - start) * 1000)
                    expect(note).to_have_value("")
                    assert note.evaluate("el => el.required") or approve.is_disabled()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (width, theme)
                    with (out / "tools-timing.txt").open("a", encoding="utf8") as timings:
                        print(width, theme, elapsed, file=timings)
                    queue.screenshot(path=out / f"tools-{width}-{theme}.png", animations="disabled")

            reason = "Chỉ dùng hai nguồn đã kiểm tra trong chiến dịch này."
            note.fill(reason)
            customer.select_option(second_id)
            dialog = page.locator(".unsaved-dialog")
            dialog.get_by_role("button", name="Ở lại").click()
            expect(customer).to_have_value(first_id)
            expect(note).to_have_value(reason)

            # The server commits but a partial receipt reaches the browser. Retry exactly the same command.
            commands = []

            def lose_receipt(route):
                commands.append(route.request.post_data_json)
                if len(commands) == 1:
                    response = route.fetch()
                    assert response.status == 201
                    route.fulfill(status=200, json={**response.json(), "tools": {}})
                else:
                    route.continue_()

            page.route("**/ai-tools/" + WRITER + "/decisions", lose_receipt)
            assert decide(latest, reason).status == 200
            expect(status).to_contain_text("Chưa xác nhận")
            expect(note).to_be_disabled()
            with page.expect_response(lambda r: r.url.endswith(WRITER + "/decisions") and r.request.method == "POST") as reply:
                approve.press("Enter")
            result = reply.value
            assert result.status == 201 and len(commands) == 2 and commands[0] == commands[1]
            expect(status).to_contain_text("Đã duyệt")
            receipt = result.json()
            assert (receipt["proposal_id"], receipt["revision"], receipt["tools"], receipt["approved_by"]) == (
                latest["id"], 2, latest["tools"], owner["id"])
            saved = accepted(api.get(desk.root + "/ai-tools", headers=owner["headers"]))
            assert saved["lists"] == [receipt] and not saved["open_proposals"]
            assert accepted(api.get(other.root + "/ai-tools", headers=owner["headers"]))["open_proposals"] == [neighbour]
            assert not desk.calls() and not other.calls() and not errors
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_business_results_link_is_only_available_to_approvers(api, agency):  # noqa: F811
    owner, base, _ = agency
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            for person, allowed in ((owner, True), (reader(api, owner, "admin"), True), (reader(api, owner, "editor"), False)):
                page = browser.new_page()
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/overview")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(person["email"])
                login.get_by_label("Mật khẩu").fill(person["password"])
                login.get_by_role("button").press("Enter")
                expect(page.locator("#workspace")).to_be_visible()
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                section = page.locator(".business-results")
                section.locator("summary").press("Enter")
                expect(section).to_contain_text("Hiệu quả đầu tư chưa đo được")
                link = section.locator("#business-owner-link")
                if allowed:
                    with page.expect_response(lambda r: base + "/owner-overview" in r.url) as response:
                        link.press("Enter")
                    assert response.value.ok
                    expect(page.locator("#owner-overview")).to_be_visible()
                else:
                    expect(link).to_be_hidden()
                    assert api.get(base + "/owner-overview", headers=person["headers"]).status_code == 404
                page.close()
        finally:
            browser.close()
