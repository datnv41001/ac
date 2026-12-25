import json
from html.parser import HTMLParser

import pytest
from fastapi import HTTPException
from app import business_intake, production_landing
from scripts.moc_rfq_review import BLOBS, FOLDER, ROOT, build, read_sources


class Page(HTMLParser):
    def __init__(self, data):
        super().__init__()
        self.elements = []
        self.feed(data.decode())

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


def test_three_layouts_one_claim_set_and_one_action():
    bundle = build()
    for layout in ("project", "specification", "quick"):
        raw = bundle[layout + ".html"]
        html = raw.decode()
        page = Page(raw)
        assert sum(tag == "button" for tag, _ in page.elements) == 1
        assert sum(tag == "h1" for tag, _ in page.elements) == 1
        visible_html = html.split("</head>", 1)[1]
        # A long layout names the one action twice: the link at the top and the button of the form it leads to.
        links = [attrs["href"] for tag, attrs in page.elements if tag == "a"]
        assert links == ([] if layout == "quick" else ["#request"]) and visible_html.count("Yêu cầu báo giá") == 1 + len(links)
        assert "số hộp dự kiến, khu vực giao hàng và thời điểm cần hàng" in visible_html
        assert "liên hệ với chúng tôi" not in html
        assert "430.000 VND / 1 hộp, đã gồm thuế" in html
        assert "Xác nhận số lượng trước khi đặt." in html
        assert 'connect-src \'none\'' in html
        assert not any("src" in attrs for _, attrs in page.elements)
        assert [attrs["name"] for _, attrs in page.elements if "data-answer" in attrs] == ["box_count", "destination", "need_date"]
        assert all("required" in attrs for _, attrs in page.elements if "data-answer" in attrs)
    assert bundle["quick.html"].index(b'<form') < bundle["quick.html"].index(b'<section')
    assert bundle["specification.html"].index(b'<section class="terms"') < bundle["specification.html"].index(b'<section class="usage"')


def test_synthetic_submit_to_sales_mapping_and_stop():
    editorial = json.loads(build()["brief-content-seo.json"])
    c = editorial["intake"]
    valid = {"box_count": 8, "destination": "north", "need_date": "2"}
    assert business_intake.validate_answers(c, c["digest"], valid, True) == {"quantity": 8, "location": "north", "required_date": "2"}
    incomplete = []
    for key in valid:
        answers = valid.copy()
        del answers[key]
        incomplete.append((answers, True))
    for answers, consent in incomplete + [(valid | {"box_count": 0}, True), (valid, False)]:
        with pytest.raises(HTTPException):
            business_intake.validate_answers(c, c["digest"], answers, consent)


def test_source_and_handoff_integrity(tmp_path):
    sources = read_sources(ROOT / FOLDER)
    packet = build()
    ticket = packet["sales.md"].decode()
    for fact in ["MOC-12", "veneer", "Dùng trong nhà.", "430.000 VND / 1 hộp", "đã gồm thuế", "1 hộp",
                 "Xác nhận số lượng trước khi đặt.", "HN", "F1", "F2", "Chưa có khách gửi form"]:
        assert fact in ticket
    assert all(json.loads(packet["sources.json"])["git_blobs"][p] for p in sources)
    for filename in BLOBS:
        (tmp_path / filename).write_bytes((ROOT / FOLDER / filename).read_bytes())
    (tmp_path / "landing-review.json").write_text("{}")
    with pytest.raises(ValueError, match="registered Git blob"):
        build(tmp_path)


def test_invalid_layout_fails_closed():
    e = json.loads(build()["brief-content-seo.json"])
    with pytest.raises(ValueError, match="Unknown landing layout"):
        production_landing.produce(e, {"buyer_action":"rfq","selling_unit":"box","product_id":"x"},
                                   {"locale":"vi-VN"}, layout="unknown")


def test_service_layout_preserves_appointment_and_escapes_untrusted_text():
    groups = {"copy": {"headline": "<service>", "value_proposition": "Check availability",
                       "benefit": "A visit", "commercial_terms": "Terms apply", "call_to_action": "Request an appointment"},
              "seo": {"page_title": "Service", "meta_description": "Ask for an appointment"}}
    plan = {"product_id": "service-dev", "buyer_action": "appointment", "selling_unit": "visit"}
    model, files = production_landing.produce(groups, plan, {"locale": "en-US", "brand": "<demo>"}, layout="project")
    html = files["landing.html"][1].decode()
    assert model["kind"] == "appointment" and model["sections"] == groups["copy"]
    assert "&lt;service&gt;" in html and "&lt;demo&gt;" in html
    assert 'Request an appointment</button>' in html and "how many boxes" not in html
