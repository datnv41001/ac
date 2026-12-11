"""Facts are numbered in the order the requester lists the claim revisions, whatever their revision ids."""

import json
from types import SimpleNamespace
from uuid import uuid4

from c3_fixtures import capture, prepared
from test_workforce import DATA, workforce as workforce_fixture

from app import c3_projection
from app.c3_evidence_review import chain

workforce = workforce_fixture

FACTS = [{"wording": "Bề mặt nhám", "qualifiers": []}, {"wording": "Chịu nước trong 30 phút", "qualifiers": []}]


def test_facts_are_numbered_in_the_listed_order(api, workforce):
    owner, reader, _, base, root, scope, _, brief = workforce
    api.put(root + "/briefs/" + brief["id"] + "/submission", headers=reader["headers"], json=DATA).raise_for_status()
    prep = prepared(api, owner, base, scope.client, scope.brand, scope.campaign, brief["id"], case={"facts": FACTS})
    wording = dict(zip(prep["params"]["claims"], [fact["wording"] for fact in FACTS], strict=True))
    # The opposite of revision-id order: numbering by revision id cannot pass this by chance.
    listed = sorted(wording, reverse=True)
    prep["params"]["claims"] = listed
    projection = capture(api, owner, prep)["projection"]
    assert [(fact["id"], fact["wording"]) for fact in projection["facts"]] == [("F1", wording[listed[0]]), ("F2", wording[listed[1]])]


def test_knowledge_preview_ignores_the_listed_order(api, workforce):
    owner, reader, _, base, root, scope, _, brief = workforce
    api.put(root + "/briefs/" + brief["id"] + "/submission", headers=reader["headers"], json=DATA).raise_for_status()
    prep = prepared(api, owner, base, scope.client, scope.brand, scope.campaign, brief["id"], case={"facts": FACTS})
    listed = prep["params"]["claims"]
    orders = []
    for claims in (listed, listed[::-1]):
        preview = prep["path"] + "/previews"
        response = api.post(preview, headers=owner["headers"], json={"key": uuid4().hex, "claims": claims, "ttl_seconds": 300})
        response.raise_for_status()
        orders.append([claim["claim_revision"] for claim in json.loads(response.json()["canonical"])["claims"]])
    assert orders == [sorted(listed), sorted(listed)]


def test_a_stored_manifest_is_read_in_the_order_it_was_numbered():
    listed = ["claim-b", "claim-a"]
    current = {"options": {"claims": listed, "workflow": "WF-03"}, "claim_order": "listed"}
    earlier = {"options": {"claims": listed, "workflow": "WF-03"}}  # prepared before listed order applied: numbered by revision id
    assert c3_projection.numbered_claims(current) == listed
    assert c3_projection.numbered_claims(earlier) == ["claim-a", "claim-b"]
    assert c3_projection.recheck_options(current)["claims"] == listed
    assert c3_projection.recheck_options(earlier)["claims"] == ["claim-a", "claim-b"]
    assert c3_projection.recheck_options(earlier)["workflow"] == "WF-03"


def _rows():
    rows = {}

    def add(id_, kind, data, subject=""):
        rows[id_] = SimpleNamespace(id=id_, kind=kind, data=data, digest="digest-" + id_, subject=subject)
        return rows[id_]

    for suffix in ("a", "b"):
        source = add("source-" + suffix, "source", {"document": "document-" + suffix})
        binding = add("binding-" + suffix, "binding", {"source": source.id, "locator": "locator-" + suffix})
        add("claim-" + suffix, "claim", {"binding": binding.id, "assertion": {"placement": {}}})
    add("product", "product", {"name": "Sample"}, "catalog")
    add("market", "market", {"name": "Vietnam"}, "market")
    return SimpleNamespace(get=lambda _model, id_: rows[id_]), rows


def _manifest(store_rows, wordings, *, listed):
    facts = [{"id": f"F{number}", "wording": wording, "qualifiers": [], "category": "description"} for number, wording in enumerate(wordings, 1)]
    payload = {
        "options": {"claims": ["claim-b", "claim-a"], "market": "market"},
        "projection": {"facts": facts},
        "pins": {"dependencies": {row.id: row.digest for row in store_rows.values()}},
        "brief_pins": {"selections": {"product": {"id": "product"}}},
    }
    if listed:
        payload["claim_order"] = "listed"
    return payload


def test_evidence_chain_pairs_each_fact_with_its_own_claim_in_both_manifest_formats():
    store, rows = _rows()
    current = chain(store, _manifest(rows, ("B", "A"), listed=True))
    earlier = chain(store, _manifest(rows, ("A", "B"), listed=False))
    assert (current["F1"]["claim_revision"], current["F2"]["claim_revision"]) == ("claim-b", "claim-a")
    assert (earlier["F1"]["claim_revision"], earlier["F2"]["claim_revision"]) == ("claim-a", "claim-b")
    assert (current["F1"]["document"], earlier["F1"]["document"]) == ("document-b", "document-a")
