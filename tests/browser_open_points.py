"""The open points of the last run in Chromium: the target of a scheduled action is changed on the screen, a step the server would refuse
is explained and never offered, people have names, no page logs an error without a plan, and the content of a case can be edited."""
from datetime import datetime, timedelta, timezone

from playwright.sync_api import expect
import pytest

from agency_fixtures import account, invite_member, make_client_data
from browser_c3_content_gate import client  # noqa: F401 -- file-backed browser database
from browser_decision_screens import MARKUP, SQLITE, screen
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted, scope
from test_action_outlook import withdraw_product
from test_ad_accounts import named_account
from test_case_split import _sku
from test_channel_editions import sqlite_channel, workforce  # noqa: F401
from test_effect_preview import Gateway
from test_review_changes import desk  # noqa: F401
from test_spend_lock import lock_spend

SMALL = """root => [...root.querySelectorAll('button,select,summary,a[href],input:not([type=checkbox])')].filter(e => e.checkVisibility())
  .map(e => [e.textContent.slice(0, 40) || e.name || e.type, Math.round(e.getBoundingClientRect().height)]).filter(([, height]) => height < 44)"""


def fits(page, part):
    for width in (1440, 820, 390):
        page.set_viewport_size({"width": width, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), width
        assert part.evaluate(SMALL) == [], width


def press(page, control):
    control.focus()
    page.keyboard.press("Enter")


@SQLITE
def test_the_target_changes_on_the_screen_and_a_refused_step_is_not_offered(api, workforce, monkeypatch):  # noqa: F811
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, CASES[0])
    owner = workforce[0]
    gate = Gateway(api, workforce[3], owner, doc, snap, plan, editor)
    gate.authorized("bai-dang")
    gate.authorized("hen-gio", mode="scheduled")
    asset = gate.assets["landing"]
    for action, cost, minutes in (("co-phi", 10, -1), ("ngay-mai", 0, 1440)):
        gate.send("schedule", action, deliverable_id=asset["deliverable_id"], expected_revision=asset["revision"], cost_vnd=cost,
                  expected_digest=asset["document_digest"], target=gate.target("landing"), **(named_account(api, gate.root, owner, gate.reviewer) if cost else {}),
                  due_at=(datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat())
    gate.allow("ngay-mai")
    lock_spend(api, gate.root, plan, gate.reviewer, owner, cap=5)
    known = {owner["id"], gate.authorizer["id"], gate.reviewer["id"]}
    with screen(gate.authorizer, owner["tenant"], "campaigns") as page:
        panel = page.locator("#campaign-engine")
        panel.locator("#engine-select").select_option(plan["campaign_id"])

        def row(action):
            return panel.locator(f'.engine-row[data-entity="{action}"]')

        def offered(action, name):
            return row(action).get_by_role("button", name=name, exact=True)

        # people have names: the reader, the founder by the role, a colleague by the address of the invitation
        expect(row("bai-dang")).to_contain_text("Lên lịch: Chủ workspace · Cho phép chạy: bạn")
        press(page, panel.get_by_text("Khóa dự báo, trần chi và người chịu trách nhiệm · đang hiệu lực", exact=True))
        expect(panel).to_contain_text("Người chịu trách nhiệm là người đề xuất: " + gate.reviewer["email"].lower())
        assert not [person for person in known if person in panel.inner_text()]

        # a step the server would refuse now is explained instead of offered
        expect(offered("bai-dang", "Chạy mô phỏng")).to_be_visible()
        expect(offered("ngay-mai", "Chạy mô phỏng")).to_have_count(0)
        expect(row("ngay-mai")).to_contain_text("Chưa đến giờ chạy.")
        expect(offered("co-phi", "Cho phép chạy")).to_have_count(0)
        expect(row("co-phi")).to_contain_text("Chưa cho phép chạy được. Việc này làm tổng chi vượt trần chi đã khóa.")

        # the target moves by keyboard; the earlier permission is gone and the screen says who has to act next
        press(page, row("bai-dang").get_by_text("Đổi đích đến", exact=True))
        choice = row("bai-dang").get_by_label("Đích đến mới")
        assert not [name for name in choice.locator("option").all_inner_texts() if name.startswith("Trang web · Chạy bằng tay")]
        fits(page, row("bai-dang"))
        choice.select_option(label=next(name for name in choice.locator("option").all_inner_texts() if name.startswith("Mạng xã hội · Chạy bằng tay")))
        press(page, offered("bai-dang", "Lưu đích đến mới"))
        expect(row("bai-dang")).to_contain_text("Đích đến: Bài mạng xã hội (mô phỏng)")
        expect(row("bai-dang")).to_be_focused()
        expect(row("bai-dang")).to_contain_text("Đổi đích: bạn")
        expect(row("bai-dang")).to_contain_text("cần một người duyệt khác cho phép chạy")
        expect(offered("bai-dang", "Cho phép chạy")).to_have_count(0)

        # someone else moves another action while this screen is open: the form does not overwrite what was not read
        gate.send("retarget_action", "hen-gio", target=gate.target("seo", "scheduled"))
        press(page, row("hen-gio").get_by_text("Đổi đích đến", exact=True))
        press(page, offered("hen-gio", "Lưu đích đến mới"))
        expect(row("hen-gio").locator(".engine-error")).to_have_text("Đích đến không còn là đích bạn vừa đọc. Tải lại trạng thái để đọc đích mới.")
        gate.allow("hen-gio")
        press(page, panel.get_by_role("button", name="Tải lại trạng thái"))
        expect(row("hen-gio")).to_contain_text("Xem trước đầu ra rồi mới chạy được.")
        gate.preview("hen-gio")
        gate.role(gate.reviewer, "viewer")
        press(page, panel.get_by_role("button", name="Tải lại trạng thái"))
        expect(row("hen-gio")).to_contain_text("Bộ điều phối sẽ không chạy việc này. Nội dung cần được một người khác còn quyền duyệt ký lại")
        expect(offered("hen-gio", "Xem trước lại")).to_have_count(0)
        # no target helps while the content is not approved: neither the form nor «another approver may allow it» is shown
        expect(panel.get_by_text("Đổi đích đến", exact=True)).to_have_count(0)
        expect(row("bai-dang")).to_contain_text("Chưa cho phép chạy được. Nội dung cần được một người khác còn quyền duyệt ký lại")
        expect(row("bai-dang")).not_to_contain_text("cần một người duyệt khác cho phép chạy")
        gate.role(gate.reviewer, "admin")
        # the desk of the campaign roles names the member too
        accepted(api.post(gate.root + "/business-desk/grants", headers=owner["headers"], json={
            "key": "ten-nguoi-nhan", "subject": gate.reviewer["id"], "role": "sales_recipient", "enabled": True, "expected_revision": 0}))
        desk_panel = page.locator("#campaign-role-desk")
        desk_panel.locator("#desk-campaign").select_option(plan["campaign_id"])
        press(page, desk_panel.get_by_text("Phân quyền theo chiến dịch", exact=True))
        expect(desk_panel.get_by_text("Nhân viên Sales · " + gate.reviewer["email"].lower(), exact=True)).to_be_visible()
        assert gate.reviewer["id"] not in desk_panel.inner_text()
        # a source of the plan is withdrawn: every row says so in plain words and offers only to cancel
        withdraw_product(api, gate)
        press(page, panel.get_by_role("button", name="Tải lại trạng thái"))
        for action in ("bai-dang", "hen-gio", "co-phi", "ngay-mai"):
            expect(row(action)).to_contain_text("Dữ liệu nguồn của kế hoạch không còn được duyệt.")
            expect(row(action).get_by_text("Đổi đích đến", exact=True)).to_have_count(0)
            assert all(name.startswith("Hủy") for name in row(action).get_by_role("button").all_inner_texts()), action
    moved = {a["id"]: a for a in gate.view()["actions"]}
    assert (moved["bai-dang"]["target"]["destination"], moved["bai-dang"]["state"], moved["bai-dang"]["retargeted_by"]) == (
        "sandbox_social", "scheduled", gate.authorizer["id"])
    assert moved["hen-gio"]["target"]["destination"] == "sandbox_search"


@SQLITE
@pytest.mark.parametrize("who", ["founder", "editor", "client"])
def test_no_page_logs_an_error_in_a_workspace_without_a_plan(api, who):  # noqa: F811
    """A new workspace of its founder, and one with customers and campaigns for an editor and for a customer."""
    owner = person = account(api, "Fresh")
    if who != "founder":
        base = "/api/tenants/" + owner["tenant"]
        data = make_client_data(api, base, owner, "A")
        role = {"role": "editor"} if who == "editor" else {"role": "client_viewer", "client_id": next(iter(data["clients"]))}
        person = account(api, "Guest")
        invite_member(api, base, owner["headers"], person["headers"], email=person["email"], **role)
    with screen(person, owner["tenant"], "overview") as page:
        said, answers = [], []
        page.on("console", lambda message: said.append(message.text) if message.type == "error" else None)
        page.on("response", lambda answer: answers.append((answer.status, answer.url)) if answer.status >= 400 else None)
        expect(page.locator("#workspace")).to_be_visible()
        views = page.evaluate("[...document.querySelectorAll('a[data-route]')].map(a => a.dataset.route)")
        assert "billing" in views and len(views) > 10
        for view in views:
            page.evaluate("view => { location.hash = '/' + view }", view)
            page.wait_for_load_state("networkidle")
            for selector in ("#engine-select", "#desk-campaign"):
                choice = page.locator(selector)
                if choice.is_visible() and choice.locator("option").count() > 1:
                    choice.select_option(index=1)
                    page.wait_for_load_state("networkidle")
        if who != "client":
            page.evaluate("location.hash = '/billing'")
            expect(page.locator("#billing-subscription")).to_contain_text("Chưa có thuê bao")
        assert said == [] and answers == []


@SQLITE
def test_the_link_to_a_version_is_large_enough_for_a_finger(api, desk):  # noqa: F811
    desk.share(desk.draft(("Báo giá lát sàn", "Lát 120 m2.")))
    with screen(desk.alice, desk.owner["tenant"], "reviews") as page:
        panel = page.locator("#review-panel")
        press(page, panel.get_by_role("button", name="v1"))
        link = panel.get_by_role("link", name="Liên kết bản này", exact=True)
        expect(link).to_be_visible()
        for width in (1440, 820, 390):
            page.set_viewport_size({"width": width, "height": 844})
            box = link.bounding_box()
            assert box["height"] >= 44 and box["width"] >= 44, (width, box)


@SQLITE
def test_the_content_of_a_case_is_edited_in_the_catalog(api):  # noqa: F811
    owner = account(api, "CaseEdit")
    path = scope(api, owner, "Synthetic tableware")
    items = path.removesuffix("/knowledge") + "/catalog/items"
    bowl, plate, cup = (_sku(api, owner, path, name, code) for name, code in (("Bát", "VA-2"), ("Đĩa " + MARKUP, "VB-7"), ("Cốc", "VC-9")))
    accepted(api.post(items, headers=owner["headers"], json={"key": "case-edit-one", "kind": "product", "code": "SET-12", "expected_revision": 0, "data": {
        "name": "Bộ 12 món", "composition": {"total_units": 12, "lines": [{"product": bowl["id"], "units": 5}, {"product": plate["id"], "units": 7}]}}}))
    with screen(owner, owner["tenant"], "knowledge") as page:
        parts = path.split("/")
        page.locator("#knowledge-client").select_option(parts[5])
        page.locator("#knowledge-brand").select_option(parts[7])
        expect(page.locator("#knowledge-edit")).to_be_visible()
        press(page, page.locator("#catalog-drawer > summary"))
        pane = page.locator("#catalog-pane")
        press(page, pane.get_by_role("button", name="Bộ 12 món", exact=True))
        press(page, pane.get_by_role("button", name="Chỉnh sửa"))
        case = pane.get_by_role("group", name="Quy cách thùng")
        expect(case.get_by_label("Bát · VA-2 · số cái")).to_have_value("5")
        expect(case).to_contain_text("Đĩa " + MARKUP)
        fits(page, case)
        # one SKU leaves, another one comes: the figures must add up before anything is saved
        press(page, case.get_by_role("button", name="Bỏ Đĩa"))
        case.get_by_label("Tìm mã hàng để thêm").fill("Cốc")
        expect(case.locator("[name=case_sku] option")).to_have_text(["Cốc · VC-9"])
        press(page, case.get_by_role("button", name="Thêm vào thùng"))
        cups = case.get_by_label("Cốc · VC-9 · số cái")
        expect(cups).to_be_focused()
        page.keyboard.type("6")
        expect(case).to_contain_text("Đã nêu 11 trên 12 cái.")
        save = pane.get_by_role("button", name="Lưu bản nháp")
        press(page, save)
        expect(pane.locator("> [role=status]")).to_have_text("Quy cách thùng chưa khớp. Xem ô “Tổng số cái trong thùng”.")
        assert [row["revision"] for row in accepted(api.get(items + "?kind=product&q=SET-12", headers=owner["headers"]))["items"]] == [1]
        case.get_by_label("Tổng số cái trong thùng").fill("11")
        press(page, save)
        expect(pane.locator("> [role=status]")).to_have_text("Đã lưu bản nháp.")
        expect(pane.get_by_text("Quy cách thùng: 11 cái, 2 mã hàng bên trong (5 + 6).", exact=True)).to_be_visible()
        # a figure nobody stated stays open, and a product that is no case carries no composition
        press(page, pane.get_by_role("button", name="Chỉnh sửa"))
        case.get_by_label("Cốc · VC-9 · số cái").fill("")
        expect(case).to_contain_text("1 mã chưa rõ số.")
        press(page, save)
        expect(pane.get_by_text("Quy cách thùng: 11 cái, 2 mã hàng bên trong (5 + chưa rõ số).", exact=True)).to_be_visible()
        expect(pane.locator("img")).to_have_count(0)
    rows = [row for row in accepted(api.get(items + "?kind=product", headers=owner["headers"]))["items"] if row["code"] == "SET-12"]
    saved = accepted(api.get(items + "/" + rows[0]["id"], headers=owner["headers"]))
    assert (saved["revision"], saved["data"]["composition"]["total_units"]) == (3, 11)
    assert [(line["product"], line["units"]) for line in saved["data"]["composition"]["lines"]] == [(bowl["id"], 5), (cup["id"], None)]
