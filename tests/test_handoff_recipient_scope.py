"""Matrix row 3, the Studio content handoff: a Content recipient or a Strategy receipt of another scope named in the body cannot be used here."""

from agency_fixtures import account
from knowledge_fixtures import accepted
from product_guide_fixtures import activate_guide, guide_case
from strategy_runtime_fixtures import commission_lab, prepare_review
from test_content_handoff_admission import counts
from test_research_instruction import api_for_research as research_fixture, pg
from test_strategy_runtime_handoff import terms

api_for_research = research_fixture


@pg
def test_recipient_and_receipt_of_another_scope_cannot_be_used_here(api_for_research):
    api = api_for_research
    outsider = account(api, "HandoffOutsider")
    with guide_case(api) as other, guide_case(api) as ctx, commission_lab(api) as pending:
        # No decision exists yet for this document: the reviewer names the Content recipient in the body.
        prepare_review(api, pending)
        endpoint = pending["studio"] + "/content-handoff"
        qa = pending["reviewer"]["headers"]
        body = terms(accepted(api.get(endpoint, headers=qa)), pending)
        strangers = (outsider["id"], other["owner"]["id"], other["recipient"]["id"])
        for stranger in strangers:
            assert api.post(endpoint, headers=qa, json=body | {"recipient_id": stranger}).status_code == 409
        after = accepted(api.get(endpoint, headers=qa))
        assert after.get("decision") is None and after["status"] == "needs_decision"
        assert not set(strangers) & {row["id"] for row in after["recipients"]}
        # Control: a recipient listed for this document is assigned with the same body.
        decided = accepted(api.post(endpoint, headers=qa, json=body))
        assert decided["decision"]["recipient_id"] == pending["recipient"]["id"]

        # The other tenant's real Strategy receipt, named under this tenant's document: refused, and nothing is recorded.
        foreign = other["guide_request"]["receipt_id"]
        assert foreign != ctx["guide_request"]["receipt_id"]
        before = counts(ctx)
        for actor in ("recipient", "reviewer", "owner"):
            assert api.post(ctx["start_guide"], headers=ctx[actor]["headers"], json={"receipt_id": foreign}).status_code == 404
        assert counts(ctx) == before
        # Control: this document's own receipt starts the guide for its recipient once the release is active.
        activate_guide(api, ctx)
        started = accepted(api.post(ctx["start_guide"], headers=ctx["recipient"]["headers"], json=ctx["guide_request"]))
        assert started["task_id"] and started["manifest_id"]
