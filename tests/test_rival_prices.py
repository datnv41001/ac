"""WF-05 · A battlecard compares our price with competitor quotes in one unit, and a changed unit or factor ends that comparison."""
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from uuid import uuid4

import pytest
from agency_fixtures import account
from app import c3_assets
from c3_fixtures import withdraw
from campaign_planner_fixtures import CASES, prepare_inputs
from fastapi import HTTPException
from knowledge_fixtures import accepted
from test_claim_desk import reader
from test_gtm_battlecard import _other_tenant

TILES = CASES[0] | {"product": "Gạch lát Mộc 60x60", "sku": "GL-60", "unit": "m²", "amount": 185000, "audience": "Chủ nhà đang sửa nhà"}
SEATS = CASES[1] | {"product": "Phần mềm lịch hẹn Lam", "sku": "PM-LH", "unit": "subscription_month", "amount": 150000, "audience": "Quản lý phòng khám"}
CLINIC = CASES[1] | {"product": "Gói vật lý trị liệu Lam", "sku": "VL-01", "unit": "visit", "amount": 330000, "audience": "Người đau lưng"}


def day(ago):
    return (datetime.now(timezone(timedelta(hours=7))).date() - timedelta(days=ago)).isoformat()


def rival(**changes):
    return {"competitor": "Gạch Bắc Hà", "product": "Gạch lát 60x60, hộp 4 viên", "source": "Báo giá đại lý số 118", "observed_on": day(3), "amount_minor": 240000,
            "currency": "VND", "unit": "box", "basis_quantity": "1", "tax": "excluded", "tax_percent": "8"} | changes


class Desk:
    """One campaign with an approved price and an issued battlecard, used through the API by its two approvers."""

    def __init__(self, api, agency, case, fact_list=None):
        self.api, (self.owner, base, ((self.customer, scope), (self.bob, _))) = api, agency
        self.cid, self.other = sorted(scope["campaigns"])[:2]
        self.base = base + "/campaigns/"
        brand = next(c["brand_id"] for c in accepted(api.get(base + "/campaigns", headers=self.owner["headers"])) if c["id"] == self.cid)
        (snap,), self.setup = prepare_inputs(api, self.owner, self.customer, next(iter(scope["clients"])), brand, self.cid, case,
                                             workflows=(c3_assets.LANDING,), fact_list=fact_list)
        self.admin = reader(api, self.owner, "admin")
        pair = [self.ok(self.owner, "/positionings", manifest_id=snap["id"], text=text) for text in ("Dành cho " + case["audience"] + ".", case["product"] + ".")]
        for draft in pair:
            self.ok(self.admin, "/positionings/" + draft["id"] + "/approve", expected_digest=draft["digest"])
        self.card = self.ok(self.admin, "/battlecards", **{k: v for side, d in zip(("left", "right"), pair, strict=True) for k, v in ((side, d["id"]), (side + "_digest", d["digest"]))})

    def post(self, who, path, campaign=None, **body):
        return self.api.post(self.base + (campaign or self.cid) + "/engine/gtm" + path, headers=who["headers"], json={"key": uuid4().hex} | body)

    def ok(self, who, path, **body):
        return accepted(self.post(who, path, **body))

    def refused(self, status, words, who, path, **body):
        answer = self.post(who, path, **body)
        assert answer.status_code == status and words in answer.text, (answer.status_code, answer.text[:400])

    def quote(self, **changes):
        return self.ok(self.owner, "/rival-quotes", **rival(**changes))

    def revise(self, quote, **changes):
        return self.ok(self.owner, "/rival-quotes/" + quote["id"] + "/revisions", expected_digest=quote["digest"], **rival(**changes))

    def factor(self, quote, theirs, ours, basis="Nhãn hộp ghi 1,44 m²"):
        made = self.ok(self.owner, "/rival-quotes/" + quote["id"] + "/factors", expected_digest=quote["digest"], to_unit=self.unit(), quote_quantity=theirs, our_quantity=ours, basis=basis)
        return made, self.post(self.admin, "/rival-factors/" + made["id"] + "/approve", expected_digest=made["digest"])

    def unit(self):
        return self.read()["our_prices"][0]["price"]["unit"]

    def pricing(self, *quotes, days=30):
        return dict(card_digest=self.card["digest"], quotes=[{"quote": q["id"], "digest": q["digest"]} for q in quotes], max_age_days=days)

    def compare(self, *quotes, **options):
        return self.ok(self.admin, "/battlecards/" + self.card["id"] + "/prices", **self.pricing(*quotes, **options))

    def approval(self, comparison):
        return dict(card_digest=self.card["digest"], comparison=comparison["id"], comparison_digest=comparison["digest"])

    def approve(self, comparison):
        return self.ok(self.owner, "/battlecards/" + self.card["id"] + "/approve", **self.approval(comparison))

    def read(self, who=None, path="/rival-prices"):
        return accepted(self.api.get(self.base + self.cid + "/engine/gtm" + path, headers=(who or self.owner)["headers"]))["cards"][0]

    def quotes(self):
        return accepted(self.api.get(self.base + self.cid + "/engine/gtm/rival-prices", headers=self.owner["headers"]))["quotes"]

    def prices(self, who=None):
        """What the sales staff read on the battlecard itself."""
        return accepted(self.api.get(self.base + self.cid + "/engine/gtm/battlecards", headers=(who or self.owner)["headers"]))[0]["prices"]


def test_the_battlecard_compares_in_one_unit_and_a_changed_unit_or_factor_ends_the_approval(api, agency):
    desk = Desk(api, agency, TILES)
    path = "/battlecards/" + desk.card["id"]
    assert desk.prices()["status"] == "none"
    box, same = desk.quote(), desk.quote(competitor="Gạch Nam Sơn", unit="m²", amount_minor=190000, tax="included", tax_percent=None)
    # a box is not a square metre: nothing is compared until another person approved the factor
    desk.refused(409, "No approved factor", desk.admin, path + "/prices", **desk.pricing(box, same))
    made = desk.ok(desk.owner, "/rival-quotes/" + box["id"] + "/factors", expected_digest=box["digest"], to_unit="m²", quote_quantity="1", our_quantity="1.44", basis="Nhãn hộp ghi 1,44 m²")
    desk.refused(409, "No approved factor", desk.admin, path + "/prices", **desk.pricing(box, same))
    desk.refused(409, "Another approver", desk.owner, "/rival-factors/" + made["id"] + "/approve", expected_digest=made["digest"])
    desk.ok(desk.admin, "/rival-factors/" + made["id"] + "/approve", expected_digest=made["digest"])
    first = desk.compare(box, same)
    # 240 000 for 1.44 m² before 8 % tax is 180 000 per m² with tax; ours is 185 000 per m² with tax
    line, plain = first["lines"]
    assert (first["ours"]["price"]["amount_minor"], first["ours"]["price"]["unit"], first["ours"]["price"]["tax"]) == (185000, "m²", "included")
    assert (line["normalised_minor"], line["difference_minor"], line["percent"], line["verdict"]) == (180000, -5000, "-2.7", "lower")
    assert (plain["normalised_minor"], plain["verdict"], plain["factor"]["kind"]) == (190000, "higher", "same_unit")
    assert {k: line["quote"][k] for k in ("source", "observed_on", "unit", "currency", "tax", "tax_percent")} == {
        "source": "Báo giá đại lý số 118", "observed_on": day(3), "unit": "box", "currency": "VND", "tax": "excluded", "tax_percent": "8"}
    assert (line["factor"]["quote_quantity"], line["factor"]["our_quantity"], line["factor"]["basis"], line["factor"]["approved_by"]) == ("1", "1.44", "Nhãn hộp ghi 1,44 m²", desk.admin["id"])
    # who compared or issued the card does not approve it; another approver does, and the sales staff read it
    assert desk.prices()["status"] == "awaiting_approval"
    desk.refused(409, "Another approver", desk.admin, path + "/approve", **desk.approval(first))
    desk.approve(first)
    viewer = reader(api, desk.owner, "viewer")
    assert (desk.prices(viewer)["status"], desk.prices(viewer)["approval"]["actor"], desk.prices(viewer)["approval"]["valid"]) == ("approved", desk.owner["id"], True)

    # the unit of the quote changes: the comparison and the approval end, and neither can be renewed without a new factor
    piece = desk.revise(box, unit="piece", amount_minor=61000)
    gone = desk.prices(viewer)
    assert (gone["status"], gone["approval"]["valid"]) == ("outdated", False)
    assert gone["reasons"] == [{"quote": box["id"], "competitor": "Gạch Bắc Hà", "reason": "quote_changed"}]
    desk.refused(409, "no longer holds", desk.owner, path + "/approve", **desk.approval(first))
    desk.refused(409, "quote has changed", desk.admin, path + "/prices", **desk.pricing(box, same))
    desk.refused(409, "No approved factor", desk.admin, path + "/prices", **desk.pricing(piece, same))
    accepted(desk.factor(piece, "4", "1.44")[1])
    assert desk.prices()["status"] == "outdated"  # a factor alone is not a comparison
    second = desk.compare(piece, same)
    # 4 pieces of 61 000 make 1.44 m²: 169 444.4 before tax, 183 000 with tax
    assert (second["revision"], second["lines"][0]["normalised_minor"], second["lines"][0]["verdict"]) == (2, 183000, "lower")
    assert (desk.prices()["status"], desk.prices()["approval"]) == ("awaiting_approval", None)
    desk.approve(second)
    assert desk.prices()["status"] == "approved"

    # the factor changes: a proposal changes nothing, its approval ends the comparison again
    made = desk.ok(desk.owner, "/rival-quotes/" + piece["id"] + "/factors", expected_digest=piece["digest"], to_unit="m²", quote_quantity="4", our_quantity="1.40", basis="Đo lại tại kho")
    assert desk.prices()["status"] == "approved"
    desk.ok(desk.admin, "/rival-factors/" + made["id"] + "/approve", expected_digest=made["digest"])
    gone = desk.prices()
    assert (gone["status"], gone["approval"]["valid"], [r["reason"] for r in gone["reasons"]]) == ("outdated", False, ["factor_changed"])
    third = desk.compare(piece, same)
    assert third["lines"][0]["normalised_minor"] == 188229  # 244 000 / 1.40 * 1.08
    desk.approve(third)
    assert desk.prices()["status"] == "approved"


def test_software_seats_per_year_and_per_month_need_no_approved_factor_and_a_tax_change_ends_the_approval(api, agency):
    desk = Desk(api, agency, SEATS)
    year = desk.quote(competitor="LịchNhanh", product="Gói chuẩn, 1 tài khoản", unit="subscription_year", amount_minor=1500000, tax_percent="10")
    desk.refused(409, "fixed by definition", desk.owner, "/rival-quotes/" + year["id"] + "/factors", expected_digest=year["digest"], to_unit="subscription_month", quote_quantity="1", our_quantity="10", basis="Sai")
    first = desk.compare(year)
    line = first["lines"][0]
    # 1 500 000 a year before 10 % tax is 137 500 a month with tax
    assert (line["normalised_minor"], line["verdict"], line["factor"]["kind"]) == (137500, "lower", "definition")
    assert (line["factor"]["quote_quantity"], line["factor"]["our_quantity"]) == ("1", "12")
    desk.approve(first)
    changed = desk.revise(year, competitor="LịchNhanh", product="Gói chuẩn, 1 tài khoản", unit="subscription_year", amount_minor=1500000, tax="unknown", tax_percent=None)
    assert desk.prices()["status"] == "outdated"
    desk.refused(409, "tax", desk.admin, "/battlecards/" + desk.card["id"] + "/prices", **desk.pricing(changed))


def test_clinic_visits_in_a_package_keep_the_exact_price_and_old_quotes_are_flagged(api, agency):
    desk = Desk(api, agency, CLINIC)
    pack = dict(competitor="Phòng khám Hoa Sen", product="Gói 3 buổi", unit="service", amount_minor=1000000, tax="included", tax_percent=None, observed_on=day(40))
    quote = desk.quote(**pack)
    accepted(desk.factor(quote, "1", "3", "Bảng giá ghi gói gồm 3 buổi")[1])
    line = desk.compare(quote, days=45)["lines"][0]
    assert (line["normalised_minor"], line["exact"], line["difference_minor"], line["verdict"]) == (333333, "1000000/3", 3333, "higher")
    shown = desk.prices()["comparison"]["lines"][0]
    assert (shown["age_days"], shown["aged"]) == (40, False)
    desk.approve(desk.compare(quote, days=30))
    view = desk.prices()
    assert (view["status"], view["comparison"]["lines"][0]["aged"], view["comparison"]["max_age_days"]) == ("approved", True, 30)
    # a new amount for the same pack keeps its approved factor, yet it needs a new comparison
    newer = desk.revise(quote, **pack | {"amount_minor": 900000, "observed_on": day(0)})
    assert desk.prices()["status"] == "outdated"
    assert desk.compare(newer)["lines"][0]["normalised_minor"] == 300000
    # back to the old unit after another one: the old factor does not come back with it
    away = desk.revise(newer, **pack | {"unit": "visit"})
    back = desk.revise(away, **pack)
    desk.refused(409, "No approved factor", desk.admin, "/battlecards/" + desk.card["id"] + "/prices", **desk.pricing(back))


def test_two_boxes_are_one_unit_only_after_their_contents_were_compared_and_approved(api, agency):
    """A box of ours and a box of theirs have the same unit name and may hold different amounts; the same goes for a service package."""
    desk = Desk(api, agency, CASES[0])  # our price: 430 000 a box, with tax
    quote = desk.quote(product="Tấm gỗ, hộp 6 tấm", amount_minor=600000, tax="included", tax_percent=None)
    path = "/battlecards/" + desk.card["id"] + "/prices"
    desk.refused(409, "No approved factor", desk.admin, path, **desk.pricing(quote))
    accepted(desk.factor(quote, "2", "3", "Hộp của họ 6 tấm, hộp của mình 4 tấm")[1])
    first = desk.compare(quote)
    line = first["lines"][0]
    assert (line["normalised_minor"], line["verdict"], line["factor"]["kind"]) == (400000, "lower", "approved")
    desk.approve(first)
    # the factor was approved for the box of this competitor, not for that of another one
    other = desk.revise(quote, competitor="Gỗ Nam Sơn", product="Tấm gỗ, hộp 6 tấm", amount_minor=600000, tax="included", tax_percent=None)
    assert desk.prices()["status"] == "outdated"
    desk.refused(409, "No approved factor", desk.admin, path, **desk.pricing(other))
    # a kilogram is a kilogram: no factor is taken
    desk.refused(409, "fixed by definition", desk.owner, "/rival-quotes/" + desk.quote(unit="kg")["id"] + "/factors", expected_digest=desk.quotes()[-1]["digest"],
                 to_unit="kg", quote_quantity="1", our_quantity="2", basis="Sai")


def test_a_withdrawn_own_price_ends_the_comparison(api, agency):
    desk = Desk(api, agency, TILES)
    quote = desk.quote(unit="m²")
    # neither who compared the prices nor who issued the card approves it, each for that reason alone
    path = "/battlecards/" + desk.card["id"]
    made = desk.ok(desk.owner, path + "/prices", **desk.pricing(quote))
    for who in (desk.owner, desk.admin):
        desk.refused(409, "Another approver", who, path + "/approve", **desk.approval(made))
    desk.approve(desk.compare(quote))
    withdraw(api, desk.owner, desk.setup, desk.setup["sources"][1])  # the source of the price; [0] is the description
    view = desk.prices()
    assert (view["status"], view["our_price"], view["approval"]["valid"]) == ("outdated", "withdrawn", False)
    assert desk.post(desk.admin, "/battlecards/" + desk.card["id"] + "/prices", **desk.pricing(quote)).status_code == 409


def test_scope_roles_replays_and_stale_bases_are_refused(api, agency):
    desk = Desk(api, agency, TILES)
    quote = desk.quote(unit="m²")
    comparison = desk.compare(quote)
    card, foreign = "/battlecards/" + desk.card["id"], account(api, "AgencyB")
    editor, viewer = reader(api, desk.owner, "editor"), reader(api, desk.owner, "viewer")
    steps = [("/rival-quotes", rival()), ("/rival-quotes/" + quote["id"] + "/revisions", rival() | {"expected_digest": quote["digest"]}),
             ("/rival-quotes/" + quote["id"] + "/factors", dict(expected_digest=quote["digest"], to_unit="box", quote_quantity="1", our_quantity="1", basis="x")),
             ("/rival-factors/" + str(uuid4()) + "/approve", {"expected_digest": "0" * 64}),
             (card + "/prices", desk.pricing(quote)), (card + "/approve", desk.approval(comparison))]
    for path, body in steps:
        for who in (viewer, editor, desk.customer, desk.bob, foreign):
            assert desk.post(who, path, **body).status_code == 404, path
    # the same identifiers under the campaign of another brand of this tenant are unknown there
    for path, body in steps[1:]:
        assert desk.post(desk.owner, path, campaign=desk.other, **body).status_code == 404, path
    for who, status in ((desk.customer, 404), (foreign, 404), (viewer, 200), (editor, 200)):
        assert api.get(desk.base + desk.cid + "/engine/gtm/rival-prices", headers=who["headers"]).status_code == status
    # a replay gives the first answer; the same key with other inputs is refused
    key, body = uuid4().hex, rival(competitor="Gạch Đông Á")
    first = accepted(desk.post(desk.owner, "/rival-quotes", **body | {"key": key}))
    assert accepted(desk.post(desk.owner, "/rival-quotes", **body | {"key": key})) == first
    assert desk.post(desk.owner, "/rival-quotes", **body | {"key": key, "amount_minor": 1}).status_code == 409
    # stale digests
    assert desk.post(desk.owner, steps[1][0], **steps[1][1] | {"expected_digest": "0" * 64}).status_code == 409
    assert desk.post(desk.admin, card + "/prices", **desk.pricing(quote) | {"card_digest": "0" * 64}).status_code == 409
    assert desk.post(desk.owner, card + "/approve", **desk.approval(comparison) | {"comparison_digest": "0" * 64}).status_code == 409
    # an older comparison of the card cannot be approved once a newer one exists
    desk.compare(quote, days=10)
    assert desk.post(desk.owner, card + "/approve", **desk.approval(comparison)).status_code == 409
    # a date in the future, a day that does not exist, a missing source, a tax rate for an unknown tax, a price of nothing
    for wrong in (dict(observed_on="2026-02-30"), dict(observed_on=20260503), dict(source=" "), dict(tax="unknown"), dict(amount_minor=0), dict(amount_minor=1.5), dict(unit="hộp"), dict(tax_percent="101")):
        assert desk.post(desk.owner, "/rival-quotes", **rival(**wrong)).status_code == 422, wrong
    assert desk.post(desk.owner, "/rival-quotes", **rival(observed_on=day(-2))).status_code == 409


def test_quotes_factors_and_comparisons_of_another_tenant_are_unknown(api, agency):
    """Row 3 of the negative test matrix for the two routes with identifier fields (tests/test_body_identifier_inventory.py)."""
    desk = Desk(api, agency, TILES)
    foreign, buyer, client, brand, campaign = _other_tenant(api)
    theirs = Desk(api, (foreign, "/api/tenants/" + foreign["tenant"], ((buyer, {"clients": [client], "campaigns": [campaign, campaign]}), (buyer, None))), CLINIC)
    mine, other = desk.quote(unit="m²"), theirs.quote(unit="visit")
    kept = desk.compare(mine), theirs.compare(other)
    path = "/battlecards/" + desk.card["id"]
    for body in (desk.pricing(other), desk.pricing(mine, other)):
        assert desk.post(desk.admin, path + "/prices", **body).status_code == 404
    assert desk.post(desk.owner, path + "/approve", **desk.approval(kept[1])).status_code == 409  # as for an unknown comparison
    assert desk.post(desk.owner, "/battlecards/" + theirs.card["id"] + "/prices", **theirs.pricing(other)).status_code == 404
    assert [d.prices()["comparison"]["id"] for d in (desk, theirs)] == [c["id"] for c in kept]
    assert {d.prices()["status"] for d in (desk, theirs)} == {"awaiting_approval"}


def test_normalising_is_exact_and_refuses_another_currency_or_an_unstated_tax():
    from app.rival_prices import normalise

    ours = {"amount_minor": 1200, "currency": "USD", "unit": "subscription_month", "basis_quantity": "1", "tax": "excluded"}
    quote = {"competitor": "X", "amount_minor": 14400, "currency": "USD", "unit": "subscription_year", "basis_quantity": "1", "tax": "excluded", "tax_percent": None}
    year = {"quote_quantity": "1", "our_quantity": "12"}
    assert normalise(quote, ours, year) == Fraction(1200)
    assert normalise(quote | {"tax": "included", "tax_percent": "10"}, ours, year) == Fraction(12000, 11)
    assert normalise(quote | {"amount_minor": 100}, ours | {"basis_quantity": "2.5"}, {"quote_quantity": "3", "our_quantity": "1"}) == 750
    for change, words in (({"currency": "VND"}, "currency"), ({"tax": "unknown"}, "tax"), ({"tax": "included"}, "tax")):
        with pytest.raises(HTTPException, match=words) as refused:
            normalise(quote | change, ours, year)
        assert refused.value.status_code == 409
    # our own price may leave its tax open: then nothing says which way to convert
    for tax, rate in (("included", "10"), ("excluded", "10")):
        with pytest.raises(HTTPException, match="our approved price"):
            normalise(quote | {"tax": tax, "tax_percent": rate}, ours | {"tax": "unknown"}, year)
