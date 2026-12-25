"""MKT-11: the page check reads every kind of schema.org price and its dates. Only the selling price is compared with the page; a former,
maximum, advertised, invoice or member price is listed apart, and a price outside its dates is never reported as a match."""
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

import pytest

from agency_fixtures import account
from app.knowledge_store import Store
from identity_fixtures import invite_member
from knowledge_fixtures import accepted
from test_marketing_catalog import paths
from test_page_structured_data import check, found, page

NOON = datetime(2026, 12, 25, 5, 0, tzinfo=timezone.utc)  # 12:00 in Viet Nam
MEMBER = {"@type": "MemberProgramTier", "name": "Gold"}
RAINCOAT = "<main><h1>Áo mưa bộ</h1><p>Mã: RAIN-1</p><p>Giá 150.000 ₫</p>%s</main>"


@pytest.fixture
def desk(api, monkeypatch):
    owner = account(api, "PriceTerms")
    root, _ = paths(api, owner)
    held = {"now": NOON}
    monkeypatch.setattr(Store, "now", lambda self: held["now"])
    return owner, root, held


def raincoat(*specs, **offer):
    """A shop for rain clothes that sells at 150.000 ₫."""
    offer = {"@type": "Offer", "price": "150000", "priceCurrency": "VND", **offer}
    if specs:
        offer["priceSpecification"] = [{"@type": "UnitPriceSpecification", "priceCurrency": "VND", **spec} for spec in specs]
    return {"@context": "https://schema.org", "@type": "Product", "sku": "RAIN-1", "name": "Áo mưa bộ", "offers": {k: v for k, v in offer.items() if v is not None}}


def report_of(api, desk, data, extra="", body=RAINCOAT):
    return accepted(check(api, desk[:2], page(data, body=body % extra if "%s" in body else body)))


def problems(rows):
    return [(r["problem"], r["structured_data"], r.get("prices")) for r in rows]


@pytest.mark.parametrize("written, kind", [
    ("https://schema.org/RegularPrice", "RegularPrice"), ("MaximumRetailPrice", "MaximumRetailPrice"), ("schema:StrikethroughPrice", "StrikethroughPrice"),
    ("http://schema.org/ListPrice", "ListPrice"), ("MSRP", "MSRP"), ("https://schema.org/SRP", "SRP"), ({"@id": "https://schema.org/MinimumAdvertisedPrice"}, "MinimumAdvertisedPrice"),
    ("InvoicePrice", "InvoicePrice"), ("Giá niêm yết", "Giá niêm yết")])
@pytest.mark.parametrize("nested", [False, True])
def test_a_reference_price_is_listed_apart_and_never_a_mismatch(api, desk, written, kind, nested):
    data = raincoat({"price": 200000, "priceType": written}, {"price": 135000, "validForMemberTier": MEMBER})
    if nested:
        data["offers"] = {"@type": "AggregateOffer", "lowPrice": 150000, "priceCurrency": "VND", "offers": [data["offers"]]}
    # shown or not, struck out by the tag or only by a style sheet, the reference price is no selling price
    for extra in ("", "<s>200.000 ₫</s>", '<span class="old">200.000 ₫</span> <p>Thành viên: 135.000 ₫</p>'):
        report = report_of(api, desk, data, extra)
        assert (report["verdict"], found(report)) == ("match", [])
        item = report["products"][0]
        assert item["structured_data"]["price"] == item["page"]["price"] == ["150000"]
        assert item["reference_prices"] == [{"type": kind, "amount": "200000", "currency": "VND"}]
        assert item["member_prices"] == [{"type": "member", "amount": "135000", "currency": "VND"}]


def test_the_same_page_after_its_last_day_reports_only_the_date(api, desk):
    specs = [{"price": 200000, "priceType": kind} for kind in ("RegularPrice", "StrikethroughPrice")] + [{"price": 135000, "validForMemberTier": MEMBER}]
    report = report_of(api, desk, raincoat(*specs, priceValidUntil="2026-12-24"), "<span>200.000 ₫</span><p>Thành viên: 135.000 ₫</p>")
    assert [m["problem"] for m in report["mismatches"]] == ["price_expired"] and report["verdict"] == "mismatch"
    assert problems(report["mismatches"]) == [("price_expired", ["2026-12-24"], ["135000", "150000", "200000"])]


def test_a_wrong_selling_price_still_differs(api, desk):
    specs = {"price": 200000, "priceType": "StrikethroughPrice"}, {"price": 135000, "validForMemberTier": MEMBER}
    wrong = report_of(api, desk, raincoat(*specs, price="155000"), "<span>200.000 ₫</span><p>135.000 ₫</p>")
    assert found(wrong) == [("RAIN-1", "price", "differs", ["150000"], ["155000"])]
    # a page that shows only the reference or member price does not show the selling price
    for shown, amount in (("200.000", "200000"), ("135.000", "135000")):
        report = report_of(api, desk, raincoat(*specs), body=RAINCOAT.replace("150.000", shown))
        assert found(report) == [("RAIN-1", "price", "differs", [amount], ["150000"])]
    # an amount that is neither, and the former price in another currency or for another unit
    assert found(report_of(api, desk, raincoat(*specs), "<p>99.000 ₫</p>")) == [("RAIN-1", "price", "differs", ["99000", "150000"], ["150000"])]
    assert found(report_of(api, desk, raincoat({**specs[0], "priceCurrency": "USD"}), "<i>200.000 ₫</i>"))[0][:3] == ("RAIN-1", "price", "differs")
    boxed = {**specs[0], "referenceQuantity": {"value": 1, "unitCode": "BX"}}
    assert found(report_of(api, desk, raincoat(boxed), "<i>200.000 ₫/kg</i>"))[0][:3] == ("RAIN-1", "price", "differs")


def test_a_sale_price_sells_and_the_advice_is_not_a_mismatch(api, desk):
    report = report_of(api, desk, raincoat({"price": 150000, "priceType": "https://schema.org/SalePrice"}, {"price": 200000, "priceType": "RegularPrice"}, price=None))
    assert (report["verdict"], found(report)) == ("match", [])
    assert problems(report["advice"]) == [("sale_price_needs_no_type", ["SalePrice"], ["150000"])]
    assert report_of(api, desk, raincoat())["advice"] == []


def test_a_price_with_a_type_and_a_member_tier_is_ignored_and_said(api, desk):
    both = {"price": 120000, "priceType": "StrikethroughPrice", "validForMemberTier": MEMBER}
    report = report_of(api, desk, raincoat(both))
    item = report["products"][0]
    assert (report["verdict"], item["reference_prices"], item["member_prices"]) == ("match", [], [])
    assert problems(report["advice"]) == [("type_and_member_tier_ignored", ["StrikethroughPrice"], ["120000"])]


def test_a_reference_price_needs_a_selling_price_beside_it(api, desk):
    former = {"price": 200000, "priceType": "StrikethroughPrice"}
    report = report_of(api, desk, raincoat(former, price=None), "<s>200.000 ₫</s>")
    assert found(report) == [("RAIN-1", "price", "reference_price_without_selling_price", [], ["StrikethroughPrice"]),
                             ("RAIN-1", "price", "not_in_structured_data", ["150000"], [])]
    # the price for members does not replace it, unless the whole offer is for members
    lone = report_of(api, desk, raincoat(former, {"price": 135000, "validForMemberTier": MEMBER}, price=None))
    assert "reference_price_without_selling_price" in [m["problem"] for m in lone["mismatches"]]
    data = raincoat()
    data["offers"] = [data["offers"], raincoat(former, price=135000, validForMemberTier=MEMBER)["offers"]]
    report = report_of(api, desk, data)
    assert found(report) == [] and report["products"][0]["member_prices"] == [{"type": "member", "amount": "135000", "currency": "VND"}]
    # an amount nobody can read is reported for a reference price as well
    assert found(report_of(api, desk, raincoat({**former, "price": "200.000"}))) == [("RAIN-1", "price", "unreadable", [], ["200.000"])]


@pytest.mark.parametrize("dates, problem", [
    ({"priceValidUntil": "2026-12-24"}, "price_expired"), ({"priceValidUntil": "2026-12-25"}, None), ({"priceValidUntil": "9999-12-31"}, None),
    ({"priceValidUntil": "2026-12-25T11:59"}, "price_expired"), ({"priceValidUntil": "2026-12-25T12:01:00"}, None),
    ({"priceValidUntil": "2026-12-25T06:00:00Z"}, None), ({"priceValidUntil": "2026-12-25T06:00:00+02:00"}, "price_expired"),
    ({"validFrom": "2026-12-26"}, "price_not_yet_valid"), ({"validFrom": "2026-12-25"}, None), ({"validFrom": "2026-12-25 12:30"}, "price_not_yet_valid"),
    ({"validFrom": "0001-01-01T00:00:00+14:00"}, None), ({"validFrom": ["2026-01-01", "2027-01-01"]}, "price_not_yet_valid"),
    ({"priceValidUntil": "31/12/2026"}, "date_unreadable"), ({"priceValidUntil": "2026-02-30"}, "date_unreadable"), ({"priceValidUntil": 1798700000}, "date_unreadable"),
    ({"priceValidUntil": "20261231"}, "date_unreadable"), ({"validFrom": ""}, "date_unreadable"), ({"priceValidUntil": None}, None)])
def test_the_dates_of_an_offer_are_read_against_the_server_time(api, desk, dates, problem):
    for data in (raincoat(**dates), raincoat(price=None)):
        if "price" not in data["offers"]:  # the same offer inside an AggregateOffer
            data["offers"] = {"@type": "AggregateOffer", "offers": [raincoat(**dates)["offers"]]}
        report = report_of(api, desk, data)
        assert [m["problem"] for m in report["mismatches"]] == ([problem] if problem else [])
        assert report["verdict"] == ("mismatch" if problem else "match")
        for m in report["mismatches"]:
            assert m["prices"] == ["150000"] and datetime.fromisoformat(m["checked_at"]) == NOON
        assert report["price_dates"]["time_zone"] == "+07:00"


def test_the_day_ends_at_midnight_in_viet_nam(api, desk):
    data = raincoat(priceValidUntil="2026-12-25")
    for moment, expected in ((datetime(2026, 12, 25, 16, 59, 59, tzinfo=timezone.utc), []), (datetime(2026, 12, 25, 17, 0, tzinfo=timezone.utc), ["price_expired"])):
        desk[2]["now"] = moment
        assert [m["problem"] for m in report_of(api, desk, data)["mismatches"]] == expected


def test_a_planned_or_ended_sale_beside_the_current_price_is_advice(api, desk):
    """The page is right: the sale price is not the price of today, so it is neither compared nor a mismatch."""
    for dates, problem in (({"validFrom": "2027-01-01"}, "price_not_yet_valid"), ({"validThrough": "2026-12-01"}, "price_expired")):
        sale = {"price": 120000, **dates}
        report = report_of(api, desk, raincoat(sale))
        assert (report["verdict"], problems(report["advice"])) == ("match", [(problem, list(dates.values()), ["120000"])])
        # the page already or still shows it: that is a wrong price today
        early = report_of(api, desk, raincoat(sale), body=RAINCOAT.replace("150.000", "120.000"))
        assert found(early) == [("RAIN-1", "price", "differs", ["120000"], ["150000"])]
        # the same holds for a member price outside its dates
        late = report_of(api, desk, raincoat({**sale, "validForMemberTier": MEMBER}), "<p>120.000 ₫</p>")
        assert found(late) == [("RAIN-1", "price", "differs", ["120000", "150000"], ["150000"])]
    # an offer that ended takes its price specifications and its nested offers with it
    ended = raincoat({"price": 150000}, price=None, priceValidUntil="2026-12-01")
    assert problems(report_of(api, desk, ended)["mismatches"]) == [("price_expired", ["2026-12-01"], ["150000"])]
    ended["offers"] = {"@type": "AggregateOffer", "priceValidUntil": "2026-12-01", "offers": [raincoat()["offers"]]}
    assert problems(report_of(api, desk, ended)["mismatches"]) == [("price_expired", ["2026-12-01"], ["150000"])]


def test_dollar_prices_of_a_coffee_roaster_with_offers_per_variant(api, desk):
    def offer(sku, price, *specs, **more):
        return {"@type": "Offer", "sku": sku, "name": f"Roast {sku}", "price": price, "priceCurrency": "USD", "priceSpecification": list(specs), **more}

    former = {"price": "19.00", "priceCurrency": "USD", "priceType": "https://schema.org/StrikethroughPrice"}
    data = {"@type": "Product", "sku": "ROAST", "name": "House roast", "offers": {"@type": "AggregateOffer", "lowPrice": 9.5, "highPrice": 15.5, "priceCurrency": "USD", "offers": [
        offer("DARK", 15.5, former, {"price": 14, "validForMemberTier": [MEMBER, {"@id": "#silver"}]}), offer("LIGHT", 9.5, priceValidUntil="2026-11-30")]}}
    body = """<main data-sku="ROAST"><h1>House roast</h1><p>ROAST</p><p>$9.50 – $15.50</p>
<article data-sku="DARK"><h3>Roast DARK</h3><p><b>$19.00</b> $15.50</p><p>Members: US$14</p></article>
<article data-sku="LIGHT"><h3>Roast LIGHT</h3><p>$9.50</p></article></main>"""
    report = report_of(api, desk, data, body=body)
    assert [(m["sku"], *p) for m, p in zip(report["mismatches"], problems(report["mismatches"]))] == [("LIGHT", "price_expired", ["2026-11-30"], ["9.5"])]
    dark = next(i for i in report["products"] if i["sku"] == "DARK")
    assert (dark["reference_prices"], dark["member_prices"]) == ([{"type": "StrikethroughPrice", "amount": "19", "currency": "USD"}], [{"type": "member", "amount": "14", "currency": "USD"}])
    wrong = report_of(api, desk, data, body=body.replace("$15.50</p><p>M", "$16.50</p><p>M"))
    assert ("DARK", "price", "differs", ["16.5"], ["15.5"]) in found(wrong)


def test_multiplied_references_stop_at_the_step_limit(api, desk):
    # one offer whose many dates (or types) would be read again for each of its many price specifications
    many = ["2026-01-01"] * 400
    started = perf_counter()
    for data in (raincoat(*[{"price": 1}] * 400, validFrom=many), raincoat(*[{"@id": "#s"}] * 400)):
        shared = {"@id": "#s", "price": 1, "priceType": ["ListPrice"] * 400} if data["offers"].get("validFrom") is None else {}
        assert check(api, desk[:2], page({"@graph": [shared, data]}, body=RAINCOAT % "")).status_code == 422
    # a long value read through many references is cut before it is read
    products = [{"@type": "Product", "sku": "RAIN-1", "offers": {"@id": "#o"}}] * 3000
    for name, value in (("priceValidUntil", "9" * 400_000), ("priceType", "9" * 400_000), ("price", "9" * 400_000), ("price", {"a": ["x"] * 60_000})):
        long = {"@id": "#o", "@type": "Offer", "price": 150000, "priceCurrency": "VND", name: value}
        assert check(api, desk[:2], page({"@graph": [long, *products]}, body=RAINCOAT % "")).status_code == 200
    assert perf_counter() - started < 20


def test_dates_and_prices_that_multiply_each_other_stop_too(api, desk):
    # every price of an offer carries every date of it, and every amount on the page is held against every reference price
    dated = raincoat(price=list(range(1, 1201)), priceValidUntil=[f"d{n}" for n in range(1200)])
    assert check(api, desk[:2], page(dated, body=RAINCOAT % "")).status_code == 422
    specs = [{"price": 1, "priceType": "MSRP", "referenceQuantity": {"value": str(n), "unitCode": "q"}} for n in range(2, 3502)]
    started = perf_counter()
    report = report_of(api, desk, raincoat(priceSpecification=specs), "<p>" + "".join(f"1₫/{n} m " for n in range(2, 14002)) + "</p>")
    assert perf_counter() - started < 8 and report["products"][0]["reference_prices"] == [{"type": "MSRP", "amount": "1", "currency": "VND"}]


def test_the_server_clock_decides_without_a_fixed_time(api):
    owner = account(api, "PriceClock")
    root, _ = paths(api, owner)
    for day, expected in (("2000-01-01", ["price_expired"]), ("9999-12-31", [])):
        report = accepted(check(api, (owner, root), page(raincoat(priceValidUntil=day), body=RAINCOAT % "")))
        assert [m["problem"] for m in report["mismatches"]] == expected
        assert all(datetime.fromisoformat(m["checked_at"]).tzinfo for m in report["mismatches"])


def test_only_staff_of_the_brand_get_the_new_answers(api, desk):
    owner, root, _ = desk
    html = page(raincoat(priceValidUntil="2026-12-01"), body=RAINCOAT % "")
    tenant, rest = root.split("/clients/")
    viewer, customer = account(api, "TermsViewer"), account(api, "TermsCustomer")
    invite_member(api, tenant, owner["headers"], viewer["headers"], email=viewer["email"], role="viewer")
    invite_member(api, tenant, owner["headers"], customer["headers"], email=customer["email"], role="client_viewer", client_id=rest.split("/")[0])
    first = accepted(check(api, desk[:2], html, viewer["headers"]))
    assert [m["problem"] for m in first["mismatches"]] == ["price_expired"] and accepted(check(api, desk[:2], html)) == first
    assert check(api, desk[:2], html, customer["headers"]).status_code == 404
    assert check(api, desk[:2], html, account(api, "TermsStranger")["headers"]).status_code == 404
    other, _ = paths(api, owner)
    assert check(api, (owner, root.replace(rest.split("/")[0], other.split("/clients/")[1].split("/")[0])), html).status_code == 404
    assert check(api, (owner, root.replace(rest.split("/")[2], str(uuid4()))), html).status_code == 404
