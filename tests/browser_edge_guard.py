"""AD-17 in Chromium, through a real TLS proxy: every main screen opens under the strict policy without one violation, the session
is renewed with its secure cookies, a landing preview still runs its own script, and injected code is refused."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
import shutil
import ssl
import subprocess
import threading

import httpx
from playwright.sync_api import expect, sync_playwright
import pytest

from agency_fixtures import account, create
from app import identity_quota
from browser_c3_content_gate import client, local_api  # noqa: F401
from screen_navigation import screen
from test_landing_mobile import page as landing_page

SCREENS = ("overview", "owner", "knowledge", "campaigns", "workforce", "reviews", "support", "support-ops", "commercial", "quotes", "contracts", "billing",
           "influence", "webhooks", "deliverables", "operations", "settings", "account")
WATCH = """window.refused=[];document.addEventListener('securitypolicyviolation',e=>refused.push(
  e.effectiveDirective+' '+e.blockedURI+' '+e.sourceFile+':'+e.lineNumber+' '+e.sample))"""


def certificate(folder):
    found = shutil.which("openssl") or next((str(p) for p in [Path("C:/Program Files/Git/usr/bin/openssl.exe")] if p.exists()), None)
    if not found:
        pytest.skip("openssl is needed for the throwaway certificate of the test proxy")
    config = folder / "openssl.cnf"
    config.write_text("[req]\ndistinguished_name=dn\nprompt=no\n[dn]\nCN=localhost\n", encoding="ascii")
    subprocess.run([found, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-config", str(config),
                    "-keyout", str(folder / "key.pem"), "-out", str(folder / "cert.pem")], check=True, capture_output=True)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(folder / "cert.pem", folder / "key.pem")
    return context


@contextmanager
def tls_proxy(target, context):
    """What the operations document asks of a proxy: it ends TLS and overwrites both forwarding headers with its own values."""
    class Handler(BaseHTTPRequestHandler):
        def relay(self):
            body = self.rfile.read(int(self.headers.get("content-length") or 0))
            headers = [(k, v) for k, v in self.headers.items() if k.lower() not in ("x-real-ip", "x-forwarded-proto", "connection", "accept-encoding")]
            headers += [("X-Real-IP", self.client_address[0]), ("X-Forwarded-Proto", "https")]
            answer = httpx.request(self.command, target + self.path, headers=headers, content=body, trust_env=False, timeout=30)
            self.send_response(answer.status_code)
            for name, value in answer.headers.multi_items():
                if name not in ("transfer-encoding", "connection", "content-length", "date", "server"):
                    self.send_header(name, value)
            self.send_header("Content-Length", str(len(answer.content)))
            self.end_headers()
            self.wfile.write(answer.content)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = relay

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    server.handle_error = lambda *args: None  # Chromium first drops a connection over the unknown certificate
    server.socket = context.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"https://localhost:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_every_main_screen_works_under_the_policy_behind_a_tls_proxy(api, tmp_path, monkeypatch):
    owner = account(api, "XuongGom")
    base = "/api/tenants/" + owner["tenant"]
    customer = create(api, base + "/clients", owner, {"name": "Gốm <img src=x onerror=alert(1)> Bát Tràng"})
    brand = create(api, base + "/brands", owner, {"name": "Men Lam", "client_id": customer["id"]})
    create(api, base + "/campaigns", owner, {"brand_id": brand["id"], "name": "Bộ ấm trà mùa xuân", "objective": "Nhận yêu cầu báo giá", "brief": "Khách mua sỉ cho quán trà."})
    monkeypatch.setattr(identity_quota, "TRUSTED_PROXIES", identity_quota.trusted_proxies("127.0.0.1/32"))
    with local_api() as direct, tls_proxy(direct, certificate(tmp_path)) as origin, sync_playwright() as pw:
        monkeypatch.setenv("AMC_PUBLIC_ORIGIN", origin)
        assert "strict-transport-security" not in httpx.get(direct, trust_env=False).headers
        browser = pw.chromium.launch(executable_path=os.getenv("AMC_BROWSER_EXECUTABLE") or None)
        try:
            for width, height, scheme in ((1440, 900, "light"), (820, 1000, "dark"), (390, 844, "light")):
                context = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, reduced_motion="reduce", ignore_https_errors=True)
                context.add_init_script(WATCH)
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("console", lambda message: errors.append(message.text) if "Content Security Policy" in message.text else None)
                loaded = page.goto(origin + "/")
                assert loaded.headers["strict-transport-security"] == "max-age=31536000"
                form = page.locator("#login-form")
                form.get_by_label("Email").fill(owner["email"])
                form.get_by_label("Mật khẩu").fill(owner["password"])
                form.get_by_label("Mật khẩu").press("Enter")
                for name in SCREENS:
                    screen(page, name)
                    page.wait_for_load_state("networkidle")
                    assert (page.evaluate("refused"), errors) == ([], []), (width, name)
                assert set(SCREENS) == set(page.locator("[data-route]").evaluate_all("items=>items.map(i=>i.dataset.route)"))
                # The business profile is the screen that builds most of its markup from text.
                screen(page, "knowledge")
                page.locator("#knowledge-client").select_option(customer["id"])
                page.locator("#knowledge-brand").select_option(brand["id"])
                for view in ("brand", "claims", "briefs", "company"):
                    page.locator(f'[data-view="{view}"]').click()
                    expect(page.locator(f'[data-view="{view}"]')).to_have_attribute("aria-pressed", "true")
                    if view == "briefs":
                        page.locator("#knowledge-new-brief").get_by_role("button").last.click()
                        expect(page.locator("#knowledge-open-title")).to_be_visible()
                    page.wait_for_load_state("networkidle")
                    assert (page.evaluate("refused"), errors) == ([], []), (width, view)
                # The name of the customer is text on the screen, never markup.
                screen(page, "settings")
                assert page.locator("img[src=x]").count() == 0
                cookies = context.cookies()
                assert len(cookies) == 3 and all(c["secure"] and c["name"].startswith("__Host-") and c["domain"] == "localhost" for c in cookies)
                assert page.evaluate("document.cookie").count("__Host-amc-refresh-") == 0
                assert page.evaluate("""async()=>{const [k,v]=document.cookie.split('; ').map(c=>c.split('=')).find(c=>c[0].startsWith('__Host-amc-csrf-'));
                    return (await fetch('/api/auth/refresh',{method:'POST',headers:{'X-AMC-CSRF':v,'X-AMC-Session':k.slice(16)}})).status}""") == 200
                if width == 390:
                    too_many_renewals(page)
                if width == 1440:
                    previews_and_attacks(page)
                context.close()
        finally:
            browser.close()


def too_many_renewals(page):
    """A person who hits the limit is told how long to wait, not to sign in again: the session is still good."""
    assert page.evaluate("""async()=>{const k=document.cookie.split('; ').map(c=>c.split('=')).find(c=>c[0].startsWith('__Host-amc-csrf-'))[0];
        const all=[];for(let n=0;n<13;n++)all.push((await fetch('/api/auth/refresh',{method:'POST',headers:{'X-AMC-Session':k.slice(16)}})).status);
        return all.at(-1)}""") == 429
    page.evaluate("()=>{const now=Date.now;Date.now=()=>now()+36e5}")
    page.locator("#refresh").click()
    expect(page.locator("#notice")).to_have_text(re.compile(r"Vui lòng thử lại sau \d+ giây\."))  # the desks below say it too


def previews_and_attacks(page):
    page.evaluate("""html=>{const f=document.createElement('iframe');f.id='kept';f.setAttribute('sandbox','allow-scripts allow-forms');
        f.srcdoc=html;document.body.append(f);window.heard=[];addEventListener('message',e=>heard.push(e.data.type))}""", landing_page())
    frame = page.frame_locator("#kept")
    expect(frame.locator("h1")).to_have_text("Kính vừa khuôn mặt")
    # Only the script of the page turns the click into this message.
    frame.locator("form").evaluate("f=>{f.consent&&(f.consent.checked=true);f.requestSubmit()}")
    page.wait_for_function("() => heard.includes('amc-landing-submit/1')")
    assert page.evaluate("refused") == []

    page.evaluate("""()=>{window.hit=[];const s=document.createElement('script');s.append("hit.push('inline')");document.body.append(s);
        const b=document.createElement('button');try{b.setAttribute('onclick',"hit.push('attribute')")}catch{}document.body.append(b);b.click();b.remove();
        const f=document.createElement('iframe');f.setAttribute('sandbox','allow-scripts allow-same-origin');
        f.onload=()=>{window.framed=true};f.srcdoc="<script>parent.hit.push('frame')</scr"+"ipt>";document.body.append(f)}""")
    for markup in ("<img src=x onerror=\"hit.push('image')\">", "<svg onload=\"hit.push('svg')\"></svg>", "<p onclick=\"hit.push('click')\">x</p>",
                   "<a href=\"javascript:hit.push('link')\">x</a>", "<iframe srcdoc='x'></iframe>", "<a href='//evil.example'>x</a>",
                   "<template><img src=x onerror=1></template>",
                   "<IMG SRC=x>", "<p title='a' onclick=1>x</p>", "<a href=\"/&#47;evil.example\">x</a>", "<p title=\"\"onclick=1>x</p>", "<!--<p>", "<script"):
        assert page.evaluate("text=>{try{document.createElement('div').innerHTML=text;return 'taken'}catch(e){return e.name}}", markup) == "TypeError", markup
    assert page.evaluate("()=>{const d=document.createElement('div');d.innerHTML='<select><option value=\"1\">Một</option></select>';return d.textContent}") == "Một"
    assert page.evaluate("()=>{const s=document.createElement('script');try{s.src='https://evil.example/x.js';return 'taken'}catch(e){return e.name}}") == "TypeError"
    page.wait_for_function("() => window.framed && refused.length>=15")
    assert page.evaluate("hit") == []
