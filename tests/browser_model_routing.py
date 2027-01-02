"""The model is gone. The run says why it waits, the owner allows the template path, an editor applies it, and the result says that no
model wrote it. Keyboard, three widths, light and dark."""

import os
from dataclasses import replace

import pytest
from playwright.sync_api import expect, sync_playwright

from agency_fixtures import agency, api  # noqa: F401
from app import model_routing as routing
from browser_c3_content_gate import client, local_api  # noqa: F401 -- file-backed browser database
from browser_visual_checks import contrast
from test_claim_desk import reader
from test_model_routing import Clock, drive
from test_workforce import CORE, LOCAL, submit_and_start, workforce as workforce  # noqa: F401


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_waiting_run_is_explained_and_the_approved_path_is_labelled(api, workforce):  # noqa: F811
    owner, _, _, base, _, scope, bind, _ = workforce
    submit_and_start(api, workforce)
    dead, circuit = replace(LOCAL, url="http://127.0.0.1:9/v1"), routing.Circuit(Clock())
    assert drive(bind, scope, dead, circuit, 1) == 0
    editor = reader(api, owner, "editor")
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        errors = []
        try:
            def screen(person):
                page = browser.new_context(viewport={"width": 1440, "height": 900}).new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/workforce")
                login = page.locator("#login-form")
                login.get_by_label("Email").fill(person["email"])
                login.get_by_label("Mật khẩu").fill(person["password"])
                login.get_by_role("button").click()
                return page, page.locator("#workforce-panel")

            def press(panel, name):
                button = panel.get_by_role("button", name=name, exact=True)
                button.focus()
                button.press("Enter")

            def unfold(panel):
                panel.locator("summary").first.wait_for()
                panel.evaluate("root => root.querySelectorAll('details').forEach(d => { d.open = true; })")
                press(panel, "Xem kết quả và chi phí")

            def audit(page, panel, stage):
                for width in (1440, 820, 390):
                    page.set_viewport_size({"width": width, "height": 900})
                    for mode in ("light", "dark"):
                        page.emulate_media(color_scheme=mode, reduced_motion="reduce")
                        expect(page.locator("html")).to_have_attribute("data-theme", mode)
                        page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')")
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (stage, width, mode)
                        found = contrast(page, "#workforce-panel", f"{stage}-{width}-{mode}")
                        assert not found["failed"] and not found["unresolved"], (stage, width, mode, found)
                    for button in panel.get_by_role("button").all():
                        if button.is_visible():
                            assert button.bounding_box()["height"] >= 44, (stage, width, button.inner_text())

            page, panel = screen(owner)
            unfold(panel)
            expect(panel).to_contain_text("Đang chờ: mô hình AI không trả lời.")
            expect(panel).to_contain_text("0 lượt xử lý")
            audit(page, panel, "waiting")
            press(panel, "Cho phép soạn theo mẫu khi mô hình không sẵn sàng")
            expect(panel.get_by_text("Đang chờ: mô hình AI không trả lời.")).to_have_count(0)  # the panel was read again
            unfold(panel)
            expect(panel).to_contain_text("Việc này vẫn theo quyết định cũ")
            assert drive(bind, scope, dead, circuit, 1) == 0

            theirs, desk = screen(editor)
            unfold(desk)
            expect(desk.get_by_role("button", name="Chuyển sang chờ mô hình")).to_have_count(0)
            press(desk, "Áp dụng quyết định mới cho việc này")
            expect(desk.get_by_text("Đang chờ: mô hình AI không trả lời.")).to_have_count(0)
            assert drive(bind, scope, dead, circuit) == len(CORE)
            press(desk, "Cập nhật tiến độ")
            expect(desk.get_by_role("heading", name="· Chờ QA")).to_be_visible()
            unfold(desk)
            expect(desk).to_contain_text("Soạn theo mẫu từ brief, không dùng mô hình AI: Director, Research, Strategy, Content. Lý do: mô hình AI không trả lời.")
            assert desk.inner_text().count(routing.LABEL) == len(CORE)
            audit(theirs, desk, "labelled")
            assert errors == []
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_owner_model_waits_rechecks_the_brand_policy_and_a_completed_run(api, agency, workforce, tmp_path):  # noqa: F811
    from pathlib import Path
    from time import perf_counter
    from urllib.parse import parse_qs, urlsplit

    from knowledge_fixtures import accepted
    from test_model_routing import policy, report

    owner, _, _, base, root, scope, bind, _ = workforce
    other_id = next(iter(agency[2][1][1]["clients"]))
    admin, editor = reader(api, owner, "admin"), reader(api, owner, "editor")
    rid = submit_and_start(api, workforce)
    dead, circuit = replace(LOCAL, url="http://127.0.0.1:9/v1"), routing.Circuit(Clock())
    assert drive(bind, scope, dead, circuit, 1) == 0
    initial = report(api, workforce, rid)
    assert initial["model_route"]["waiting"] == "model_unreachable" and initial["checkpoints"] == []
    out = Path(os.getenv("OWNER_SHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    errors, queries, writes = [], [], []
    endpoint = base + "/model-waits"
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900}, color_scheme="light", has_touch=True)
            page.on("pageerror", lambda error: errors.append(str(error)))

            def observe(request):
                path = urlsplit(request.url).path
                if path.startswith(endpoint):
                    queries.append(path)
                if request.method not in ("GET", "HEAD", "OPTIONS") and path.startswith(base + "/"):
                    writes.append((request.method, path))

            page.on("request", observe)
            # Only the 100-row collection is synthetic here. Both exact lookup routes use the live API.
            from uuid import uuid4

            seed = next(item for item in accepted(api.get(root + "/runs", headers=owner["headers"])) if item["id"] == rid)
            newer = [dict(seed, id=str(uuid4()), title=f"Newer run {i}") for i in range(100)]
            page.route(origin + root + "/runs", lambda route: route.fulfill(json=newer))
            page.goto(origin + "/?workspace=" + owner["tenant"] + "#/owner")
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(owner["email"])
            login.get_by_label("Mật khẩu").fill(owner["password"])
            with page.expect_response(lambda r: urlsplit(r.url).path == root + "/runs") as listing:
                login.get_by_role("button").press("Enter")
            seen = listing.value.json()
            assert len(seen) == 100 and rid not in {r["id"] for r in seen}
            expect(page.locator("#workspace")).to_be_visible()
            expect(page.locator("#workspace")).not_to_have_attribute("data-loading", "true")
            customer = page.get_by_label("Xem số của", exact=True)
            load = page.locator("#model-waits-load")
            panel = page.locator("#model-waits")
            detail = page.locator("#model-wait-detail")
            button = panel.locator(f'button[data-run="{rid}"]')

            def choose(ident):
                with page.expect_response(lambda r: urlsplit(r.url).path == base + "/owner-overview"
                                          and parse_qs(urlsplit(r.url).query).get("client_id") == [ident]):
                    customer.select_option(ident)
                expect(load).to_be_enabled()
                expect(button).to_have_count(0)
                expect(panel).not_to_contain_text("Paper Street")

            def fetch(ident):
                choose(ident)
                with page.expect_response(lambda r: urlsplit(r.url).path == endpoint) as observed:
                    load.press("Enter")
                response = observed.value
                assert response.ok and response.request.method == "GET"
                assert parse_qs(urlsplit(response.url).query)["client_id"] == [ident]
                if ident == scope.client:
                    expect(panel).to_contain_text("mô hình AI không trả lời")
                    expect(button).to_be_visible()
                    assert button.bounding_box()["height"] >= 44
                else:
                    assert rid not in response.text()
                    expect(button).to_have_count(0)

            def inspect_run(touch=False):
                start = perf_counter()
                with page.expect_response(lambda r: urlsplit(r.url).path == endpoint + "/" + rid) as observed:
                    if touch:
                        button.tap()
                    else:
                        button.press("Enter")
                response = observed.value
                assert response.request.method == "GET" and response.ok
                assert parse_qs(urlsplit(response.url).query)["client_id"] == [scope.client]
                expect(detail).to_contain_text("Đang áp dụng")
                expect(detail).to_contain_text("Thương hiệu")
                elapsed = round((perf_counter() - start) * 1000)
                for text in (rid[:8], "Paper Street", "Launch"):
                    expect(detail).to_contain_text(text)
                return elapsed

            expect(load).to_be_visible()
            assert not queries
            fetch(other_id)
            fetch(scope.client)
            inspect_run()
            before = detail.inner_text()
            with page.expect_response(lambda r: urlsplit(r.url).path == root + "/runs/" + rid):
                page.locator("#model-wait-open").press("Enter")
            opened = page.locator("#waiting-run-report")
            expect(opened).to_have_attribute("data-run", rid)
            expect(opened).to_be_visible()
            expect(opened).to_contain_text("mô hình AI không trả lời")
            page.go_back()
            expect(load).to_be_visible()
            expect(opened).to_have_count(0)
            # The approver changes the brand outside the page. This must not pin that decision to the run.
            approved = accepted(policy(api, admin, scope, "deterministic"))
            assert approved["revision"] == 1
            for width, height in ((1440, 900), (820, 1000), (390, 844)):
                page.set_viewport_size({"width": width, "height": height})
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    choose(other_id)
                    fetch(scope.client)
                    elapsed = inspect_run(touch=width < 1440)
                    expect(detail).to_contain_text("theo mẫu")
                    assert detail.inner_text() != before
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (width, theme)
                    with (out / "waits-timing.txt").open("a", encoding="utf8") as timings:
                        print(width, theme, elapsed, file=timings)
                    panel.screenshot(path=out / f"waits-{width}-{theme}.png", animations="disabled")

            waiting = report(api, workforce, rid)
            assert waiting["journal"] == initial["journal"] and waiting["state"] == "queued"
            assert waiting["model_route"]["policy"]["digest"] == approved["digest"]
            assert waiting["model_route"]["pinned"] == initial["model_route"]["pinned"]
            # The worker finishes through the explicitly permitted template path after the list was loaded.
            choose(other_id)
            fetch(scope.client)
            accepted(api.post(f"{root}/runs/{rid}/model-routing", headers=editor["headers"], json={
                "expected_revision": approved["revision"], "expected_digest": approved["digest"]}))
            assert drive(bind, scope, dead, circuit) == len(CORE)
            done = report(api, workforce, rid)
            assert done["state"] == "awaiting_qa" and done["model_route"]["waiting"] is None
            with page.expect_response(lambda r: urlsplit(r.url).path == endpoint + "/" + rid):
                button.press("Enter")
            expect(page.locator("#model-waits-status")).to_contain_text("không còn chờ")
            expect(panel).not_to_contain_text("Đang áp dụng")
            assert not writes and not errors
        finally:
            browser.close()
