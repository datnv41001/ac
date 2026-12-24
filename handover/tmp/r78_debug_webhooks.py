"""Run 78, temporary probe (deleted before the commit): what the owner and a staff member get from the page right after sign-in."""
import os

import pytest
from playwright.sync_api import sync_playwright

from agency_fixtures import account, create, invite_member
from browser_c3_content_gate import client, local_api  # noqa: F401


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_debug(api, agency):
    owner, base, _ = agency
    editor = account(api, "Editor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    made = create(api, base + "/webhooks/endpoints", owner, {"provider": "sandbox-ad"})
    listed = api.get(base + "/webhooks/endpoints", headers=editor["headers"])
    print("API as the editor:", listed.status_code, listed.text[:160], flush=True)
    with local_api() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        for n, actor in enumerate((owner, editor)):
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("console", lambda m: print("CONSOLE", m.type, m.text[:240]) if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e: print("PAGEERROR", str(e)[:400]))
            page.on("response", lambda r: print("RESP", r.status, r.url.split("/", 3)[-1][:90]) if "/api/" in r.url else None)
            page.on("requestfailed", lambda r: print("REQFAILED", r.url.split("/", 3)[-1][:90], r.failure))
            page.goto(origin + "/?workspace=" + actor["tenant"] + "#/webhooks")
            login = page.locator("#login-form")
            login.get_by_label("Email").fill(actor["email"])
            secret = login.get_by_label("Mật khẩu")
            secret.fill(actor["password"])
            secret.press("Enter")
            page.wait_for_timeout(7000)
            print(f"ACTOR {n} {actor['email'][:10]} | access={page.evaluate('document.body.dataset.access')} role={page.evaluate('document.body.dataset.role')} "
                  f"screen={page.evaluate('document.body.dataset.screen')} | list={page.locator('#webhook-list').inner_text()[:90]!r} "
                  f"| notice={page.locator('#webhook-notice').inner_text()[:200]!r} | global={page.locator('#notice').inner_text()[:200]!r} "
                  f"| hidden={page.locator('#webhook-desk').evaluate('el => el.hidden')} off={page.locator('#webhook-desk').evaluate('el => el.classList.contains(String.fromCharCode(115,99,114,101,101,110,45,111,102,102))')}",
                  flush=True)
            page.close()
        browser.close()
