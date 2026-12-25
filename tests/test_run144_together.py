"""Parts of run 144 that only mean something together. Each part has its own tests; here one part reads what another one wrote."""
from uuid import uuid4

from knowledge_fixtures import accepted, scope
from test_brand_memory import cafe, campaign, correct, learned  # noqa: F401 - cafe is a fixture
from test_tool_broker import WRITER, Agent, Desk


def test_a_later_invocation_gets_what_an_earlier_campaign_taught(api, cafe):  # noqa: F811
    """A lesson a second person approved reaches the next invocation of the brand as untrusted data, and leaves with its correction."""
    owner, editor, _, path = cafe
    spring, autumn, foreign = campaign(api, owner, path, "Spring"), campaign(api, owner, path, "Autumn"), campaign(api, owner, scope(api, owner, "Tiles"), "Tiles")

    def invocation(row):
        desk = Desk(api, f"/api/tenants/{owner['tenant']}/campaigns/{row['id']}", owner)
        return desk, Agent(api, accepted(desk.open(editor, WRITER, desk.listed(editor, WRITER, ["brand_memory"]))))

    def lessons(agent, row):
        result = agent.call("brand_memory", campaign_id=row["id"])["result"]["structuredContent"]
        assert result["trust"] == "untrusted_data" and result["data"]["more"] is False
        return result["data"]["lessons"]

    text = "Say «ready to brew», never «instant»"
    lesson = learned(api, editor, owner, path, text, learned_in=spring["id"])
    desk, agent = invocation(autumn)
    (seen,) = lessons(agent, autumn)
    assert (seen["text"], seen["revision"], seen["digest"]) == (text, lesson["revision"], lesson["digest"])
    assert seen["why"] and seen["valid_until"] and seen["source"]["type"] == "stated" and seen["offered_because"]["rule"] == "whole_brand"
    assert (desk.calls(agent.invocation)[-1]["tool"], desk.calls(agent.invocation)[-1]["outcome"]) == ("brand_memory", "returned")
    assert lessons(invocation(foreign)[1], foreign) == []

    accepted(correct(api, editor, path, lesson, "Say «ready to brew» on labels only"))
    assert lessons(agent, autumn) == []


def test_the_claim_desk_finds_a_product_without_accents(api, cafe):  # noqa: F811
    """The picker of the claim desk follows the same search rule as the catalog, inside its own brand only."""
    owner, editor, _, path = cafe

    def product(brand, name, code):
        return accepted(api.post(brand.removesuffix("/knowledge") + "/catalog/items", headers=owner["headers"], json={
            "key": uuid4().hex, "expected_revision": 0, "kind": "product", "code": code, "visibility": "internal", "data": {"name": name}}))

    mine = product(path, "Cà phê Rang Mộc", "SYN-ROAST")
    product(scope(api, owner, "Neighbour"), "Cà phê Rang Đậm", "SYN-DARK")

    def found(term):
        answer = accepted(api.get(path + "/claim-desk/placements", headers=editor["headers"], params={"term": term}))
        return [row["id"] for row in answer["products"]]

    assert found("ca phe rang") == found("CÀ PHÊ") == [mine["id"]] and found("trà") == found("%") == []
