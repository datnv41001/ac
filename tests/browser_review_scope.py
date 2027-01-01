"""AD-39: a matching title, version and state do not identify a customer's document."""
import os
from pathlib import Path
from time import perf_counter

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import agency, api, create  # noqa: F401
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_handoff_outcome import SQLITE, signed_in
from browser_visual_checks import contrast
from knowledge_fixtures import accepted
from test_review_changes import desk as review_desk  # noqa: F401


@SQLITE
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_same_title_and_version_keep_each_clients_review_and_feedback_separate(api, agency, review_desk, width):  # noqa: F811
    desk = review_desk
    title = "Hướng dẫn chọn vật liệu"
    campaigns = accepted(api.get(desk.base + "/campaigns", headers=desk.editor["headers"]))
    pair = []
    for (reader, scope), name, text, note in zip(
        agency[2], ("Client A", "Client B"), ("Chọn gạch cho phòng khách.", "Chọn gỗ cho phòng ngủ."),
        ("Thêm màu gạch cho phòng khách.", "Ghi rõ loại gỗ cho phòng ngủ."), strict=True,
    ):
        campaign = next(c for c in campaigns if c["id"] == sorted(scope["campaigns"])[0])
        doc = create(api, desk.base + "/deliverables", desk.editor,
                     {"title": title, "campaign_id": campaign["id"], "content": {"client_preview": text}})
        shared = desk.share(desk.base + "/deliverables/" + doc["id"])
        assert (shared["title"], shared["version"], shared["status"], shared["deliverable_id"]) == (title, 1, "pending", doc["id"])
        pair.append((reader, name, campaign["name"], shared, text, note))

    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            with signed_in(browser, origin, desk.editor, desk.owner["tenant"], "reviews", width) as page:
                def reload_workspace():
                    page.reload()
                    login = page.locator("#login-form")
                    login.get_by_label("Email").fill(desk.editor["email"])
                    login.get_by_label("Mật khẩu").fill(desk.editor["password"])
                    login.get_by_role("button").press("Enter")
                    expect(page.locator("#workspace")).to_be_visible()
                    expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")

                def check_reviews(returned):
                    buttons = page.locator("#review-panel .review-buttons button").filter(has_text=title)
                    expect(buttons).to_have_count(2)
                    for _, name, campaign, review, text, note in pair:
                        button = buttons.filter(has_text=name).filter(has_text=campaign)
                        expect(button).to_be_visible()
                        expect(button).to_contain_text("Khách yêu cầu sửa" if returned else "Chờ khách duyệt")
                        start = perf_counter()
                        with page.expect_response(lambda r: r.url.endswith(desk.base + "/reviews/" + review["id"])) as read:
                            button.press("Enter")
                        assert read.value.json()["deliverable_id"] == review["deliverable_id"]
                        article = page.locator("#review-panel article").filter(has=page.locator("pre.review-preview"))
                        expect(article.locator("pre.review-preview")).to_have_text(text)
                        expect(article).to_contain_text(name)
                        expect(article).to_contain_text(campaign)
                        assert "review=" + review["id"] in page.url
                        if folder := os.getenv("AMC_MS209_SCREENSHOTS"):
                            Path(folder).mkdir(parents=True, exist_ok=True)
                            with (Path(folder) / "times.txt").open("a", encoding="utf8") as log:
                                print(width, name[-1], returned, round(1000 * (perf_counter() - start)), file=log)
                        if returned:
                            expect(article).to_contain_text(note)

                def check_delivery():
                    listing = page.locator("#deliverables-list .item").filter(has_text=title)
                    expect(listing).to_have_count(2)
                    for i, (_, name, campaign, review, _, note) in enumerate(pair):
                        expect(listing.filter(has_text=name).filter(has_text=campaign)).to_be_visible()
                        row = page.locator(f'#handoff-desk .handoff-row[data-document="{review["deliverable_id"]}"]')
                        for value in (title, name, campaign, note):
                            expect(row).to_contain_text(value)
                        expect(row).not_to_contain_text(pair[1 - i][-1])
                        expect(row.locator(".state-chip")).to_have_text("Khách trả lại để sửa")

                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                check_reviews(False)
                for reader, _, _, review, _, note in pair:
                    accepted(desk.decide(reader, review, "changes_requested", note=note))
                # Exercise the actual cursor endpoint with one receipt per page.
                page.route("**/reviews", lambda route: route.continue_(url=route.request.url + "?limit=1"))
                reload_workspace()
                article = page.locator("#review-panel article")
                expect(article).to_contain_text(pair[1][-1])
                expect(article).not_to_contain_text(pair[0][-1])
                expect(page.locator("#review-panel .review-buttons button").filter(has_text=title)).to_have_count(1)
                page.get_by_role("button", name="Xem thêm bản bàn giao").press("Enter")
                check_reviews(True)
                menu = page.locator("#menu-toggle")
                if menu.is_visible():
                    menu.press("Enter")
                page.locator('.sidebar [data-route="deliverables"]').press("Enter")
                check_delivery()
                reload_workspace()
                check_delivery()
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    for selector in ("#deliverables-list", "#handoff-desk"):
                        audit = contrast(page, selector, theme)
                        assert not audit["failed"], audit["failed"]
                    if folder := os.getenv("AMC_MS209_SCREENSHOTS"):
                        Path(folder).mkdir(parents=True, exist_ok=True)
                        page.locator("#handoff-desk").screenshot(path=Path(folder) / f"feedback-{width}-{theme}.png", animations="disabled")
                _, _, _, chosen, _, note = pair[0]
                row = page.locator(f'#handoff-desk .handoff-row[data-document="{chosen["deliverable_id"]}"]')
                row.get_by_role("button", name="Xem bản đã gửi").press("Enter")
                expect(article).to_contain_text(note)
                assert "review=" + chosen["id"] in page.url
                page.go_back()
                expect(row).to_be_visible()
                page.go_forward()
                expect(article).to_contain_text(note)
                if width == 1440:
                    for route in ("deliverables", "reviews"):
                        page.locator(f'.sidebar [data-route="{route}"]').press("Enter")
                    expect(article).to_contain_text(note)
                    assert "review=" + chosen["id"] in page.url
                page.go_back()
                row.get_by_role("button", name="Mở bản cần sửa").press("Enter")
                expect(article).to_be_empty()
                assert "review=" not in page.url
                expect(page.get_by_label("Bản làm việc")).to_have_value(chosen["deliverable_id"])
                expect(page.locator("#notice")).to_contain_text(note)
        finally:
            browser.close()


@SQLITE
@pytest.mark.parametrize("width", [1440, 390])
def test_qa_after_reload_approves_only_the_selected_clients_version(api, agency, review_desk, width):  # noqa: F811
    owner, base, ((_, first), (_, second)) = agency
    title = "Bảng hướng dẫn bảo quản"

    def submit(actor, scope, text):
        doc = create(api, base + "/deliverables", actor, {"title": title, "campaign_id": sorted(scope["campaigns"])[0],
                                                         "content": {"client_preview": text}})
        return accepted(api.post(base + "/deliverables/" + doc["id"] + "/submit", headers=actor["headers"]))

    a = submit(owner, first, "Đặt gạch ở nơi khô ráo.")
    b = submit(review_desk.editor, second, "Bọc gỗ trước khi vận chuyển.")
    assert a["qa_revision"] == b["qa_revision"] and a["id"] != b["id"]
    assert a["qa_evidence"]["content_digest"] != b["qa_evidence"]["content_digest"]
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            with signed_in(browser, origin, owner, owner["tenant"], "reviews", width) as page:
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                panel = page.locator("#review-panel")
                queue = panel.locator(".workspace-row-link").filter(has_text=title)
                pick = panel.get_by_label("Bản làm việc", exact=True)
                approve = panel.get_by_role("button", name="QA duyệt", exact=True)
                expect(queue).to_have_count(2)
                queue.filter(has_text="Client A").press("Enter")
                expect(pick).to_have_value(a["id"])
                expect(approve).to_have_count(0)
                expect(panel.get_by_role("button", name="Trả lại để sửa", exact=True)).to_have_count(0)

                page.reload()
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(owner["email"])
                login.get_by_label("Mật khẩu").fill(owner["password"])
                login.get_by_role("button").press("Enter")
                expect(page.locator("#workspace")).to_be_visible()
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                expect(queue).to_have_count(2)
                queue.filter(has_text="Client B").press("Enter")
                expect(pick).to_have_value(b["id"])
                expect(panel.get_by_label("Nội dung khách sẽ xem")).to_have_value(b["content"]["client_preview"])
                expect(approve).to_be_enabled()
                with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/review")) as sent:
                    approve.press("Enter")
                response = sent.value
                assert response.ok and response.url.endswith(base + "/deliverables/" + b["id"] + "/review")
                payload = response.request.post_data_json
                assert (payload["decision"], payload["expected_qa_revision"], payload["expected_content_digest"]) == (
                    "approved", b["qa_revision"], b["qa_evidence"]["content_digest"])
                expect(queue).to_have_count(1)
                expect(queue).to_contain_text("Client A")
                for doc, status in ((a, "submitted"), (b, "approved")):
                    saved = accepted(api.get(base + "/deliverables/" + doc["id"], headers=owner["headers"]))
                    assert (saved["campaign_id"], saved["qa_revision"], saved["status"]) == (doc["campaign_id"], doc["qa_revision"], status)
                    assert saved["qa_approved_digest"] == (None if doc is a else b["qa_evidence"]["content_digest"])
        finally:
            browser.close()


@SQLITE
def test_external_reader_reopens_the_exact_receipt_and_cannot_open_another_clients_link(api, agency, review_desk):  # noqa: F811
    desk, tenant = review_desk, review_desk.owner["tenant"]
    _, other_scope = agency[2][1]
    title, preview = "Hướng dẫn chọn vật liệu", "Chọn gạch cho phòng khách."
    first, second = (desk.share(desk.draft((title, preview))) for _ in range(2))
    assert first["version"] == second["version"] == 1
    assert first["digest"] == second["digest"]
    assert first["deliverable_id"] != second["deliverable_id"]
    other_text = "Thông tin riêng về gỗ của khách thứ hai."
    other = create(api, desk.base + "/deliverables", desk.editor, {
        "campaign_id": sorted(other_scope["campaigns"])[0], "title": title,
        "content": {"client_preview": other_text},
    })
    denied = desk.share(desk.base + "/deliverables/" + other["id"])
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            with signed_in(browser, origin, desk.alice, tenant, "reviews", 390) as page:
                panel = page.locator("#review-panel")
                rows = panel.locator(".review-buttons button").filter(has_text=title)
                article = panel.locator("article")

                def login_again():
                    login = page.locator("#login-form")
                    login.get_by_label("Email").fill(desk.alice["email"])
                    login.get_by_label("Mật khẩu").fill(desk.alice["password"])
                    login.get_by_role("button").press("Enter")

                def check_receipt(receipt, action):
                    path = desk.base + "/reviews/" + receipt["id"]
                    with page.expect_response(lambda r: r.url.endswith(path)) as opened:
                        action()
                    assert opened.value.json()["deliverable_id"] == receipt["deliverable_id"]
                    expect(article.locator("pre.review-preview")).to_have_text(preview)
                    link = article.get_by_role("link", name="Liên kết bản này")
                    expect(link).to_be_visible()
                    assert "review=" + receipt["id"] in link.get_attribute("href")
                    assert "review=" + receipt["id"] in page.url

                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                expect(rows).to_have_count(2)
                # Hold the successful reply to a real comment until the next document is open.
                page.evaluate("""() => {
                    const send = window.fetch;
                    const held = new Promise(resolve => window.releaseComment = resolve);
                    window.fetch = async (url, options) => {
                        const result = await send(url, options);
                        if (url.endsWith('/events')) await held;
                        return result;
                    };
                }""")
                for receipt in (first, second):
                    choice = rows.filter(has_text=receipt["deliverable_id"][:8])
                    expect(choice).to_have_count(1)
                    check_receipt(receipt, lambda button=choice: button.press("Enter"))
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    note = article.get_by_label("Ý kiến của bạn")
                    if receipt is first:
                        note.fill("Ý kiến ở bản đầu")
                        with page.expect_response(lambda r: r.url.endswith(first["id"] + "/events")) as posted:
                            article.get_by_role("button", name="Gửi bình luận").press("Enter")
                        assert posted.value.ok
                note.fill("Ghi chú bản thứ hai")
                page.evaluate("() => {window.releaseComment(); return new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))}")
                expect(note).to_have_value("Ghi chú bản thứ hai")
                assert "review=" + second["id"] in page.url
                note.fill("")
                page.reload()
                check_receipt(second, login_again)
                page.goto(origin + "/?workspace=" + tenant + "&review=" + denied["id"])
                with page.expect_response(lambda r: r.url.endswith(desk.base + "/reviews/" + denied["id"])) as blocked:
                    login_again()
                assert blocked.value.status == 404
                assert other_text not in blocked.value.text()
                expect(article).to_contain_text("Không mở được bản bàn giao.")
                expect(article.locator("pre.review-preview, .review-link")).to_have_count(0)
                expect(rows).to_have_count(2)
                expect(panel).not_to_contain_text(other_text)
                expect(panel).not_to_contain_text(other["id"][:8])
        finally:
            browser.close()
