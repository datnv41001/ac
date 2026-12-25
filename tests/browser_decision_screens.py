"""Nobody decides on a screen that is still loading what the decision depends on: the changes of a version (AIO-07) and the phone check of
a landing page (MKT-12). An edit in the catalog form keeps the composition of a case (MKT-15)."""
from contextlib import contextmanager
import os

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import account, agency, api  # noqa: F401
from app import production_landing
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted, scope
from test_case_split import _sku
from test_channel_editions import lifecycle, sqlite_channel, workforce  # noqa: F401
from test_landing_mobile import HIDE
from test_review_changes import desk  # noqa: F401

SQLITE = pytest.mark.parametrize("api", ["sqlite"], indirect=True)
MARKUP = '<img src=x onerror="window.ran=1">'
# The answer of one route waits in the page until the test lets it go.
HOLD = """{const real=fetch, gate=new Promise(go=>{window.letGo=go});
window.fetch=async(path,...rest)=>{const answer=await real(path,...rest);if(String(path).endsWith('%s'))await gate;return answer}}"""


@contextmanager
def screen(person, tenant, where, held="/none"):
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.add_init_script(HOLD % held)
            page.goto(origin + "/?workspace=" + tenant + "#/" + where)
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(person["email"])
            login.get_by_label("Mật khẩu").fill(person["password"])
            login.get_by_role("button").click()
            yield page
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme)
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            assert not errors and page.evaluate("window.ran") is None
        finally:
            browser.close()


@SQLITE
def test_the_decision_on_a_version_appears_after_its_changes(api, desk):  # noqa: F811
    terms = "Phạm vi: lát 120 m2.\nĐặt cọc 30%.\nHạn 5 ngày.\nBảo hành 12 tháng."
    path = desk.draft(("Báo giá lát sàn", terms))
    desk.decide(desk.alice, desk.share(path), "changes_requested", note="Giảm cọc " + MARKUP).raise_for_status()
    desk.edit(path, "Báo giá " + MARKUP, terms.replace("30%", "20% " + MARKUP).replace("\nBảo", "\n\nBảo"))
    desk.share(path)
    with screen(desk.alice, desk.owner["tenant"], "reviews", "/changes") as page:
        panel = page.locator("#review-panel")
        panel.get_by_role("button", name="v2").press("Enter")
        approve = panel.get_by_role("button", name="Duyệt phiên bản này")
        expect(panel.get_by_text("Đang tải phần thay đổi so với bản trước…")).to_be_visible()
        expect(approve).to_have_count(0)
        page.evaluate("letGo()")
        expect(approve).to_be_visible()
        expect(panel.get_by_text("Đang tải phần thay đổi")).to_have_count(0)
        expect(panel.get_by_text("Ý kiến lần đó: Giảm cọc " + MARKUP, exact=True)).to_be_visible()
        rows = panel.locator(".claim-comparison")
        # A title has no line number; an added empty line is named, not shown as an empty box.
        expect(rows.nth(0).locator("h5")).to_have_text(["Tiêu đề · Trước", "Tiêu đề · Sau"])
        expect(rows.nth(1).locator("h5")).to_have_text(["Nội dung · Trước · dòng 2", "Nội dung · Sau · dòng 2"])
        expect(rows.nth(1).locator("pre")).to_have_text(["Đặt cọc 30%.", f"Đặt cọc 20% {MARKUP}."])
        expect(rows.nth(2).locator("pre")).to_have_text(["(không có)", "(dòng trống)"])
        expect(panel.locator("img")).to_have_count(0)


@SQLITE
def test_the_approval_of_a_page_appears_after_its_phone_check(api, workforce, monkeypatch):  # noqa: F811
    doc, snap, plan, editor, other, _ = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    owner, buyer, _, base, *_ = workforce

    def look(*_):
        view = accepted(api.get(doc + "/studio", headers=owner["headers"]))
        with monkeypatch.context() as patch:
            patch.setattr(production_landing, "CSS", production_landing.CSS + HIDE)
            accepted(api.post(doc + "/studio/production", headers=owner["headers"], json={
                "kind": "landing", "expected_revision": view["revision"], "expected_plan_digest": plan["digest"], "expected_version": 0,
                "expected_groups": {group: view["asset_digests"][group] for group in ("copy", "seo")}}))
        with screen(owner, owner["tenant"], "reviews", "/mobile-check") as page:
            expect(page.locator("#workspace")).to_be_visible()
            page.evaluate("location.hash='/reviews'")
            panel = page.locator("#review-panel")
            panel.get_by_text("Soạn và bàn giao cho khách", exact=True).click()
            panel.get_by_label("Bản làm việc").select_option(doc.rsplit("/", 1)[1])
            studio = panel.locator(".marketing-studio")
            studio.locator("summary").first.press("Enter")
            studio.locator(".studio-nav").get_by_role("button", name="Nội dung trang", exact=True).press("Enter")
            studio.locator(".production-studio > summary").press("Enter")
            approve = studio.get_by_role("button", name="Duyệt bản sản xuất")
            expect(studio.get_by_text("Nút hành động trên điện thoại: đang kiểm tra")).to_be_visible()
            expect(approve).to_have_count(0)
            page.evaluate("letGo()")
            expect(approve).to_be_visible()
            expect(studio.get_by_text("Nút hành động trên điện thoại (390 px): không đạt")).to_be_visible()
            expect(studio.get_by_text("Không nên duyệt bản này")).to_be_visible()

    lifecycle(api, base, owner, buyer, other, doc, snap, plan, editor, look)


@SQLITE
def test_a_new_name_keeps_the_composition_of_the_case(api):  # noqa: F811
    owner = account(api, "CaseScreen")
    path = scope(api, owner, "Synthetic tableware")
    items = path.removesuffix("/knowledge") + "/catalog/items"
    bowl = _sku(api, owner, path, "Bowl", "VA-2")
    plate = _sku(api, owner, path, "Plate", "VB-7")
    wanted = {"total_units": 12, "lines": [{"product": bowl["id"], "units": 5}, {"product": plate["id"], "units": 7}]}
    first = accepted(api.post(items, headers=owner["headers"], json={"key": "case-screen-one", "kind": "product", "code": "SET-12", "expected_revision": 0,
                                                                    "data": {"name": "Bộ 12 món", "composition": wanted}}))
    before = accepted(api.get(items + "/" + first["id"], headers=owner["headers"]))["data"]["composition"]
    with screen(owner, owner["tenant"], "knowledge") as page:
        parts = path.split("/")
        page.locator("#knowledge-client").select_option(parts[5])
        page.locator("#knowledge-brand").select_option(parts[7])
        expect(page.locator("#knowledge-edit")).to_be_visible()
        page.locator("#catalog-drawer > summary").press("Enter")
        pane = page.locator("#catalog-pane")
        pane.get_by_role("button", name="Bộ 12 món", exact=True).press("Enter")
        stated = pane.get_by_text("Quy cách thùng: 12 cái, 2 mã hàng bên trong (5 + 7).", exact=True)
        expect(stated).to_be_visible()  # whoever approves the case reads what it holds
        pane.get_by_role("button", name="Chỉnh sửa").press("Enter")
        name = pane.locator(".catalog-form [name=name]")
        name.fill(MARKUP)
        name.press("Enter")
        expect(pane.get_by_role("status")).to_have_text("Đã lưu bản nháp.")
        expect(pane.locator(".catalog-detail h4")).to_have_text(MARKUP)
        expect(stated).to_be_visible()
        expect(pane.locator("img")).to_have_count(0)
    saved = [row for row in accepted(api.get(items + "?kind=product", headers=owner["headers"]))["items"] if row["code"] == "SET-12"]
    assert len(saved) == 1
    after = accepted(api.get(items + "/" + saved[0]["id"], headers=owner["headers"]))
    assert (after["revision"], after["data"]["name"], after["data"]["composition"]) == (2, MARKUP, before)
