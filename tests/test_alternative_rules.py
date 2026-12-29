"""V2-M03. Compare approved terms at the customer's original quantity."""
from app.rfq_alternatives import compatible_price, same_family


def test_only_the_variant_may_change_within_the_approved_placement():
    original = dict(product="product-v1", variant="blue", market="market-v1",
                    channel="web", locale="vi-VN", region="HN")
    candidate = dict(original, variant="green", region="Hà Nội")
    assert same_family(original, candidate)
    assert same_family(dict(original, variant=None), candidate)
    for changed in (dict(product="product-v2"), dict(variant=None), dict(variant="blue"),
                    dict(market="market-v2"), dict(channel="store"), dict(locale="en-US"),
                    dict(region="HCM")):
        assert not same_family(original, candidate | changed)
    assert (original["variant"], original["region"], candidate["region"]) == ("blue", "HN", "Hà Nội")


def test_alternative_must_cover_requested_quantity_without_rounding_or_unit_conversion():
    original = dict(currency="VND", amount_minor=430_000, basis_quantity="1", tax="included",
                    unit="box", moq="5", tier_min="5", tier_max="10", conditions=[])
    # The customer wants three boxes. Raising that to the original minimum would hide this option.
    candidate = dict(original, amount_minor=490_000, moq="2", tier_min="3", tier_max="4")
    assert compatible_price(original, candidate, "3")
    assert compatible_price(original, candidate, "4")
    assert not compatible_price(original, candidate, "5")
    for changed in (dict(currency="USD"), dict(tax="excluded"), dict(unit="piece"),
                    dict(basis_quantity="2"), dict(moq="4"), dict(tier_min="4")):
        assert not compatible_price(original, candidate | changed, "3")
    bulk = dict(original, unit="kg")
    variable = dict(candidate, unit="kg", moq="3.125", tier_min="2", tier_max=None)
    assert not compatible_price(bulk, variable, "3.124")
    assert compatible_price(bulk, variable, "3.125")
    assert compatible_price(bulk, variable, "3.126")
