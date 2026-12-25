"""AD-16 and AD-17: every sensitive route has a limit, answers carry a strict policy, and nobody but the proxy speaks for the proxy."""

import base64
import hashlib
from pathlib import Path
import re
from uuid import uuid4

from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, SecretStr
import pytest

from agency_fixtures import account, create
from app import identity, identity_quota, production_landing, security
from app import workforce as workforce_module
from app.main import app
from identity_fixtures import invite_member
from test_device_sessions import login, signup
from test_landing_mobile import page as landing_page
from test_onboarding import link_secret
from test_webhooks import PROVIDER, deliver, event
from test_workforce import submit_and_start, workforce  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
T = "/api/tenants/{tenant_id}"
PRODUCTION = T + "/deliverables/{did}/studio/production"
# What makes the route sensitive, and the quota that holds it. A new sensitive route has to be added here on purpose.
SENSITIVE = {
    "POST /api/auth/register": ("mail password public secret", "register"),
    "POST /api/auth/login": ("password public secret", "login"),
    "POST /api/auth/refresh": ("public", "login"),
    "POST /api/auth/logout-cookie": ("public", "login"),
    "POST /api/auth/reauthenticate": ("password secret", "login"),
    "POST /api/auth/request-verification": ("mail", "verification_issue"),
    "POST /api/auth/verify-email": ("secret", "verification_redeem"),
    "POST /api/me/invitation-link": ("secret", "verification_redeem"),
    "POST /api/me/invitation-link/accept": ("secret", "verification_redeem"),
    f"POST {T}/invitations": ("mail", "invitation"),
    f"POST {T}/invitations/{{iid}}/resend": ("mail", "invitation"),
    "POST /api/webhooks/{provider}": ("public", "login"),
    f"POST {PRODUCTION}": ("rendering", "invitation"),
    f"POST {PRODUCTION}/{{pid}}/storyboard-distributions": ("rendering", "invitation"),
    f"POST {T}/workforce/briefs/{{bid}}/run": ("AI work", "invitation"),
    f"POST {T}/campaigns/{{campaign_id}}/engine/plans/{{plan_id}}/runs/{{kind}}": ("AI work", "invitation"),
    f"POST {T}/deliverables/{{did}}/studio/content-handoff/product-guide": ("AI work", "invitation"),
}


def via(peer="203.0.113.9", **kw):
    """The same application, reached from one network address."""
    return TestClient(app, client=(peer, 40000), **kw)


def policy_of(response):
    rows = [row.split() for row in response.headers["content-security-policy"].split(";")]
    assert len({row[0] for row in rows}) == len(rows)
    return {row[0]: row[1:] for row in rows}


def limited(send, allowed, refused=404):
    """`allowed` attempts reach the route, the next one is told when to come back."""
    seen = [send().status_code for _ in range(allowed)]
    assert seen == [refused] * allowed, seen
    last = send()
    assert last.status_code == 429 and 0 < int(last.headers["retry-after"]) <= 300, last.text


def test_the_inventory_lists_every_sensitive_route_with_its_limit():
    from app.edge_guard import inventory
    rows = inventory(app)
    assert [row for row in rows if not row["limits"]] == [], "a sensitive route has no limit"
    assert {row["route"]: (" ".join(row["reasons"]), " ".join(row["limits"])) for row in rows} == SENSITIVE


def test_a_new_sensitive_route_without_a_limit_is_found():
    from app import edge_guard

    class Body(BaseModel):
        token: SecretStr

    class Outer(BaseModel):
        inner: list[Body]

    new = FastAPI()
    signed_in = [Depends(security.current_user)]
    new.post("/public")(lambda: 1)
    new.add_route("/bare", lambda request: None, methods=["PUT"])

    @new.post("/secret", dependencies=signed_in)
    def secret(body: Outer): return 1

    @new.get("/named/{token}", dependencies=signed_in)
    def named(token: str): return 1

    @new.post("/password", dependencies=signed_in)
    def password(value: str): return security.check_password(value, "")

    @new.post("/mail", dependencies=signed_in)
    def mail():
        def later(): return identity.deliver("a", "b")
        return later()

    @new.get("/render", dependencies=signed_in)
    def render():
        from app.production_creative import produce
        return produce({}, {}, {})

    @new.post("/plain", dependencies=signed_in)
    def plain(): return 1

    @new.post("/held", dependencies=[Depends(edge_guard.redeem_limit)])
    def held(body: Body): return 1

    team = APIRouter(prefix="/{tenant_id}", dependencies=[Depends(edge_guard.start_limit)])
    team.post("/mail")(mail)

    @team.post("/work")
    def work(): return workforce_module.queue(None, None, "", "", None)

    new.include_router(team)
    new.post("/unheld", dependencies=signed_in)(work)

    found = {row["route"]: (row["reasons"], row["limits"]) for row in edge_guard.inventory(new)}
    assert found == {"POST /public": (["public"], []), "PUT /bare": (["public"], []), "POST /secret": (["secret"], []), "GET /named/{token}": (["secret"], []), "POST /password": (["password"], []),
                     "POST /mail": (["mail"], []), "GET /render": (["rendering"], []), "POST /held": (["secret"], ["verification_redeem"]),
                     "POST /unheld": (["AI work"], []), "POST /{tenant_id}/work": (["AI work"], ["invitation"]),
                     "POST /{tenant_id}/mail": (["mail"], [])}, "the limit of AI work is no limit for its neighbours"


def test_the_limits_that_were_missing_really_refuse(api):
    _, proof = login(api, signup(api))
    _, other = login(api, signup(api))
    limited(lambda: api.post("/api/auth/refresh", headers=proof | {"X-AMC-CSRF": "wrong"}), 12, 403)
    assert api.post("/api/auth/logout-cookie", headers=proof).status_code == 429
    assert api.post("/api/auth/refresh", headers=other).status_code == 200, "another session keeps its own limit"

    owner, person, stranger = (account(api, name) for name in ("GachMen", "NguoiNhan", "NguoiKhac"))
    base = "/api/tenants/" + owner["tenant"]
    offer = create(api, base + "/invitations", owner, {"email": person["email"], "role": "viewer"})
    link, secret = "/api/me/invitation-link", {"token": link_secret(person["email"], offer["id"])}
    # Verifying the address took one of the ten.
    limited(lambda: api.post(link, headers=person["headers"], json={"token": "x" * 43}), 9)
    assert api.post(link + "/accept", headers=person["headers"], json=secret).status_code == 429
    assert api.post(link, headers=stranger["headers"], json=secret).status_code == 404

    point = create(api, base + "/webhooks/endpoints", owner, {"provider": PROVIDER})
    limited(lambda: deliver(api, event("spend", id="same"), endpoint=point["id"], secret="0" * 64, timestamp=1), 12, 401)
    assert deliver(api, event("spend"), endpoint=point["id"], secret=point["secret"]).status_code == 201


def test_rendering_and_ai_work_are_limited_per_person_and_never_charged_to_a_foreign_tenant(api):
    owner, stranger, colleague = (account(api, name) for name in ("XuongIn", "TiemHoa", "DongNghiep"))
    root = "/api/tenants/" + owner["tenant"]
    invite_member(api, root, owner["headers"], colleague["headers"], email=colleague["email"], role="viewer")
    production = "/deliverables/none/studio/production"
    # Every body is refused as such, so a start or a file never comes into being: 422 means that the limit let the person through.
    paths = [production, production + "/none/storyboard-distributions", "/workforce/briefs/none/run", "/campaigns/none/engine/plans/none/runs/none",
             "/deliverables/none/studio/content-handoff/product-guide"]

    def send(actor, path, tenant=root):
        return api.post(tenant + path, headers=actor["headers"], json={"budget_microusd": -1})

    for other in (stranger, colleague):
        assert [send(other, path).status_code for path in paths] == [404] * 5
    assert [send(owner, path).status_code for path in paths] == [422] * 5
    # One of the forty was the invitation.
    limited(lambda: send(owner, paths[0]), 34, 422)
    assert [send(owner, path).status_code for path in paths] == [429] * 5
    assert api.get(root + "/workforce/briefs", headers=owner["headers"]).status_code == 200, "reading is not work"
    assert send(stranger, paths[0], "/api/tenants/" + stranger["tenant"]).status_code == 422


def test_ai_work_starts_once_for_one_brief(api, workforce):  # noqa: F811
    owner, _, _, _, root, _, _, brief = workforce
    first = submit_and_start(api, workforce)
    assert submit_and_start(api, workforce) == first
    again = api.post(f"{root}/briefs/{brief['id']}/run", headers=owner["headers"], json={"budget_microusd": 5})
    assert again.status_code == 409, "a larger budget is not a second start"
    assert [run["id"] for run in api.get(root + "/runs", headers=owner["headers"]).json()] == [first]


def test_every_answer_carries_the_policy(client, monkeypatch):
    def broken():
        raise RuntimeError("synthetic")

    monkeypatch.setitem(app.dependency_overrides, security.current_user, broken)
    with via(raise_server_exceptions=False) as web:
        answers = {200: web.get("/"), 404: web.get("/static/none.js"), 422: web.post("/api/auth/login", json={}), 500: web.get("/api/me")}
        script = web.get("/static/app.js")
    assert script.headers["content-type"].startswith("text/javascript")
    for status, answer in [*answers.items(), (200, script)]:
        assert answer.status_code == status, answer.text
        rules = policy_of(answer)
        assert rules["default-src"] == rules["object-src"] == rules["base-uri"] == rules["frame-ancestors"] == ["'none'"]
        assert rules["script-src"][0] == "'self'" and all(re.fullmatch(r"'sha256-[\w+/]{43}='", item) for item in rules["script-src"][1:])
        assert rules["connect-src"] == ["'self'"] and rules["require-trusted-types-for"] == ["'script'"]
        assert answer.headers["x-content-type-options"] == "nosniff" and answer.headers["x-frame-options"] == "DENY"
        assert {"camera=()", "microphone=()", "geolocation=()"} <= set(answer.headers["permissions-policy"].split(", "))
        assert "strict-transport-security" not in answer.headers


def test_the_page_itself_needs_nothing_the_policy_refuses():
    html = (ROOT / "app/static/index.html").read_text(encoding="utf-8")
    assert not re.search(r"<script(?![^>]*\ssrc=\"/static/)", html) and not re.search(r"\son[a-z]+\s*=|\sstyle\s*=|javascript:", html)
    assert html.index("trusted-html.js") < html.index("app.js")


def test_every_template_of_the_screens_passes_the_markup_gate():
    """The browser refuses the whole template when one tag or attribute is not on the list, and the screen stays empty."""
    static = ROOT / "app/static"
    plain = set("".join(re.findall(r"PLAIN = new Set\(\((.*?)\)\.split", (static / "trusted-html.js").read_text(encoding="utf-8"), re.S)).replace("'", " ").replace("+", " ").split())
    assert {"div", "option"} <= plain and not plain & {"script", "iframe", "img", "svg", "style", "template", "link", "base", "object", "embed"}
    for path in sorted(static.glob("*.js")):
        if path.name != "trusted-html.js":
            source = path.read_text(encoding="utf-8")
            assert set(re.findall(r"<([a-z][a-z0-9]*)[ >]", source)) <= plain, path.name
            assert not re.search(r"<[a-z][^<>]*\s(?:on[a-z]+|style|src[a-z]*)=", source), path.name


def test_the_scripts_of_the_landing_previews_are_the_only_inline_ones():
    from app.edge_guard import LANDING_SCRIPTS
    contract = {"fields": [], "locale": "vi-VN", "digest": "0" * 64, "consent": {"label": "Đồng ý"}, "action": "appointment",
                "qualification": {"minimum_order_quantities": [], "accept_inquiries": False}}
    texts = {key: "Mẫu" for key in ("headline", "value_proposition", "benefit", "commercial_terms", "call_to_action")}
    plan = {"product_id": "p", "buyer_action": "appointment", "selling_unit": "visit", "intake_contract": contract}
    pages = [landing_page(), landing_page("quick")]
    for layout in (None, "project"):
        _, files = production_landing.produce({"copy": texts, "seo": {"page_title": "a", "meta_description": "b"}}, plan, {"locale": "vi-VN"}, layout=layout)
        pages.append(files["landing.html"][1].decode())
    for html in pages:
        [script] = re.findall(r"<script>(.*?)</script>", html, re.S)
        assert base64.b64encode(hashlib.sha256(script.encode()).digest()).decode() in LANDING_SCRIPTS


def test_the_api_reference_keeps_its_own_narrow_policy(client):
    for path in ("/docs", "/redoc"):
        answer = client.get(path)
        rules = policy_of(answer)
        assert "'unsafe-inline'" not in rules["script-src"] and "'self'" not in rules["script-src"]
        for script in re.findall(r"<script>(.*?)</script>", answer.text, re.S):
            assert f"'sha256-{base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()}'" in rules["script-src"]
        for source in re.findall(r'<script src="([^"]+)"', answer.text):
            assert source in rules["script-src"]
    assert policy_of(client.get("/docs/none"))["script-src"][0] == "'self'"


def test_only_the_configured_proxy_can_say_that_the_visitor_uses_tls(client, monkeypatch):
    monkeypatch.setattr(identity_quota, "TRUSTED_PROXIES", identity_quota.trusted_proxies("192.0.2.80/32"))

    def hsts(peer, headers=(), base="http://testserver"):
        return via(peer, base_url=base).get("/api/health", headers=list(headers)).headers.get("strict-transport-security")

    forged = [("x-forwarded-proto", "https"), ("x-forwarded-ssl", "on"), ("forwarded", "proto=https")]
    assert hsts("203.0.113.9", forged) is None and hsts("192.0.2.80") is None
    assert hsts("192.0.2.80", forged[:1]) == "max-age=31536000" == hsts("203.0.113.9", base="https://testserver")
    for doubled in ([("x-forwarded-proto", "https")] * 2, [("x-forwarded-proto", "https, http")], [("x-forwarded-proto", "http")]):
        assert hsts("192.0.2.80", doubled) is None


def test_a_forged_address_gives_no_new_attempts_and_the_proxy_separates_visitors(client, monkeypatch):
    monkeypatch.setattr(identity_quota, "TRUSTED_PROXIES", identity_quota.trusted_proxies("192.0.2.80/32"))
    body = {"email": f"{uuid4().hex}@example.com", "password": "wrong"}

    def attempt(peer, visitor):
        headers = {"X-Real-IP": visitor, "X-Forwarded-For": visitor, "Forwarded": "for=" + visitor}
        return via(peer).post("/api/auth/login", json=body, headers=headers).status_code

    assert [attempt("203.0.113.9", f"198.51.100.{n}") for n in range(13)] == [401] * 12 + [429]
    assert [attempt("192.0.2.80", "198.51.100.7") for _ in range(13)] == [401] * 12 + [429]
    assert attempt("192.0.2.80", "198.51.100.8") == 401


def test_a_visitor_behind_a_proxy_on_the_same_computer_is_not_the_local_dispatcher(client, monkeypatch):
    """The dispatcher is known by its loopback address, and a proxy on that computer lends this address to everybody."""
    owner = account(client, "TiemBanh")
    base = "/api/tenants/" + owner["tenant"]
    customer = create(client, base + "/clients", owner, {"name": "Bánh Mì Sáng"})
    brand = create(client, base + "/brands", owner, {"name": "Lò Than", "client_id": customer["id"]})
    campaign = create(client, base + "/campaigns", owner, {"brand_id": brand["id"], "name": "Khai trương", "objective": "Nhận đơn đặt", "brief": "Khách quanh phố."})
    monkeypatch.setenv("AMC_SANDBOX_DISPATCH_KEY", "k" * 40)

    def ready(**headers):
        answer = via("127.0.0.1").get(f"{base}/campaigns/{campaign['id']}/sandbox/dispatch-ready",
                                      headers=owner["headers"] | {"X-AMC-Sandbox-Dispatch": "k" * 40} | headers)
        return answer.status_code

    for proxies in ("", "127.0.0.1/32"):
        monkeypatch.setattr(identity_quota, "TRUSTED_PROXIES", identity_quota.trusted_proxies(proxies))
        assert ready() == 200
        for name, value in (("X-Real-IP", "203.0.113.9"), ("X-Real-IP", "127.0.0.1"), ("X-Forwarded-For", "127.0.0.1"),
                            ("X-Forwarded-Proto", "https"), ("Forwarded", "for=127.0.0.1")):
            assert ready(**{name: value}) == 404, (proxies, name)


def test_a_proxy_list_that_trusts_the_whole_internet_stops_the_start(monkeypatch):
    from app.edge_guard import install
    for wide in ("0.0.0.0/0", "127.0.0.1, ::/0", "0.0.0.0/1, 128.0.0.0/1"):
        monkeypatch.setattr(identity_quota, "TRUSTED_PROXIES", identity_quota.trusted_proxies(wide))
        with pytest.raises(RuntimeError, match="AMC_IDENTITY_TRUSTED_PROXIES"):
            install(FastAPI())


def test_the_session_cookies_are_safe_behind_a_tls_proxy(client, monkeypatch):
    """The proxy ends TLS and speaks plain HTTP to the application, so the application must not judge by its own scheme."""
    monkeypatch.setattr(identity_quota, "TRUSTED_PROXIES", identity_quota.trusted_proxies("192.0.2.80/32"))
    monkeypatch.setenv("AMC_PUBLIC_ORIGIN", "https://amc.example.test")
    proxy = via("192.0.2.80", headers={"Host": "amc.example.test", "X-Forwarded-Proto": "https", "X-Real-IP": "198.51.100.7"})
    body = signup(proxy)
    answer = proxy.post("/api/auth/login", json=body)
    cookies = answer.headers.get_list("set-cookie")
    assert len(cookies) == 3
    for cookie in cookies:
        name, *terms = [part.strip().lower() for part in cookie.split(";")]
        assert name.startswith("__host-") and {"secure", "path=/", "samesite=lax"} <= set(terms) and not any(t.startswith("domain") for t in terms)
        assert ("httponly" in terms) == name.startswith("__host-amc-refresh-")
    _, proof = login(proxy, body)
    for origin in ("http://amc.example.test", "https://evil.example"):
        refused = proxy.post("/api/auth/refresh", headers=proof | {"Origin": origin, "X-Forwarded-Host": "evil.example"})
        assert refused.status_code == 403 and "set-cookie" not in refused.headers
    renewed = proxy.post("/api/auth/refresh", headers=proof | {"Origin": "https://amc.example.test"})
    assert renewed.status_code == 200 and "; Secure" in renewed.headers["set-cookie"] and "HttpOnly" in renewed.headers["set-cookie"]


def test_every_launcher_leaves_the_forwarding_headers_to_the_application():
    for name in ("Dockerfile", "README.md", "scripts/start_local.py"):
        text = (ROOT / name).read_text(encoding="utf-8")
        lines = [line for line in text.splitlines() if "app.main:app" in line]
        assert lines and all("--no-proxy-headers" in line or "proxy_headers=False" in line for line in lines), name
    assert "AMC_IDENTITY_TRUSTED_PROXIES" in (ROOT / "compose.yaml").read_text(encoding="utf-8")
