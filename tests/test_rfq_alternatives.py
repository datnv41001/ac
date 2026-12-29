"""V2-M03. Public variant evidence may support discussion, never replace the buyer's requested product."""
from datetime import datetime, timezone

import pytest

from app import c3_assets
from app.knowledge_contracts import price_wording
from c3_fixtures import withdraw
from knowledge_fixtures import accepted, revision
from test_channel_editions import commission, workforce as workforce_fixture
from test_claim_desk import reader
from test_registry import PG, pool as pool_fixture
from test_rfq_consultation import ROUTE, SALES, consult, sqlite_consultation, stocked_facts, stop_consent, stop_source
from test_rfq_solution import read_advice, ready, unavailable
from test_sales_journey_reliability import transition
from test_studio_postgres import agency_draft

pool, workforce = pool_fixture, workforce_fixture


def add_variant(api, owner, base, inquiry, *, sku="MOC-L3", name="Gỗ tiêu âm Mộc nhỏ",
                restricted=False, other_product=False, region=None, unit="box", minimum="2", maximum="8"):
    """Create approved knowledge through the ordinary APIs, independent of the pinned landing manifest."""
    origin = inquiry["value"]["landing_source"]
    path = base + "/clients/" + origin["client_id"] + "/brands/" + origin["brand_id"] + "/knowledge"
    claims = accepted(api.get(path + "/revisions?kind=claim", headers=owner["headers"]))
    prior, = [row for row in claims if row["subject"] == "fact-1"]
    price_row = accepted(api.get(path + "/revisions/" + prior["id"], headers=owner["headers"]))
    placement = price_row["data"]["assertion"]["placement"].copy()
    assert placement["variant"] is None and placement["product"] == inquiry["value"]["product_id"]

    def make(kind, data, suffix="", visibility="public"):
        return revision(api, owner, path, f"alt-{sku}-{kind}{suffix}", kind, data, visibility=visibility)

    if other_product:
        product = make("product", {"name": "Dòng sản phẩm khác", "sku": sku + "-BASE"})
        placement["product"] = product["id"]
    if region:
        placement["region"] = region
    variant = make("variant", {"product": placement["product"], "name": name, "sku": sku})
    placement["variant"] = variant["id"]
    policy = make("policy", {"placement": placement, "payment": "Trả trước"})
    price = dict(amount_minor=312345, currency="VND", unit=unit, basis_quantity="1", tax="included",
                 moq=minimum, tier_min=minimum, tier_max=maximum, conditions=["Trả trước"])
    offer = make("offer", {"placement": placement, "policy": policy["id"], "price": price,
                           "valid_until": "2095-01-01T00:00:00Z"})

    def support(category, wording, qualifiers, **values):
        statement = dict(placement=placement, category=category, wording=wording, qualifiers=qualifiers, **values)
        visibility = "restricted" if restricted else "public"
        source = make("source", {
            "publisher": "SYNTHETIC_ALT_SUPPLIER", "document": "SYNTHETIC_ALT_DOCUMENT",
            "valid_until": "2099-01-01T00:00:00Z",
            "entries": [{"locator": "alt locator", "excerpt": "SYNTHETIC_ALT_EXCERPT", "assertion": statement}],
        }, category, visibility)
        binding = make("binding", {"source": source["id"], "locator": "alt locator", "assertion": statement},
                       category, visibility)
        claim = make("claim", {"binding": binding["id"], "assertion": statement}, category)
        return source, claim

    origin_fact, description = support("description", "Bề mặt mờ", [])
    source, claim = support("price", price_wording(price), ["Trả trước"], offer=offer["id"], price=price,
                            quantity=minimum)
    return dict(path=path, name=name, sku=sku, product=variant, offer=offer, source=source, claim=claim,
                description=description, origin_fact=origin_fact)


def check_variant(api, owner, operator, sales, alternate, base, plan, first, second):
    desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
    a, b = first["entity_id"], second["entity_id"]
    initial = ready(api, desk, sales, a, "adjust_quantity")
    assert not initial.get("alternatives")
    variant = add_variant(api, owner, base, first)
    assert read_advice(api, desk, alternate, a).status_code == 404
    assert read_advice(api, desk, operator, a).status_code == 404
    current = ready(api, desk, sales, a, "adjust_quantity")
    assert current["digest"] != initial["digest"] and current["revision"] == initial["revision"] == 2
    for key in ("draft", "offer", "questions"):
        assert current[key] == initial[key]
    assert current["draft"]["estimate"] is None
    option, = current["alternatives"]
    assert option == {
        "name": variant["name"], "sku": variant["sku"], "quantity": "3", "minimum_quantity": "2",
        "unit_label": "hộp", "conditions": ["Trả trước"], "valid_until": option["valid_until"],
        "price_claim_digest": variant["claim"]["digest"],
        "fact": {"wording": "Bề mặt mờ", "qualifiers": [], "claim_digest": variant["description"]["digest"]},
    }
    assert datetime.fromisoformat(option["valid_until"]) == datetime(2095, 1, 1, tzinfo=timezone.utc)
    for marker in ("alt locator", "SYNTHETIC_ALT", variant["source"]["id"], variant["product"]["id"]):
        assert marker not in str(current)
    assert ready(api, desk, sales, a, "adjust_quantity") == current

    def apply(rid, view, **fields):
        cmd = transition(plan["id"], rid, "consultation", 2, note="Đã xác nhận nhu cầu năm hộp.",
                         quantity="5", advice_digest=view["digest"], **fields)
        return api.post(f"{desk}/{SALES}/decisions", headers=sales["headers"], json=cmd)

    assert apply(a, initial).status_code == 409
    assert apply(a, current, product_id=variant["product"]["id"]).status_code == 422
    sibling = ready(api, desk, sales, b, "adjust_quantity")
    assert sibling["alternatives"] == [option] and sibling["digest"] != current["digest"]
    assert apply(b, current).status_code == 409
    receipt = accepted(apply(b, sibling))
    assert receipt["advice_digest"] == sibling["digest"]
    assert receipt["value"]["product_id"] == second["value"]["product_id"]
    assert receipt["value"]["intake"] == second["value"]["intake"]
    assert receipt["value"]["state"] == "awaiting_assignment"
    assert "alternatives" not in receipt["value"]
    assign = transition(plan["id"], b, "assign", 3, assignee_id=sales["id"])
    accepted(api.post(f"{desk}/{ROUTE}/decisions", headers=operator["headers"], json=assign))
    assert not ready(api, desk, sales, b, "review_terms").get("alternatives")

    # Removing just the candidate's source invalidates advice without disturbing the original product.
    accepted(withdraw(api, owner, variant, variant["source"]))
    updated = ready(api, desk, sales, a, "adjust_quantity")
    assert updated["digest"] != current["digest"] and not updated.get("alternatives")
    assert updated["draft"] == initial["draft"] and updated["revision"] == 2
    assert apply(a, current).status_code == 409
    assert accepted(apply(a, updated))["value"]["product_id"] == first["value"]["product_id"]


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_sourced_variant_tracks_requested_quantity_and_withdrawal_sqlite(api, workforce, monkeypatch):
    sqlite_consultation(api, workforce, monkeypatch, check_variant)


@PG
def test_sourced_variant_tracks_requested_quantity_and_withdrawal_postgres(pool):
    api = pool.api
    base, owner, buyer, _, campaign = pool.cases[0]
    plan = {}
    doc, _, snap = agency_draft(pool, c3_assets.LANDING, rfq=True, approved_facts=stocked_facts(),
                                before_queue=lambda snap, *_: plan.update(commission(api, base, owner, campaign, snap)))
    consult(api, base, owner, buyer, pool.cases[1][2], doc, snap, plan, reader(api, owner, "editor"), check_variant)


@pytest.mark.parametrize("api", ["sqlite"], indirect=True)
def test_other_scope_and_ineligible_evidence_are_excluded_before_limiting_candidates(api, workforce, monkeypatch):
    def inspect(api, owner, operator, sales, alternate, base, plan, first, second):
        desk = base + "/campaigns/" + plan["campaign_id"] + "/business-desk"
        a, b = first["entity_id"], second["entity_id"]
        add_variant(api, owner, base, first, sku="PRIVATE", name="Liên hệ help@example.com")
        no_fact = add_variant(api, owner, base, first, sku="WITHDRAWN")
        accepted(withdraw(api, owner, no_fact, no_fact["origin_fact"]))
        for index, patch in enumerate(({"restricted": True}, {"other_product": True}, {"region": "HCM"},
                                       {"unit": "piece"}, {"minimum": "4"}, {"maximum": "2"})):
            add_variant(api, owner, base, first, sku=f"BAD-{index}", name=f"Không phù hợp {index}", **patch)
        assert not ready(api, desk, sales, a, "adjust_quantity").get("alternatives")
        valid = [add_variant(api, owner, base, first, sku=f"GOOD-{i}", name=f"Phương án {i}") for i in range(4)]
        current = ready(api, desk, sales, a, "adjust_quantity")
        choices = {item["sku"] for item in current["alternatives"]}
        assert len(current["alternatives"]) == len(choices) == 3
        assert [item["sku"] for item in current["alternatives"]] == [v["sku"] for v in valid[:3]]
        assert ready(api, desk, sales, a, "adjust_quantity") == current
        stop_consent(api, owner, base, first)
        unavailable(api, desk, sales, a, "blocked")
        assert not accepted(read_advice(api, desk, sales, a)).get("alternatives")
        assert ready(api, desk, sales, b, "adjust_quantity")["alternatives"] == current["alternatives"]
        stop_source(api, owner, base, second)
        unavailable(api, desk, sales, b, "source_unavailable")
        assert not accepted(read_advice(api, desk, sales, b)).get("alternatives")

    sqlite_consultation(api, workforce, monkeypatch, inspect)
