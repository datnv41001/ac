"""One approver proposes the spend lock on the campaign screen and another one approves it there (MKT-10)."""
import os

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import agency, api  # noqa: F401
from app import c3_assets
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted
from test_claim_desk import reader
from test_spend_lock import approved_plan


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_the_spend_lock_is_proposed_and_approved_on_the_campaign_screen(api, agency):  # noqa: F811
    owner, base, ((customer, scope), _) = agency
    cid = sorted(scope["campaigns"])[0]
    brand = next(c["brand_id"] for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == cid)
    snaps, _ = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), brand, cid, CASES[0], workflows=(c3_assets.LANDING,))
    root, approver = base + "/campaigns/" + cid, reader(api, owner, "admin")
    approved_plan(api, owner, base, root, snaps[0]["id"], 0, 30000)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            def screen(person):
                page = browser.new_context(viewport={"width": 390, "height": 900}).new_page()
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(person["email"])
                login.get_by_label("Mật khẩu").fill(person["password"])
                login.get_by_role("button").click()
                panel = page.locator("#campaign-engine")
                panel.locator("#engine-select").select_option(cid)
                return panel

            def unfold(panel, state):
                panel.get_by_text("Khóa dự báo, trần chi và người chịu trách nhiệm · " + state, exact=True).click()

            mine = screen(owner)
            unfold(mine, "chưa khóa")
            mine.get_by_text("Đề xuất khóa chi mới (bạn là người chịu trách nhiệm)", exact=True).click()
            form = mine.locator("form").filter(has=mine.page.get_by_role("button", name="Gửi đề xuất khóa chi"))
            for label, value in (("Trần chi (VND)", "10000"), ("Chi dự báo thấp nhất (VND)", "6000"), ("Chi dự báo cao nhất (VND)", "9000"),
                                 ("Kết quả dự báo", "Lượt gửi yêu cầu"), ("Kết quả thấp nhất", "3"), ("Kết quả cao nhất", "8"),
                                 ("Giả định", "Giá mỗi lượt nhấp giữ nguyên"), ("Nguồn của dự báo", "Báo cáo tháng 11")):
                form.get_by_label(label, exact=True).fill(value)
            form.get_by_role("button").click()
            expect(mine.get_by_text("Bản đề xuất 1 đang chờ duyệt", exact=True)).to_be_attached()  # the screen was read again
            unfold(mine, "chưa khóa")
            mine.get_by_text("Bản đề xuất 1 đang chờ duyệt", exact=True).click()
            expect(mine.get_by_text("Cần một người duyệt khác.", exact=True)).to_be_visible()
            expect(mine.get_by_role("button", name="Duyệt khóa chi")).to_have_count(0)

            theirs = screen(approver)
            unfold(theirs, "chưa khóa")
            theirs.get_by_text("Bản đề xuất 1 đang chờ duyệt", exact=True).click()
            expect(theirs).to_contain_text("Người chịu trách nhiệm là người đề xuất")
            theirs.get_by_role("button", name="Duyệt khóa chi").click()
            unfold(theirs, "đang hiệu lực")
            expect(theirs).to_contain_text("Trần chi 10.000 VND · Chi dự báo 6.000 VND đến 9.000 VND")
        finally:
            browser.close()
    lock = accepted(api.get(root + "/sandbox", headers=owner["headers"]))["spend_lock"]
    assert (lock["in_force"], lock["cap_vnd"], lock["owner_id"], lock["approved_by"]) == (True, 10000, owner["id"], approver["id"])
