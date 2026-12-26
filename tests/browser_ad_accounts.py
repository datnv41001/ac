"""The ad accounts on the campaign screen (WF-12): one person adds an account, another approves it, and an ad booked before the list
existed is told apart, named, authorized by whoever read the account, and previewed with it. By keyboard, on a phone and wider."""
from datetime import datetime, timedelta, timezone

from playwright.sync_api import expect

from app import ad_accounts
from browser_c3_content_gate import client  # noqa: F401 -- file-backed browser database
from browser_decision_screens import MARKUP, SQLITE, screen
from browser_open_points import fits, press
from campaign_planner_fixtures import CASES
from knowledge_fixtures import accepted
from test_ad_accounts import Book, ref
from test_channel_editions import sqlite_channel, workforce  # noqa: F401
from test_effect_preview import Gateway
from test_spend_lock import lock_spend

LIST = "Tài khoản quảng cáo của thương hiệu · "


@SQLITE
def test_an_ad_booked_earlier_runs_only_with_an_account_two_people_put_on_the_list(api, workforce, monkeypatch):  # noqa: F811
    doc, snap, plan, editor, *_ = sqlite_channel(api, workforce, monkeypatch, CASES[1])
    owner = workforce[0]
    gate = Gateway(api, workforce[3], owner, doc, snap, plan, editor)
    ad = next(a for a in accepted(api.get(gate.root + "/engine/plans/" + plan["id"] + "/production", headers=owner["headers"]))["assets"] if a["kind"] == "ad")
    lock_spend(api, gate.root, plan, owner, gate.authorizer, cap=0)
    with monkeypatch.context() as earlier:  # the release before this one asked for no account
        earlier.setattr(ad_accounts, "require", lambda *a, **kw: None)
        gate.send("schedule", "quang-cao", deliverable_id=ad["deliverable_id"], expected_revision=ad["revision"], expected_digest=ad["document_digest"], cost_vnd=0,
                  due_at=(datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(), target={
                      "contract": "sandbox-capability/1", "mode": "manual", "group": "ad", "channel": "paid_media", "destination": "sandbox_ad_slot",
                      "group_digest": ad["digest"], "action_type": "rehearse_placement"})
        gate.send("authorize", "quang-cao", by=gate.authorizer)

    def opened(page):
        panel = page.locator("#campaign-engine")
        panel.locator("#engine-select").select_option(plan["campaign_id"])
        return panel, panel.locator('.engine-row[data-entity="quang-cao"]')

    def unfold(page, part, start):
        press(page, part.locator("summary").filter(has_text=start).first)

    with screen(owner, owner["tenant"], "campaigns") as page:
        panel, row = opened(page)
        expect(row).to_contain_text("Việc này chưa ghi tài khoản quảng cáo nên chưa được chạy.")
        expect(row).to_contain_text("Thương hiệu này chưa có tài khoản dùng được.")
        for name in ("Chạy mô phỏng", "Xem trước đầu ra"):
            expect(row.get_by_role("button", name=name, exact=True)).to_have_count(0)
        unfold(page, panel, LIST + "0 đã duyệt")
        unfold(page, panel, "Thêm tài khoản quảng cáo")
        send = panel.get_by_role("button", name="Gửi tài khoản chờ duyệt")
        form = panel.locator("form").filter(has=page.get_by_role("button", name="Gửi tài khoản chờ duyệt"))
        form.get_by_label("Số tài khoản trên nền tảng").fill("123-456-789")
        form.get_by_label("Tên gọi").fill(MARKUP)
        press(page, send)
        expect(form.locator(".engine-error")).to_have_text("Số tài khoản Google Ads có đúng 10 chữ số.")
        expect(form.get_by_label("Tên gọi")).to_have_value(MARKUP)
        form.get_by_label("Số tài khoản trên nền tảng").fill("123-456-7890")
        press(page, send)
        listed = panel.locator("summary").filter(has_text=LIST + "0 đã duyệt · 1 chờ duyệt")
        expect(listed).to_be_focused()
        page.keyboard.press("Enter")
        unfold(page, panel, "Google Ads 123-456-7890 · " + MARKUP)
        expect(panel.get_by_text("Cần một người duyệt khác đồng ý.", exact=True)).to_be_visible()
        expect(panel.get_by_role("button", name="Duyệt tài khoản này")).to_have_count(0)

    with screen(gate.authorizer, owner["tenant"], "campaigns") as page:
        panel, row = opened(page)
        unfold(page, panel, LIST)
        unfold(page, panel, "Google Ads 123-456-7890 · " + MARKUP)
        press(page, panel.get_by_role("button", name="Duyệt tài khoản này"))
        expect(panel.locator("summary").filter(has_text=LIST + "1 đã duyệt")).to_be_focused()
    book = Book(api, gate.root, gate.reviewer, owner)
    first = next(iter(book.rows().values()))
    assert (first["state"], first["proposed_by"], first["approved_by"]) == ("approved", owner["id"], gate.authorizer["id"])

    with screen(owner, owner["tenant"], "campaigns") as page:
        panel, row = opened(page)
        unfold(page, row, "Ghi tài khoản quảng cáo")
        press(page, row.get_by_role("button", name="Lưu tài khoản cho việc này"))
        expect(row).to_be_focused()
        expect(row).to_contain_text("Trả từ tài khoản quảng cáo: Google Ads 123-456-7890")
        expect(row).to_contain_text("Ghi tài khoản: bạn")
        expect(row.get_by_role("button", name="Cho phép chạy với tài khoản này")).to_have_count(0)
        # A new booking names the account in the same form.
        unfold(page, panel, "Lên lịch cho một nhóm nội dung đã duyệt")
        form = panel.locator("form").filter(has=page.get_by_role("button", name="Giao tác vụ sandbox"))
        form.get_by_label("Tài khoản quảng cáo (cần khi có chi phí hoặc là quảng cáo)").select_option("0")
        form.get_by_label("Mã lịch nhóm").fill("dat-moi")
        form.get_by_label("Thời gian đến hạn").fill((datetime.now() + timedelta(days=30)).strftime("%Y-%m-%dT%H:%M"))
        form.get_by_label("Dự toán (VND)").fill("5")
        press(page, form.get_by_role("button", name="Giao tác vụ sandbox"))
        expect(panel.locator('.engine-row[data-entity="dat-moi"]')).to_contain_text("Trả từ tài khoản quảng cáo: Google Ads 123-456-7890")

    second = book.approved(platform="meta_ads", number="act_2039485761029384", name="Trang chính")
    with screen(gate.authorizer, owner["tenant"], "campaigns") as page:
        panel, row = opened(page)
        allow = row.get_by_role("button", name="Cho phép chạy với tài khoản này")
        expect(row.get_by_role("button", name="Cho phép chạy", exact=True)).to_have_count(0)
        expect(allow).to_be_visible()
        # The owner moves the action to another account while this screen is open.
        gate.send("name_account", "quang-cao", ad_account=second)
        press(page, allow)
        expect(row.locator(".engine-error")).to_have_text("Tài khoản quảng cáo không còn là tài khoản bạn vừa đọc. Tải lại trạng thái để đọc lại.")
        press(page, panel.get_by_role("button", name="Tải lại trạng thái"))
        expect(row).to_contain_text("Trả từ tài khoản quảng cáo: Meta Ads 2039485761029384 · Trang chính · VND · múi giờ Asia/Ho_Chi_Minh · thuộc ")
        press(page, allow)
        press(page, row.get_by_role("button", name="Xem trước đầu ra"))
        expect(row.locator(".engine-preview")).to_contain_text("Tài khoản quảng cáo sẽ trả tiền: Meta Ads 2039485761029384")
        unfold(page, panel, LIST)
        unfold(page, panel, "Google Ads 123-456-7890")
        unfold(page, row, "Đổi tài khoản quảng cáo")
        fits(page, panel)
        press(page, row.get_by_role("button", name="Chạy mô phỏng", exact=True))
        expect(row).to_contain_text("Đã thực thi mô phỏng")
    done = next(a for a in gate.view()["actions"] if a["id"] == "quang-cao")
    assert (done["state"], ref({**done["sandbox_output"]["ad_account"], "id": done["ad_account"]["account_id"]})) == ("executed", second)
