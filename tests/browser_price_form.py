"""Who types a price finds "Lượt" in the form and sees that "Dịch vụ" leaves the unit open (AD-49)."""
import os
from pathlib import Path

from playwright.sync_api import expect
import pytest

from agency_fixtures import account, api  # noqa: F401
from browser_c3_content_gate import client  # noqa: F401 -- file-backed browser database
from browser_decision_screens import screen
from knowledge_fixtures import scope

WORDS = ["Cái", "Hộp", "m²", "Tấn", "kg", "Lượt", "Người", "Máy", "Tháng", "Năm", "Dịch vụ (chưa rõ cách tính)"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_the_price_form_offers_a_visit_and_marks_the_vague_unit(api, monkeypatch):  # noqa: F811
    monkeypatch.setenv("AMC_BROWSER_TEST_URL", "http://127.0.0.1:9")  # the catalogue journey reads it at import; its form helper needs no server
    from browser_catalog import enter_item

    owner = account(api, "PriceForm")
    parts = scope(api, owner, "Đội Kỹ Thuật Sen").split("/")
    folder = os.getenv("AMC_PRICE_FORM_EVIDENCE")
    with screen(owner, owner["tenant"], "knowledge") as page:
        page.locator("#knowledge-client").select_option(parts[5])
        page.locator("#knowledge-brand").select_option(parts[7])
        expect(page.locator("#knowledge-edit")).to_be_visible()
        page.locator("#catalog-drawer > summary").press("Enter")
        pane = page.locator("#catalog-pane")
        enter_item(pane, "service", {"name": "Bảo trì quạt trần", "code": "QUAT"})
        enter_item(pane, "market", {"name": "Việt Nam", "code": "VN", "locales": "vi-VN"})
        place = {"product": ("Bảo trì quạt trần",), "market": ("Việt Nam",), "locale": "vi-VN", "region": "VN-DN", "channel": "web"}
        enter_item(pane, "policy", {**place, "warranty": "12 tháng"})
        pane.get_by_label("Loại dữ liệu").select_option("offer")
        pane.get_by_role("button", name="Thêm mới", exact=True).click()
        unit = pane.locator(".catalog-form [name=unit]")
        assert unit.locator("option").all_text_contents() == WORDS
        unit.select_option("visit")
        for width, height in ((1440, 900), (820, 1180), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme)
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                unit.scroll_into_view_if_needed()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                if folder:
                    Path(folder).mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=str(Path(folder) / f"price-form-{width}-{theme}.png"))
        enter_item(pane, "offer", {**place, "policy": ("12 tháng",), "currency": "VND", "amount": "117000", "unit": "visit", "basis_quantity": "1",
                                   "moq": "1", "tier_min": "1", "tax": "included"}, approve=False)
        expect(pane.locator(".catalog-detail dd").get_by_text("Lượt", exact=True)).to_be_visible()
