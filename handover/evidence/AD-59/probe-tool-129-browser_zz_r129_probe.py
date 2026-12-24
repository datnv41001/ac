"""Probe of the preparation of run 129 (scratch clone only; never part of the repository): is the red contrast audit of the
product-guide studio a MEASUREMENT-TIMING fault or a fault of the interface? The exact steps of test_guide_in_live_studio —
per viewport a new page (light), then for theme in (light, dark): the steps of its capture() (switch, expect the attribute, the
two asserts, the contrast audit, scrollIntoView, the screenshot with animations disabled) — with ONE difference: the audit is
taken IMMEDIATELY (as the journey does) and AGAIN after the page has settled (1.5 s), and both are recorded instead of asserted.
The computed colour, background and transition of the summary element and of its ancestors are written to a JSON file."""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from agency_fixtures import postgres_api
from browser_product_guide import working_guide
from browser_strategy_handoff import VIEWPORTS, open_handoff
from browser_visual_checks import contrast
from product_guide_fixtures import activate_guide, advance_guide, guide_case
from test_registry import PG

INFO = """() => {
  const s = document.querySelector('.guide-source summary');
  if (!s) return {missing: true};
  const cs = getComputedStyle(s);
  const rows = [];
  let e = s;
  while (e && rows.length < 10) {
    const c = getComputedStyle(e);
    rows.push([e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\\s+/).join('.') : ''), c.backgroundColor, c.color]);
    e = e.parentElement;
  }
  return {color: cs.color, ancestors: rows, theme: document.documentElement.dataset.theme, animations: document.getAnimations().length};
}"""


def audit_meta(audit):
    return {"failed": audit["failed"], "checked": audit.get("checked"), "minimum_ratio": audit.get("minimum_ratio")}


def instrumented_capture(page, panel, folder, name, theme):
    page.emulate_media(color_scheme=theme)
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
    immediate = contrast(page, ".product-guide-studio", theme)
    at_once = page.evaluate(INFO)
    page.wait_for_timeout(1500)
    settled = contrast(page, ".product-guide-studio", theme)
    after = page.evaluate(INFO)
    anchor = panel.locator(".guide-component") if page.viewport_size["width"] < 600 else panel
    anchor.evaluate("e => e.scrollIntoView({block: 'start'})")
    page.screenshot(path=folder / name, animations="disabled")
    return {"immediate": audit_meta(immediate), "after_1_5_s": audit_meta(settled), "style_at_once": at_once, "style_after": after}


@PG
def test_probe(tmp_path):
    out = {"runs": []}
    folder = Path(os.environ.get("R129_PROBE_SHOTS") or tmp_path)
    folder.mkdir(parents=True, exist_ok=True)
    with postgres_api() as api, sync_playwright() as pw:
        origin = str(api.base_url).rstrip("/")
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            with guide_case(api, instructions=True) as ctx:
                activate_guide(api, ctx)
                page, handoff, _ = open_handoff(browser, origin, ctx, ctx["recipient"], VIEWPORTS[0])
                start = handoff.get_by_role("button", name="Bắt đầu soạn hướng dẫn")
                start.focus()
                expect(start).to_be_focused()
                with page.expect_response(lambda res: res.url.endswith("/content-handoff/product-guide") and res.request.method == "POST") as reply:
                    start.press("Enter")
                assert reply.value.ok
                admitted = reply.value.json()
                assert admitted["status"] == "queued"
                advance_guide(ctx)
                handoff.get_by_role("button", name="Kiểm tra tiến độ hướng dẫn").click()
                expect(handoff.locator(".guide-component")).to_be_visible()
                data = api.get(ctx["base"] + "/workforce/runs/" + admitted["run_id"], headers=ctx["recipient"]["headers"]).json()
                did = data["deliverable_id"]
                page.close()
                for size in VIEWPORTS:
                    page, panel, _ = working_guide(browser, origin, ctx, ctx["recipient"], did, size)
                    focus = panel.get_by_label("Tiêu đề", exact=True)
                    focus.focus()
                    focus.press("Tab")
                    expect(panel.get_by_label("Cách trình bày các bước")).to_be_focused()
                    for theme in ("light", "dark"):
                        name = f"guide-{size[0]}-{theme}.png"
                        out["runs"].append({"width": size[0], "theme": theme, **instrumented_capture(page, panel, folder, name, theme)})
                    page.close()
        finally:
            out["browser"] = browser.version
    target = Path(os.environ.get("R129_PROBE_OUT") or (Path(tmp_path) / "probe.json"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
