"""AD-27 / MKT-20. Chromium against the real local API, with synthetic translations in disposable SQLite."""
import os
from time import perf_counter
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import agency, api  # noqa: F401
from app import c3_assets
from browser_c3_content_gate import client, local_api  # noqa: F401
from campaign_planner_fixtures import prepare_inputs
from knowledge_fixtures import accepted
from test_claim_desk import reader
from test_localization import EN_TITLE, PUMP, PUMP_FACTS, _approved, _body, _campaign, _setup


def enter(browser, origin, tenant, person, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900}, color_scheme="light", has_touch=True)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(origin + "/?workspace=" + tenant + "#/deliverables")
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(person["email"])
    login.get_by_label("Mật khẩu").fill(person["password"])
    login.get_by_role("button").press("Enter")
    expect(page.locator("#workspace")).to_be_visible()
    expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
    expect(page.locator("#deliverables-list")).to_be_visible()
    return page


def open_translation(page, row):
    desk = page.locator("#translation-desk")
    expect(desk).to_be_visible()
    desk.locator("#translation-document").select_option(row["deliverable_id"])
    desk.locator("#translation-locale").select_option(row["target"]["locale"])
    review = desk.locator("#translation-review")
    expect(review).to_contain_text(row["target"]["title"])
    return review, desk.locator("#translation-handover")


def hand_over(page, button, path, row):
    endpoint = path + "/" + row["id"] + "/handover"
    with page.expect_response(lambda response: response.url.endswith(endpoint) and response.request.method == "POST") as sent:
        button.focus()
        page.keyboard.press("Enter")
    result = sent.value
    payload = result.request.post_data_json
    assert payload["expected_digest"] == row["digest"]
    assert sorted(payload["confirm_unstated"]) == sorted(row["unstated"])
    assert payload["key"]
    return result


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_owner_confirms_each_unstated_term_before_handover(api, agency, tmp_path):  # noqa: F811
    owner, base, (_, (customer, scope)) = agency
    campaign = _campaign(api, owner, base, scope)
    [snap], _ = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), campaign["brand_id"], campaign["id"], PUMP,
                               workflows=(c3_assets.LANDING,), fact_list=PUMP_FACTS)
    translator, editor = reader(api, owner, "admin"), reader(api, owner, "editor")
    source = "An inspection costs $1,250.50 per machine and takes 2-3 hours.\nPumps up to 500 lb, wholesale only from 5 machines."
    target = "Một lần kiểm tra giá 1.250,50 USD mỗi máy và mất 2-3 giờ.\nBơm tối đa 226,8 kg, chỉ bán sỉ từ 5 máy."
    path, digest = _approved(api, base, translator, owner, campaign["id"], "Lam pump inspection", source)
    terms = ["Plant supervisors", "Not valid for submersible pumps."]
    body = _body(snap, digest, target_locale="vi-VN", units={"lb": "kg"}, title="Kiểm tra bơm Lam", text=target,
                 terms=[{"approved": term} for term in terms])
    row = accepted(api.post(path, headers=translator["headers"], json=body))
    assert (row["state"], row["unstated"]) == ("ready", terms)
    out = Path(os.getenv("OWNER_SHOTS", tmp_path))
    errors = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            worker = enter(browser, origin, owner["tenant"], editor, errors)
            expect(worker.locator("#translation-desk")).to_be_hidden()
            expect(worker.locator("body")).not_to_contain_text(target.splitlines()[0])
            worker.context.close()

            page = enter(browser, origin, owner["tenant"], owner, errors)
            review, button = open_translation(page, row)
            for text in [*source.splitlines(), *target.splitlines(), *terms]:
                expect(review).to_contain_text(text)
            boxes = review.get_by_role("checkbox")
            expect(boxes).to_have_count(2)
            expect(button).to_be_disabled()
            for box in boxes.all():
                expect(box).not_to_be_checked()
            for width, height in ((1440, 900), (820, 1000), (390, 844)):
                page.set_viewport_size({"width": width, "height": height})
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    reload = page.locator("#translation-reload")
                    start = perf_counter()
                    with page.expect_response(lambda r: r.url.endswith(path + "/handover-candidates")):
                        if width == 1440:
                            reload.click()
                        else:
                            reload.tap()
                    expect(button).to_be_visible()
                    expect(review).to_contain_text(row["target"]["title"])
                    with (out / "timing.txt").open("a", encoding="utf8") as timings:
                        print(width, theme, round((perf_counter() - start) * 1000), file=timings)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (width, theme)
                    page.locator("#translation-desk").screenshot(path=out / f"translation-{width}-{theme}.png", animations="disabled")

            boxes.first.focus()
            page.keyboard.press("Space")
            expect(boxes.first).to_be_checked()
            expect(button).to_be_disabled()
            page.keyboard.press("Tab")
            expect(boxes.last).to_be_focused()
            page.keyboard.press("Space")
            expect(button).to_be_enabled()
            page.keyboard.press("Space")
            expect(button).to_be_disabled()
            page.keyboard.press("Space")
            expect(button).to_be_enabled()
            response = hand_over(page, button, path, row)
            assert response.ok
            package = response.json()
            assert (package["id"], package["text"], package["approved_by"], package["translator"]) == (
                row["id"], target, owner["id"], translator["id"])
            expect(page.locator("#translation-notice")).to_contain_text("Đã bàn giao")
            stored, = accepted(api.get(path, headers=owner["headers"]))
            assert (stored["id"], stored["state"]) == (row["id"], "handed_over")
            assert errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_replaced_translation_is_not_handed_over_from_a_stale_screen(api, agency):  # noqa: F811
    owner, _, _, translator, snap, _, path, digest = _setup(api, agency)
    first = accepted(api.post(path, headers=translator["headers"], json=_body(snap, digest)))
    errors = []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = enter(browser, origin, owner["tenant"], owner, errors)
            _, button = open_translation(page, first)
            expect(button).to_be_enabled()
            # A second person replaces the translation after the owner has read the original.
            revised = _body(snap, digest, title=EN_TITLE + " revised")
            latest = accepted(api.post(path, headers=translator["headers"], json=revised))
            assert latest["state"] == "ready" and latest["id"] != first["id"]
            response = hand_over(page, button, path, first)
            assert response.status == 409
            expect(page.locator("#translation-notice")).to_contain_text("Chưa bàn giao")
            expect(page.locator("#translation-review")).to_be_empty()
            rows = accepted(api.get(path, headers=owner["headers"]))
            assert [(r["id"], r["state"]) for r in rows] == [(first["id"], "superseded"), (latest["id"], "ready")]
            assert errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_owner_lookup_keeps_the_selected_client_and_retries_a_lost_receipt(api, agency):  # noqa: F811
    owner, base, editor, translator, snap, _, path, digest = _setup(api, agency)
    (_, first_scope), (_, other_scope) = agency[2]
    client_id = next(iter(first_scope["clients"]))
    other = _campaign(api, owner, base, other_scope)
    elsewhere, _ = _approved(api, base, editor, owner, other["id"], "Other customer", "Other approved preview")
    row = accepted(api.post(path, headers=translator["headers"], json=_body(snap, digest)))
    errors, keys = [], []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = enter(browser, origin, owner["tenant"], owner, errors)
            page.locator(".sidebar [data-route=owner]").click()
            page.get_by_label("Xem số của").select_option(client_id)
            link = page.get_by_role("link", name="Đối chiếu bản dịch")
            expect(link).to_have_attribute("href", "#/deliverables?translations=" + client_id)
            link.press("Enter")
            picker = page.locator("#translation-document")
            expect(picker).to_be_focused()
            for refresh in (False, True):
                if refresh:
                    with page.expect_response(lambda r: r.url.endswith(base + "/deliverables")):
                        page.locator("#refresh").click()
                    expect(page.locator("#refresh")).to_be_enabled()
                assert "translations=" + client_id in page.url
                expect(picker.locator(f'option[value="{row["deliverable_id"]}"]')).to_have_count(1)
                expect(picker.locator(f'option[value="{elsewhere.split("/")[-2]}"]')).to_have_count(0)
            _, button = open_translation(page, row)

            def lose_first_receipt(route):
                keys.append(route.request.post_data_json["key"])
                if len(keys) == 1:
                    response = route.fetch()
                    assert response.ok
                    route.fulfill(status=200, json={})
                else:
                    route.continue_()

            page.route("**/" + row["id"] + "/handover", lose_first_receipt)
            button.click()
            expect(page.locator("#translation-notice")).to_contain_text("Chưa nhận được xác nhận")
            button.click()
            expect(page.locator("#translation-notice")).to_contain_text("Đã bàn giao")
            assert len(keys) == 2 and keys[0] == keys[1]
            assert not errors
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_owner_translation_queue_rechecks_the_link_and_clears_after_handover(api, agency, tmp_path):  # noqa: F811
    from urllib.parse import parse_qs, urlsplit
    from test_localization import TITLE

    owner, base, _, translator, snap, _, path, digest = _setup(api, agency)
    (_, first), (_, other) = agency[2]
    client_id, other_id = next(iter(first["clients"])), next(iter(other["clients"]))
    original = accepted(api.post(path, headers=translator["headers"], json=_body(snap, digest)))
    assert original["state"] == "ready"
    out = Path(os.getenv("OWNER_SHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    errors, calls = [], []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = enter(browser, origin, owner["tenant"], owner, errors)

            def queue_request(request):
                return request.method == "GET" and urlsplit(request.url).path == base + "/translation-queue"

            page.on("request", lambda request: calls.append(request.url) if queue_request(request) else None)
            page.locator(".sidebar [data-route=owner]").press("Enter")
            panel = page.locator("#owner-decisions")
            customer = page.get_by_label("Xem số của", exact=True)
            load = panel.locator("#translation-queue-load")
            queue = panel.locator("#translation-queue")
            link = queue.get_by_role("link").filter(has_text=TITLE)

            def select_client(ident):
                with page.expect_response(lambda r: urlsplit(r.url).path == base + "/owner-overview"
                                          and parse_qs(urlsplit(r.url).query).get("client_id") == [ident]):
                    customer.select_option(ident)
                expect(load).to_be_enabled()
                expect(link).to_have_count(0)

            def fetch(ident, row=None, touch=False):
                expect(customer).to_have_value(ident)
                expect(load).to_be_enabled()
                count = len(calls)
                start = perf_counter()
                with page.expect_response(lambda r: queue_request(r.request)) as observed:
                    if touch:
                        load.tap()
                    else:
                        load.press("Enter")
                response = observed.value
                assert response.ok and parse_qs(urlsplit(response.url).query)["client_id"] == [ident]
                if row is None:
                    expect(queue).to_contain_text("Không có bản dịch chờ bạn.")
                    elapsed = perf_counter() - start
                    expect(link).to_have_count(0)
                else:
                    expect(link).to_be_visible()
                    elapsed = perf_counter() - start
                    expect(queue).to_contain_text("Tiếng Anh")
                    dest = urlsplit(link.get_attribute("href").removeprefix("#"))
                    assert dest.path == "/deliverables"
                    assert parse_qs(dest.query) == {"translations": [ident], "document": [row["deliverable_id"]],
                                                   "locale": ["en-US"], "translation": [row["id"]]}
                    expect(queue).not_to_contain_text(row["target"]["text"].splitlines()[0])
                assert len(calls) == count + 1
                return round(elapsed * 1000)

            select_client(other_id)
            assert not calls  # The owner chooses whether to run the additional check.
            fetch(other_id)
            for width, height in ((1440, 900), (820, 1000), (390, 844)):
                page.set_viewport_size({"width": width, "height": height})
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme)
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    if customer.input_value() == client_id:
                        select_client(other_id)
                    select_client(client_id)
                    elapsed = fetch(client_id, original, touch=width < 1440)
                    with (out / "queue-timing.txt").open("a", encoding="utf8") as timings:
                        print(width, theme, elapsed, file=timings)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (width, theme)
                    assert link.bounding_box()["height"] >= 44
                    panel.screenshot(path=out / f"owner-translations-{width}-{theme}.png", animations="disabled")

            language = page.get_by_label("Ngôn ngữ bản dịch", exact=True)
            for locale in ("vi-VN", "en-US"):
                with page.expect_response(lambda r: queue_request(r.request)) as filtered:
                    language.select_option(locale)
                assert parse_qs(urlsplit(filtered.value.url).query)["locale"] == [locale]
                if locale == "vi-VN":
                    expect(queue).to_contain_text("Không có bản dịch chờ bạn.")
                else:
                    expect(link).to_contain_text(original["deliverable_id"][:8])

            # Same document and locale, but a new translation. The old link must not silently select its replacement.
            revised = _body(snap, digest, title=EN_TITLE + " revised")
            latest = accepted(api.post(path, headers=translator["headers"], json=revised))
            assert latest["state"] == "ready" and latest["id"] != original["id"]
            link.press("Enter")
            notice = page.locator("#translation-notice")
            review = page.locator("#translation-review")
            button = page.locator("#translation-handover")
            expect(notice).to_contain_text("Bản dịch đã thay đổi")
            expect(review).not_to_contain_text(latest["target"]["title"])
            expect(button).not_to_be_enabled()
            page.go_back()
            fetch(client_id, latest)
            link.press("Enter")
            expect(page.locator("#translation-document")).to_have_value(latest["deliverable_id"])
            expect(page.locator("#translation-locale")).to_have_value("en-US")
            expect(review).to_contain_text(latest["target"]["title"])
            expect(button).to_be_enabled()
            response = hand_over(page, button, path, latest)
            assert response.ok and response.json()["id"] == latest["id"]
            expect(notice).to_contain_text("Đã bàn giao")
            page.go_back()
            fetch(client_id)
            stored = accepted(api.get(path, headers=owner["headers"]))
            assert [(r["id"], r["state"]) for r in stored] == [(original["id"], "superseded"), (latest["id"], "handed_over")]
            assert not errors
        finally:
            browser.close()
