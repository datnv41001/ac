"""AD-39. Browse past page one, narrow to an older client and reopen the actual receipt."""
from contextlib import contextmanager
import os
from pathlib import Path
from time import perf_counter
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import create
from app.database import get_db
from app.delivery_models import ClientReview
from app.models import Deliverable
from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_handoff_outcome import SQLITE, signed_in
from browser_visual_checks import contrast
from knowledge_fixtures import accepted
from test_review_changes import desk  # noqa: F401


def seed_page(api, agency, desk):  # noqa: F811
    """Two real shares, plus 99 newer receipts solely in the disposable SQLite fixture."""
    title = "Bảng màu mùa xuân"
    first = desk.share(desk.draft((title, "Ưu tiên màu sáng.")))
    note = "Đã chọn mẫu xanh cho phòng khách."
    accepted(desk.decide(desk.alice, first, "approved", note=note))
    doc = create(api, desk.base + "/deliverables", desk.editor, {
        "title": title, "campaign_id": sorted(agency[2][1][1]["campaigns"])[0], "content": {"client_preview": "Bảng mẫu khác."}})
    second = desk.share(desk.base + "/deliverables/" + doc["id"])
    with contextmanager(api.app.dependency_overrides[get_db])() as db:
        sent = db.get(ClientReview, second["id"])
        oldest = db.get(ClientReview, first["id"])
        assert oldest.created_at < sent.created_at
        for _ in range(99):
            extra = Deliverable(tenant_id=sent.tenant_id, campaign_id=sent.campaign_id, created_by=desk.editor["id"],
                                title=title, content=doc["content"], status="shared", reviewed_by=sent.qa_by)
            db.add(extra)
            db.flush()
            db.add(ClientReview(tenant_id=sent.tenant_id, client_id=sent.client_id, brand_id=sent.brand_id, campaign_id=sent.campaign_id,
                                deliverable_id=extra.id, version=1, title=title, preview=sent.preview, digest=sent.digest,
                                requested_by=sent.requested_by, qa_by=sent.qa_by, expires_at=sent.expires_at,
                                created_at=sent.created_at))
        db.commit()
    return first, second, note


@SQLITE
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_find_customer_decision_beyond_a_hundred_documents(api, agency, desk, width):  # noqa: F811
    first, second, note = seed_page(api, agency, desk)
    tenant = desk.owner["tenant"]
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            with signed_in(browser, origin, desk.editor, tenant, "deliverables", width) as page:
                root = page.locator("#handoff-desk")
                rows = root.locator(".handoff-row")
                chosen = root.locator(f'[data-document="{first["deliverable_id"]}"]')
                client_filter = root.get_by_label("Lọc theo khách hàng")
                search = root.get_by_label("Tìm tiêu đề hoặc phản hồi")
                more = root.get_by_role("button", name="Xem thêm bản giao")
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                expect(rows).to_have_count(100)
                expect(chosen).to_have_count(0)
                expect(more).to_be_visible()
                more.press("Enter")
                expect(rows).to_have_count(101)
                expect(chosen).to_contain_text(note)
                expect(more).to_have_count(0)
                assert len(set(rows.evaluate_all("nodes => nodes.map(node => node.dataset.document)"))) == 101
                client_filter.select_option(first["client_id"])
                expect(rows).to_have_count(1)
                expect(chosen).to_contain_text(note)
                search.fill("da chon mau xanh")
                start = perf_counter()
                with page.expect_response(lambda r: "/handoffs?" in r.url and "q=" in r.url) as result:
                    search.press("Enter")
                assert parse_qs(urlparse(result.value.url).query) == {"q": ["da chon mau xanh"], "client_id": [first["client_id"]]}
                expect(chosen).to_contain_text(note)
                elapsed = round((perf_counter() - start) * 1000)
                expect(root).not_to_contain_text("Client B ·")
                with page.expect_response(lambda r: "/handoffs?" in r.url and "q=" in r.url):
                    page.locator("#refresh").press("Enter")
                expect(client_filter).to_have_value(first["client_id"])
                expect(search).to_have_value("da chon mau xanh")
                expect(chosen).to_contain_text(note)
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    audit = contrast(page, "#handoff-desk", theme)
                    assert not audit["failed"], audit["failed"]
                    if folder := os.getenv("AMC_MS210_SCREENSHOTS"):
                        Path(folder).mkdir(parents=True, exist_ok=True)
                        root.screenshot(path=Path(folder) / f"search-{width}-{theme}.png", animations="disabled")
                        (Path(folder) / f"time-{width}.txt").write_text(str(elapsed), encoding="utf8")
                # Delay A after its response arrives. Changing client must win even
                # when the old successful response settles after B's empty result.
                page.evaluate("""() => {
                    const send = window.fetch;
                    const held = new Promise(resolve => window.releaseSearch = resolve);
                    window.fetch = async (url, options) => {
                        const result = await send(url, options);
                        if (String(url).includes('q=xanh')) await held;
                        return result;
                    };
                }""")
                search.fill("xanh")
                with page.expect_response(lambda r: "q=xanh" in r.url):
                    search.press("Enter")
                search.fill("da chon mau xanh")
                client_filter.select_option(second["client_id"])
                expect(rows).to_have_count(0)
                expect(root.get_by_role("status")).to_have_text("Không có bản giao phù hợp.")
                page.evaluate("() => {window.releaseSearch(); return new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))}")
                expect(rows).to_have_count(0)
                expect(client_filter).to_have_value(second["client_id"])
                root.get_by_role("button", name="Xóa bộ lọc").press("Enter")
                expect(rows).to_have_count(100)
                expect(client_filter).to_have_value("")
                expect(search).to_have_value("")
                search.fill("phong khach")
                search.press("Enter")
                expect(chosen).to_contain_text(note)
                chosen.get_by_role("button", name="Xem bản đã gửi").press("Enter")
                expect(page.locator("#review-panel article")).to_contain_text(note)
                assert "review=" + first["id"] in page.url
        finally:
            browser.close()


@SQLITE
@pytest.mark.parametrize("width", [1440, 820, 390])
def test_filter_handoffs_by_current_response(api, agency, desk, monkeypatch, width):  # noqa: F811
    from datetime import datetime

    title = "Bảng màu mùa xuân"
    other = create(api, desk.base + "/deliverables", desk.editor, {
        "title": title, "campaign_id": sorted(agency[2][1][1]["campaigns"])[0], "content": {"client_preview": "Bảng mẫu khác."}})
    late = desk.share(desk.base + "/deliverables/" + other["id"])
    back = desk.share(desk.draft((title, "Ưu tiên màu sáng.")))
    note = "Bổ sung mẫu xanh cho phòng khách."
    accepted(desk.decide(desk.alice, back, "changes_requested", note=note))
    waiting = desk.share(desk.draft((title, "Ưu tiên màu ấm.")))
    # Exactly one unanswered share is due. All three immutable receipts came through the API.
    now = datetime.fromisoformat(late["expires_at"])
    assert now < datetime.fromisoformat(waiting["expires_at"])
    monkeypatch.setattr("app.handoff_outcome.utcnow", lambda: now)
    monkeypatch.setattr("app.delivery.utcnow", lambda: now)
    tenant = desk.owner["tenant"]
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            with signed_in(browser, origin, desk.editor, tenant, "deliverables", width) as page:
                root = page.locator("#handoff-desk")
                rows = root.locator(".handoff-row")
                state = root.locator("#handoff-state")
                customer = root.get_by_label("Lọc theo khách hàng")
                search = root.get_by_label("Tìm tiêu đề hoặc phản hồi")
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                expect(rows).to_have_count(3)
                expect(state).to_have_accessible_name("Trạng thái phản hồi")
                expect(state).to_have_value("")
                state.select_option("returned_by_customer")
                expect(rows).to_have_count(1)
                expect(rows).to_have_attribute("data-document", back["deliverable_id"])
                expect(rows).to_contain_text(note)
                customer.select_option(late["client_id"])
                expect(root.get_by_role("status")).to_have_text("Không có bản giao phù hợp.")
                expect(rows).to_have_count(0)
                state.select_option("customer_deadline_passed")
                expect(rows).to_have_attribute("data-document", late["deliverable_id"])
                expect(rows.locator(".state-chip")).to_have_text("Quá hạn, khách chưa trả lời")
                search.fill("mua xuan")
                params = {"state": ["customer_deadline_passed"], "client_id": [late["client_id"]], "q": ["mua xuan"]}

                def filtered(response):
                    url = urlparse(response.url)
                    return url.path == desk.base + "/handoffs" and parse_qs(url.query) == params

                start = perf_counter()
                with page.expect_response(filtered) as result:
                    search.press("Enter")
                assert result.value.ok
                expect(rows).to_have_attribute("data-document", late["deliverable_id"])
                elapsed = round((perf_counter() - start) * 1000)
                with page.expect_response(filtered):
                    page.locator("#refresh").press("Enter")
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                expect(customer).to_have_value(late["client_id"])
                expect(state).to_have_value("customer_deadline_passed")
                expect(search).to_have_value("mua xuan")
                expect(rows).to_have_attribute("data-document", late["deliverable_id"])
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    audit = contrast(page, "#handoff-desk", theme)
                    assert not audit["failed"], audit["failed"]
                    if folder := os.getenv("AMC_MS211_SCREENSHOTS"):
                        Path(folder).mkdir(parents=True, exist_ok=True)
                        root.screenshot(path=Path(folder) / f"state-{width}-{theme}.png", animations="disabled")
                        (Path(folder) / f"time-{width}.txt").write_text(str(elapsed), encoding="utf8")
                root.get_by_role("button", name="Xóa bộ lọc").press("Enter")
                expect(rows).to_have_count(3)
                for control in (customer, state, search):
                    expect(control).to_have_value("")
                state.select_option("with_customer")
                expect(rows).to_have_count(1)
                expect(rows).to_have_attribute("data-document", waiting["deliverable_id"])
                expect(rows.locator(".state-chip")).to_have_text("Chờ khách quyết định")
        finally:
            browser.close()


@SQLITE
def test_waiting_handoffs_show_nearest_deadline_before_newer_shares(api, agency, desk, monkeypatch):  # noqa: F811
    from datetime import datetime, timedelta
    from uuid import uuid4

    from app.models import utcnow

    # Change only the deadline requested by the fixture. All receipts remain immutable.
    with monkeypatch.context() as clock:
        clock.setattr("test_review_changes.utcnow", lambda: utcnow() - timedelta(hours=2))
        soon = desk.share(desk.draft(("Bảng màu phòng khách", "Ưu tiên tông màu sáng.")))
    approved, middle, _ = seed_page(api, agency, desk)
    later = desk.share(desk.draft(("Bảng màu sân vườn", "Ưu tiên tông màu ấm.")))
    assert datetime.fromisoformat(soon["expires_at"]) < datetime.fromisoformat(middle["expires_at"]) < datetime.fromisoformat(later["expires_at"])
    if folder := os.getenv("AMC_MS212_SCREENSHOTS"):
        Path(folder).mkdir(parents=True, exist_ok=True)
    tenant = desk.owner["tenant"]
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            with signed_in(browser, origin, desk.editor, tenant, "deliverables", 1440) as page:
                root = page.locator("#handoff-desk")
                rows = root.locator(".handoff-row")
                status = root.locator("#handoff-status")
                state = root.locator("#handoff-state")
                more = root.get_by_role("button", name="Xem thêm bản giao")
                expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
                for width in (1440, 820, 390):
                    page.set_viewport_size({"width": width, "height": 900})
                    if width != 1440:
                        root.get_by_role("button", name="Xóa bộ lọc").press("Enter")
                    expect(rows).to_have_count(100)
                    expect(rows.first).to_have_attribute("data-document", later["deliverable_id"])
                    expect(status).not_to_contain_text("Hạn gần nhất trước")
                    start = perf_counter()
                    with page.expect_response(lambda r: "/handoffs?" in r.url and "state=with_customer" in r.url) as result:
                        state.select_option(label="Chờ khách")
                    expect(status).to_contain_text("Hạn gần nhất trước")
                    expect(rows).to_have_count(100)
                    expect(rows.first).to_have_attribute("data-document", soon["deliverable_id"])
                    elapsed = round((perf_counter() - start) * 1000)
                    assert parse_qs(urlparse(result.value.url).query) == {"state": ["with_customer"]}
                    expect(more).to_be_visible()
                    if width == 1440:
                        # The 100 identical B deadlines straddle the page boundary between the two A shares.
                        cursor = result.value.json()["next"]
                        with page.expect_response(lambda r: "/handoffs?" in r.url and "cursor=" in r.url) as following:
                            more.press("Enter")
                        assert parse_qs(urlparse(following.value.url).query) == {"state": ["with_customer"], "cursor": [cursor]}
                        expect(rows).to_have_count(102)
                        expect(rows.nth(100)).to_be_focused()
                        expect(more).to_have_count(0)
                        expect(status).to_contain_text("Hạn gần nhất trước")
                        ids = rows.evaluate_all("nodes => nodes.map(node => node.dataset.document)")
                        assert len(set(ids)) == 102 and approved["deliverable_id"] not in ids
                        assert ids[0] == soon["deliverable_id"] and ids[-1] == later["deliverable_id"]
                    # Keep both distinct deadlines visible in a compact screenshot.
                    root.locator("#handoff-client").select_option(soon["client_id"])
                    expect(rows).to_have_count(2)
                    expect(rows.first).to_have_attribute("data-document", soon["deliverable_id"])
                    expect(rows.last).to_have_attribute("data-document", later["deliverable_id"])
                    assert rows.locator("time").evaluate_all("nodes => nodes.map(n => Date.parse(n.dateTime))") == [
                        int(datetime.fromisoformat(r["expires_at"]).timestamp() * 1000) for r in (soon, later)]
                    expect(status).to_contain_text("Hạn gần nhất trước")
                    for theme in ("light", "dark"):
                        page.emulate_media(color_scheme=theme)
                        expect(page.locator("html")).to_have_attribute("data-theme", theme)
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                        audit = contrast(page, "#handoff-desk", theme)
                        assert not audit["failed"], audit["failed"]
                        if folder:
                            root.screenshot(path=Path(folder) / f"due-{width}-{theme}.png", animations="disabled")
                    if folder:
                        (Path(folder) / f"time-{width}.txt").write_text(str(elapsed), encoding="utf8")

                # A second sender moves the first document past the cursor while the editor is reading.
                root.get_by_label("Lọc theo khách hàng").select_option("")
                expect(rows).to_have_count(100)
                expect(rows.first).to_have_attribute("data-document", soon["deliverable_id"])
                accepted(desk.decide(desk.alice, soon, "changes_requested", note="Thêm mã màu."))
                accepted(api.post(desk.base + "/reviews/" + soon["id"] + "/resend", headers=desk.owner["headers"], json={
                    "expected_revision": 1, "digest": soon["digest"], "expires_at": (utcnow() + timedelta(days=1)).isoformat(),
                    "message": "Mời xem lại.", "request_key": uuid4().hex}))
                more.press("Enter")
                retry = root.get_by_role("button", name="Tìm lại", exact=True)
                expect(retry).to_be_focused()
                expect(rows).to_have_count(0)
                retry.press("Enter")
                expect(rows).to_have_count(100)
                expect(state).to_have_value("with_customer")
                more.press("Enter")
                expect(rows).to_have_count(102)
                expect(rows.last).to_have_attribute("data-document", soon["deliverable_id"])
                expect(rows.last).to_contain_text("Đã gửi phiên bản 2")
        finally:
            browser.close()
