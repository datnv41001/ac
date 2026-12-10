"""Check the exported RFQ layouts in a local Chromium; no external page loads."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(executable, folder):
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=executable, headless=True)
        for width, height, theme in [(1440, 960, "light"), (820, 960, "light"), (390, 844, "light"), (390, 844, "dark")]:
            page = browser.new_page(viewport={"width":width,"height":height}, color_scheme=theme)
            page.route("http**://**/*", lambda route: route.abort())
            for layout in ("specification", "quick", "project"):
                page.goto((folder / (layout + ".html")).as_uri())
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.keyboard.press("Tab")
                assert page.evaluate("document.activeElement.matches('input,select')")
                page.get_by_role("spinbutton").fill("8")
                page.locator('[name="destination"]').select_option("north")
                page.locator('[name="need_date"]').select_option("2")
                page.get_by_role("checkbox").check()
                page.get_by_role("button").focus()
                page.keyboard.press("Enter")
                assert "Studio" in page.get_by_role("status").inner_text()
                results.append({"width":width, "theme":theme, "layout":layout, "keyboard_submit":"local_preview",
                    "dom_ready_ms": page.evaluate('performance.getEntriesByType("navigation")[0].domContentLoadedEventEnd')})
                if layout == "specification":
                    page.reload()
                    page.screenshot(path=str(folder / f"preview-{width}-{theme}.png"), full_page=True)
            page.close()
        browser.close()
    (folder / "browser-check.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"{len(results)} browser cases passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("chromium")
    args = parser.parse_args()
    check(args.chromium, Path(__file__).resolve().parents[1] / "docs/evaluation/moc-rfq")
