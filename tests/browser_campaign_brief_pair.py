"""WF-06. A real operator can follow the right brief to its queue entry after reload."""
import json
import os
from pathlib import Path
from time import monotonic

import pytest
from playwright.sync_api import expect, sync_playwright

from browser_c3_content_gate import client, local_api  # noqa: F401
from browser_visual_checks import AUDIT, contrast, no_motion
from campaign_planner_fixtures import CASES
from test_campaign_brief_pair import commission_pair, sqlite_pair, workforce as workforce


def sign_in(page, owner):
    login = page.locator("#login-form")
    login.get_by_label("Email").fill(owner["email"])
    login.get_by_label("Mật khẩu").fill(owner["password"])
    login.get_by_label("Mật khẩu").press("Enter")


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_same_title_briefs_are_distinguishable_and_focus_the_right_request(api, workforce, tmp_path):
    owner = workforce[0]
    (_, _, plan, _), ids = sqlite_pair(api, workforce)
    folder = Path(os.getenv("AMC_DESK_SCREENSHOTS", tmp_path)) / "brief-pair"
    folder.mkdir(parents=True, exist_ok=True)
    errors, views = [], []
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce", has_touch=True)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/?workspace=" + owner["tenant"] + "#/workforce")
            sign_in(page, owner)
            panel = page.locator("#workforce-panel")
            links = panel.locator(".workspace-row-link").filter(has_text=CASES[0]["objective"])
            expect(links).to_have_count(2)
            assert len(set(links.all_inner_texts())) == 2
            expect(panel.get_by_text("Launch kit · Chờ brief", exact=True)).to_have_count(1)
            collision = page.evaluate("""() => {
                const a='abcdef01-1', b='abcdef01-2', show=workspaceCodes([a,b,a]);
                return [show(a),show(b),workspaceCodes([a,a])(a)];
            }""")
            assert collision == ["abcdef01-1", "abcdef01-2", "abcdef01"]

            def capture(surface, selector, width):
                for theme in ("light", "dark"):
                    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                    element = page.locator(selector)
                    element.evaluate("e=>e.scrollIntoView({block:'center'})")
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                    assert element.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
                    audit = contrast(page, selector, f"{surface}-{width}-{theme}")
                    assert not audit["failed"] and not audit["unresolved"], audit
                    assert not no_motion(page)
                    views.append(dict(surface=surface, width=width, theme=theme, minimum_ratio=audit["minimum_ratio"]))
                    page.screenshot(path=folder / f"{surface}-{width}-{theme}.png", animations="disabled")
                    if surface == "production" and width == 820 and theme == "light":
                        # Sample inside the theme change task. Waiting for a frame can hide mismatched ink and paper.
                        instant = element.evaluate("""card => {
                            const inspect = """ + AUDIT + """;
                            const mode = document.getElementById("theme-mode"), previous = mode.value;
                            function choose(value) {
                                mode.value = value;
                                mode.dispatchEvent(new Event("change", {bubbles:true}));
                            }
                            try {
                                choose("dark");
                                return {theme:document.documentElement.dataset.theme, ...inspect(card)};
                            } finally {
                                choose(previous);
                            }
                        }""")
                        assert instant["theme"] == "dark" and not instant["unresolved"]
                        assert any(row["tag"] == "summary" for row in instant["checked"])
                        assert all(row["pass"] for row in instant["checked"]), instant["checked"]

            elapsed = []
            for width, height in ((1440, 900), (820, 1180), (390, 844)):
                page.set_viewport_size({"width": width, "height": height})
                if width != 1440:
                    page.goto(origin + "/?workspace=" + owner["tenant"] + "#/workforce")
                    page.reload()
                    sign_in(page, owner)
                expect(links).to_have_count(2)
                capture("briefs", "#workforce-panel .team-overview", width)
                for kind, ref in plan["manifests"].items():
                    bid = ref["brief_id"]
                    code = "Brief " + bid[:8]
                    link = panel.get_by_role("button", name=CASES[0]["objective"] + " · " + code)
                    expect(link).to_have_attribute("aria-controls", "workforce-brief-" + bid)
                    started = monotonic()
                    if width == 1440:
                        link.press("Enter")
                    else:
                        link.tap()
                    summary = panel.locator("#workforce-brief-" + bid + " > summary")
                    expect(summary).to_be_focused()
                    expect(summary).to_contain_text(code)
                    elapsed.append(round((monotonic() - started) * 1000))
                    expect(panel.get_by_text(code + " · Lượt " + ids[kind][:8], exact=True)).to_be_visible()
                page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
                engine = page.locator("#campaign-engine")
                engine.locator("#engine-select").select_option(workforce[5].campaign)
                selector = '#campaign-engine .engine-card:has(h4:text-is("Sản xuất và hàng chờ QA"))'
                for kind, ref in plan["manifests"].items():
                    label = "Brief " + ref["brief_id"][:8] + " · Lượt " + ids[kind][:8]
                    title = "Chiến lược" if kind == "strategy" else "Trang đích"
                    row = page.locator(selector).locator(".engine-row").filter(has=page.locator(f'strong:text-is("{title}")'))
                    expect(row.locator("small").filter(has_text="Brief ")).to_contain_text(label)
                capture("production", selector, width)
            assert not errors, errors
            (folder / "views.json").write_text(json.dumps(dict(views=views, focus_ms=elapsed), indent=2), encoding="utf8")
        finally:
            browser.close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_before_queue_the_chosen_manifest_and_action_show_the_same_brief(api, workforce):
    owner, buyer, _, _, _, scope, _, _ = workforce
    _, _, plan, _ = commission_pair(api, owner, buyer, scope.client, scope.brand, scope.campaign)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
            page.goto(origin + "/?workspace=" + owner["tenant"] + "#/campaigns")
            sign_in(page, owner)
            panel = page.locator("#campaign-engine")
            panel.locator("#engine-select").select_option(scope.campaign)
            panel.get_by_text("Đề xuất phiên bản kế tiếp", exact=True).tap()
            for kind, ref in plan["manifests"].items():
                title = "Chiến lược" if kind == "strategy" else "Trang đích"
                code = "Brief " + ref["brief_id"][:8]
                choice = panel.locator(f'input[type=checkbox][value="{ref["id"]}"]')
                expect(choice).to_be_checked()
                expect(choice.locator("..")).to_contain_text(code)
                button = panel.get_by_role("button", name="Xếp việc " + title, exact=True)
                expect(button).to_be_visible()
                expect(button.locator("..").locator("small")).to_have_text(code)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        finally:
            browser.close()
