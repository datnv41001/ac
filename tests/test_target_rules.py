"""V2-W01. Only approved revenue units and explicit company excerpts can seed targets."""

from app.sales_targets import account_name, target_amount


def test_revenue_target_requires_a_positive_whole_vnd_amount():
    kpi = {"name": "Doanh thu", "unit": "VND", "target": "100.00"}
    for fields, expected in (
        ({}, 100),
        ({"name": "  DOANH   THU RÒNG ", "target": "1"}, 1),
        ({"target": "9000000000000000"}, 9_000_000_000_000_000),
    ):
        amount = target_amount(kpi | fields)
        assert type(amount) is int and amount == expected

    for fields in (
        {"name": "Chi phí"}, {"name": "Tăng trưởng doanh thu"}, {"unit": "USD"},
        *({"target": value} for value in ("0", "-1", "0.5", "1.000001", "9000000000000001", "", "NaN", "Infinity")),
    ):
        assert target_amount(kpi | fields) is None, fields


def test_account_excerpt_is_one_explicit_company_without_contact_details():
    prefix = "Doanh nghiệp: "
    assert account_name(prefix + "Công ty An") == "Công ty An"
    assert account_name(prefix + "  Công ty Bình  ") == "Công ty Bình"
    assert account_name("Công ty An") is None
    for text in (
        "", "   ", "Công ty An\nCông ty Bình", "Công ty An\rLiên hệ",
        "Công ty\u200b An", "Công ty \u202eAn", "An @ Bình", "An care@example.com",
        "An 12345678", "An 0900 000 681", "An https://example.com",
    ):
        assert account_name(prefix + text) is None, repr(text)
