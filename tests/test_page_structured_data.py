"""MKT-11 · SEO/GEO — «Đối chiếu trang với structured data theo SKU. Tách biến thể với thành phần.» (AD-11, part two).

A staff member pastes the HTML of a rendered page. The answer compares, per SKU, what a visitor sees with the schema.org JSON-LD of the
same page, and keeps the variants of a product apart from the components of a set; the approved masters of the catalog are the arbiter.
"""
import json
from uuid import uuid4

import pytest

from agency_fixtures import account
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from test_marketing_catalog import approve, paths, save

GROUP = {"@type": "ProductGroup", "productGroupID": "TILE", "name": "Gạch men Hạ Long", "hasVariant": [
    {"@type": "Product", "sku": "TILE-W", "name": "Gạch men trắng", "offers": {
        "@type": "Offer", "availability": "https://schema.org/InStock", "price": "245000", "priceCurrency": "VND",
        "priceSpecification": {"@type": "UnitPriceSpecification", "price": 245000, "priceCurrency": "VND",
                               "referenceQuantity": {"@type": "QuantitativeValue", "value": "1", "unitCode": "MTK"}}}},
    {"@type": "Product", "sku": "TILE-G", "name": "Gạch men xám", "offers": {
        "@type": "Offer", "availability": "OutOfStock", "price": 260000.0, "priceCurrency": "VND"}}]}
BUNDLE = {"@type": "Product", "sku": "BATH", "name": "Bộ phòng tắm", "offers": {
    "@type": "Offer", "price": "5400000", "priceCurrency": "VND", "availability": "http://schema.org/InStock", "includesObject": [
        {"@type": "TypeAndQuantityNode", "amountOfThisGood": 1, "typeOfGood": {"@type": "Product", "sku": "MIRROR", "name": "Gương tròn"}},
        {"@type": "TypeAndQuantityNode", "amountOfThisGood": 6, "typeOfGood": {"@id": "#white"}}]}}
GROUP["hasVariant"][0]["@id"] = "#white"
BODY = """<main><section><h1>Gạch men <b>Hạ Long</b></h1><p>Mã: TILE</p><table>
<tr><td>Gạch men trắng<td>TILE-W<td><s>300.000 ₫</s> <span>245.000</span><sup>₫</sup> / m²<td>Còn hàng
<tr><td>Gạch men xám<td>TILE-G<td>260.000 đ<td>Hết hàng</table></section>
<section><h2>Bộ phòng tắm</h2><p>Mã sản phẩm: BATH</p><p>5.400.000 VND</p><p>Có sẵn</p><ul><li>1 × Gương tròn (MIRROR)</li></ul></section></main>
<footer>Giao hàng 30.000 ₫</footer><p hidden>TILE-W 1 ₫</p>"""


def page(*data, body=BODY):
    scripts = "".join('<script type="application/ld+json">' + (d if isinstance(d, str) else json.dumps(d)) + "</script>" for d in data)
    return "<!doctype html><html><head><title>TILE-W 9 ₫</title>" + scripts + "</head><body>" + body + "</body></html>"


def graph(change=None):
    data = json.loads(json.dumps({"@context": "https://schema.org", "@graph": [GROUP, BUNDLE]}))
    if change:
        change(*data["@graph"])
    return data


@pytest.fixture
def shop(api):
    """A building-materials brand with approved masters: one product with two variants, one set and one part of that set."""
    owner = account(api, "PageCheck")
    root, knowledge = paths(api, owner)

    def master(kind, code, **data):
        row = accepted(save(api, owner, root, kind, data, code=code))
        accepted(approve(api, owner, knowledge, row))
        return row

    tile = master("product", "TILE", name="Gạch men Hạ Long")
    for code, name in (("TILE-W", "Gạch men trắng"), ("TILE-G", "Gạch men xám")):
        master("variant", code, name=name, product=tile["id"])
    master("product", "BATH", name="Bộ phòng tắm")
    master("product", "MIRROR", name="Gương tròn")
    return owner, root


def check(api, shop, html, headers=None):
    owner, root = shop
    return api.post(root + "/page-check", headers=headers or owner["headers"], json={"html": html})


def found(report):
    return [(m["sku"], m["field"], m["problem"], m["page"], m["structured_data"]) for m in report["mismatches"]]


def test_a_matching_page_is_compared_per_sku_with_variants_apart_from_components(api, shop):
    report = accepted(check(api, shop, page(graph())))
    assert found(report) == [] and report["verdict"] == "match"
    items = {i["sku"]: i for i in report["products"]}
    assert set(items) == {"TILE", "TILE-W", "TILE-G", "BATH", "MIRROR"}
    white = items["TILE-W"]
    assert white["compared"] == ["sku", "name", "price", "currency", "unit", "availability"]
    # the struck price, the hidden paragraph, the title and the delivery fee are not the price of this SKU
    assert white["page"] == {"name": ["Gạch men trắng"], "price": ["245000"], "currency": ["VND"], "unit": ["m²"], "availability": ["available"]}
    assert items["TILE-G"]["page"]["availability"] == items["TILE-G"]["structured_data"]["availability"] == ["unavailable"]
    assert items["MIRROR"]["compared"] == ["sku", "name"] and items["BATH"]["page"]["price"] == ["5400000"]
    # the white tile is a variant of its product and, at the same time, a component of the set: two separate lists
    assert {f["sku"]: (f["variants"], f["components"], f["unresolved"]) for f in report["families"]} == {
        "TILE": (["TILE-G", "TILE-W"], [], []), "BATH": ([], ["MIRROR", "TILE-W"], [])}
    assert accepted(check(api, shop, page(graph()))) == report


def offer(group, n=0):
    return group["hasVariant"][n]["offers"]


@pytest.mark.parametrize("change, expected", [
    (lambda g, b: g["hasVariant"][0].update(name="Gạch men"), [("TILE-W", "name", "not_on_page", [], ["Gạch men"])]),
    (lambda g, b: b.update(name="Bộ phòng"), [("BATH", "name", "differs", ["Bộ phòng tắm"], ["Bộ phòng"])]),
    (lambda g, b: offer(g, 1).update(price="245000"), [("TILE-G", "price", "differs", ["260000"], ["245000"])]),
    (lambda g, b: offer(g, 1).update(price="260.000"), [("TILE-G", "price", "unreadable", [], ["260.000"]),
                                                      ("TILE-G", "price", "not_in_structured_data", ["260000"], [])]),
    (lambda g, b: b["offers"].update(priceCurrency="USD"), [("BATH", "currency", "differs", ["VND"], ["USD"])]),
    (lambda g, b: b["offers"].pop("priceCurrency"), [("BATH", "currency", "not_in_structured_data", ["VND"], [])]),
    (lambda g, b: offer(g)["priceSpecification"]["referenceQuantity"].update(unitCode="BX"), [("TILE-W", "unit", "differs", ["m²"], ["box"])]),
    (lambda g, b: offer(g).pop("priceSpecification"), [("TILE-W", "unit", "not_in_structured_data", ["m²"], [])]),
    (lambda g, b: offer(g, 1).update(availability="https://schema.org/InStock"),
     [("TILE-G", "availability", "differs", ["unavailable"], ["available"])]),
    (lambda g, b: b["offers"].pop("availability"), [("BATH", "availability", "not_in_structured_data", ["available"], [])]),
    (lambda g, b: g["hasVariant"].pop(1), [("TILE-G", "sku", "not_in_structured_data", ["TILE-G"], [])]),
    (lambda g, b: g["hasVariant"][1].update(sku="TILE-X"), [("TILE-G", "sku", "not_in_structured_data", ["TILE-G"], []),
                                                           ("TILE-X", "sku", "not_on_page", [], ["TILE-X"]),
                                                           ("TILE-X", "relation", "not_in_catalog", [], ["variant of TILE"])]),
    (lambda g, b: g["hasVariant"][1].pop("sku"), [(None, "sku", "missing", [], ["Gạch men xám"]),
                                                 ("TILE-G", "sku", "not_in_structured_data", ["TILE-G"], [])]),
])
def test_every_mismatch_is_listed_with_both_values(api, shop, change, expected):
    report = accepted(check(api, shop, page(graph(change))))
    assert found(report) == expected and report["verdict"] == "mismatch"


def test_a_component_is_never_taken_for_a_variant_nor_the_reverse(api, shop):
    def swap(group, bundle):
        mirror = bundle["offers"]["includesObject"].pop(0)["typeOfGood"]
        group["hasVariant"].append(mirror)
        group["offers"] = {"@type": "Offer", "includesObject": {"@type": "TypeAndQuantityNode", "typeOfGood": group["hasVariant"].pop(1)}}

    report = accepted(check(api, shop, page(graph(swap))))
    assert found(report) == [("MIRROR", "relation", "product_listed_as_variant", [], ["variant of TILE"]),
                             ("TILE-G", "relation", "variant_listed_as_component", [], ["component of TILE"]),
                             ("TILE-G", "relation", "variant_not_linked", [], [])]
    assert report["mismatches"][-1]["catalog"] == ["variant of TILE"]
    family = next(f for f in report["families"] if f["sku"] == "TILE")
    assert (family["variants"], family["components"], family["unresolved"]) == (["TILE-W"], [], ["MIRROR", "TILE-G"])
    # a component that names no SKU cannot be listed, so it is reported and not dropped
    for good in ({"@type": "TypeAndQuantityNode", "typeOfGood": {"@id": "#gone"}}, {"@type": "Product", "sku": "MIRROR", "name": "Gương tròn"}):
        report = accepted(check(api, shop, page(graph(lambda group, bundle: bundle["offers"]["includesObject"].append(good)))))
        assert found(report) == [(None, "relation", "component_without_sku", [], ["component of BATH"])]


def test_another_industry_reads_the_reverse_link_and_shows_several_prices(api, shop):
    """A coffee roaster: variants point at their group, dollars, a price for 250 g, and a second price in the same card."""
    owner = shop[0]
    root, knowledge = paths(api, owner)
    beans = accepted(save(api, owner, root, "product", {"name": "House blend"}, code="BLEND"))
    accepted(approve(api, owner, knowledge, beans))
    accepted(approve(api, owner, knowledge, accepted(save(api, owner, root, "variant", {"name": "House blend dark", "product": beans["id"]}, code="BLEND-D"))))
    data = {"@type": ["Product"], "sku": "BLEND-D", "name": "House blend dark", "inProductGroupWithID": "BLEND", "offers": [
        {"@type": "Offer", "availability": "PreOrder", "priceSpecification": [
            {"price": 15.5, "priceCurrency": "USD", "referenceQuantity": {"value": 250, "unitCode": "GRM"}},
            {"price": 19, "priceCurrency": "USD", "priceType": "https://schema.org/StrikethroughPrice"}]}]}
    body = '<article data-sku="BLEND-D"><h3>House Blend Dark</h3><p>$15.50 / 250 g</p><p>Pre-order</p>%s</article>'
    good = accepted(check(api, (owner, root), page(data, body=body % "")))
    assert (good["verdict"], good["families"]) == ("match", [{"sku": "BLEND", "variants": ["BLEND-D"], "components": [], "unresolved": []}])
    report = accepted(check(api, (owner, root), page(data, body=body % "<p>Member price $14</p>")))
    assert found(report) == [("BLEND-D", "price", "differs", ["14", "15.5"], ["15.5"])]


@pytest.mark.parametrize("shown, price, currency, unit", [
    ("1.250.000đ/hộp", "1250000", "VND", "BX"), ("Giá 1,250,000 VNĐ", "1250000.00", "VND", None), ("12,34 € per piece", "12.34", "EUR", "C62"),
    ("US$1,250.50", 1250.5, "USD", None), ("120.000\u00a0₫ / 10 viên", 120000, "VND", ("10", "H87")), ("C$ 7", 7, "CAD", None)])
def test_a_price_is_read_as_the_visitor_reads_it(api, shop, shown, price, currency, unit):
    spec = {"@type": "UnitPriceSpecification", "price": price, "priceCurrency": currency}
    if unit:
        value, code = unit if isinstance(unit, tuple) else (1, unit)
        spec["referenceQuantity"] = {"value": value, "unitCode": code}
    data = {"@type": "Product", "sku": "MIRROR", "name": "Gương tròn", "offers": {"@type": "Offer", "priceSpecification": spec}}
    body = "<h1>Gương tròn</h1><p>Mã: MIRROR</p><p>5 đĩa</p><p>" + shown + "</p>"
    report = accepted(check(api, shop, page(data, body=body)))
    assert found(report) == [] and {"price", "currency"} <= set(report["products"][0]["compared"])
    wrong = accepted(check(api, shop, page(data, body=body.replace("7", "8").replace("1", "2"))))
    assert [m["field"] for m in wrong["mismatches"]][:1] == ["price"]


def test_the_set_keeps_its_own_price_when_its_part_stands_beside_it(api, shop):
    """The part is named at the same level as the set; a group known by its ID only still owns the heading above its variants."""
    body = "<div><h1>Bộ phòng tắm</h1><p>BATH</p><p>5.400.000 VND</p><p>Còn hàng</p><p>Gương tròn (MIRROR)</p></div>"
    data = graph(lambda group, bundle: bundle["offers"]["includesObject"].pop(1))["@graph"][1]
    assert found(accepted(check(api, shop, page(data, body=body)))) == []
    body = BODY.split("<section><h2>")[0].replace("<p>Mã: TILE</p>", "")
    report = accepted(check(api, shop, page(graph()["@graph"][0], body=body.replace("Hạ Long", "Đồng Nai"))))
    assert found(report) == [("TILE", "name", "differs", ["Gạch men Đồng Nai"], ["Gạch men Hạ Long"])]


def test_a_lone_sku_that_is_not_shown_and_a_variant_of_another_product(api, shop):
    """A page of one SKU is compared even when the SKU itself is not printed; a variant hung under the wrong product is named."""
    data = {"@type": "Product", "sku": "TILE-W", "name": "Gạch men trắng", "isVariantOf": {"@type": "ProductGroup", "productGroupID": "BATH"},
            "offers": {"@type": "AggregateOffer", "lowPrice": 245000, "highPrice": 300000, "priceCurrency": "VND"}}
    body = "<h1>Gạch men trắng</h1><p>Từ 245.000 ₫ đến 310.000 ₫</p>"
    alone = accepted(check(api, shop, page({k: v for k, v in data.items() if k != "isVariantOf"}, body=body)))
    assert found(alone) == [("TILE-W", "price", "differs", ["245000", "310000"], ["245000", "300000"]),
                            ("TILE-W", "sku", "not_on_page", [], ["TILE-W"])]
    moved = accepted(check(api, shop, page(data, body=body.replace("310", "300") + "<p>TILE-W</p>")))
    assert found(moved) == [("TILE-W", "relation", "variant_of_another_product", [], ["variant of BATH"])]
    assert moved["families"] == [{"sku": "BATH", "variants": [], "components": [], "unresolved": ["TILE-W"]}]


def test_a_page_that_cannot_be_compared_is_never_a_match(api, shop):
    empty = accepted(check(api, shop, "<p>Welcome</p>"))
    assert (empty["verdict"], empty["products"]) == ("nothing_to_compare", [])
    broken = accepted(check(api, shop, page("{not json", body="<p>Welcome</p>")))
    assert (broken["verdict"], found(broken)) == ("mismatch", [(None, "structured_data", "invalid_json", [], [])])
    assert check(api, shop, "<div>" * 300).status_code == 422
    assert check(api, shop, "").status_code == 422


def test_structured_data_that_contradicts_itself_or_shows_nothing_is_never_a_match(api, shop):
    def tile(price, **more):
        return {"@type": "Product", "sku": "TILE-W", "name": "Gạch men trắng", "offers": {"@type": "Offer", "price": price, "priceCurrency": "VND"}, **more}

    body = "<h1>Gạch men trắng</h1><p>TILE-W</p><p>245.000 ₫</p>"
    # two plugins describe the same node with two prices, in either order
    for prices in (("245000", "999000"), ("999000", "245000")):
        report = accepted(check(api, shop, page(*[tile(p, **{"@id": "#tile"}) for p in prices], body=body)))
        assert found(report) == [("TILE-W", "price", "differs", ["245000"], ["245000", "999000"])]
    # one node split over two blocks is still one product
    whole = tile("245000", **{"@id": "#tile"})
    parts = [{k: whole[k] for k in keys} for keys in (("@id", "@type", "sku"), ("@id", "@type", "name", "offers"))]
    assert found(accepted(check(api, shop, page(*parts, body=body)))) == []
    groups = [{"@type": "ProductGroup", "productGroupID": code, "name": "Old name"} for code in ("TILE", "BATH")]
    silent = accepted(check(api, shop, page(*groups, body="<p>Welcome</p>")))
    assert found(silent) == [("BATH", "sku", "not_on_page", [], ["BATH"]), ("TILE", "sku", "not_on_page", [], ["TILE"])]
    bare = accepted(check(api, shop, page(*[{k: g[k] for k in ("@type", "productGroupID")} for g in groups], body="<p>Welcome</p>")))
    assert (bare["verdict"], found(bare)) == ("nothing_to_compare", [])


def test_units_and_currencies_belong_to_their_price(api, shop):
    """The price per box and the price per m² are swapped: the same amounts and the same units, but not the same offer."""
    def tile(*prices):
        return {"@type": "Product", "sku": "TILE-W", "name": "Gạch men trắng", "offers": {"@type": "Offer", "priceSpecification": [
            {"price": price, "priceCurrency": currency, "referenceQuantity": {"value": 1, "unitCode": unit}} for price, currency, unit in prices]}}

    body = "<h1>Gạch men trắng</h1><p>TILE-W</p><p>245.000 ₫/m²</p><p>980.000 ₫/hộp</p>"
    assert found(accepted(check(api, shop, page(tile((245000, "VND", "MTK"), (980000, "VND", "BX")), body=body)))) == []
    assert found(accepted(check(api, shop, page(tile((245000, "VND", "BX"), (980000, "VND", "MTK")), body=body)))) == [
        ("TILE-W", "unit", "differs", ["box (980000)", "m² (245000)"], ["box (245000)", "m² (980000)"])]
    body = "<h1>Gạch men trắng</h1><p>TILE-W</p><p>$10 / box</p><p>12 € / box</p>"
    assert found(accepted(check(api, shop, page(tile((10, "AUD", "BX"), (12, "EUR", "BX")), body=body)))) == []
    assert found(accepted(check(api, shop, page(tile((10, "EUR", "BX"), (12, "USD", "BX")), body=body)))) == [
        ("TILE-W", "currency", "differs", ["EUR (12)", "USD (10)"], ["EUR (10)", "USD (12)"])]


def test_an_offer_with_its_own_sku_speaks_for_that_sku(api, shop):
    """Many shops declare one product and give every offer the SKU of a variant."""
    data = {"@type": "Product", "sku": "TILE", "name": "Gạch men Hạ Long", "offers": [
        {"@type": "Offer", "sku": sku, "name": name, "price": price, "priceCurrency": "VND", "availability": stock}
        for sku, name, price, stock in (("TILE-W", "Gạch men trắng", 245000, "InStock"), ("TILE-G", "Gạch men xám", 250000, "OutOfStock"))]}
    report = accepted(check(api, shop, page(data, body=BODY.split("<section><h2>")[0].replace(" / m²", ""))))
    assert found(report) == [("TILE-G", "price", "differs", ["260000"], ["250000"]),
                             ("TILE-G", "relation", "variant_not_linked", [], []), ("TILE-W", "relation", "variant_not_linked", [], [])]


def test_a_delivery_fee_in_the_footer_is_not_the_price_of_the_only_product(api, shop):
    data = {"@type": "Product", "sku": "MIRROR", "name": "Gương tròn", "offers": {"@type": "Offer", "price": 900000, "priceCurrency": "VND"}}
    footer = "<footer><p>Giao hàng 30.000 ₫</p></footer>"
    assert found(accepted(check(api, shop, page(data, body="<main><h1>Gương tròn</h1><p>MIRROR</p><p>900.000 ₫</p></main>" + footer)))) == []
    card = "<article><h3>Gương tròn</h3><p>MIRROR</p><footer>910.000 ₫</footer></article>"
    assert found(accepted(check(api, shop, page(data, body=card)))) == [("MIRROR", "price", "differs", ["910000"], ["900000"])]


def test_extreme_input_is_refused_quickly(api, shop):
    shared = {"@id": "#offer", "@type": "Offer", "priceSpecification": [{"price": 1}] * 4000}
    many = {"@graph": [shared] + [{"@type": "Product", "sku": "TILE", "offers": {"@id": "#offer"}}] * 1000}
    assert check(api, shop, page(many)).status_code == 422
    assert check(api, shop, "".join(f"<p data-sku=S{n}>x</p>" for n in range(201))).status_code == 422
    owner, root = shop
    for body in ('{"html": 5}', '{"html": "x", "url": "https://example.com"}', "[]"):
        reply = api.post(root + "/page-check", headers={**owner["headers"], "content-type": "application/json"}, content=body)
        assert reply.status_code == 422


def test_only_an_approved_master_decides_and_a_restricted_one_stays_unknown(api, shop):
    owner, root = shop
    knowledge = root.replace("/catalog", "/knowledge")
    bath = next(i["id"] for i in api.get(root + "/items", headers=owner["headers"], params={"kind": "product"}).json()["items"] if i["code"] == "BATH")
    moved = accepted(save(api, owner, root, "variant", {"name": "Gạch men xám", "product": bath}, code="TILE-G", expected_revision=1))
    assert found(accepted(check(api, shop, page(graph())))) == []  # the draft does not count yet
    accepted(approve(api, owner, knowledge, moved))
    assert found(accepted(check(api, shop, page(graph())))) == [
        ("TILE-G", "relation", "variant_of_another_product", [], ["variant of TILE"]), ("TILE-G", "relation", "variant_not_linked", [], [])]
    secret = accepted(save(api, owner, root, "product", {"name": "Bồn mới"}, code="SECRET-9", visibility="restricted"))
    accepted(approve(api, owner, knowledge, secret))
    viewer = account(api, "PageViewer")
    invite_member(api, root.split("/clients/")[0], owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    html = "<p>SECRET-9</p>"
    assert found(accepted(check(api, shop, html))) == [("SECRET-9", "sku", "not_in_structured_data", ["SECRET-9"], [])]
    hidden = accepted(check(api, shop, html, viewer["headers"]))
    assert (hidden["verdict"], hidden["products"]) == ("nothing_to_compare", [])


def test_only_staff_of_the_brand_read_the_check(api, shop):
    owner, root = shop
    html = page(graph())
    base, client_id = root.split("/clients/")[0], root.split("/clients/")[1].split("/")[0]
    viewer, customer = account(api, "PageViewer"), account(api, "PageCustomer")
    invite_member(api, base, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    invite_member(api, base, owner["headers"], customer["headers"], email=customer["email"], role="client_viewer", client_id=client_id)
    assert accepted(check(api, shop, html, viewer["headers"]))["verdict"] == "match"
    assert check(api, shop, html, customer["headers"]).status_code == 404
    assert check(api, shop, html, account(api, "PageStranger")["headers"]).status_code == 404
    # another customer of the same tenant: its brand does not know these masters, and its path does not open this brand
    other, _ = paths(api, owner)
    unknown = accepted(check(api, (owner, other), html))
    assert {p["catalog"] for p in unknown["products"]} == {None}
    assert {m["problem"] for m in unknown["mismatches"]} == {"not_in_catalog"}
    crossed = root.replace(client_id, other.split("/clients/")[1].split("/")[0])
    assert check(api, (owner, crossed), html).status_code == 404
    assert check(api, (owner, root.replace(root.split("/brands/")[1].split("/")[0], str(uuid4()))), html).status_code == 404


def unit_price(amount, currency, code, quantity=1, **terms):
    return {"@type": "UnitPriceSpecification", "price": amount, "priceCurrency": currency,
            "referenceQuantity": {"@type": "QuantitativeValue", "value": quantity, "unitCode": code}, **terms}


def mirror_prices(api, shop, shown, *specs):
    data = {"@type": "Product", "sku": "MIRROR", "name": "Gương tròn",
            "offers": {"@type": "Offer", "priceSpecification": list(specs)}}
    return accepted(check(api, shop, page(data, body="<h1>Gương tròn</h1><p>MIRROR</p>" + shown)))


def test_equal_amounts_keep_their_currency_and_unit_together(api, shop):
    shown = "<p>10 USD / hộp</p><p>10 EUR / kg</p>"
    usd, eur = unit_price(10, "USD", "BX"), unit_price("10.00", "EUR", "KGM")
    # Specification order is immaterial. Former and member offers do not replace the two selling prices.
    extras = (unit_price(14, "EUR", "KGM", priceType="RegularPrice"),
              unit_price(8, "USD", "BX", validForMemberTier={"@type": "MemberProgramTier", "name": "Gold"}))
    annotated = shown + "<p>Giá niêm yết 14 EUR / kg</p><p>Thành viên 8 USD / hộp</p>"
    good = mirror_prices(api, shop, annotated, eur, *extras, usd)
    assert (good["verdict"], found(good)) == ("match", [])
    item, = good["products"]
    assert item["page"]["price"] == item["structured_data"]["price"] == ["10"]
    assert item["reference_prices"] == [{"type": "RegularPrice", "amount": "14", "currency": "EUR"}]
    assert item["member_prices"] == [{"type": "member", "amount": "8", "currency": "USD"}]
    # The sets of amounts, currencies and units are identical. Only the pairing changed.
    swapped = mirror_prices(api, shop, annotated, unit_price(10, "EUR", "BX"), *extras, unit_price(10, "USD", "KGM"))
    assert swapped["verdict"] == "mismatch"
    mismatch, = found(swapped)
    assert mismatch[:3] == ("MIRROR", "unit", "differs")
    assert mismatch[3] and mismatch[4] and mismatch[3] != mismatch[4]


@pytest.mark.parametrize("quantity", ["invalid", 0])
def test_invalid_reference_quantity_cannot_be_read_as_one(api, shop, quantity):
    shown = "<p>10 USD / hộp</p>"
    good = mirror_prices(api, shop, shown, unit_price(10, "USD", "BX"))
    assert (good["verdict"], found(good)) == ("match", [])
    bad = mirror_prices(api, shop, shown, unit_price(10, "USD", "BX", quantity))
    assert bad["verdict"] == "mismatch"
    assert any(row[:3] == ("MIRROR", "price", "unreadable") for row in found(bad))
