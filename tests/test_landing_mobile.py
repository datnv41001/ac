"""MKT-12: the call to action of the really rendered page on a phone, the errors of its form, the consent and the recorded event."""

from base64 import b64decode
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from agency_fixtures import account, create
from app import c3_assets, landing_mobile, production_landing
from app.models import Deliverable, Membership
from app.workforce_models import WorkforceRun
from campaign_planner_fixtures import CASES, facts
from knowledge_fixtures import accepted
from test_channel_editions import commission, lifecycle, pool, sqlite_channel, workforce  # noqa: F401
from test_claim_desk import reader
from test_registry import PG
from test_studio_postgres import agency_draft

BRIEFS = json.loads((Path(__file__).parent / "evaluation/department/briefs-v1.json").read_text(encoding="utf8"))["cases"]
SELECTED = {"quantity": 3, "box_count": 3, "destination": "north", "site": "north", "preferred_time": "7", "need_date": "7",
            "receiving_shift": "evening"}
CTA = "Đặt lịch đo kính"
HIDE = "@media(max-width:480px){header a{display:none}}"


def statuses(report):
    return {row["id"]: row["status"] for row in report["checks"]}


def walk(api, base, doc, owner, buyer, other, stranger, plan, action, monkeypatch, demote):
    """Prepare a page, read its phone check, repair the page, approve it, then use its form with and without errors."""
    url = doc + "/studio/production"
    view = accepted(api.get(doc + "/studio", headers=owner["headers"]))
    reviewer, editor = reader(api, owner, "admin"), reader(api, owner, "editor")

    def prepare(version, kind="landing", groups=("copy", "seo"), **options):
        body = {"kind": kind, "expected_revision": view["revision"], "expected_plan_digest": plan["digest"],
                "expected_groups": {g: view["asset_digests"][g] for g in groups}, "expected_version": version}
        item = accepted(api.post(url, headers=owner["headers"], json=body | options))
        return item, url + "/" + item["id"]

    def check(path, actor=owner):
        return api.get(path + "/mobile-check", headers=actor["headers"])

    with monkeypatch.context() as patch:
        patch.setattr(production_landing, "CSS", production_landing.CSS + HIDE)
        broken, broken_path = prepare(0)
    seen = accepted(check(broken_path))
    assert seen["result"] == "fail" and statuses(seen)["shown"] == "fail"
    data = b64decode(accepted(api.get(broken_path + "/files/landing.html", headers=owner["headers"]))["base64"])
    repaired = landing_mobile.inspect(data.replace(HIDE.encode(), b""), broken["master"]["sections"]["call_to_action"])
    assert repaired["result"] == "pass" and repaired["action"]["element"] == "a"
    # A long landing layout puts the page text before its form, so its header leads there.
    long, long_path = prepare(1, landing_layout="project")
    seen = accepted(check(long_path))
    assert (seen["result"], statuses(seen)["first"], seen["action"]["target"], seen["before_action"]["sections"]) == ("pass", "pass", "#request", 0)
    # The same page without that link, as it was stored before: the reviewer is told, the page is not called broken.
    label = long["master"]["sections"]["call_to_action"]
    data = b64decode(accepted(api.get(long_path + "/files/landing.html", headers=owner["headers"]))["base64"]).decode()
    earlier = data.replace(f'<a href="#request">{escape(label)}</a>', "")
    seen = landing_mobile.inspect(earlier.encode(), label)
    assert earlier != data and seen["result"] == "review" and statuses(seen)["first"] == "review" and seen["before_action"]["sections"] == 2

    item, path = prepare(2, landing_layout="quick")
    seen = accepted(check(path))
    assert seen["result"] == "pass" and set(statuses(seen).values()) == {"pass"}, seen
    assert seen["action"]["label"] == item["master"]["sections"]["call_to_action"] and seen["action"]["element"] == "button"
    assert min(seen["action"]["width_px"], seen["action"]["height_px"]) >= 44 and seen["width_px"] == 390
    data = b64decode(accepted(api.get(path + "/files/landing.html", headers=owner["headers"]))["base64"])
    assert (seen["package_id"], seen["package_digest"], seen["studio_revision"]) == (item["id"], item["digest"], view["revision"])
    assert seen["file_digest"] == sha256(data).hexdigest() == item["files"]["landing.html"]["sha256"]
    assert accepted(check(path)) == seen
    assert {check(path, actor).status_code for actor in (buyer, other, editor, stranger)} == {404}
    crossed = path.replace("/tenants/" + owner["tenant"], "/tenants/" + stranger["tenant"])
    assert crossed != path and check(crossed, stranger).status_code == 404
    assert check(url + "/" + "0" * 36).status_code == 404
    assert check(prepare(0, "creative", ("copy", "creative_brief"))[1]).status_code == 404

    verdict = {"expected_digest": item["digest"], "note": "Đã xem nút hành động trên điện thoại và biểu mẫu."}
    assert api.post(path + "/visits", headers=owner["headers"], json={"request_id": uuid4().hex}).status_code == 409
    accepted(api.post(path + "/approve", headers=reviewer["headers"], json=verdict))
    assert accepted(check(path, reviewer)) == seen

    visit = accepted(api.post(path + "/visits", headers=owner["headers"], json={"request_id": uuid4().hex}))
    contract = item["master"]["intake_contract"]
    answers = {field["id"]: SELECTED[field["id"]] for field in contract["fields"]}
    form = {"request_id": uuid4().hex, "visit_id": visit["entity_id"], "contract_digest": contract["digest"], "consent": True, "answers": answers}

    def submit(**changes):
        return api.post(path + "/submissions", headers=owner["headers"], json=form | changes)

    required = next(field["id"] for field in contract["fields"] if field["required"])
    missed, refused = submit(answers={k: v for k, v in answers.items() if k != required}), submit(consent=False)
    assert missed.status_code == 422 and "every required answer" in missed.json()["detail"]
    assert refused.status_code == 422 and "Consent is required" in refused.json()["detail"]
    assert submit(contract_digest="0" * 64).status_code == 412
    sandbox = base + "/campaigns/" + plan["campaign_id"] + "/sandbox"
    assert accepted(api.get(sandbox, headers=owner["headers"]))["intake_measurement"]["valid_submissions"] == 0
    event = accepted(submit())
    assert event["kind"] == action and event["value"]["landing_digest"] == item["digest"]
    assert event["value"]["intake"]["consent"] == {"purpose": contract["consent"]["purpose"], "granted": True}
    assert accepted(submit())["id"] == event["id"]
    assert accepted(api.get(sandbox, headers=owner["headers"]))["intake_measurement"]["valid_submissions"] == 1
    demote(reviewer)
    assert check(path, reviewer).status_code == 404
    return path


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
@pytest.mark.parametrize("case", [CASES[0], BRIEFS[1]], ids=lambda c: c["id"])
def test_the_phone_check_precedes_the_approval_and_the_form_keeps_its_errors_consent_and_event(api, workforce, monkeypatch, case):  # noqa: F811
    doc, snap, plan, editor, other, _ = sqlite_channel(api, workforce, monkeypatch, case)
    owner, buyer, bob, base, _, scope, engine, _ = workforce
    stranger = account(api, "Stranger")

    def remove(actor):
        with Session(engine) as db:
            db.delete(db.get(Membership, (scope.tenant, actor["id"])))
            db.commit()

    def inspect(*_):
        path = walk(api, base, doc, owner, buyer, other, stranger, plan, case["buyer_action"], monkeypatch, remove)
        # The page is not reachable through a document of another customer, nor through another document of the same campaign.
        client = next(c["id"] for c in accepted(api.get(base + "/clients", headers=owner["headers"])) if c["id"] != scope.client)
        brand = create(api, base + "/brands", owner, {"client_id": client, "name": "Second brand", "product_truth": "Glass"})
        campaign = create(api, base + "/campaigns", owner, {"brand_id": brand["id"], "name": "Second", "brief": "Second launch", "objective": "Reach"})
        for client_id, brand_id, campaign_id, recipient in ((client, brand["id"], campaign["id"], bob), (scope.client, scope.brand, scope.campaign, buyer)):
            brief = create(api, base + "/workforce/briefs", owner, {"campaign_id": campaign_id, "recipient_id": recipient["id"], "title": "Second kit"})
            with Session(engine) as db:
                mine = db.query(WorkforceRun).filter_by(deliverable_id=doc.rsplit("/", 1)[1]).one()
                second = Deliverable(tenant_id=scope.tenant, campaign_id=campaign_id, title="Second", content={"client_preview": "Second"}, created_by=editor["id"])
                db.add(second)
                db.flush()
                db.add(WorkforceRun(tenant_id=scope.tenant, client_id=client_id, brand_id=brand_id, campaign_id=campaign_id, brief_id=brief["id"],
                                    deliverable_id=second.id, plan=[], budget_microusd=0, state="awaiting_qa", knowledge=mine.knowledge))
                sibling = base + "/deliverables/" + second.id
                db.commit()
            assert accepted(api.get(sibling + "/studio/production", headers=owner["headers"])) == []
            assert api.get(sibling + path.removeprefix(doc) + "/mobile-check", headers=owner["headers"]).status_code == 404

    lifecycle(api, base, owner, buyer, other, doc, snap, plan, editor, inspect)


@PG
def test_the_phone_check_on_postgres(pool, monkeypatch):  # noqa: F811
    base, owner, buyer, _, cid = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=facts(CASES[0]),
                                before_queue=lambda snap, *_: plan.update(commission(pool.api, base, owner, cid, snap)))
    other, stranger = pool.cases[1][2], pool.cases[2][1]  # case 1 is another customer of the same tenant, case 2 another tenant

    def demote(actor):
        pool.owner.execute("update memberships set role='editor' where tenant_id=%s and user_id=%s", (owner["tenant"], actor["id"]))

    lifecycle(pool.api, base, owner, buyer, other, doc, snap, plan, reader(pool.api, owner, "editor"),
              lambda *_: walk(pool.api, base, doc, owner, buyer, other, stranger, plan, "rfq", monkeypatch, demote))


def page(layout=None):
    """A page of the product's own renderer for an eyewear shop."""
    groups = {"copy": {"headline": "Kính vừa khuôn mặt", "value_proposition": "Đo tại cửa hàng", "benefit": "Thử gọng trước khi chọn.",
                       "commercial_terms": "Theo lịch trống.", "call_to_action": CTA},
              "seo": {"page_title": "Đo kính", "meta_description": "Đặt lịch đo kính tại cửa hàng"}}
    plan = {"product_id": "eyewear", "buyer_action": "appointment", "selling_unit": "visit"}
    _, files = production_landing.produce(groups, plan, {"locale": "vi-VN", "brand": "Mắt Sáng"}, layout=layout)
    return files["landing.html"][1].decode()


@pytest.mark.parametrize("layout,result,element,sections", [
    (None, "pass", "a", 0), ("quick", "pass", "button", 0), ("project", "pass", "a", 0), ("specification", "pass", "a", 0)])
def test_every_page_of_the_renderer_is_read_as_it_is(layout, result, element, sections):
    report = landing_mobile.inspect(page(layout).encode(), CTA)
    assert (report["result"], report["action"]["element"], report["before_action"]["sections"]) == (result, element, sections), report
    assert report["action"]["height_px"] == 44 and report["action"]["width_px"] >= 44
    assert not [row for row in report["checks"] if row["status"] == "fail"]


@pytest.mark.parametrize("layout", ["project", "specification"])
def test_a_long_page_stored_without_a_link_to_its_form_is_still_shown_to_the_reviewer(layout):
    report = landing_mobile.inspect(page(layout).replace(LINK, "").encode(), CTA)
    assert (report["result"], report["action"]["element"], report["before_action"]["sections"]) == ("review", "button", 2), report


def css(rule):
    return "</style>", rule + "</style>"


LINK = f'<a href="#request">{CTA}</a>'
BROKEN = {
    "no phone viewport": ('content="width=device-width, initial-scale=1"', 'content="width=1024"', "viewport", "fail"),
    "no action": (LINK, "", "present", "fail"),
    "a second phone viewport": ("<title>", '<meta name="viewport" content="width=1024"><title>', "viewport", "fail"),
    "another wording": (LINK, '<a href="#request">Xem thêm</a>', "present", "fail"),
    "hidden on a phone": (*css("@media (max-width: 390px) { a { display: none } }"), "shown", "fail"),
    "hidden parent on a phone": (*css("@media screen and (max-width:30em){header{display:none!important}}"), "shown", "fail"),
    "hidden in the dark only": (*css("@media(prefers-color-scheme:dark){header a[href]{display:none}}"), "shown", "fail"),
    "hidden in the light only": (*css("@media(prefers-color-scheme:light){header a{display:none}}@media(prefers-color-scheme:dark){header a{display:flex}}"), "shown", "fail"),
    "hidden from exactly 390 px": (*css("@media(min-width:390px){a{display:none}}"), "shown", "fail"),
    "hidden by an important rule": (*css("a{display:none!important}header a{display:flex}"), "shown", "fail"),
    "hidden attribute": ("<header>", "<header hidden>", "shown", "fail"),
    "hidden in place": (LINK, LINK.replace("<a ", '<a style="display:none" '), "shown", "fail"),
    "not read aloud": ("<header>", '<header aria-hidden="true">', "shown", "fail"),
    "transparent": (*css("a{opacity:0}"), "shown", "review"),
    "off the screen": (*css("@media(max-width:480px){header a{position:absolute;left:-9999px}}"), "shown", "review"),
    "pulled off the screen": (*css("header a{margin-left:-900px}"), "shown", "review"),
    "cut by its parent": (*css("header{max-height:0}"), "shown", "review"),
    "squeezed by its parent": (*css("header{max-width:20px}"), "shown", "review"),
    "pushed off the screen": (*css("main{margin-left:120%}"), "shown", "review"),
    "covered by a thick line": (*css(".banner{outline:900px solid}"), "shown", "review"),
    "written without a color": (*css("header a{color:transparent}"), "shown", "review"),
    "a size set again below the root": (*css(":root{--h:44px}header{--h:0px}header a{min-height:var(--h)}"), "shown", "review"),
    "words hidden inside the action": (LINK, f'<a href="#request"><span hidden>{CTA}</span></a>', "shown", "review"),
    "popover": ("<header>", "<header popover>", "shown", "fail"),
    "capital letters": (*css("A{DISPLAY:none}"), "shown", "fail"),
    "sheet with a condition": ("</head>", '<style media="(max-width:480px)">a{gap:0}</style></head>', "shown", "review"),
    "sheet cut short": (*css("@media(max-width:480px){a{opacity:0"), "shown", "review"),
    "two columns kept on a phone": ("{.grid{grid-template-columns:1fr}}", "{.grid{gap:2rem}}", "shown", "review"),
    "letters drawn together": (*css("header a{letter-spacing:-1em}"), "shown", "review"),
    "covered by a banner": (*css(".banner{position:fixed}"), "shown", "review"),
    "covered by a drawn layer": (*css("body::before{content:'';position:fixed}"), "shown", "review"),
    "unknown condition": (*css("@supports(display:grid){a{display:none}}"), "shown", "review"),
    "unknown selector": (*css("header > a{display:none}"), "shown", "review"),
    "moved by the layout": (*css("form{order:-1}"), "shown", "review"),
    "another action first": ("<header>", '<header><a href="#request">Trang chủ</a>', "first", "fail"),
    "low target": (*css("@media(max-width:480px){a{min-height:32px}}"), "target", "fail"),
    "share of the parent's height": (*css("header a{min-height:50%}"), "target", "fail"),
    "inline target": (*css("header a{display:inline}"), "target", "fail"),
    "narrow target": ("header{background:#153d30", "header a{padding:0;font-size:1px}header{background:#153d30", "target", "fail"),
    "low submit button": (*css("form button{min-height:2rem}"), "target", "fail"),
    "another spoken label": (LINK, LINK.replace("<a ", '<a aria-label="Xem" '), "label", "fail"),
    "unreadable label": (*css("a{font-size:4px}"), "label", "fail"),
    "submit without a label": ("Gửi yêu cầu tổng hợp</button>", "</button>", "label", "fail"),
    "dead link": ('href="#request"', 'href="#contact"', "destination", "fail"),
    "link out of the page": ('href="#request"', 'href="https://example.invalid/#request"', "destination", "fail"),
    "button without a link": ('<a href="#request">', '<a role="button">', "destination", "fail"),
    "link to the top": ('href="#request"', 'href=""', "destination", "fail"),
    "form without a submit button": ('<button type="submit">', '<button type="button">', "destination", "fail"),
    "disabled submit button": ('<button type="submit">', '<button type="submit" disabled>', "destination", "fail"),
    "disabled group": ('<button type="submit">', '<fieldset disabled><button type="submit">', "destination", "fail"),
    "form hidden on a phone": (*css("@media(max-width:480px){form{display:none}}"), "destination", "fail"),
}


@pytest.mark.parametrize("old,new,name,status", BROKEN.values(), ids=BROKEN)
def test_a_page_that_loses_its_action_on_a_phone_does_not_pass(old, new, name, status):
    good = page()
    assert good.count(old) == 1
    report = landing_mobile.inspect(good.replace(old, new).encode(), CTA)
    row = next(row for row in report["checks"] if row["id"] == name)
    assert row["status"] == status and row["evidence"], report
    assert report["result"] != "pass"


@pytest.mark.parametrize("rule", [
    "@media(min-width:391px){a{display:none}}", "@media print{a{display:none}}", "a:focus-visible{display:none}",
    "a{display:none}header a{display:inline-flex}", "a:not([href]){display:none}", "header a{width:auto}", ":where(a){display:none}", "/* a{display:none} */", ".absent a{display:none}",
    "a{font-size:4px}header a{font:16px serif}"])
def test_a_rule_that_is_not_in_force_on_a_phone_is_not_reported(rule):
    good = page()
    assert landing_mobile.inspect(good.replace(*css(rule)).encode(), CTA) == landing_mobile.inspect(good.encode(), CTA)


def test_a_declared_width_limits_the_width_that_is_promised():
    for rule in ("header a{width:50px}", "header a{max-width:50px}"):
        assert landing_mobile.inspect(page().replace(*css(rule)).encode(), CTA)["action"]["width_px"] == 50


def test_a_page_wide_action_hidden_only_on_a_phone_does_not_hide_behind_the_form_button():
    """The quick layout has one button; a second, hidden copy of the action is still reported."""
    broken = page("quick").replace("<header>", f'<header><a class="top" href="#request">{CTA}</a>').replace(*css("@media(max-width:480px){.top{display:none}}"))
    report = landing_mobile.inspect(broken.encode(), CTA)
    assert statuses(report)["shown"] == "fail" and report["action"]["element"] == "button"
