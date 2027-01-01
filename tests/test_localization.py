"""MKT-20 · Localization — «Đổi locale và đơn vị. Bản dịch giữ giá, đối tượng và qualifier.»

A person translates an approved text into the other locale, with a change of units; the product compares both texts and names
every price, currency, quantity, date, audience and qualifier that was lost or changed. Such a translation is never handed over.
"""
from decimal import Decimal
from uuid import uuid4

import pytest
import c3_fixtures
from agency_fixtures import account
from app import c3_assets
from c3_fixtures import capture, withdraw
from campaign_planner_fixtures import CASES, prepare_inputs
from knowledge_fixtures import accepted, revision
from test_claim_desk import reader

TITLE = "Tấm gỗ tiêu âm Mộc cho phòng thu"
TEXT = ("Dành cho nhà thầu phòng thu. Dùng trong nhà.\n\n"
        "Giá 430.000 VND/hộp, đã gồm thuế, tối thiểu 10 hộp. Xác nhận số lượng trước khi đặt.\n"
        "Mỗi hộp nặng 12,5 kg, phủ 2,88 m². Giá áp dụng đến ngày 31/12/2026.")
EN_TITLE = "Mộc acoustic wood panels for studios"
EN = ("For recording studio contractors. For indoor use only.\n\n"
      "430,000 VND per box, tax included, minimum 10 boxes. Confirm the quantity before ordering.\n"
      "Each box weighs 27.56 lb and covers 31 sq ft. Price valid until December 31, 2026.")
AUDIENCE, INDOOR, CONFIRM = "Nhà thầu phòng thu", "Dùng trong nhà.", "Xác nhận số lượng trước khi đặt."
TERMS = [{"approved": AUDIENCE, "target": "recording studio contractors"}, {"approved": INDOOR, "target": "indoor use"},
         {"approved": CONFIRM, "target": "Confirm the quantity before ordering"}]
UNITS = {"kg": "lb", "m²": "sq ft"}

PUMP = CASES[1] | {"locale": "en-US", "audience": "Plant supervisors", "objective": "Book more pump inspections",
                   "cta": "Book an inspection.", "kpi": "Confirmed inspections", "product": "Lam pump inspection"}
PUMP_FACTS = [{"wording": "The report states the condition of the machine.", "qualifiers": ["Not valid for submersible pumps."]}]


def _campaign(api, owner, base, scope, index=0):
    ids = sorted(scope["campaigns"])
    return next(c for c in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if c["id"] == ids[index])


def _approved(api, base, author, approver, campaign, title, text):
    """An ordinary deliverable, submitted by its author and approved by another person."""
    doc = accepted(api.post(base + "/deliverables", headers=author["headers"], json={
        "campaign_id": campaign, "title": title, "content": {} if text is None else {"client_preview": text}}))
    path = base + "/deliverables/" + doc["id"]
    ready = accepted(api.post(path + "/submit", headers=author["headers"]))
    done = accepted(api.post(path + "/review", headers=approver["headers"], json={
        "decision": "approved", "note": "Compared with the approved facts", "expected_qa_revision": ready["qa_revision"],
        "expected_content_digest": ready["qa_evidence"]["content_digest"]}))
    return path + "/localizations", done["qa_approved_digest"]


def _body(manifest, digest, **changes):
    return {"key": uuid4().hex, "manifest_id": manifest["id"], "expected_content_digest": digest, "target_locale": "en-US",
            "units": UNITS, "title": EN_TITLE, "text": EN, "terms": TERMS} | changes


def _setup(api, agency):
    owner, base, ((customer, scope), _) = agency
    campaign = _campaign(api, owner, base, scope)
    [snap], setup = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), campaign["brand_id"], campaign["id"], CASES[0],
                                   workflows=(c3_assets.LANDING,))
    # the sources of this brief are restricted, so its manifest and its translations belong to the approvers of the tenant
    editor, translator = reader(api, owner, "editor"), reader(api, owner, "admin")
    path, digest = _approved(api, base, editor, owner, campaign["id"], TITLE, TEXT)
    return owner, base, editor, translator, snap, setup, path, digest


def _handover(api, path, who, row, **changes):
    return api.post(path + "/" + row["id"] + "/handover", headers=who["headers"],
                    json={"key": uuid4().hex, "expected_digest": row["digest"], "confirm_unstated": row["unstated"]} | changes)


def test_a_translation_with_another_locale_and_unit_is_handed_over_only_when_nothing_was_lost(api, agency):
    owner, base, editor, translator, snap, setup, path, digest = _setup(api, agency)
    body = _body(snap, digest)
    row = accepted(api.post(path, headers=translator["headers"], json=body))
    assert (row["state"], row["findings"], row["unstated"], row["compare_by_hand"]) == ("ready", [], [], [])
    assert (row["source"]["locale"], row["target"]["locale"], row["source"]["digest"]) == ("vi-VN", "en-US", digest)
    assert [(c["written"], c["value"], c["unit"]) for c in row["conversions"]] == [("12,5 kg", "27.56", "lb"), ("2,88 m2", "31", "sq ft")]
    assert "half up" in row["rounding"]
    # the same key gives the same answer; the same key for another translation is refused
    assert accepted(api.post(path, headers=translator["headers"], json=body)) == row
    assert api.post(path, headers=translator["headers"], json=body | {"title": "Another title"}).status_code == 409

    def problems(who=translator, **changes):
        answer = accepted(api.post(path, headers=who["headers"], json=_body(snap, digest, **changes)))
        assert answer["state"] == ("blocked" if answer["findings"] else "ready")
        return answer, {(f["kind"], f["problem"]) for f in answer["findings"]}

    for old, new, expected in (
        ("430,000 VND", "403,000 VND", ("price", "changed")), ("430,000 VND", "430.000 VND", ("price", "changed")),
        ("430,000 VND", "430,000 USD", ("currency", "changed")), ("430,000 VND per box, ", "", ("price", "lost")),
        ("per box", "per piece", ("price", "changed")), ("430,000 VND per box", "430,000 VND", ("price", "changed")),
        ("tax included, ", "", ("qualifier", "lost")), ("tax included", "tax excluded", ("qualifier", "changed")), ("minimum 10", "maximum 10", ("qualifier", "changed")),
        ("minimum 10 boxes", "minimum order", ("quantity", "lost")), ("27.56 lb", "12.5 kg", ("quantity", "changed")),
        ("27.56 lb", "27.55 lb", ("quantity", "changed")), ("December 31, 2026", "December 31, 2027", ("date", "changed")),
        ("For recording studio contractors. ", "", ("audience", "lost")), ("For indoor use only.", "", ("qualifier", "lost")),
        ("For indoor use only", "Not for indoor use", ("qualifier", "changed")),
        (" Confirm the quantity before ordering.", "", ("qualifier", "lost")),
        ("boxes.", "boxes, 5% off.", ("quantity", "added")),
    ):
        assert old in EN
        answer, seen = problems(text=EN.replace(old, new))
        assert expected in seen, (old, new, answer["findings"])
        assert all(f["approved"] or f["found"] for f in answer["findings"])
        refused = _handover(api, path, owner, answer)
        assert refused.status_code == 409 and expected[0] in refused.text, refused.text[:300]
    # an approved audience or qualifier nobody accounted for is named too
    _, seen = problems(terms=TERMS[1:])
    assert seen == {("audience", "unaccounted")}
    _, seen = problems(terms=[TERMS[0], TERMS[1] | {"target": None}, TERMS[2]])
    assert seen == {("qualifier", "lost")}
    # the newest translation of a locale is the only one that can be handed over
    assert _handover(api, path, owner, row).status_code == 409
    fresh, _ = problems()
    assert _handover(api, path, translator, fresh).status_code == 403
    assert _handover(api, path, owner, fresh, expected_digest="0" * 64).status_code == 409
    send = {"key": uuid4().hex, "expected_digest": fresh["digest"], "confirm_unstated": []}
    done = api.post(path + "/" + fresh["id"] + "/handover", headers=owner["headers"], json=send)
    package = accepted(done)
    assert (package["text"], package["title"], package["locale"], package["translator"], package["approved_by"]) == (
        EN, EN_TITLE, "en-US", translator["id"], owner["id"])
    assert accepted(api.post(path + "/" + fresh["id"] + "/handover", headers=owner["headers"], json=send)) == package
    assert _handover(api, path, owner, fresh).status_code == 409
    rows = accepted(api.get(path, headers=owner["headers"]))
    assert [r["state"] for r in rows if r["id"] in (row["id"], fresh["id"])] == ["superseded", "handed_over"]


def test_who_may_translate_and_what_stops_a_stale_text(api, agency):
    owner, base, editor, translator, snap, setup, path, digest = _setup(api, agency)
    (customer, scope), (other_customer, other_scope) = agency[2]

    def send(who, where=path, **changes):
        return api.post(where, headers=who["headers"], json=_body(snap, digest, **changes))

    outsider = account(api, "AgencyB")
    for who in (customer, other_customer, outsider):
        assert send(who).status_code == 404
        assert api.get(path, headers=who["headers"]).status_code == 404
    viewer = reader(api, owner, "viewer")
    assert send(viewer).status_code in (403, 404) and send(editor).status_code == 404
    # another campaign of the brand's customer and another customer of the tenant do not take this manifest
    for campaign in (_campaign(api, owner, base, scope, 1), _campaign(api, owner, base, other_scope)):
        elsewhere, same = _approved(api, base, editor, owner, campaign["id"], TITLE, TEXT)
        assert same == digest and send(translator, elsewhere).status_code == 404
    draft = accepted(api.post(base + "/deliverables", headers=editor["headers"], json={
        "campaign_id": sorted(scope["campaigns"])[0], "title": TITLE, "content": {"client_preview": TEXT}}))
    assert send(translator, base + "/deliverables/" + draft["id"] + "/localizations").status_code == 409
    for nothing in (None, " "):
        empty, blank = _approved(api, base, editor, owner, sorted(scope["campaigns"])[0], TITLE, nothing)
        assert send(translator, empty, expected_content_digest=blank).status_code == 409
    assert send(translator, expected_content_digest="0" * 64).status_code == 412
    assert send(translator, target_locale="vi-VN").status_code == 409
    assert send(translator, target_locale="fr-FR").status_code == 422
    for units in ({"kg": "sq ft"}, {"kg": "kg"}, {"kg": "stone"}):
        assert send(translator, units=units).status_code == 422
    # PostgreSQL stores no NUL character, so it is refused before the journal
    assert send(translator, text=EN + "\0").status_code == 422
    assert send(translator, terms=[TERMS[0] | {"target": "contractors\0"}, *TERMS[1:]]).status_code == 422
    assert send(translator, terms=[*TERMS, {"approved": "Không có trong brief", "target": "x"}]).status_code == 422
    # an approver never hands over their own translation, and nobody without the right does
    mine = accepted(send(translator))
    assert mine["state"] == "ready" and _handover(api, path, translator, mine).status_code == 403
    assert _handover(api, path, editor, mine).status_code == _handover(api, path, outsider, mine).status_code == 404
    assert _handover(api, elsewhere, owner, mine).status_code == 404
    assert accepted(api.get(path, headers=viewer["headers"])) == [] and len(accepted(api.get(path, headers=owner["headers"]))) == 1
    # a withdrawn fact stops the handover of a translation that was ready
    accepted(withdraw(api, owner, setup))
    assert _handover(api, path, owner, mine).status_code == 409


def test_an_english_text_becomes_vietnamese_and_unstated_terms_are_confirmed(api, agency):
    owner, base, (_, (customer, scope)) = agency
    campaign = _campaign(api, owner, base, scope)
    [snap], _ = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), campaign["brand_id"], campaign["id"], PUMP,
                               workflows=(c3_assets.LANDING,), fact_list=PUMP_FACTS)
    admin = reader(api, owner, "admin")
    path, digest = _approved(api, base, admin, owner, campaign["id"], "Lam pump inspection",
                             "An inspection costs $1,250.50 per machine and takes 2-3 hours.\nPumps up to 500 lb, wholesale only from 5 machines.")
    text = "Một lần kiểm tra giá 1.250,50 USD mỗi máy và mất 2-3 giờ.\nBơm tối đa 226,8 kg, chỉ bán sỉ từ 5 máy."
    body = _body(snap, digest, target_locale="vi-VN", units={"lb": "kg"}, title="Kiểm tra bơm Lam", text=text, terms=[
        {"approved": "Plant supervisors"}, {"approved": "Not valid for submersible pumps."}])
    row = accepted(api.post(path, headers=admin["headers"], json=body))
    assert (row["state"], row["findings"]) == ("ready", [])
    assert [(c["value"], c["unit"]) for c in row["conversions"]] == [("226.8", "kg")]
    # the approved text does not state them, so the approver must say so
    assert row["unstated"] == ["Plant supervisors", "Not valid for submersible pumps."]
    assert _handover(api, path, owner, row, confirm_unstated=[]).status_code == 409
    assert accepted(_handover(api, path, owner, row))["text"] == text
    # swapping who a price is for is a change even when every word survives
    worse = accepted(api.post(path, headers=admin["headers"], json=body | {"key": uuid4().hex, "text": text.replace("bán sỉ", "bán lẻ")}))
    assert {(f["kind"], f["problem"]) for f in worse["findings"]} == {("audience", "changed")}


@pytest.mark.parametrize(("value", "unit", "target", "expected"), [
    ("1", "kg", "lb", "2.20"), ("1", "lb", "kg", "0.454"), ("1000", "kg", "tonne", "1"), ("2.54", "cm", "in", "1"),
    ("125", "g", "kg", "0.125"), ("10", "ft", "m", "3.05"), ("1", "sq ft", "m²", "0.0929"), ("5", "mm", "m", "0.005"), ("25", "g", "lb", "0.0551"),
    ("0", "kg", "lb", "0"), ("5", "L", "gal", "1.32"), ("1.005", "m", "m", "1.01")])
def test_conversion_is_exact_and_a_small_result_keeps_three_digits(value, unit, target, expected):
    from app.localization import convert

    assert convert(Decimal(value), unit, target) == Decimal(expected)


@pytest.mark.parametrize(("vi", "en"), [
    ("Giá 1,2 triệu đồng.", "Price: 1,200,000 VND."), ("500.000-760.000đ", "500,000 - 760,000 VND"), ("₫760.000/lượt", "₫760,000 per visit"),
    ("Bảo hành 12 tháng.", "A 12-month warranty."), ("12 tháng 3 ngày", "12 months 3 days"), ("Từ tháng 3/2027", "From March 2027"), ("Đến hết ngày 5 tháng 4 năm 2027", "Until 04/05/2027")])
def test_both_locales_read_the_same_price_quantity_and_date(vi, en):
    from app.localization import read

    assert [t[:2] for t in read(vi, "vi-VN")] == [t[:2] for t in read(en, "en-US")] != []


@pytest.mark.parametrize(("vi", "en", "expected"), [
    ("Bán lẻ 430.000đ, bán sỉ 380.000đ", "Retail 430,000 VND, wholesale 380,000 VND", set()),
    ("Bán lẻ 430.000đ, bán sỉ 380.000đ", "Retail 380,000 VND, wholesale 430,000 VND", {("price", "order")}),
    ("Bán lẻ 430.000đ, bán sỉ 380.000đ", "Wholesale 430,000 VND, retail 380,000 VND", {("audience", "changed")}),
    ("Khách lẻ: 10 hộp. Khách sỉ: 20 hộp", "Wholesale: 10 boxes. Retail: 20 boxes", {("audience", "order")}),
    ("120.000 VND/kg", "120,000 VND/lb", {("price", "changed")}), ("Từ 10-20 kg", "From 22.05-44.09 lb", set()),
    ("Từ 10-20 kg", "From 10-44.09 lb", {("quantity", "changed")}), ("Tối thiểu 10 tấm", "Minimum 10 panels", set()),
    ("Hai triệu đồng", "Two million dong", {("price", "changed")}), ("10 g", "0 lb", {("quantity", "changed")}),
    # a condition stays with its own number
    ("Tối thiểu 10 hộp, tối đa 20 hộp", "Minimum 10 boxes, maximum 20 boxes", set()),
    ("Tối thiểu 10 hộp, tối đa 20 hộp", "Maximum 10 boxes, minimum 20 boxes", {("qualifier", "changed")}),
    ("Tối thiểu 10 hộp, giao trong 5 ngày", "10 boxes, delivery in minimum 5 days", {("qualifier", "changed")}),
    ("430.000đ chưa gồm thuế, 473.000đ đã gồm thuế", "430,000 VND excluding tax, 473,000 VND including tax", set()),
    ("430.000đ chưa gồm thuế, 473.000đ đã gồm thuế", "430,000 VND including tax, 473,000 VND excluding tax", {("qualifier", "changed")}),
    ("Bán lẻ 430.000đ chưa VAT, bán sỉ 380.000đ", "Retail 430,000 VND, wholesale 380,000 VND plus VAT", {("qualifier", "changed")}),
    ("430.000đ cho khách sỉ, 500.000đ", "430,000 VND, 500,000 VND for wholesale", {("audience", "changed")}),
    ("430.000 VND/hộp, tối thiểu 10 hộp", "Minimum 10 boxes, 430,000 VND per box", set()),
    ("Không yêu cầu tối thiểu 10 hộp", "A minimum of 10 boxes is required", {("qualifier", "changed")}),
    # everyday ways to state a condition
    ("Không quá 5 kg, không dưới 10 hộp", "At most 11.02 lb, no fewer than 10 boxes", set()),
    ("Giá không có VAT 430.000đ", "Price with VAT 430,000 VND", {("qualifier", "changed")}),
    ("Giá trước thuế 430.000đ", "Price 430,000 VND", {("qualifier", "lost")}), ("Giá đã có VAT 430.000đ", "Price incl. VAT 430,000 VND", set()),
    ("Giá từ 430.000đ", "Price from 430,000 VND", set()), ("Giá từ 430.000đ", "Price 430,000 VND", {("qualifier", "lost")}),
    ("Từ 5 hộp trở lên", "At least 5 boxes", set()), ("5 hộp trở lên", "5 boxes", {("qualifier", "lost")}),
    ("Khoảng 3 ngày", "About 3 days", set()), ("Khoảng 3 ngày", "3 days", {("qualifier", "lost")}),
    ("Hơn 500 máy", "Over 500 machines", set()), ("Dưới 500 máy", "Over 500 machines", {("qualifier", "changed")}),
    ("Giới thiệu xưởng, từ tháng 3/2027", "About our workshop, from March 2027", set()),
    ("Không bán lẻ.", "Not for retail.", set()), ("Không bán lẻ.", "Retail.", {("audience", "changed")}),
    # another dollar, another measure
    ("100 đô la Úc", "100 Australian dollars", set()), ("100 đô la Úc", "$100", {("currency", "changed")}),
    ("100 đô la Hồng Kông", "$100", {("quantity", "lost"), ("price", "added")}), ("10.000 nhân dân tệ", "10,000 won", {("currency", "changed")}),
    ("Bình 5 lít", "A 5-gallon can", {("quantity", "changed")}), ("Giữ ở 25°C", "Store at 25°F", {("quantity", "changed")}),
    ("430.000 VND/tấm", "430,000 VND per panel", set()), ("430.000 VND/tấm", "430,000 VND per box", {("price", "changed")}),
    # a number beyond the decimal precision is still an answer
    ("999999999999999999999999 tỷ đồng", "999999999999999999999999 billion VND", set())])
def test_a_price_stays_with_its_audience_and_a_rate_is_not_converted(vi, en, expected):
    from app.localization import check

    findings, *_ = check(vi, en, ("vi-VN", "en-US"), {"kg": "lb"}, {}, {})
    assert {(f["kind"], f["problem"]) for f in findings} == expected


def test_a_noun_the_product_cannot_read_is_left_to_the_approver():
    from app.localization import check

    findings, _, _, by_hand = check("Mộc\n430.000 VND/ván, 2 lớp sơn", "Mộc\n430,000 VND per plank, 2 coats", ("vi-VN", "en-US"), {}, {}, {})
    assert findings == []
    assert by_hand == [{"line": 2, "approved": "430.000 VND/ván", "found": "430,000 VND per plank"},
                       {"line": 2, "approved": "2 lớp", "found": "2 coats"}]


def test_an_editor_translates_from_open_sources_and_never_sees_the_restricted_translation(api, agency, monkeypatch):
    owner, base, (_, (customer, scope)) = agency
    campaign = _campaign(api, owner, base, scope)
    with monkeypatch.context() as open_sources:
        open_sources.setattr(c3_fixtures, "revision", lambda *a, **k: revision(*a, **k | (
            {"visibility": "public"} if a[4] in ("source", "binding") else {})))
        [snap], setup = prepare_inputs(api, owner, customer, next(iter(scope["clients"])), campaign["brand_id"], campaign["id"], PUMP,
                                       workflows=(c3_assets.LANDING,), fact_list=[{"wording": "On-site service", "qualifiers": []}])
    editor, admin = reader(api, owner, "editor"), reader(api, owner, "admin")
    path, digest = _approved(api, base, editor, owner, campaign["id"], "Lam pump inspection", "For plant supervisors. An inspection takes 2 hours.")
    body = _body(snap, digest, target_locale="vi-VN", units={}, title="Kiểm tra bơm Lam", text="Cho quản đốc nhà máy. Mỗi lần kiểm tra mất 2 giờ.",
                 terms=[{"approved": "Plant supervisors", "target": "quản đốc nhà máy"}])
    # a second brief of the campaign rests on a restricted source
    assertion = {"placement": setup["placement"], "category": "description", "wording": "Online service", "qualifiers": []}
    source = revision(api, owner, setup["path"], "source-private", "source", {
        "publisher": "Synthetic", "document": "Synthetic", "valid_until": "2099-01-01T00:00:00Z",
        "entries": [{"locator": "page 1", "excerpt": "Synthetic", "assertion": assertion}]}, visibility="restricted")
    binding = revision(api, owner, setup["path"], "binding-private", "binding",
                       {"source": source["id"], "locator": "page 1", "assertion": assertion}, visibility="restricted")
    claim = revision(api, owner, setup["path"], "fact-private", "claim", {"binding": binding["id"], "assertion": assertion})
    private = capture(api, owner, setup | {"params": setup["params"] | {"key": uuid4().hex, "claims": [claim["id"]]}})
    first, hidden = (accepted(api.post(path, headers=admin["headers"], json=body | {"key": uuid4().hex, "manifest_id": private["id"]})) for _ in range(2))
    assert hidden["state"] == "ready"
    assert api.post(path, headers=editor["headers"], json=body | {"manifest_id": private["id"]}).status_code == 404
    mine = accepted(api.post(path, headers=editor["headers"], json=body))
    assert mine["state"] == "ready"
    assert [r["translation_id"] for r in _translation_queue(api, base, owner)["items"]] == [mine["id"]]
    assert [r["id"] for r in accepted(api.get(path, headers=editor["headers"]))] == [mine["id"]]
    assert [(r["id"], r["state"]) for r in accepted(api.get(path, headers=owner["headers"]))] == [
        (first["id"], "superseded"), (hidden["id"], "superseded"), (mine["id"], "ready")]
    # the editor could not know of the restricted one, and still only the newest is handed over
    assert _handover(api, path, owner, hidden).status_code == 409
    assert _handover(api, path, editor, mine).status_code == 404
    assert accepted(_handover(api, path, owner, mine))["translator"] == editor["id"]
    # the editor works from the pinned brief; a fact withdrawn since then stops at the approver, whose handover checks everything again
    accepted(withdraw(api, owner, setup))
    late = accepted(api.post(path, headers=editor["headers"], json=body | {"key": uuid4().hex}))
    assert not _translation_queue(api, base, owner)["items"]
    assert late["state"] == "ready" and _handover(api, path, owner, late).status_code == 409
    assert api.post(path, headers=admin["headers"], json=body | {"key": uuid4().hex}).status_code == 409


def test_two_spellings_of_one_condition_do_not_block_the_translation():
    from app.localization import Term, check

    terms = {name: Term(approved=name, target=target) for name, target in (("Dùng trong nhà.", "Indoor use"), ("Dùng trong nhà", "indoor use."))}
    needed = dict.fromkeys(terms, "qualifier")
    assert check("Dùng trong nhà", "Indoor use", ("vi-VN", "en-US"), {}, needed, terms)[0] == []
    # one phrase for two different conditions hides one of them
    needed |= {"Tránh nước": "qualifier"}
    terms["Tránh nước"] = Term(approved="Tránh nước", target="indoor use")
    findings = check("Dùng trong nhà. Tránh nước", "Indoor use", ("vi-VN", "en-US"), {}, needed, terms)[0]
    assert [(f["problem"], f["approved"]) for f in findings] == [("ambiguous", "Tránh nước")]


def _candidates(api, path, actor):
    return accepted(api.get(path + "/handover-candidates", headers=actor["headers"]))


def test_handover_candidates_select_the_newest_translation_before_checking_who_may_send_it(api, agency):
    owner, _, _, admin, snap, _, path, digest = _setup(api, agency)

    def translate(actor, **changes):
        return accepted(api.post(path, headers=actor["headers"], json=_body(snap, digest, **changes)))

    first = translate(admin)
    assert _candidates(api, path, owner) == [{**first, "source_title": TITLE, "source_preview": TEXT}]
    assert _candidates(api, path, admin) == []
    # A newer blocked translation must not bring back the earlier ready one.
    blocked = translate(admin, text=EN.replace("430,000 VND", "403,000 VND"))
    assert blocked["state"] == "blocked" and _candidates(api, path, owner) == []
    ready = translate(admin)
    assert [row["id"] for row in _candidates(api, path, owner)] == [ready["id"]]
    own = translate(owner)
    assert _candidates(api, path, owner) == []
    assert _handover(api, path, owner, ready).status_code == 409
    [candidate] = _candidates(api, path, admin)
    assert candidate == {**own, "source_title": TITLE, "source_preview": TEXT}
    assert accepted(_handover(api, path, admin, candidate))["approved_by"] == admin["id"]
    assert _candidates(api, path, admin) == _candidates(api, path, owner) == []


def test_handover_candidates_are_private_to_the_document_and_its_tenant_approvers(api, agency):
    owner, base, editor, admin, snap, _, path, digest = _setup(api, agency)
    (customer, scope), (other_customer, other_scope) = agency[2]
    first = accepted(api.post(path, headers=admin["headers"], json=_body(snap, digest)))
    for actor in (editor, reader(api, owner, "viewer"), customer, other_customer, account(api, "OtherAgency")):
        assert api.get(path + "/handover-candidates", headers=actor["headers"]).status_code == 404
    # Even identical approved source text on another document does not share the translation.
    for campaign in (_campaign(api, owner, base, scope), _campaign(api, owner, base, scope, 1), _campaign(api, owner, base, other_scope)):
        elsewhere, same = _approved(api, base, editor, owner, campaign["id"], TITLE, TEXT)
        assert same == digest and _candidates(api, elsewhere, owner) == []
    assert [row["id"] for row in _candidates(api, path, owner)] == [first["id"]]


def test_handover_candidates_recheck_the_approved_revision_and_the_brief(api, agency):
    owner, base, editor, admin, snap, setup, path, digest = _setup(api, agency)
    old = accepted(api.post(path, headers=admin["headers"], json=_body(snap, digest)))
    assert [row["id"] for row in _candidates(api, path, owner)] == [old["id"]]
    doc = path.removesuffix("/localizations")
    accepted(api.patch(doc + "/draft", headers=editor["headers"], json={"title": TITLE, "client_preview": TEXT}))
    assert _candidates(api, path, owner) == []
    ready = accepted(api.post(doc + "/submit", headers=editor["headers"]))
    done = accepted(api.post(doc + "/review", headers=owner["headers"], json={
        "decision": "approved", "note": "Checked the same text again", "expected_qa_revision": ready["qa_revision"],
        "expected_content_digest": ready["qa_evidence"]["content_digest"]}))
    assert done["qa_approved_digest"] == digest and done["qa_approved_revision"] > old["source"]["qa_revision"]
    assert _candidates(api, path, owner) == []
    assert _handover(api, path, owner, old).status_code == 412
    assert not _translation_queue(api, base, owner)["items"]
    current = accepted(api.post(path, headers=admin["headers"], json=_body(snap, digest)))
    assert [row["id"] for row in _candidates(api, path, owner)] == [current["id"]]
    accepted(withdraw(api, owner, setup))
    assert accepted(api.get(path, headers=owner["headers"]))[-1]["state"] == "ready"
    assert _candidates(api, path, owner) == []
    assert _handover(api, path, owner, current).status_code == 409


def _translation_queue(api, base, actor, **params):
    return accepted(api.get(base + "/translation-queue", headers=actor["headers"], params=params))


def _queue_entry(row, scope):
    return {"deliverable_id": row["deliverable_id"], "campaign_id": sorted(scope["campaigns"])[0],
            "client_id": next(iter(scope["clients"])), "title": TITLE, "locale": row["target"]["locale"],
            "revision": row["revision"], "translation_id": row["id"]}


def test_translation_queue_keeps_identical_documents_separate_and_rechecks_the_latest_translation(api, agency, monkeypatch):
    owner, base, editor, admin, snap, setup, path, digest = _setup(api, agency)
    scope = agency[2][0][1]
    second, same = _approved(api, base, editor, owner, sorted(scope["campaigns"])[0], TITLE, TEXT)
    assert same == digest

    def translate(where, actor, **changes):
        return accepted(api.post(where, headers=actor["headers"], json=_body(snap, digest, **changes)))

    def check(actor, *expected):
        queue = _translation_queue(api, base, actor)
        assert queue["total"] == len(queue["items"]) == len(expected)
        assert {r["translation_id"]: r for r in queue["items"]} == {r["id"]: _queue_entry(r, scope) for r in expected}

    first = translate(path, admin)
    other = translate(second, admin)
    assert first["deliverable_id"] != other["deliverable_id"]
    check(owner, first, other)
    with monkeypatch.context() as patch:
        patch.setattr("app.localization.QUEUE_PAGE", 1)
        page = _translation_queue(api, base, owner, locale="en-US")
        assert page["page_size"] == page["next_offset"] == 1
        last = _translation_queue(api, base, owner, locale="en-US", offset=page["next_offset"])
        assert "next_offset" not in last
        assert [r["deliverable_id"] for r in page["items"] + last["items"]] == sorted([first["deliverable_id"], other["deliverable_id"]])
        assert _translation_queue(api, base, owner, offset=2) == {"total": 0, "items": [], "page_size": 1}
    assert not _translation_queue(api, base, owner, locale="vi-VN")["items"]
    for invalid in ({"offset": -1}, {"locale": "unknown"}):
        assert api.get(base + "/translation-queue", params=invalid, headers=owner["headers"]).status_code == 422
    check(admin)
    blocked = translate(path, admin, text=EN.replace("430,000 VND", "403,000 VND"))
    assert blocked["state"] == "blocked"
    check(owner, other)
    fresh = translate(path, admin)
    check(owner, fresh, other)
    own = translate(path, owner)
    check(owner, other)
    check(admin, own)
    assert _candidates(api, path, owner) == []
    assert [row["id"] for row in _candidates(api, second, owner)] == [other["id"]]
    accepted(_handover(api, second, owner, other))
    check(owner)
    check(admin, own)
    accepted(withdraw(api, owner, setup))
    assert _handover(api, path, admin, own).status_code == 409
    check(admin)


def test_translation_queue_filters_clients_and_never_returns_the_source_or_translation_body(api, agency):
    from agency_fixtures import create

    owner, base, editor, admin, snap, _, path, digest = _setup(api, agency)
    (customer, scope), (other_customer, other_scope) = agency[2]
    first = accepted(api.post(path, headers=admin["headers"], json=_body(snap, digest)))
    campaign = _campaign(api, owner, base, other_scope)
    other_client = next(iter(other_scope["clients"]))
    [manifest], _ = prepare_inputs(api, owner, other_customer, other_client, campaign["brand_id"], campaign["id"], CASES[0],
                                   workflows=(c3_assets.LANDING,))
    elsewhere, same = _approved(api, base, editor, owner, campaign["id"], TITLE, TEXT)
    second = accepted(api.post(elsewhere, headers=admin["headers"], json=_body(manifest, same)))
    assert _translation_queue(api, base, owner)["total"] == 2
    for row, source in ((first, scope), (second, other_scope)):
        client = next(iter(source["clients"]))
        assert _translation_queue(api, base, owner, client_id=client) == {"total": 1, "page_size": 10, "items": [_queue_entry(row, source)]}

    outsider = account(api, "OtherAgency")
    endpoint = base + "/translation-queue"
    for actor in (editor, reader(api, owner, "viewer"), customer, other_customer, outsider):
        assert api.get(endpoint, headers=actor["headers"]).status_code == 404
    foreign_base = "/api/tenants/" + outsider["tenant"]
    away = create(api, foreign_base + "/clients", outsider, {"name": "Another client"})
    assert _translation_queue(api, foreign_base, outsider) == {"total": 0, "page_size": 10, "items": []}
    assert api.get(endpoint, headers=owner["headers"], params={"client_id": away["id"]}).status_code == 404
