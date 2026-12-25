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
            expect(desk.get_by_text("Đã chuyển sang QA")).to_be_visible()
            unfold(desk)
            expect(desk).to_contain_text("Soạn theo mẫu từ brief, không dùng mô hình AI: Director, Research, Strategy, Content. Lý do: mô hình AI không trả lời.")
            assert desk.inner_text().count(routing.LABEL) == len(CORE)
            audit(theirs, desk, "labelled")
            assert errors == []
        finally:
            browser.close()
