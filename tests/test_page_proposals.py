"""WF-11. Independent review on a pasted sample. No real site or CMS."""
import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from threading import Event
from datetime import datetime, timezone
from uuid import uuid4

import psycopg
import pytest
from sqlalchemy import event, text
from sqlalchemy.orm import Session

from agency_fixtures import account
from app.knowledge_store import Store
from identity_fixtures import invite_member
from knowledge_fixtures import accepted, call
from test_marketing_catalog import paths
from test_page_structured_data import BODY, graph, offer, page, shop as page_shop

from test_verified_identity import wait_for_lock

shop = page_shop

URL = "https://shop.example/tiles"
WHITE, GREY = "/tiles?sku=TILE-W", "/tiles?sku=TILE-G"


def sample(*, swapped=False, price=260000, **terms):
    def configure(g, b):
        offer(g).update(url=GREY if swapped else WHITE)
        offer(g, 1).update(url=WHITE if swapped else GREY, price=price, **terms)
    body = BODY.replace("<td>TILE-W", f'<td><a href="{WHITE}">TILE-W</a>').replace("<td>TILE-G", f'<td><a href="{GREY}">TILE-G</a>')
    return page(graph(configure), body=body)


def post(api, who, path, **body):
    return api.post(path, headers=who["headers"], json=body)


def member(api, owner, role):
    other = account(api, "Page" + role)
    invite_member(api, "/api/tenants/" + owner["tenant"], owner["headers"], other["headers"], email=other["email"], role=role)
    return other


def correction(**terms):
    return dict(key=uuid4().hex, html=sample(price=245000, **terms), page_url=URL,
                changes=[{"sku": "TILE-G", "field": "price", "value": "260000"}])


def review(proposal, body, decision="approve"):
    return dict(key=uuid4().hex, expected_digest=proposal["digest"], html=body["html"], page_url=body["page_url"], decision=decision)


def test_variant_urls_are_compared_to_visible_links_and_never_fetched(api, shop):
    owner, root = shop
    check = root + "/page-check"
    html = sample(swapped=True)
    assert accepted(post(api, owner, check, html=html))["verdict"] == "match"
    data = accepted(post(api, owner, check, html=html, page_url=URL))
    assert data["verdict"] == "mismatch"
    assert {(r["sku"], r["field"]) for r in data["mismatches"]} == {("TILE-W", "url"), ("TILE-G", "url")}
    good = accepted(post(api, owner, check, html=sample(), page_url=URL))
    assert good["verdict"] == "match"
    white = next(i for i in good["products"] if i["sku"] == "TILE-W")
    assert white["url_check"]["status"] == "match" and white["url_check"]["page"] == [URL + "?sku=TILE-W"]
    for unsafe in ("https://person:secret@shop.example", URL + "?token=secret", "file:///secret", "/relative", URL + "#secret"):
        reply = post(api, owner, check, html=html, page_url=unsafe)
        assert reply.status_code == 422 and "secret" not in reply.text
    for unsafe in ("//other.example/secret", "?token=secret", "javascript:secret()"):
        data = post(api, owner, check, html=sample().replace(WHITE, unsafe), page_url=URL)
        assert accepted(data)["verdict"] == "mismatch" and "secret" not in data.text


def test_url_bound_correction_needs_independent_review_of_the_same_page(api, shop):
    owner, root = shop
    editor = member(api, owner, "editor")
    path = root + "/page-proposals"
    body = correction()
    proposal = accepted(post(api, editor, path, **body))
    assert proposal == accepted(post(api, editor, path, **body))
    assert proposal["page_url"] == URL and proposal["page_sha256"] == hashlib.sha256(body["html"].encode()).hexdigest()
    assert proposal["changes"] == body["changes"] and proposal["after"]["verdict"] == "match"
    assert proposal["before"]["mismatches"] == [dict(sku="TILE-G", field="price", problem="differs", page=["260000"], structured_data=["245000"])]
    assert next(f for f in proposal["after"]["families"] if f["sku"] == "BATH")["components"] == ["MIRROR", "TILE-W"]
    assert post(api, editor, path, **(body | {"page_url": URL + "/other"})).status_code == 409
    detail = path + "/" + proposal["id"]
    url = detail + "/review"
    decision = review(proposal, body)
    for changed in (dict(expected_digest="0" * 64), dict(html=body["html"] + " "), dict(page_url=URL + "/other")):
        assert post(api, owner, url, **(decision | changed)).status_code == 409
    receipt = accepted(post(api, owner, url, **decision))
    assert receipt["decision"] == "approve" and receipt["digest"] == proposal["digest"]
    assert accepted(post(api, owner, url, **decision)) == receipt
    for changed in (dict(key=uuid4().hex), dict(decision="reject")):
        assert post(api, owner, url, **(decision | changed)).status_code == 409
    read = api.get(detail, headers=editor["headers"])
    assert accepted(read) == {"proposal": proposal, "review": receipt}
    assert "no-store" in read.headers["cache-control"]
    assert "<html" not in read.text and "doctype" not in read.text


def test_only_scoped_staff_can_review_and_a_decision_is_final(api, shop):
    owner, root = shop
    path = root + "/page-proposals"
    body = correction()
    viewer, editor, admin = (member(api, owner, role) for role in ("viewer", "editor", "admin"))
    assert post(api, viewer, path, **body).status_code in (403, 404)
    proposal = accepted(post(api, owner, path, **body))
    detail = path + "/" + proposal["id"]
    other, _ = paths(api, owner)
    assert api.get(detail.replace(root, other), headers=owner["headers"]).status_code == 404
    assert api.get(detail, headers=account(api, "Outsider")["headers"]).status_code == 404
    for who in (editor, owner):
        assert post(api, who, detail + "/review", **review(proposal, body)).status_code == 403
    receipt = accepted(post(api, admin, detail + "/review", **review(proposal, body, "reject")))
    assert receipt["decision"] == "reject"
    assert post(api, admin, detail + "/review", **review(proposal, body)).status_code == 409


def test_an_expired_price_or_withdrawn_master_blocks_approval(api, shop, monkeypatch):
    owner, root = shop
    editor = member(api, owner, "editor")
    path = root + "/page-proposals"
    year = 2027
    monkeypatch.setattr(Store, "now", lambda self: datetime(year, 1, 1, tzinfo=timezone.utc))
    body = correction(priceValidUntil="2027-06-01")
    before = accepted(post(api, editor, path, **body))
    url = path + "/" + before["id"] + "/review"
    year = 2028
    assert post(api, owner, url, **review(before, body)).status_code == 409
    year = 2027
    grey = before["masters"]["TILE-G"]
    accepted(call(api, owner, root.removesuffix("/catalog") + "/knowledge", "/revisions/" + grey["id"] + "/events",
                  state="withdrawn", expected_digest=grey["digest"], expected_sequence=grey["sequence"], reason="Retire grey tile"))
    assert post(api, owner, url, **review(before, body)).status_code == 409


def test_corrections_must_fix_every_difference_without_guessing_urls_or_terms(api, shop):
    owner, root = shop
    path = root + "/page-proposals"
    body = correction()
    bad = [dict(html=sample()), dict(html=body["html"].replace(f'<a href="{GREY}">TILE-G</a>', "TILE-G")),
           dict(html=correction(priceValidUntil="2020-01-01")["html"]), dict(changes=body["changes"] * 2)]
    for change in (dict(value="999"), dict(field="validForMemberTier"), dict(sku="TILE-W")):
        bad.append(dict(changes=[body["changes"][0] | change]))
    for changes in bad:
        assert post(api, owner, path, **(body | changes)).status_code == 422
    fixes = [{"sku": sku, "field": "url", "value": URL + "?sku=" + sku} for sku in ("TILE-W", "TILE-G")]
    corrected = accepted(post(api, owner, path, **(body | dict(html=sample(swapped=True), changes=fixes))))
    assert corrected["after"]["verdict"] == "match"


def test_relative_variant_links_use_the_same_origin_base_and_ignore_hidden_choices(api, shop):
    owner, root = shop
    path = root + "/page-check"
    base = '<base href="/products/">'
    html = sample().replace("<head>", "<head>" + base).replace(GREY, "/products/grey?sku=TILE-G")
    anchor = '<a href="/products/grey?sku=TILE-G">TILE-G</a>'
    choice = '<a href="grey?sku=TILE-G">TILE-G</a>'
    html = html.replace(anchor, choice + '<a hidden href="/old-grey">TILE-G</a>')
    report = accepted(post(api, owner, path, html=html, page_url="https://SHOP.example:443/tiles"))
    assert report["page_url"] == URL and report["verdict"] == "match"
    grey = next(p for p in report["products"] if p["sku"] == "TILE-G")
    assert grey["url_check"]["page"] == grey["url_check"]["structured_data"] == ["https://shop.example/products/grey?sku=TILE-G"]
    assert grey["url_check"]["status"] == "match"
    assert report["url_evidence_sha256"] == accepted(post(api, owner, path, html=html, page_url=URL))["url_evidence_sha256"]
    for conflicting in (html.replace(base, base + '<base href="/other/">'),
                        html.replace(base, '<base href="https://elsewhere.example/">'),
                        html.replace(choice, '<a href="grey?sku=TILE-G" href="/other">TILE-G</a>')):
        assert post(api, owner, path, html=conflicting, page_url=URL).status_code == 422


def test_empty_sku_anchor_cannot_authorize_a_price_correction(api, shop):
    owner, root = shop
    body = correction()
    anchor = f'<a href="{GREY}">TILE-G</a>'
    # The SKU text is visible outside the link. Its only linked label is hidden.
    empty = f'<a data-sku="TILE-G" href="{GREY}"><span hidden>TILE-G</span></a>TILE-G'
    body["html"] = body["html"].replace(anchor, empty)
    report = accepted(post(api, owner, root + "/page-check", html=body["html"], page_url=URL))
    grey = next(p for p in report["products"] if p["sku"] == "TILE-G")
    assert grey["url_check"]["page"] == [] and grey["url_check"]["status"] != "match"
    assert post(api, owner, root + "/page-proposals", **body).status_code == 422


def test_an_ambiguous_or_conditional_price_is_not_a_public_correction(api, shop):
    owner, root = shop
    path = root + "/page-proposals"
    for extra in ({"validForMemberTier": {"name": "Gold"}}, {"priceType": "https://shop.example/?token=secret"}):
        rejected = post(api, owner, path, **correction(priceSpecification={"price": 260000, **extra}))
        assert rejected.status_code == 422 and "secret" not in rejected.text
    body = correction()
    another = page({"@type": ["Product"], "sku": "TILE-G", "offers": {"@type": "Offer", "price": 260000, "priceCurrency": "VND"}}, body="")
    html = body["html"].replace("</head>", another[another.index("<script"):another.index("</head>")] + "</head>")
    assert post(api, owner, path, **(body | {"html": html})).status_code == 422
    # A lone variant cannot establish which product the proposed correction belongs to.
    data = graph()["@graph"][0]["hasVariant"][1]
    data["offers"].update(price="245000", url=GREY)
    html = page(data, body=f'<h1>Gạch men xám</h1><a href="{GREY}">TILE-G</a><p>260.000 đ</p><p>Hết hàng</p>')
    assert post(api, owner, path, **(body | {"html": html})).status_code == 422


def test_review_can_fix_a_unit_but_cannot_change_visible_content(api, shop):
    owner, root = shop
    path = root + "/page-proposals"
    body = correction() | dict(html=sample().replace('"unitCode": "MTK"', '"unitCode": "BX"'),
                               changes=[{"sku": "TILE-W", "field": "unitCode", "value": "MTK"}])
    result = accepted(post(api, owner, path, **body))
    mismatch, = result["before"]["mismatches"]
    assert mismatch["page"] == ["m²"] and mismatch["structured_data"] == ["box"]
    assert result["after"]["products"][0]["structured_data"]["unit"] == ["m²"]
    admin = member(api, owner, "admin")
    check = path + "/" + result["id"] + "/review"
    decision = review(result, body)
    assert post(api, admin, check, **(decision | {"html": sample()})).status_code == 409
    assert accepted(post(api, admin, check, **decision))["decision"] == "approve"


def test_tier_and_currency_and_quantity_errors_remain_visible(api, shop):
    owner, root = shop
    for quantity in ([{"value": 1, "unitCode": "MTK"}, "bad"], {"value": 2}):
        def change(g, b):
            offer(g)["priceSpecification"]["referenceQuantity"] = quantity
        report = accepted(post(api, owner, root + "/page-check", html=page(graph(change))))
        assert any(m["problem"] == "unreadable" for m in report["mismatches"])
    body = correction(priceCurrency="USD")
    body["changes"].append(dict(sku="TILE-G", field="priceCurrency", value="VND"))
    assert accepted(post(api, owner, root + "/page-proposals", **body))["after"]["verdict"] == "match"


def test_shared_selector_and_conflicting_product_url_cannot_prove_variant_choice(api, shop):
    owner, root = shop
    check = root + "/page-check"
    shared = sample().replace(WHITE, "/tiles").replace(GREY, "/tiles")
    report = accepted(post(api, owner, check, html=shared, page_url=URL))
    assert {(r["sku"], r["problem"]) for r in report["mismatches"]} == {("TILE-G", "ambiguous"), ("TILE-W", "ambiguous")}
    html = sample().replace('"sku": "TILE-W"', '"sku": "TILE-W", "url": "/other"')
    report = accepted(post(api, owner, check, html=html, page_url=URL))
    assert [(r["sku"], r["problem"]) for r in report["mismatches"]] == [("TILE-W", "ambiguous")]


@pytest.mark.parametrize("api", ["postgres"], indirect=True)
def test_only_one_reviewer_can_decide_a_pending_proposal(api, shop):
    """Hold approval before commit and observe the competing rejection waiting on PostgreSQL."""
    owner, root = shop
    editor, admin = member(api, owner, "editor"), member(api, owner, "admin")
    body = correction()
    proposal = accepted(post(api, editor, root + "/page-proposals", **body))
    detail = root + "/page-proposals/" + proposal["id"]
    entered, release = Queue(), Event()

    def hold(session):
        if not release.is_set():
            session.flush()
            entered.put(session.connection().scalar(text("select pg_backend_pid()")))
            assert release.wait(timeout=12)

    with psycopg.connect(os.environ["AMC_MIGRATION_DSN"], autocommit=True) as observer, ThreadPoolExecutor(2) as pool:
        event.listen(Session, "before_commit", hold)
        try:
            first = pool.submit(post, api, owner, detail + "/review", **review(proposal, body))
            locker = entered.get(timeout=6)
            second = pool.submit(post, api, admin, detail + "/review", **review(proposal, body, "reject"))
            wait_for_lock(observer, locker)
        finally:
            release.set()
            try:
                first.result(timeout=10)
            finally:
                event.remove(Session, "before_commit", hold)
    receipt = accepted(first.result())
    assert receipt["decision"] == "approve" and second.result().status_code == 409
    assert accepted(api.get(detail, headers=editor["headers"]))["review"] == receipt


def test_invisible_text_does_not_prove_a_variant_link(api, shop):
    owner, root = shop
    body = correction()
    old = f'<a href="{GREY}">TILE-G</a>'
    empty = f'<a data-sku="TILE-G" href="{GREY}"><span>&#8203;</span></a>TILE-G'
    body["html"] = body["html"].replace(old, empty)
    report = accepted(post(api, owner, root + "/page-check", html=body["html"], page_url=URL))
    grey = next(i for i in report["products"] if i["sku"] == "TILE-G")
    assert grey["url_check"]["status"] == "unknown"
    assert post(api, owner, root + "/page-proposals", **body).status_code == 422


def test_a_bare_dollar_sign_cannot_prove_a_currency_for_review(api, shop):
    owner, root = shop
    body = correction(priceCurrency="CAD")
    body["html"] = body["html"].replace("260.000 đ", "$260000")
    assert post(api, owner, root + "/page-proposals", **body).status_code == 422
    for currency in ("USD", "CAD"):
        html = sample(priceCurrency=currency).replace("260.000 đ", "$260000")
        report = accepted(post(api, owner, root + "/page-check", html=html, page_url=URL))
        assert any(r["field"] == "currency" and r["page"] == ["$"] for r in report["mismatches"])
    body["html"] = body["html"].replace("$260000", "C$260000")
    assert accepted(post(api, owner, root + "/page-proposals", **body))["after"]["verdict"] == "match"
