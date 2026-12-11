"""Bring evaluation briefs to the Strategy journey in the case shape its fixtures build from, with the brief's own content."""

CHANNEL_ACTION = {"trang sản phẩm": "purchase", "trang báo giá": "rfq", "trang đặt lịch": "appointment", "trang đăng ký mẫu": "sample_request", "trang ghi danh": "registration"}
SHARED = ("company", "product", "sku", "audience", "objective", "kpi", "cta", "market", "locale", "region", "channel", "hypotheses", "kpi_method", "kpi_unit", "kpi_window")


def _qualifiers(text):
    return [text] if isinstance(text, str) else list(text)


def brief_case(source):
    """An evaluation brief with two facts, a description and a price, as the case the journey fixtures build from.

    The holdout names no buyer action and says it through the channel instead; the frozen set names both.
    """
    description, price = source["facts"]
    terms = {key: value for key, value in price["price"].items() if value is not None}
    return {
        "id": source["id"],
        "buyer_action": source.get("buyer_action") or CHANNEL_ACTION[source["channel"]],
        **{key: source[key] for key in SHARED},
        "facts": [
            {"wording": description["wording"], "qualifiers": _qualifiers(description["qualifiers"])},
            {"category": "price", "wording": price["wording"], "qualifiers": _qualifiers(price["qualifiers"]), "quantity": price["quantity"], "price": terms},
        ],
    }
