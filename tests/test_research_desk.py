"""C8a · A selected passage, its interpretation, an independent challenge and the handoff to Market."""

import json
from unicodedata import normalize
from uuid import uuid4

from agency_fixtures import account
from knowledge_fixtures import accepted, call, revision, scope
from test_claim_desk import reader
from test_market_observations import change, listed

IDEA = "Có thể thử giao sớm cho 12 cửa hàng."
ALTERNATIVE = "Cửa hàng có thể chỉ cần giao sớm vào ngày lễ."
GAP = "Chưa so sánh ngày thường với ngày lễ."
PRIVATE = "Dòng ngoài trích dẫn chỉ có trên tài liệu gốc."


def passage(publisher, document, excerpt):
    return dict(publisher=publisher, document=document, date="2025-01-02", rights="Được dùng nội bộ",
                text=f"{PRIVATE}\n\n  {excerpt}\nHết báo cáo.", paragraph=2, excerpt=excerpt)


FIRST = passage("Nhóm A", "Khảo sát", "Có 12 cửa hàng muốn nhận hàng sớm.")
SECOND = passage("Nhóm B", "Phỏng vấn", "Các chủ tiệm hỏi giờ giao buổi sáng.")


def setup_brand(api):
    owner = account(api, "ResearchDesk")
    return owner, scope(api, owner, "Báo cáo giả lập")


def route(path):
    return path.removesuffix("/knowledge") + "/research-desk"


def ideas(api, actor, path, **params):
    return accepted(api.get(route(path), headers=actor["headers"], params=params))["items"]


def propose(api, actor, path, *sources, statement=IDEA, **opts):
    return call(api, actor, route(path), "", statement=statement, sources=list(sources), **opts)


def challenge(api, actor, path, ident, alternative=ALTERNATIVE, missing=GAP, **opts):
    return call(api, actor, route(path), f"/{ident}/challenges", alternative=alternative, missing=missing, **opts)


def transfer(api, actor, path, ident, **opts):
    return call(api, actor, route(path), f"/{ident}/transfer", **opts)


def publish_source(api, actor, path, subject, source, **opts):
    product = revision(api, actor, path, subject + "-p", "product", {"name": "Synthetic pack"})
    market = revision(api, actor, path, subject + "-m", "market", {"name": "Vietnam", "locales": ["vi-VN"]})
    place = dict(product=product["id"], variant=None, market=market["id"], locale="vi-VN", channel="web", region="HN")
    entry = {"locator": "row 2", "excerpt": source["excerpt"],
             "assertion": dict(placement=place, category="description", wording="Synthetic pack", qualifiers=[])}
    return revision(api, actor, path, subject, "source", {"publisher": source["publisher"], "document": source["document"],
                                                       "valid_until": "2099-01-01T00:00:00Z", "entries": [entry]}, **opts)


def test_reviewed_idea_becomes_observations_only_against_approved_sources(api):
    owner, path = setup_brand(api)
    editor = reader(api, owner, "editor")
    first = publish_source(api, owner, path, "survey", FIRST)
    second = publish_source(api, owner, path, "interviews", SECOND)
    key = uuid4().hex
    made = propose(api, editor, path, FIRST, SECOND, key=key)
    assert made.status_code == 201, made.text
    ident = made.json()["id"]
    assert accepted(propose(api, editor, path, FIRST, SECOND, key=key)) == made.json()
    assert propose(api, editor, path, FIRST, SECOND, key=key, statement="Sửa ý").status_code == 409
    [pending] = ideas(api, owner, path)
    assert pending["independent"] == 2 and not pending["ready"] and pending["can_challenge"]
    assert pending["challenge"] is None and not pending["can_transfer"]
    assert not ideas(api, editor, path)[0]["can_challenge"]
    assert transfer(api, editor, path, ident).status_code == 409
    assert challenge(api, editor, path, ident).status_code == 409

    reply_key = uuid4().hex
    reply = challenge(api, owner, path, ident, key=reply_key)
    assert reply.status_code == 201, reply.text
    assert accepted(challenge(api, owner, path, ident, key=reply_key)) == reply.json()
    assert challenge(api, owner, path, ident).status_code == 409
    [ready] = ideas(api, editor, path)
    assert ready["challenge"]["alternative"] == ALTERNATIVE and ready["challenge"]["missing"] == GAP
    assert ready["ready"] and ready["can_transfer"] and not ready["can_challenge"]
    assert not listed(api, owner, path, "observations")

    transfer_key = uuid4().hex
    sent = transfer(api, editor, path, ident, key=transfer_key)
    assert sent.status_code == 201, sent.text
    assert accepted(transfer(api, editor, path, ident, key=transfer_key)) == sent.json()
    [after] = ideas(api, editor, path)
    assert after["transferred"] and not after["can_transfer"]
    observations = listed(api, editor, path, "observations")
    assert len(observations) == 2 and set(observations) == set(sent.json()["observations"])
    assert {o["source"]["revision_id"]: o["excerpt"] for o in observations.values()} == {
        first["id"]: FIRST["excerpt"], second["id"]: SECOND["excerpt"]}
    [conclusion] = listed(api, editor, path, "conclusions").values()
    assert conclusion["statement"] == IDEA and {o["id"] for o in conclusion["observations"]} == set(observations)
    change(api, owner, path, first, "withdrawn")
    assert listed(api, editor, path, "conclusions")[conclusion["id"]]["state"] == "unsupported"


def test_passage_checks_use_its_own_nonempty_paragraph_and_keep_only_the_excerpt(api):
    owner, path = setup_brand(api)
    quote = normalize("NFD", FIRST["excerpt"].replace("12 cửa", "12   cửa"))
    for invalid in (FIRST | {"excerpt": FIRST["excerpt"].replace("sớm", "muộn")},
                    FIRST | {"paragraph": 1}, FIRST | {"paragraph": 0}, FIRST | {"paragraph": 4},
                    FIRST | {"text": FIRST["excerpt"], "paragraph": 1}, FIRST | {"date": "2099-01-01"},
                    FIRST | {"date": "2025-02-30"}, FIRST | {"rights": " "}, FIRST | {"publisher": ""},
                    FIRST | {"document": ""}, FIRST | {"text": "x" * 60001}):
        assert propose(api, owner, path, invalid).status_code == 422
    assert propose(api, owner, path, FIRST, statement="Có 2 cửa hàng.").status_code == 422
    assert propose(api, owner, path, FIRST, statement="Có 12 cửa hàng và 13 quán.").status_code == 422
    assert propose(api, owner, path).status_code == 422
    assert propose(api, owner, path, *([FIRST] * 5)).status_code == 422
    assert not ideas(api, owner, path)
    made = accepted(propose(api, owner, path, FIRST | {"excerpt": quote}))
    [kept] = ideas(api, owner, path)
    for record in (made, kept):
        assert PRIVATE not in json.dumps(record, ensure_ascii=False)
        [source] = record["sources"]
        assert "text" not in source and source["paragraph"] == 2 and len(source["digest"]) == 64
        assert " ".join(normalize("NFC", source["excerpt"]).split()) == FIRST["excerpt"]
        for field in ("publisher", "document", "date", "rights"):
            assert source[field] == FIRST[field]


def test_same_publisher_or_relabelled_document_does_not_supply_an_independent_source(api):
    owner, path = setup_brand(api)
    editor = reader(api, owner, "editor")
    same_publisher = SECOND | {"publisher": FIRST["publisher"]}
    same_text = FIRST | {"publisher": SECOND["publisher"], "document": SECOND["document"]}
    for sources in ((FIRST,), (FIRST, same_publisher), (FIRST, same_text)):
        ident = accepted(propose(api, editor, path, *sources))["id"]
        accepted(challenge(api, owner, path, ident))
        row = next(item for item in ideas(api, owner, path) if item["id"] == ident)
        assert row["independent"] == 1 and row["challenge"] and not row["ready"] and not row["can_transfer"]
        assert transfer(api, owner, path, ident).status_code == 409
    assert not listed(api, owner, path, "observations")


def test_a_failed_handoff_writes_neither_an_observation_nor_a_conclusion(api):
    owner, path = setup_brand(api)
    editor = reader(api, owner, "editor")
    ident = accepted(propose(api, owner, path, FIRST, SECOND))["id"]
    accepted(challenge(api, editor, path, ident))
    publish_source(api, owner, path, "survey", FIRST)
    publish_source(api, owner, path, "different", SECOND | {"excerpt": "Các chủ tiệm hỏi giờ giao buổi tối."})
    publish_source(api, owner, path, "draft", SECOND, approve=False)
    assert transfer(api, editor, path, ident).status_code == 409
    assert not listed(api, owner, path, "observations") and not listed(api, owner, path, "conclusions")
    second = publish_source(api, owner, path, "correct", SECOND)
    change(api, owner, path, second, "withdrawn")
    assert transfer(api, editor, path, ident).status_code == 409
    assert not listed(api, owner, path, "observations") and not listed(api, owner, path, "conclusions")


def test_brand_client_and_actor_scope_on_every_step(api, agency):
    owner, base, ((contact, first), (_, other)) = agency
    path, sibling, foreign = [f"{base}/clients/{min(data['clients'])}/brands/{brand}/knowledge"
                              for data, brand in ((first, min(first["brands"])), (first, max(first["brands"])), (other, min(other["brands"])))]
    viewer = reader(api, owner, "viewer")
    ident = accepted(propose(api, owner, path, FIRST, SECOND))["id"]
    [seen] = ideas(api, viewer, path)
    assert seen["id"] == ident and not seen["can_challenge"] and not seen["can_transfer"]
    for actor in (viewer, contact, account(api, "Unrelated")):
        if actor != viewer:
            assert api.get(route(path), headers=actor["headers"]).status_code == 404
        assert propose(api, actor, path, FIRST).status_code == 404
        assert challenge(api, actor, path, ident).status_code == 404
        assert transfer(api, actor, path, ident).status_code == 404
    for elsewhere in (sibling, foreign):
        assert not ideas(api, owner, elsewhere)
        assert challenge(api, owner, elsewhere, ident).status_code == 404
        assert transfer(api, owner, elsewhere, ident).status_code == 404


def test_contact_details_are_hidden_from_the_receipts_and_the_list(api):
    owner, path = setup_brand(api)
    editor = reader(api, owner, "editor")
    email, phone = "panel@example.test", "0901234567"
    data = passage("Khảo sát " + email, "Báo cáo " + phone, f"Gửi lời mời qua {email} hoặc {phone}.")
    made = accepted(propose(api, owner, path, data | {"rights": "Nội bộ " + email}, statement="Liên hệ qua " + email))
    reply = accepted(challenge(api, editor, path, made["id"], alternative="Đổi số " + phone, missing="Xác nhận địa chỉ " + email))
    for result in (made, reply, ideas(api, owner, path)):
        text = json.dumps(result, ensure_ascii=False)
        assert email not in text and phone not in text and PRIVATE not in text


def test_challenges_follow_their_idea_across_page_boundaries(api):
    owner, path = setup_brand(api)
    editor = reader(api, owner, "editor")
    oldest = accepted(propose(api, owner, path, FIRST))["id"]
    newest = accepted(propose(api, owner, path, FIRST, SECOND))["id"]
    for body in ({"alternative": ""}, {"missing": " "}, {"alternative": "x" * 601}):
        assert challenge(api, editor, path, oldest, **body).status_code == 422
    accepted(challenge(api, editor, path, oldest))
    first = accepted(api.get(route(path), headers=owner["headers"], params={"limit": 1, "offset": 0}))
    last = accepted(api.get(route(path), headers=owner["headers"], params={"limit": 1, "offset": 1}))
    assert first["more"] and not last["more"]
    assert first["items"][0]["id"] == newest and first["items"][0]["challenge"] is None
    assert last["items"][0]["id"] == oldest and last["items"][0]["challenge"]["missing"] == GAP


def test_numbers_must_be_whole_and_keep_their_sign_decimal_and_unit():
    from app.research_desk import _intact_quote, _numbers

    line = "Tăng 5%, có 15% khách thích A và 12,5% thích B."
    assert not _intact_quote(line, "5% khách")
    assert not _intact_quote(line, "có 15")
    assert not _intact_quote(line, "5% thích B")
    assert _intact_quote(line, "5%")
    assert _intact_quote(line, "có 15% khách")
    assert not _intact_quote("Tỷ lệ -12,5 %", "12,5 %")
    assert _numbers("Giảm -12,5 % trong 3 tháng.") == {"-12,5%", "3"}
    assert _numbers("12,5%") != _numbers("12.5%")


def test_ambiguous_or_restricted_catalog_sources_never_grant_a_transfer(api):
    owner, path = setup_brand(api)
    editor = reader(api, owner, "editor")
    ident = accepted(propose(api, editor, path, FIRST, SECOND))["id"]
    accepted(challenge(api, owner, path, ident))
    publish_source(api, owner, path, "one", FIRST)
    publish_source(api, owner, path, "red", SECOND, visibility="restricted")
    assert not ideas(api, editor, path)[0]["can_transfer"]
    assert transfer(api, editor, path, ident).status_code == 409
    assert transfer(api, owner, path, ident).status_code == 409
    publish_source(api, owner, path, "eligible", SECOND)
    assert ideas(api, editor, path)[0]["can_transfer"]
    publish_source(api, owner, path, "duplicate", SECOND)
    assert transfer(api, editor, path, ident).status_code == 409
    assert not listed(api, owner, path, "observations")


def test_a_part_of_a_number_or_a_range_is_never_a_quote(api):
    owner, path = setup_brand(api)
    for line, cut, idea in (("Bán 1 250 000 đồng mỗi hộp", "250 000 đồng mỗi hộp", "Giá 250 000"), ("Doanh số –5% trong quý", "5% trong quý", "Tăng 5%"),
                            ("Khách tăng 5-10% mỗi tháng", "Khách tăng 5", "Khách tăng 5"), ("Quỹ 15 triệu mỗi tháng", "Quỹ 15", "Quỹ 15")):
        made = propose(api, owner, path, passage("Nhóm A", "Khảo sát", line) | {"excerpt": cut}, statement=idea)
        assert made.status_code == 422 and "cắt mất" in made.text, line
    for line, idea, status in (("Khách tăng 2-5% mỗi tháng", "Khách -5%", 422), ("Giai đoạn 2020-2021 bán chậm", "Năm 2021 bán chậm", 201),
                               ("Quỹ 12 nghìn mỗi hộp", "Quỹ 12 tỷ", 422), ("Quỹ 12 nghìn mỗi hộp", "Quỹ 12 nghìn", 201), ("Doanh số −5% trong quý", "Giảm –5%", 201)):
        assert propose(api, owner, path, passage("Nhóm A", "Khảo sát", line), statement=idea).status_code == status, (line, idea)


def test_one_site_or_one_text_with_small_edits_is_one_source(api):
    owner, path = setup_brand(api)
    site, desk = (passage(host, title, text) for host, title, text in (
        ("https://tin.example", "Bài một", "Có 12 cửa hàng muốn nhận hàng sớm."), ("kinhdoanh.tin.example", "Bài hai", "Chủ tiệm hỏi giờ giao buổi sáng.")))
    edited = passage("Nhóm B", "Bản đăng lại", FIRST["excerpt"].upper().replace(".", "!"))
    for pair in ((site, desk), (FIRST, edited)):
        accepted(propose(api, owner, path, *pair))
    assert [row["independent"] for row in ideas(api, owner, path)] == [1, 1]
    accepted(propose(api, owner, path, passage("mot.com.vn", "Bài", FIRST["excerpt"]), passage("hai.com.vn", "Bài", SECOND["excerpt"])))
    assert ideas(api, owner, path)[0]["independent"] == 2


def test_a_source_given_twice_is_handed_over_once(api):
    owner, path = setup_brand(api)
    publish_source(api, owner, path, "survey", FIRST)
    publish_source(api, owner, path, "interviews", SECOND)
    ident = accepted(propose(api, owner, path, FIRST, FIRST, SECOND))["id"]
    accepted(challenge(api, reader(api, owner, "editor"), path, ident))
    assert len(accepted(transfer(api, owner, path, ident))["observations"]) == 2


def test_an_invisible_mark_is_no_paragraph(api):
    owner, path = setup_brand(api)
    accepted(propose(api, owner, path, FIRST | {"text": "\ufeff\n" + FIRST["text"]}))
