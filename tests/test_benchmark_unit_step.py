"""A brief whose price is sold by "service" reaches an approved plan only after people state the unit its price card names (AD-49).

The evaluation set stays as it was locked and the product keeps refusing the vague unit. What the benchmark adds is the step a
team takes: read the card, propose the unit with the excerpt, have the commercial reviewer approve it, then go on.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import get_args
from uuid import uuid4

import pytest

from agency_fixtures import account, create, make_client_data
from app import c3_assets
from app.c3_order_units import fact_lines
from app.knowledge_contracts import Unit
from campaign_planner_fixtures import prepare_inputs
from evaluation.c3.recovery_fixture import attestation, resolve_unit
from holdout_brief import brief_case
from identity_fixtures import invite_member
from knowledge_fixtures import accepted

SOURCE = Path(__file__).parent / "evaluation/c3/holdout-v1.json"
LOCKED = "c497ff707c986acaa3c48ba799ab1a378f194d3e7cd4262834d41a4aae0fe477"  # docs/evaluation/C3-HOLDOUT-AND-PILOT.md
BRIEFS = {case["id"]: case for case in json.loads(SOURCE.read_text(encoding="utf-8"))["cases"]}
VAGUE = [key for key, case in BRIEFS.items() if case["workflow"] == "WF-03" and case["facts"][1]["price"]["unit"] == "service"]


def scoped(api):
    owner, recipient = account(api, "UnitStudio"), account(api, "UnitBuyer")
    base = "/api/tenants/" + owner["tenant"]
    scope = make_client_data(api, base, owner, "Unit")
    client, campaign = next(iter(scope["clients"])), next(iter(scope["campaigns"]))
    brand = next(row for row in accepted(api.get(base + "/campaigns", headers=owner["headers"])) if row["id"] == campaign)["brand_id"]
    invite_member(api, base, owner["headers"], recipient["headers"], email=recipient["email"], role="client_viewer", client_id=client)
    return owner, recipient, base, client, brand, campaign


def inputs(api, place, source, **step):
    owner, recipient, _, client, brand, campaign = place
    case = brief_case(source)
    return prepare_inputs(api, owner, recipient, client, brand, campaign, case, workflows=(c3_assets.RESEARCH,), fact_list=case["facts"], **step)


def test_the_locked_set_is_unchanged_and_ten_strategy_briefs_keep_the_vague_unit():
    assert sha256(SOURCE.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == LOCKED
    assert len(VAGUE) == 10 and {BRIEFS[key]["persona"] for key in VAGUE} == {"service", "inhouse"}


@pytest.mark.parametrize("key,unit,line", [("service-01", "visit", "117.000 VND / 1 lượt"), ("inhouse-01", "participant", "137.000 VND / 1 người")])
def test_a_vague_price_is_refused_until_the_unit_on_its_card_is_approved(api, key, unit, line):
    source, steps = BRIEFS[key], []
    with pytest.raises(AssertionError, match="exact selling unit"):
        inputs(api, scoped(api), source)  # without the step nothing starts, as in the recorded runs
    place = scoped(api)
    owner, _, base, _, _, campaign = place

    def state_the_unit(prepared):
        steps.append(resolve_unit(api, source, owner, prepared) | {"marketing": prepared["marketing"]})
        return steps[0]["selection"]

    (snap,), _ = inputs(api, place, source, before_manifest=state_the_unit)
    assert [(s["unit_before"], s["unit_confirmed"], s["source_excerpt"]) for s in steps] == [("service", unit, source["facts"][1]["wording"])]
    # Asked once per price: the next brief of this brand is offered the corrected card and no longer the vague one.
    offered = {row["id"] for row in accepted(api.get(steps[0]["marketing"] + "/choices?kind=claim", headers=owner["headers"]))["items"]}
    assert steps[0]["claim"] in offered and steps[0]["original_claim"] not in offered
    description, price = snap["projection"]["facts"]
    assert (description["id"], price["id"]) == ("F1", "F2")  # the corrected price keeps its place in the brief
    terms = {k: v for k, v in source["facts"][1]["price"].items() if v is not None} | {"unit": unit}
    assert {k: v for k, v in price["price"].items() if v is not None} == terms  # only the unit changed
    assert line in " ".join(fact_lines(price, snap["projection"]))
    root = base + "/campaigns/" + campaign + "/engine/plans"
    plan = create(api, root, owner, {"expected_revision": 0, "key": uuid4().hex, "duration_days": 14, "budget_vnd": 50000, "target_outcome": source["kpi"],
                                     "manifest_ids": [snap["id"]]})
    accepted(api.post(root + "/" + plan["id"] + "/approve", headers=owner["headers"], json={"key": uuid4().hex, "expected_digest": plan["digest"]}))
    active = accepted(api.get(base + "/campaigns/" + campaign + "/engine/planner", headers=owner["headers"]))["active"]
    assert (active["id"], active["selling_unit"]) == (plan["id"], unit)


@pytest.mark.parametrize("wording", ["Giá 117.000 VND/dịch vụ.", "Giá 117.000 VND.", "Giá 117.000 VND/gói."])
def test_a_card_that_names_no_known_unit_is_left_for_people(wording):
    source = BRIEFS["service-01"]
    vague = source | {"facts": [source["facts"][0], source["facts"][1] | {"wording": wording}]}
    with pytest.raises(ValueError):
        attestation(vague, {"claim": "c", "claim_digest": "0" * 64, "offer_digest": "0" * 64})


def test_the_price_form_offers_every_unit_in_words_and_names_the_vague_one_last():
    """Who types the price must be able to choose "Lượt"; without it a service price is typed as "service" and stopped later."""
    script = (Path(__file__).resolve().parents[1] / "app/static/catalog.js").read_text(encoding="utf-8")
    offered = re.findall(r"'([^']+)'", re.search(r"^    unit: \[(.+)\],$", script, re.M)[1])
    assert sorted(offered) == sorted(get_args(Unit)) and offered[-1] == "service"
    words = dict(re.findall(r"^    (\w+): '(.+)',$", script[script.index("const friendly = {"):script.index("const placement")], re.M))
    assert {unit for unit in offered if unit not in words} == {"m²", "kg"}  # already the word people use
    assert words["visit"] == "Lượt" and words["service"] == "Dịch vụ (chưa rõ cách tính)"
