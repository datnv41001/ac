"""Two texts that look the same on the screen get the same QA warning, and a character nobody can see is named."""

import unicodedata

import pytest

from agency_fixtures import account, create
from app import text_hygiene
from app.revision_qa import content_digest
from identity_fixtures import invite_member
from test_c3_studio import studio_fixture as studio_fixture_base
from test_workforce import DATA, LOCAL, call_model, process_one, workforce as workforce_fixture

workforce = workforce_fixture
studio_fixture = studio_fixture_base

CLAIM = "Đây là ly tốt nhất."
WAYS = {
    "plain": CLAIM,
    "nfd": unicodedata.normalize("NFD", CLAIM),
    "no-break space": CLAIM.replace("tốt nhất", "tốt\u00a0nhất"),
    "two spaces": CLAIM.replace("tốt nhất", "tốt  nhất"),
    "zero width space": CLAIM.replace("tốt", "tố\u200bt"),
    "soft hyphen": CLAIM.replace("nhất", "nh\u00adất"),
}
FAMILY = "\U0001f468\u200d\U0001f469\u200d\U0001f467"
CLEAN = [
    "Gốm Bát Tràng, nung ở 1.200 độ.\nGiao trong 3 ngày; đổi trả miễn phí.",
    unicodedata.normalize("NFD", "Khóa học tiếng Nhật buổi tối"),
    f"Cả nhà cùng vui {FAMILY}!",
    "\u2764\ufe0f\u200d\U0001f525 \U0001f3f3\ufe0f\u200d\U0001f308 \U0001f469\U0001f3fd\u200d\U0001f4bb \U0001f642\u200d\u2194\ufe0f 1\ufe0f\u20e3 \u2122\ufe0f \u270c\U0001f3fd",
    "\U0001f3f4\U000e0067\U000e0062\U000e0065\U000e006e\U000e0067\U000e007f",
    "می\u200cخواهم",
]


def made(api, agency, preview, title="Bộ ly sứ", actor=None):
    owner, base, readers = agency
    body = {"title": title, "content": {"client_preview": preview}, "campaign_id": next(iter(readers[0][1]["campaigns"]))}
    path = base + "/deliverables/" + create(api, base + "/deliverables", actor or owner, body)["id"]
    return path, read(api, path, owner)


def read(api, path, actor):
    answer = api.get(path, headers=actor["headers"])
    assert answer.status_code == 200, answer.text
    return answer.json()


def test_one_sentence_in_six_ways_gets_one_warning(api, agency):
    documents = {way: made(api, agency, text)[1] for way, text in WAYS.items()}
    reports = {way: doc["qa_evidence"] for way, doc in documents.items()}
    assert reports["plain"]["findings"][0]["categories"] == ["superiority"]
    for way, text in WAYS.items():
        assert reports[way]["findings"] == reports["plain"]["findings"], way
        # The warning is about a copy: what is stored and signed is what the person wrote.
        assert documents[way]["content"]["client_preview"] == text
        assert reports[way]["content_digest"] == content_digest("Bộ ly sứ", text)
    assert len({r["content_digest"] for r in reports.values()}) == len(WAYS)
    assert {way: r["hidden_characters"] for way, r in reports.items() if "hidden_characters" in r} == {
        "zero width space": {"client_preview": {"total": 1, "items": [{"position": 13, "code": "U+200B", "name": "ZERO WIDTH SPACE"}]}},
        "soft hyphen": {"client_preview": {"total": 1, "items": [{"position": 17, "code": "U+00AD", "name": "SOFT HYPHEN"}]}},
    }


def test_a_hidden_character_in_place_of_a_space_hides_nothing(api, agency):
    plain = made(api, agency, CLAIM)[1]["qa_evidence"]["findings"]
    for text in ("Đây là ly\u200btốt nhất.", "Đây là ly tốt\u200bnhất.", "Đây là ly tốt \u200b nhất."):
        assert made(api, agency, text)[1]["qa_evidence"]["findings"] == plain, ascii(text)
    # Both kinds in one sentence: the two readings together lose no category, and a claim found twice is listed once.
    found = made(api, agency, "Ly t\u200bốt nhất, giá\u200brẻ.\nSố một.\nSố\u200b một.")[1]["qa_evidence"]["findings"]
    assert [(f["claim"], f["categories"]) for f in found] == [
        ("Ly tốt nhất, giárẻ.", ["superiority"]), ("Số một.", ["superiority"]), ("Số một.", ["superiority"]), ("Ly t ốt nhất, giá rẻ.", ["price"]),
    ]
    # A break inside one letter does not make the same sentence count twice.
    assert len(made(api, agency, "Ly tốt nhất cho bo\u200b\u0302\u0301.")[1]["qa_evidence"]["findings"]) == 1


def test_a_clean_document_keeps_its_report_and_the_title_is_checked_too(api, agency):
    for text in CLEAN:
        report = made(api, agency, text)[1]["qa_evidence"]
        assert set(report) == {"qa_revision", "content_digest", "ruleset_version", "evaluated_at", "state", "findings"}, text
        assert report["findings"] == []
    report = made(api, agency, "Mở bán thứ Hai.", title="Ly\u2060 số\u00a0một\u202e")[1]["qa_evidence"]
    assert [(f["field"], f["claim"]) for f in report["findings"]] == [("title", "Ly số một")]
    assert [i["code"] for i in report["hidden_characters"]["title"]["items"]] == ["U+2060", "U+202E"]
    assert "client_preview" not in report["hidden_characters"]


def test_an_old_approval_stands_until_a_new_assessment(api, agency, monkeypatch):
    owner, base, readers = agency
    editor = account(api, "HygieneEditor")
    invite_member(api, base, owner["headers"], editor["headers"], email=editor["email"], role="editor")
    with monkeypatch.context() as before:
        before.setattr(text_hygiene, "hidden", lambda text: {"total": 0, "items": []})  # the report as it was before this check
        path, doc = made(api, agency, "Lớp yoga\u200b buổi sáng.", title="Lịch tháng 5", actor=editor)
        api.post(path + "/submit", headers=editor["headers"]).raise_for_status()
        old = doc["qa_evidence"]
        verdict = {"decision": "approved", "expected_qa_revision": old["qa_revision"], "expected_content_digest": old["content_digest"]}
        api.post(path + "/review", headers=owner["headers"], json=verdict).raise_for_status()
    kept = read(api, path, owner)
    assert kept["qa_approved_digest"] == old["content_digest"] and "hidden_characters" not in kept["qa_evidence"]
    for actor in (readers[0][0], readers[1][0], account(api, "Outside")):
        assert api.post(path + "/assessment", headers=actor["headers"]).status_code == 404
    api.post(path + "/assessment", headers=owner["headers"]).raise_for_status()
    now = read(api, path, owner)
    assert now["qa_evidence"]["hidden_characters"]["client_preview"]["total"] == 1
    assert now["qa_evidence"]["findings"] == old["findings"] and now["qa_evidence"]["content_digest"] == old["content_digest"]
    assert now["qa_approved_digest"] is None and now["qa_approved_revision"] is None
    # The same report again takes nothing away: an approval given on it stays.
    api.post(path + "/review", headers=owner["headers"], json=verdict).raise_for_status()
    api.post(path + "/assessment", headers=owner["headers"]).raise_for_status()
    assert read(api, path, owner)["qa_approved_digest"] == old["content_digest"]


def test_a_quote_is_still_found_when_the_source_has_the_hidden_character(api, workforce):
    owner, alice, _, base, root, scope, bind, brief = workforce
    said = "Vở 80 trang tốt\u00ad nhất."
    api.put(root + "/briefs/" + brief["id"] + "/submission", headers=alice["headers"], json={**DATA, "sources": [{"label": "Thẻ sản phẩm", "excerpt": said}]}).raise_for_status()
    run = api.post(root + "/briefs/" + brief["id"] + "/run", headers=owner["headers"], json={})
    assert run.status_code == 200, run.text
    while process_one(bind, scope, LOCAL, call_model):
        pass
    did = api.get(root + "/runs/" + run.json()["id"], headers=owner["headers"]).json()["deliverable_id"]
    path = base + "/deliverables/" + did
    for preview in (said, "Vở 80 trang tốt nhất."):
        api.patch(path + "/draft", headers=owner["headers"], json={"title": "Vở kẻ ngang", "client_preview": preview}).raise_for_status()
        assert [f["status"] for f in read(api, path, owner)["qa_evidence"]["findings"]] == ["source_quote"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_a_marketing_run_reports_them_as_well(api, studio_fixture):
    owner, _, _, path, _, _ = studio_fixture
    view = api.get(path + "/studio", headers=owner["headers"]).json()
    view["groups"]["copy"]["headline"] = "GB-6060 cho\u200b công trình"
    api.patch(path + "/studio", headers=owner["headers"], json={"expected_revision": view["revision"], "groups": view["groups"]}).raise_for_status()
    report = read(api, path, owner)["qa_evidence"]
    assert report["content_evidence"]["statements"]
    assert report["hidden_characters"]["title"]["items"] == [{"position": 12, "code": "U+200B", "name": "ZERO WIDTH SPACE"}]


@pytest.mark.parametrize(
    "text,codes",
    [
        ("Mua ngay\U000e0068\U000e0069", ["U+E0068", "U+E0069"]),
        ("a\u202eb\u2066c\u2069", ["U+202E", "U+2066", "U+2069"]),
        ("tốt\u200d nhất\ufe0f", ["U+200D", "U+FE0F"]),
        ("\U0001f600\u200d\u200d\U0001f600", ["U+200D", "U+200D"]),
        ("\U0001f600\ufe0f\ufe0e\U000e0101", ["U+FE0E", "U+E0101"]),
        # A flag that is not one of the three real ones carries text nobody sees.
        ("\U0001f3f4\U000e0068\U000e0069\U000e007f", ["U+E0068", "U+E0069", "U+E007F"]),
        ("t\u034fốt \u3164nhất\x08", ["U+034F", "U+3164", "U+0008"]),
        ("سنة \u0601 2026", []),
    ],
)
def test_what_a_reader_cannot_see(text, codes):
    assert [i["code"] for i in text_hygiene.hidden(text)["items"]] == codes


def test_the_list_is_short_and_the_total_is_true():
    found = text_hygiene.hidden("ly" + "\u200b" * 5000)
    assert found["total"] == 5000 and [i["position"] for i in found["items"]] == list(range(3, 23))


def test_the_copy_keeps_lines_letters_and_emoji():
    copy = text_hygiene.comparable
    assert copy("Dòng\u2003 \tmột\r\n\r\nDòng\u200b hai") == "Dòng một\n\nDòng hai"
    assert copy("½ ﬁ Ａ Đ đ") == "½ ﬁ Ａ Đ đ"
    assert copy(f"{FAMILY} ốc") == f"{FAMILY} ốc"
    assert copy("o\u200b\u0302\u0301") == "ố" and copy("tốt\u3164nhất \u2800x") == "tốt nhất x"
